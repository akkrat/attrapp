# Measurements

Our recorded runs are in [landing.json](landing.json) and the page's screenshots in [pictures/](pictures).
[clips/](clips) holds the films the READMEs link to, each with a still of it.
The publication puts each film beside the page, since GitHub's file view has no player for one.

[simslim.json](simslim.json) identifies the two runs with the same app and the older fixed profile. It also
records [MobAI's measurements](https://github.com/MobAI-App/simslim/pull/85) at boot and after an app quit.
Those are separate from our process lists. The calculator uses the app-open samples in `landing.json`.

For `runs.auto` and `runs.device`, the first two samples come from fresh iPhone 18 Pro devices on
iOS 27.2. We ran them one at a time on the same Mac. We took a sample 60 seconds after `simctl bootstatus`
finished, installed the same build of [Signals](../experiments/signals/App/Signals.swift) on each, then
took another 60 seconds after `simctl launch` returned. The app stayed on its first screen. In both cases
we counted every process under the device's `launchd_sim`, plus `launchd_sim` itself, one render server
and three Metal hosts. We took screenshots after the second sample. The app-open sample comes first
in the file and supplies the chart and calculator.

The [open-source app samples](showcase.md) record source revisions, checked interactions, limitations,
and credits for the gallery's NetNewsWire and Ice Cubes captures.

- `python3 site/build.py` makes [site/index.html](../site/index.html)'s data, the README's tables and its charts from
  this folder and nothing else, so they can be made again wherever the repository is.
- `scripts/test_site.py`, which runs with the other unit tests, fails when the page or the README differs from what
  this folder says.
- `python3 site/collect.py` writes the lab data on the Mac that made the runs. It leaves `simslim.json` alone. The test
  fails on that Mac as well when a newer journey has passed than this folder has, of the two kinds it takes new each
  time: [experiments/costs_device.py](../experiments/costs_device.py), what a device weighs as an agent uses it, and
  `scripts/validate_shared.py`, two agents' devices on one shared device, which runs the lab's own probe and stays in
  the lab's repository.

Memory is each process's physical footprint, what Activity Monitor shows, in MB.

| In landing.json | What it is |
| --- | --- |
| `runs` | Each option's measurements, with every process in the device and CoreSimulator's helpers on the Mac. The first is the one the page leads with. |
| `costs` | The journey of `costs_device.py`, step by step, with what started and stopped at each step. |
| `installations` | One shared device with none to five copies of an app. |
| `blind` | Coding agents that were told nothing about attrapp, and their devices at the heaviest. |
| `bluetooth` | The Bluetooth stand-in's runs. |
| `pictures` | Which run each screenshot came from. |
| `clips` | Which run each clip came from, its size, and its still. |
| `chosen` | The runs taken new each time, as `collect.py` took them. |
