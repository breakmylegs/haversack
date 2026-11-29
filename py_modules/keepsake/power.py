"""Whether this device has a system battery, and its charge (ADR-0049, R2).

Machines on mains power, such as a Steam Machine, have no battery rule for transfers.
``/sys/class/power_supply/*/type`` is ``Battery`` for a system battery. A battery with
``scope`` ``Device`` belongs to a peripheral, such as a controller, and does not count.

Haversack runs on SteamOS and Bazzite handhelds only since the strip (ADR-0098), so the
Windows reading the PC host needed is gone, and the root is always honoured.

Returns True, False, or None when it cannot tell (fail closed: callers treat None as
"may have a battery").
"""

from __future__ import annotations

import glob
import os


def _read(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def linux_battery(root: str = "/") -> bool | None:
    base = os.path.join(root, "sys", "class", "power_supply")
    if not os.path.isdir(base):
        return None
    for supply in sorted(glob.glob(os.path.join(base, "*"))):
        if _read(os.path.join(supply, "type")) == "Battery" and _read(os.path.join(supply, "scope")) != "Device":
            return True
    return False


def linux_battery_state(root: str = "/") -> tuple[int | None, bool | None]:
    """(percent, on mains power) from the first system battery and any mains supply."""
    base = os.path.join(root, "sys", "class", "power_supply")
    percent: int | None = None
    charging: bool | None = None
    mains = False
    for supply in sorted(glob.glob(os.path.join(base, "*"))):
        kind = _read(os.path.join(supply, "type"))
        if kind == "Battery" and _read(os.path.join(supply, "scope")) != "Device" and percent is None:
            text = _read(os.path.join(supply, "capacity"))
            percent = int(text) if text.isdigit() else None
            status = _read(os.path.join(supply, "status"))
            if status in ("Charging", "Full", "Not charging"):
                charging = True
            elif status == "Discharging":
                charging = False
        elif kind in ("Mains", "USB") and _read(os.path.join(supply, "online")) == "1":
            mains = True
    return percent, True if mains else charging  # a charger that is plugged in wins over a battery's status


def battery_state(root: str = "/") -> tuple[int | None, bool | None]:
    """Charge and mains power, or None for each part it cannot tell (Replication's battery rule)."""
    return linux_battery_state(root)


def battery_present(root: str = "/") -> bool | None:
    return linux_battery(root)
