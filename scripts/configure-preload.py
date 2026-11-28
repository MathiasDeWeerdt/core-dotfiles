#!/usr/bin/env python3
"""Use preload on rotational root storage, or honor DOTFILES_PRELOAD=on/off."""
import json
import os
import shutil
import subprocess
import sys


def rotational():
    source = subprocess.run(["findmnt", "-n", "-o", "SOURCE", "/"], check=True, capture_output=True, text=True).stdout.strip().split("[", 1)[0]
    result = subprocess.run(["lsblk", "--json", "--inverse", "--output", "ROTA", source], check=True, capture_output=True, text=True)

    def walk(devices):
        return any(item.get("rota") in (True, 1, "1") or walk(item.get("children", [])) for item in devices)

    return walk(json.loads(result.stdout).get("blockdevices", []))


def main():
    mode = os.environ.get("DOTFILES_PRELOAD", "auto")
    if mode not in {"auto", "on", "off"}:
        raise ValueError()
    if not shutil.which("preload"):
        if mode == "on":
            raise RuntimeError()
        print("Preload is not installed; no service changes made.")
        return
    try:
        enabled = mode == "on" or mode == "auto" and rotational()
    except (OSError, ValueError, subprocess.SubprocessError):
        enabled = False  # Unknown storage: avoid speculative extra background I/O.
    active = subprocess.run(["systemctl", "is-active", "--quiet", "preload.service"]).returncode == 0
    at_boot = subprocess.run(["systemctl", "is-enabled", "--quiet", "preload.service"], capture_output=True).returncode == 0
    if (active, at_boot) != (enabled, enabled):
        subprocess.run(["sudo", "systemctl", "enable" if enabled else "disable", "--now", "preload.service"], check=True)
    print("Preload " + ("enabled" if enabled else "disabled") + "; policy=" + mode + ". No launch-speed improvement is assumed.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        print("Preload configuration failed; use DOTFILES_PRELOAD=auto, on, or off.", file=sys.stderr)
        sys.exit(1)
