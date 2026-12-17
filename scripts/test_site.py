"""The landing page, the README's tables and its charts are made from measurements/ (site/build.py), and
the lab data from the runs in evidence/ (site/collect.py). These fail when one lags behind the other."""
import importlib.util
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def module(name):
    spec = importlib.util.spec_from_file_location(f"site_{name}", ROOT / "site" / f"{name}.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


class SiteTests(unittest.TestCase):
    def test_same_app_and_helpers_in_the_two_matched_runs(self):
        data = module("build").load()
        auto, device = (data["runs"][key][:2] for key in ("auto", "device"))
        for runs in (auto, device):
            self.assertEqual([run["app"] for run in runs], ["Signals", None])
            self.assertEqual([p[0] for p in runs[0]["device"] if p[2] == "app"], ["Signals"])
            for run in runs:
                self.assertEqual(sorted(p[0] for p in run["mac"]), ["SimMetalHost"] * 3 + ["SimRenderServer", "launchd_sim"])
        self.assertEqual(auto[0]["date"], device[0]["date"])

    def test_simslim_boot_figures_are_separate_from_the_app_runs(self):
        build = module("build")
        data = build.load()
        matched, upstream = data["simslim"]["matched"], data["simslim"]["upstream"]
        run = data["runs"]["auto"][0]
        chart = build.chart(data, dark=False)
        self.assertIn("SimSlim auto", chart)
        self.assertIn(f"SimSlim {matched['version']} auto", build.numbers(data))
        self.assertIn(build.megabytes(build.total(run)[0]), chart)
        upstream["bootMB"]["auto"] = 123
        page = build.page_data(data)
        self.assertEqual(page["simslim"]["upstream"]["bootMB"]["auto"], 123)
        self.assertEqual(page["runs"]["auto"][0], run)
        self.assertEqual(build.chart(data, dark=False), chart)
        self.assertNotIn("123 MB", build.numbers(data))
        self.assertIn(upstream["source"], build.numbers(data))

    def test_the_page_and_the_readme_are_made_from_the_measurements(self):
        build = module("build")
        stale = [str(path.relative_to(ROOT)) for path, text in build.outputs(build.load()).items()
                 if not path.exists() or path.read_text() != text]
        self.assertEqual(stale, [], "these lag behind measurements/: run python3 site/build.py")

    def test_a_film_a_readme_links_to_is_one_the_publication_puts_beside_the_page(self):
        linked = {name for readme in (ROOT / "README.md", ROOT / "bluetooth" / "claw" / "README.md")
                  for name in re.findall(r"everlof\.github\.io/attrapp/([\w-]+\.mp4)", readme.read_text())}
        self.assertTrue(linked)
        for name in linked:
            self.assertTrue((ROOT / "measurements" / "clips" / name).is_file(), f"{name} is not in measurements/clips/")

    @unittest.skipUnless((ROOT / "site" / "collect.py").exists(), "the collector is only in the lab's own copy")
    def test_another_device_s_helpers_are_not_counted(self):
        # A weighing of 8 December: the shared device's four helpers and launchd_sim, and the four of a device that
        # another session booted meanwhile, which has its own launchd_sim elsewhere (TODO T57).
        weighed = {"SimRenderServer 95206": 94.7, "SimMetalHost 95207": 7.3, "SimMetalHost 95208": 7.3, "SimMetalHost 95209": 39.2,
                   "launchd_sim 95210": 5.3, "SimRenderServer 96541": 93.0, "SimMetalHost 96545": 7.3, "SimMetalHost 96548": 7.3,
                   "SimMetalHost 96550": 15.9}
        kept = dict(module("collect").own_helpers(weighed))
        self.assertEqual(sorted(kept), ["SimMetalHost 95207", "SimMetalHost 95208", "SimMetalHost 95209", "SimRenderServer 95206", "launchd_sim 95210"])
        self.assertEqual(dict(module("collect").own_helpers({"SimRenderServer 1": 9.0, "SimMetalHost 2": 7.0})), {"SimRenderServer 1": 9.0, "SimMetalHost 2": 7.0})

    @unittest.skipUnless((ROOT / "evidence").is_dir() and (ROOT / "site" / "collect.py").exists(),
                         "the runs are only on the Mac that made them")
    def test_the_measurements_have_the_newest_runs(self):
        collect = module("collect")
        have = json.loads((ROOT / "measurements" / "landing.json").read_text()).get("chosen", {})
        self.assertEqual(have, collect.selection(),
                         "evidence/ has newer runs than measurements/: run python3 site/collect.py, then python3 site/build.py")


if __name__ == "__main__":
    unittest.main()
