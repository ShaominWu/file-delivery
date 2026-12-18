"""Install the hourly scanner without changing reporting or cleanup jobs."""
import os
import plistlib
import subprocess
from pathlib import Path

base = Path(__file__).resolve().parents[1]
agents = Path.home() / "Library/LaunchAgents"
domain = f"gui/{os.getuid()}"
job = plistlib.loads((base / "mac_setup/hourly.plist").read_bytes())
for key in ("WorkingDirectory", "StandardOutPath", "StandardErrorPath"):
    job[key] = job[key].replace("__BASE__", str(base))
job["ProgramArguments"] = [arg.replace("__BASE__", str(base)) for arg in job["ProgramArguments"]]
target = agents / (job["Label"] + ".plist")


def launch(*args, check=True):
    return subprocess.run(["launchctl", *args], check=check, capture_output=True, text=True)


def unload(label):
    service = domain + "/" + label
    status = launch("print", service, check=False)
    if status.returncode == 0:
        if "state = running" in status.stdout:
            raise RuntimeError(f"Wait for {label} to finish before installing")
        launch("bootout", service)


unload(job["Label"])
target.write_bytes(plistlib.dumps(job))
launch("enable", domain + "/" + job["Label"])
launch("bootstrap", domain, str(target))
launch("print", domain + "/" + job["Label"])
for suffix in ("0800", "1000", "1130", "watchdog"):
    label = "com.ferrum.delivery." + suffix
    unload(label)
    launch("disable", domain + "/" + label)
print("Hourly delivery enabled at minute 00")
