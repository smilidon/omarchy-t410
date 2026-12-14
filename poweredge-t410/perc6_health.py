"""Read-only PERC 6/i telemetry. No third-party Python dependencies."""
import re
import subprocess
import time

CLI = "/usr/local/sbin/MegaCli64"

def collect(run=None):
    deadline = time.monotonic() + 30
    def command(*args):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return ""
        try:
            p = subprocess.run([CLI, *args], capture_output=True, text=True,
                               timeout=min(8, remaining), errors="replace")
            if p.returncode or not re.search(r"Exit Code:\s*0x0+\b", p.stdout, re.I):
                return ""
            return p.stdout
        except (OSError, subprocess.TimeoutExpired):
            return ""
    query = run or command
    # This host has one controller; explicitly target adapter zero.
    ld = query("-LDInfo", "-Lall", "-a0")
    pd = query("-PDList", "-a0")
    bbu = query("-AdpBbuCmd", "-GetBbuStatus", "-a0")
    states = re.findall(r"^\s*State\s*:\s*(.+)$", ld, re.M)
    count = len(re.findall(r"^\s*Virtual Drive:\s*\d+", ld, re.M))
    known = bool(count and count == len(states) and all(
        s.strip().lower() in ("optimal", "degraded", "offline", "partially degraded")
        for s in states))
    normalized = [s.strip().lower() for s in states]
    vd = ("Offline" if "offline" in normalized else
          "Degraded" if any("degraded" in s for s in normalized) else
          "Optimal" if known else "Unavailable")
    disks = re.split(r"(?m)^\s*Enclosure Device ID:\s*", pd)[1:]
    rebuilds = []
    complete = bool(disks)
    for disk in disks:
        enc = re.match(r"(\d+)", disk)
        slot = re.search(r"(?m)^\s*Slot Number:\s*(\d+)", disk)
        state = re.search(r"(?m)^\s*Firmware state:\s*(.+)$", disk)
        if not (enc and slot and state):
            complete = False
            continue
        if "rebuild" in state[1].lower():
            address = "[" + enc[1] + ":" + slot[1] + "]"
            progress = query("-PDRbld", "-ShowProg", "-PhysDrv", address, "-a0")
            match = re.search(r"(\d{1,3})\s*%\s*(?:complete|completed)?", progress, re.I)
            percent = int(match[1]) if match and int(match[1]) <= 100 else None
            rebuilds.append((address, percent))
    rebuild = ("Rebuilding" if rebuilds else "Idle" if complete else "Unavailable")
    def field(name):
        m = re.search(r"(?im)^\s*" + re.escape(name) + r"\s*:\s*(.+)$", bbu)
        return m[1].strip().lower() if m else None
    flags = [field(x) for x in ("Battery Replacement required", "Pack is about to fail",
                               "Battery Pack Missing")]
    learning = field("Learn Cycle Active")
    battery = ("Failed" if "yes" in flags else
               "Maintenance" if learning == "yes" else
               "Healthy" if flags == ["no"] * 3 and learning == "no"
               and field("Battery State") in ("optimal", "operational") else "Unavailable")
    policies = re.findall(r"(?m)^\s*Current Cache Policy:\s*([^,\n]+)", ld)
    return {
        "raid_virtual_disk": vd,
        "raid_rebuild": rebuild,
        "raid_rebuild_progress": "; ".join(
            a + " " + (str(p) + "%" if p is not None else "unknown")
            for a, p in rebuilds) or None,
        "raid_battery": battery,
        "raid_cache_policy": "; ".join(p.strip() for p in policies) or None,
        "raid_telemetry": "Available" if known and complete and battery != "Unavailable"
                          and all(p is not None for _, p in rebuilds) else "Incomplete",
    }
