import unittest
from perc6_health import collect

LD = "Virtual Drive: 0 (Target Id: 0)\nState: Optimal\nCurrent Cache Policy: WriteBack, ReadAhead\n"
PD = "Enclosure Device ID: 32\nSlot Number: 2\nFirmware state: Online, Spun Up\n"
BBU = "Battery State: Operational\nBattery Replacement required: No\nPack is about to fail: No\nBattery Pack Missing: No\nLearn Cycle Active: No\n"

class TestRaid(unittest.TestCase):
    def sample(self, ld=LD, pd=PD, bbu=BBU, progress=""):
        return collect(lambda *args: {"-LDInfo": ld, "-PDList": pd,
            "-AdpBbuCmd": bbu, "-PDRbld": progress}[args[0]])

    def test_healthy(self):
        r = self.sample()
        self.assertEqual(r["raid_virtual_disk"], "Optimal")
        self.assertEqual(r["raid_battery"], "Healthy")
        self.assertEqual(r["raid_rebuild"], "Idle")
        self.assertIsNone(r["raid_rebuild_progress"])

    def test_degraded(self):
        self.assertEqual(self.sample(ld=LD.replace("Optimal", "Degraded"))["raid_virtual_disk"], "Degraded")

    def test_offline(self):
        self.assertEqual(self.sample(ld=LD + LD.replace("Optimal", "Offline"))["raid_virtual_disk"], "Offline")

    def test_rebuild(self):
        r = self.sample(pd=PD.replace("Online", "Rebuild"), progress="Completed 64%")
        self.assertEqual(r["raid_rebuild_progress"], "[32:2] 64%")

    def test_unknown_progress(self):
        self.assertEqual(self.sample(pd=PD.replace("Online", "Rebuild"))["raid_rebuild_progress"], "[32:2] unknown")

    def test_missing(self):
        r = self.sample(ld="", pd="", bbu="")
        for key in ("raid_virtual_disk", "raid_rebuild", "raid_battery"):
            self.assertEqual(r[key], "Unavailable")

    def test_battery_failure(self):
        self.assertEqual(self.sample(bbu=BBU.replace("required: No", "required: Yes"))["raid_battery"], "Failed")

    def test_learning(self):
        self.assertEqual(self.sample(bbu=BBU.replace("Active: No", "Active: Yes"))["raid_battery"], "Maintenance")

    def test_partial(self):
        self.assertEqual(self.sample(ld=LD + "Virtual Drive: 1")["raid_virtual_disk"], "Unavailable")

if __name__ == "__main__":
    unittest.main()
