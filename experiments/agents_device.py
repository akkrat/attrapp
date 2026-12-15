#!/usr/bin/env python3
"""Agents at once, each building an app in a git worktree of its own with Xcode's shared compile cache and trying it
in a device of its own: in light devices and in whole Simulators (TODO T85).

    agents_device.py run LABEL [--agents=4] [--rounds=2] [--modes=light,whole] [--iterations=2] [--shots=3]
                               [--builds=plain,seed,warm]

The app is NetNewsWire at the showcase's revision (build/showcase-sources-1/NetNewsWire, measurements/showcase.md),
the scheme NetNewsWire-iOS, Debug, for the Simulator; its test plan holds the app's iOS unit tests. The build settings
are a recipe published for agents that work in parallel worktrees (`recipe`): Xcode 26's compilation cache in one
folder that every build shares, Xcode 27's prefix mapping with the worktree's root mapped, so that the same source in
another folder is the same to the cache, and indexing off. Each worktree has its own DerivedData, inside it. The
lab's cache is build/LABEL/cache rather than the one in ~/Library, so that it starts empty.

Untimed, first: a worktree for each agent and for the builds below, with the file NetNewsWire's
buildscripts/updateSecrets.sh writes and the packages resolved into it, and a device for each agent, "SIMULACRUM
AGENT N", an iPhone 18 Pro on iOS 27.2, made when it is missing and booted once whole, since a device's first boot
migrates its data. Then, timed, with none of this tool's devices up:

    plain   a build in a worktree of its own with none of the recipe and a fresh DerivedData
    seed    a build with the recipe, into the empty cache
    warm    a build with the recipe in another worktree, a fresh DerivedData, the cache as the seed left it

Then ROUNDS rounds of each MODE, light, whole, whole, light and so on, so that a Mac that grows busier or quieter
weighs on both alike. In a round every agent starts at once. Its device is booted in the round's mode, as
timing_device.py boots it, and ITERATIONS times the agent adds a line of its own to iOS/AppDelegate.swift, builds for
testing with the recipe (the first time into a fresh DerivedData), installs the app, launches it, takes SHOTS
screenshots and runs the unit tests with `xcodebuild test-without-building`. Then the app is uninstalled, untimed, and
the device shut down.

Every five seconds the Mac's swap, compressor, free memory, the kernel's memory pressure level and the free disk are
read and kept. When the level stays critical or the disk runs low, the builds and tests under way are ended, the
devices shut down and no further round runs. A round's DerivedData is removed when the round is over, since each
build of NetNewsWire takes gigabytes; the build logs are kept, compressed. evidence/LABEL keeps them, the tests'
output and the pictures, and result.json the seconds and the memory, with each mode's medians.

It boots AGENTS Simulator devices at once, whole among them: ask first.
"""
import gzip
import json
import os
import pathlib
import plistlib
import re
import shutil
import signal
import statistics
import subprocess
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import timing_device as timing                    # a device made whole or light while it is shut down
import xctest_device as xctest                    # simctl, the lab's devices and test runs

ROOT, light_device, say = xctest.ROOT, xctest.light_device, xctest.say
SOURCE = ROOT / "build/showcase-sources-1/NetNewsWire"
REVISION = "e0780be604470300665e4ee392108d710481b1fd"
SECRETS = "Modules/Secrets/Sources/Secrets/SecretKey.swift"   # what buildscripts/updateSecrets.sh writes; not in git
EDITED = "iOS/AppDelegate.swift"
SCHEME = "NetNewsWire-iOS"
APP = "DerivedData/Build/Products/Debug-iphonesimulator/NetNewsWire.app"
NAME = "SIMULACRUM AGENT {}"
MODES = ("light", "whole")
BUILDS = ("plain", "seed", "warm")
EACH = ("build", "install", "launch", "screenshots", "unit tests")
# What the showcase's build of NetNewsWire set (measurements/showcase.md), in every build here.
SHOWCASE = ["ARCHS=arm64", "ONLY_ACTIVE_ARCH=YES", "CODE_SIGNING_ALLOWED=NO", "CODE_SIGNING_REQUIRED=NO",
            "ORGANIZATION_IDENTIFIER=org.attrapp.showcase", "DEVELOPMENT_TEAM=", "DEVELOPER_ENTITLEMENTS=-dev"]
# kern.memorystatus_vm_pressure_level is 1 normal, 2 warning, 4 critical: critical for this many readings in a row
# stops the rounds, as does less free disk than this, in GB.
CRITICAL, READINGS, DISK = 4, 3, 6


def recipe(worktree, cache):
    """The recipe's build settings as published, but for the cache's folder and the worktree's root."""
    return ["COMPILATION_CACHE_ENABLE_CACHING=YES", f"COMPILATION_CACHE_CAS_PATH={cache}",
            "SWIFT_ENABLE_PREFIX_MAPPING=YES", "SWIFT_ENABLE_PROJECT_PREFIX_MAPPING=YES",
            "CLANG_ENABLE_PREFIX_MAPPING=YES", "CLANG_ENABLE_PROJECT_PREFIX_MAPPING=YES",
            f"SWIFT_OTHER_PREFIX_MAPPINGS={worktree}=/^wt", f"CLANG_OTHER_PREFIX_MAPPINGS={worktree}=/^wt",
            "COMPILER_INDEX_STORE_ENABLE=NO", "INDEX_ENABLE_DATA_STORE=NO"]


def memory():
    """The Mac's memory and free disk now."""
    def sysctl(name):
        return subprocess.run(["sysctl", "-n", name], capture_output=True, text=True, timeout=30).stdout.strip()

    pages = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=30).stdout
    size = int(re.search(r"page size of (\d+) bytes", pages).group(1))

    def gigabytes(name):
        return round(int(re.search(rf"{name}:\s+(\d+)", pages).group(1)) * size / 2**30, 2)
    swap = float(re.search(r"used = ([\d.]+)M", sysctl("vm.swapusage")).group(1))
    return dict(at=round(time.time(), 1), swapGB=round(swap / 1024, 2), compressorGB=gigabytes("Pages occupied by compressor"),
                freeGB=gigabytes("Pages free"), pressure=int(sysctl("kern.memorystatus_vm_pressure_level")),
                diskGB=round(shutil.disk_usage(ROOT).free / 2**30, 1), load=round(os.getloadavg()[0]))


class Meter(threading.Thread):
    """Reads the Mac's memory every five seconds, with the phase it is in, and says stop when the kernel's level stays
    critical or the disk runs low. `too_heavy` is what xctest_device.xcodebuild asks of a watch."""

    def __init__(self):
        super().__init__(daemon=True)
        self.readings, self.phase, self.done, self.stop, self.why = [], "prepare", threading.Event(), threading.Event(), None

    @property
    def too_heavy(self):
        return self.stop.is_set()

    def run(self):
        critical = 0
        while not self.done.wait(5):
            try:
                now = memory()
            except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
                continue
            self.readings.append(dict(now, phase=self.phase))
            critical = critical + 1 if now["pressure"] >= CRITICAL else 0
            if not self.stop.is_set() and (critical >= READINGS or now["diskGB"] < DISK):
                self.why = (f"the kernel's memory pressure was critical for {critical * 5} s" if critical >= READINGS
                            else f"{now['diskGB']} GB of disk left")
                say("stopping:", self.why)
                self.stop.set()

    def held(self, began, ended):
        """The most the Mac's memory came to between two moments, and how far its swap grew."""
        window = [each for each in self.readings if began <= each["at"] <= ended]
        if not window:
            return {}
        return dict(readings=len(window), swapGB=max(each["swapGB"] for each in window),
                    swapGrewGB=round(max(each["swapGB"] for each in window) - window[0]["swapGB"], 2),
                    compressorGB=max(each["compressorGB"] for each in window), freeGB=min(each["freeGB"] for each in window),
                    pressure=max(each["pressure"] for each in window), load=max(each["load"] for each in window),
                    diskGB=min(each["diskGB"] for each in window))


def ended(process, why):
    """The process and what it started ended, first asked and then made to."""
    for sign in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sign)
            process.wait(20)
            break
        except (OSError, subprocess.TimeoutExpired):
            continue
    return why


def build(folder, log, settings, meter, limit=3600):
    """One `xcodebuild build-for-testing` of a worktree, its output kept compressed: its seconds, how it ended and what
    its output says of the compile cache."""
    command = ["/usr/bin/xcodebuild", "build-for-testing", "-project", str(folder / "NetNewsWire.xcodeproj"), "-scheme", SCHEME,
               "-configuration", "Debug", "-sdk", "iphonesimulator", "-destination", "generic/platform=iOS Simulator",
               "-derivedDataPath", str(folder / "DerivedData"), "-clonedSourcePackagesDirPath", str(folder / "SourcePackages"),
               "-disableAutomaticPackageResolution", *SHOWCASE, *settings]
    began, ending = time.monotonic(), None
    with open(log, "w") as output:
        process = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
        while process.poll() is None:
            if time.monotonic() - began > limit:
                ending = ended(process, f"ended by this tool after {limit} s")
            elif meter.stop.is_set():
                ending = ended(process, f"ended by this tool: {meter.why}")
            if ending:
                break
            time.sleep(1)
    seconds = round(time.monotonic() - began, 1)
    text = log.read_text(errors="replace")
    with open(log, "rb") as plain, gzip.open(f"{log}.gz", "wb") as packed:
        shutil.copyfileobj(plain, packed)
    log.unlink()
    succeeded = "** TEST BUILD SUCCEEDED **" in text
    return dict(seconds=seconds, exit=0 if succeeded else process.returncode or 1, ending=ending,
                cache={word: len(re.findall(rf"(?i)cache {word}", text)) for word in ("hit", "miss")},
                said=list(dict.fromkeys(line.strip()[:300] for line in text.splitlines() if re.search(r"\berror:", line)))[:8])


def worktree(folder, out):
    """A worktree of NetNewsWire at the showcase's revision, with the secrets file and the packages resolved into it."""
    subprocess.run(["git", "-C", str(SOURCE), "worktree", "add", "--detach", str(folder), REVISION], check=True, capture_output=True, timeout=600)
    shutil.copyfile(SOURCE / SECRETS, folder / SECRETS)
    with open(out / f"resolve-{folder.name}.txt", "w") as output:
        done = subprocess.run(["/usr/bin/xcodebuild", "-resolvePackageDependencies", "-project", str(folder / "NetNewsWire.xcodeproj"),
                               "-scheme", SCHEME, "-clonedSourcePackagesDirPath", str(folder / "SourcePackages")],
                              stdout=output, stderr=subprocess.STDOUT, timeout=1200)
    assert done.returncode == 0, f"the packages of {folder.name} were not resolved: evidence/{out.name}/resolve-{folder.name}.txt"


def gigabytes(folder):
    done = subprocess.run(["du", "-sk", str(folder)], capture_output=True, text=True, timeout=600)
    return round(int(done.stdout.split()[0]) / 2**20, 2) if done.returncode == 0 and done.stdout else None


def agent(number, out, folder, udid, cache, label, index, iterations, shots, meter, start):
    """One agent's work in a round: its device booted, ITERATIONS times a change, a build and the app tried, the device
    shut down. The seconds of each step, and what went wrong."""
    run = dict(agent=number, steps={}, iterations=[], said={})
    bundle = None

    def simctl(into, name, *arguments, limit=600):
        # A step that runs out of time is kept with the time it was given: in a whole device under four builds, the
        # launch of agents-1 ran past 180 s in every agent.
        begun = time.monotonic()
        try:
            done = xctest.simctl(*arguments, limit=limit)
        except subprocess.TimeoutExpired:
            into[name] = dict(seconds=round(time.monotonic() - begun, 2), exit="timed out")
            raise AssertionError(f"{name} ran past {limit} s")
        into[name] = dict(seconds=round(time.monotonic() - begun, 2), exit=done.returncode)
        if done.returncode:
            run["said"][name] = (done.stderr or done.stdout).strip()[-300:]
        return done

    def tidy(*arguments, limit=600):
        """What is done after the work, whatever became of it: a call that runs out of time is written down, not raised."""
        try:
            done = xctest.simctl(*arguments, limit=limit)
            if done.returncode:
                run["said"][arguments[0]] = (done.stderr or done.stdout).strip()[-300:]
        except subprocess.TimeoutExpired:
            run["said"][arguments[0]] = f"ran past {limit} s"

    start.wait()
    began = time.monotonic()
    try:
        done = xctest.simctl("boot", udid, limit=600)
        if done.returncode == 0:
            done = xctest.simctl("bootstatus", udid, limit=900)
        run["steps"]["boot"] = dict(seconds=round(time.monotonic() - began, 2), exit=done.returncode)
        assert done.returncode == 0, f"the device did not boot: {(done.stderr or done.stdout).strip()[-300:]}"
        for iteration in range(1, iterations + 1):
            assert not meter.stop.is_set(), meter.why
            each = dict(iteration=iteration)
            run["iterations"].append(each)
            with open(folder / EDITED, "a") as source:
                source.write(f"// {label}: agent {number}, round {index}, change {iteration}\n")
            each["build"] = build(folder, out / f"build-{iteration}.txt", recipe(folder, cache), meter)
            assert each["build"]["exit"] == 0, f"build {iteration}: {each['build']['ending'] or each['build']['said']}"
            app = folder / APP
            bundle = plistlib.loads((app / "Info.plist").read_bytes())["CFBundleIdentifier"]
            simctl(each, "install", "install", udid, str(app))
            simctl(each, "launch", "launch", udid, bundle, limit=600)
            begun, taken = time.monotonic(), []
            for shot in range(shots):
                taken.append(xctest.simctl("io", udid, "screenshot", str(out / f"shot-{iteration}-{shot + 1}.png"), limit=120).returncode)
            each["screenshots"] = dict(seconds=round(time.monotonic() - begun, 2), exit=max(taken, default=1))
            there = out / f"tests-{iteration}"
            there.mkdir()
            xctestrun = next(iter(sorted((folder / "DerivedData/Build/Products").glob("*.xctestrun"))))
            outcome = xctest.xcodebuild(there, "unit", xctestrun, udid, 900, meter)
            each["unit tests"] = dict(seconds=outcome["seconds"], exit=0 if outcome["verdict"] == "succeeded" else 1, verdict=outcome["verdict"],
                                      cases=len(outcome["cases"]), failed=[case["test"] for case in outcome["cases"] if case["result"] == "failed"],
                                      ending=outcome["ending"], said=outcome["said"][:4])
    except (AssertionError, ValueError, KeyError, StopIteration, subprocess.SubprocessError, OSError) as error:
        run["stopped"] = f"{type(error).__name__}: {error}"
        say(f"agent {number}: stopped:", run["stopped"])
    finally:
        if bundle:
            tidy("uninstall", udid, bundle)
        begun = time.monotonic()
        tidy("shutdown", udid)
        run["steps"]["shutdown"] = dict(seconds=round(time.monotonic() - begun, 2), exit=0 if "shutdown" not in run["said"] else 1)
        run["wall"] = round(time.monotonic() - began, 1)
        run["seconds"] = round(sum(step["seconds"] for step in run["steps"].values())
                               + sum(each[name]["seconds"] for each in run["iterations"] for name in EACH if name in each), 1)
        run["complete"] = ("stopped" not in run and len(run["iterations"]) == iterations
                           and all(step["exit"] == 0 for step in run["steps"].values())
                           and all(each.get(name, {}).get("exit") == 0 for each in run["iterations"] for name in EACH))
    return run


def one(index, mode, out, agents, cache, label, iterations, shots, meter):
    """A round: every agent at once, its device booted as MODE and a fresh DerivedData."""
    there = out / f"{index}-{mode}"
    levels = {}
    for number, (folder, udid) in agents.items():
        (there / f"agent-{number}").mkdir(parents=True)
        levels[number] = timing.prepare(udid, mode, there / f"agent-{number}")
        shutil.rmtree(folder / "DerivedData", ignore_errors=True)
    meter.phase = there.name
    start, runs = threading.Event(), {}

    def work(number, folder, udid):
        # An agent whose thread fails still leaves its line in the round; in agents-1 one that did took the round with it.
        try:
            runs[number] = agent(number, there / f"agent-{number}", folder, udid, cache, label, index, iterations, shots, meter, start)
        except Exception as error:
            runs[number] = dict(agent=number, steps={}, iterations=[], said={}, stopped=f"{type(error).__name__}: {error}",
                                seconds=None, wall=None, complete=False)
    threads = [threading.Thread(target=work, args=(number, folder, udid)) for number, (folder, udid) in agents.items()]
    for thread in threads:
        thread.start()
    began, clock = time.time(), time.monotonic()
    start.set()
    for thread in threads:
        thread.join()
    seconds, ended_at = round(time.monotonic() - clock, 1), time.time()
    for number, (folder, udid) in agents.items():
        runs[number]["level"] = levels[number]
        shutil.rmtree(folder / "DerivedData", ignore_errors=True)
    return dict(round=index, mode=mode, seconds=seconds, agents=[runs[number] for number in sorted(runs)],
                memory=meter.held(began, ended_at), macSlept=timing.slept(began, clock),
                stopped=meter.why if meter.stop.is_set() else None, complete=all(run["complete"] for run in runs.values()))


def medians(rounds):
    """Each mode's medians from its complete rounds: a round's seconds, an agent's, each step's, and the Mac's memory."""
    found = {}
    for mode in dict.fromkeys(each["mode"] for each in rounds):
        done = [each for each in rounds if each["mode"] == mode and each["complete"] and not each["macSlept"]]
        if not done:
            continue
        runs = [run for each in done for run in each["agents"]]
        steps = {name: round(statistics.median(run["steps"][name]["seconds"] for run in runs), 1) for name in ("boot", "shutdown")}
        for iteration in range(len(runs[0]["iterations"])):
            for name in EACH:
                steps[f"{name} {iteration + 1}"] = round(statistics.median(run["iterations"][iteration][name]["seconds"] for run in runs), 1)
        found[mode] = dict(rounds=len(done), seconds=round(statistics.median(each["seconds"] for each in done), 1),
                           agentSeconds=round(statistics.median(run["seconds"] for run in runs), 1), steps=steps,
                           memory={key: round(statistics.median(each["memory"][key] for each in done), 2)
                                   for key in ("swapGrewGB", "swapGB", "compressorGB", "freeGB", "pressure")
                                   if all(key in each["memory"] for each in done)})
    return found


def run(label, agents=4, rounds=2, modes=MODES, iterations=2, shots=3, builds=BUILDS):
    out = ROOT / "evidence" / label
    out.mkdir(parents=True)                          # a label is used once
    place = ROOT / "build" / label
    place.mkdir(parents=True)
    cache = place / "cache"
    version = subprocess.run(["/usr/bin/xcodebuild", "-version"], capture_output=True, text=True, timeout=120).stdout.split()
    booted = json.loads(xctest.simctl("list", "-j", "devices", "booted", limit=180).stdout or "{}").get("devices", {})
    result = dict(label=label, app=dict(name="NetNewsWire", revision=REVISION, scheme=SCHEME), recipe=recipe("WORKTREE", "CACHE"),
                  showcase=SHOWCASE, agents=agents, modes=list(modes), roundsOfEachMode=rounds, iterations=iterations, shots=shots,
                  xcode=" ".join(version[:2]), mac=dict(memoryGB=round(int(subprocess.check_output(["sysctl", "-n", "hw.memsize"])) / 2**30),
                                                         cores=int(subprocess.check_output(["sysctl", "-n", "hw.ncpu"]))),
                  othersBooted=sum(len(group) for group in booted.values()), builds={}, rounds=[], checks={})
    meter, devices, began = Meter(), {}, time.time()
    meter.start()
    try:
        names = [*(name for name in ("plain", "seed") if name in builds), *(f"agent-{number}" for number in range(1, agents + 1))]
        say(f"worktrees: {', '.join(names)}")
        for name in names:
            worktree(place / name, out)
        first = out / "first-boots"
        first.mkdir()
        for number in range(1, agents + 1):
            udid, state = xctest.device(NAME.format(number))
            assert state == "Shutdown", f"{NAME.format(number)} is {state}; shut it down first"
            devices[number] = udid
            say(f"{NAME.format(number)}: a first boot, whole")
            light_device.remove(udid)
            xctest.boot_real(udid, [], first)
            begun = time.monotonic()
            for arguments, limit in ((("boot", udid), 600), (("bootstatus", udid), 1200)):
                done = xctest.simctl(*arguments, limit=limit)
                assert done.returncode == 0, f"simctl {arguments[0]} exited {done.returncode}: {(done.stderr or done.stdout).strip()[-300:]}"
            xctest.simctl("shutdown", udid, limit=300)
            result.setdefault("firstBoots", []).append(round(time.monotonic() - begun, 1))
        for name in builds:
            folder = place / ("agent-1" if name == "warm" else name)
            meter.phase, begun = name, time.time()
            say(f"build: {name}")
            done = result["builds"][name] = build(folder, out / f"build-{name}.txt", [] if name == "plain" else recipe(folder, cache), meter)
            done["memory"] = meter.held(begun, time.time())
            shutil.rmtree(folder / "DerivedData", ignore_errors=True)
            say(f"build: {name} in {done['seconds']} s, exit {done['exit']}, cache lines {done['cache']}")
            assert done["exit"] == 0, f"the {name} build failed: {done['ending'] or done['said']}"
            if name == "seed":
                result["cacheGBAfterSeed"] = gigabytes(cache)
        order = [mode for index in range(rounds) for mode in (modes if index % 2 == 0 else modes[::-1])]
        for index, mode in enumerate(order, 1):
            if meter.stop.is_set():
                break
            say(f"round {index}: {mode}, {agents} agents at once")
            done = one(index, mode, out, {number: (place / f"agent-{number}", udid) for number, udid in devices.items()},
                       cache, label, iterations, shots, meter)
            result["rounds"].append(done)
            (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
            say(f"round {index}: {mode} in {done['seconds']} s; agents " + ", ".join(f"{run['seconds']}" for run in done["agents"])
                + f"; swap grew {done['memory'].get('swapGrewGB')} GB to {done['memory'].get('swapGB')}, compressor {done['memory'].get('compressorGB')} GB,"
                + f" pressure {done['memory'].get('pressure')}" + ("" if done["complete"] else "; not complete: "
                + "; ".join(f"agent {run['agent']}: {run.get('stopped') or run['said']}" for run in done["agents"] if not run["complete"])))
    except (AssertionError, ValueError, KeyError, subprocess.SubprocessError, OSError) as error:
        result["stopped"] = f"{type(error).__name__}: {error}"
        say("stopped:", result["stopped"])
    finally:
        meter.done.set()
        meter.join(30)
        for number, udid in devices.items():
            if xctest.device(NAME.format(number))[1] != "Shutdown":
                xctest.simctl("shutdown", udid, limit=300)
            light_device.remove(udid)                # whole again, as the lab's devices are left
            xctest.boot_real(udid, [], out)
        result["cacheGB"] = gigabytes(cache)
        result["medians"] = medians(result["rounds"])
        light, whole = (result["medians"].get(mode, {}).get("seconds") for mode in ("light", "whole"))
        if light and whole:
            result["medians"]["light"]["ofWhole"] = round(light / whole, 2)
        checks = result["checks"]
        checks["every build succeeded"] = bool(result["builds"]) and all(done["exit"] == 0 for done in result["builds"].values())
        checks["every agent of every round did every step"] = bool(result["rounds"]) and all(done["complete"] for done in result["rounds"])
        checks["the light rounds were booted empty"] = all((run.get("level") or {}).get("level") == "empty"
                                                           for done in result["rounds"] if done["mode"] == "light" for run in done["agents"])
        checks["the Mac did not sleep in a round"] = not any(done["macSlept"] for done in result["rounds"])
        checks["no round was stopped for memory or disk"] = not meter.stop.is_set()
        checks["every mode has a complete round"] = all(mode in result["medians"] for mode in modes)
        result["passed"] = all(checks.values()) and "stopped" not in result
        result["secondsUp"] = round(time.time() - began, 1)
        result["readings"] = meter.readings
        (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
        for name, done in result["builds"].items():
            say(f"build {name}: {done['seconds']} s")
        for mode, found in result["medians"].items():
            say(f"{mode}: a round {found['seconds']} s, an agent {found['agentSeconds']} s (median of {found['rounds']} rounds)"
                + (f", {found['ofWhole']} of whole" if "ofWhole" in found else "") + f"; {found['memory']}; "
                + ", ".join(f"{name} {seconds}" for name, seconds in found["steps"].items()))
        for name, ok in checks.items():
            say("ok  " if ok else "FAIL", name)
        say(f"evidence/{label}/result.json after {result['secondsUp']} s")
    return result


def main():
    arguments = sys.argv[1:]
    options = dict(part[2:].split("=", 1) for part in arguments if part.startswith("--") and "=" in part)
    words = [part for part in arguments if not part.startswith("--")]
    if len(words) != 2 or words[0] != "run":
        print(__doc__)
        return 2
    modes = tuple(options.get("modes", ",".join(MODES)).split(","))
    builds = tuple(name for name in options.get("builds", ",".join(BUILDS)).split(",") if name)
    if not modes or set(modes) - set(MODES) or set(builds) - set(BUILDS):
        print(f"modes are among {', '.join(MODES)}, builds among {', '.join(BUILDS)}")
        return 2
    result = run(words[1], int(options.get("agents", 4)), int(options.get("rounds", 2)), modes, int(options.get("iterations", 2)),
                 int(options.get("shots", 3)), builds)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
