"""Offline support summaries. Raw logs and command output stay on the machine."""

import os
from pathlib import Path
import re


def read_field(path):
    try:
        return path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return ""


def live_session():
    return "boot=live" in read_field(Path("/proc/cmdline")).split()


def wireless_devices(sysfs):
    # Only emit numeric model IDs. A custom interface or driver name could
    # contain a user's name. A PCI network controller can be unbound.
    for device in sorted((sysfs / "bus/pci/devices").glob("*")):
        if not read_field(device / "class").startswith("0x0280"):
            continue
        vendor = read_field(device / "vendor")
        product = read_field(device / "device")
        if all(re.fullmatch(r"0x[0-9a-fA-F]{4}", value) for value in (vendor, product)):
            state = "bound" if (device / "driver").exists() else "no binding detected"
            yield f"PCI network controller {vendor[2:]}:{product[2:]} · {state}"
    for switch in sorted((sysfs / "class/rfkill").glob("rfkill*")):
        if read_field(switch / "type") == "wlan":
            for kind in ("hard", "soft"):
                value = read_field(switch / kind)
                state = {"0": "off", "1": "on"}.get(value, "unknown")
                yield f"Wi-Fi {kind} block · {state}"


def support_report(run_command, sysfs=Path("/sys")):
    """Build from fixed fields only. Never accept text from the log viewer."""
    kernel = re.match(r"\d{1,3}\.\d{1,3}\.\d{1,4}", os.uname().release)
    lines = [
        "Oscara Beta 9 · support summary",
        "Session · " + ("live" if live_session() else "standard"),
        "Kernel · " + (kernel.group() if kernel else "unknown"),
        "Firmware boot · " + ("UEFI" if (sysfs / "firmware/efi").is_dir() else "EFI unavailable"),
    ]
    code, audit = run_command(["dpkg", "--audit"])
    if code != 0:
        status = "unavailable"
    elif audit:
        status = "review package details"
    else:
        status = "no findings"
    lines.append("Package audit · " + status)
    for service in ("NetworkManager", "wpa_supplicant", "lightdm"):
        code, state = run_command(["systemctl", "is-active", service], timeout=3)
        if code not in (0, 3) or state not in (
            "active", "inactive", "activating", "deactivating", "failed", "reloading"
        ):
            state = "unknown"
        lines.append(f"{service} · {state}")
    lines.extend(wireless_devices(sysfs))
    return "\n".join(lines) + "\n"


def save_report(path, summary):
    # Exclusive creation also rejects symlinks, including broken ones.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as report:
            report.write(summary)
            report.flush()
            os.fsync(report.fileno())
    except OSError:
        path.unlink(missing_ok=True)
        raise
