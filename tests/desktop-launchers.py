#!/usr/bin/env python3
"""Offline desktop launch, profile privacy, preload, and signed-bootstrap tests."""
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def module(name, file):
    loader = importlib.machinery.SourceFileLoader(name, str(ROOT / file))
    spec = importlib.util.spec_from_loader(name, loader)
    result = importlib.util.module_from_spec(spec)
    loader.exec_module(result)
    return result


chrome = module("chrome_profile", "local-bin/.local/bin/chrome-profile")
preload = module("preload_config", "scripts/configure-preload.py")


class Desktop(unittest.TestCase):
    def test_chrome_profile_selection_cancel_and_option_injection(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root / "Profile 2").mkdir()
            state = root / "Local State"
            state.write_text(json.dumps({"profile": {"info_cache": {
                "Profile 2": {"name": "Private fixture name"}, "../outside": {"name": "invalid"}}}}))
            before = state.read_bytes()
            with patch.dict(os.environ, {"CHROME_USER_DATA_DIR": work}), \
                 patch.object(chrome.shutil, "which", side_effect=lambda name: "/fixture/" + name), \
                 patch.object(sys, "argv", ["chrome-profile", "https://example.invalid/path"]), \
                 patch.object(chrome.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "Profile 2\n")) as chooser, \
                 patch.object(chrome.os, "execv") as execute:
                chrome.main()
                self.assertIn("--", chooser.call_args.args[0])
                self.assertIn("--profile-directory=Profile 2", execute.call_args.args[1])
                self.assertIn("https://example.invalid/path", execute.call_args.args[1])
                execute.reset_mock()
                chooser.return_value = subprocess.CompletedProcess([], 1, "")
                self.assertEqual(chrome.main(), 0)
                execute.assert_not_called()
                chooser.return_value = subprocess.CompletedProcess([], 0, "unknown\n")
                with self.assertRaises(RuntimeError):
                    chrome.main()
                execute.assert_not_called()
                with patch.object(sys, "argv", ["chrome-profile", "--disable-web-security"]):
                    with self.assertRaises(ValueError):
                        chrome.main()
                with patch.dict(os.environ, {"CHROME_USER_DATA_DIR": str(ROOT / "private-browser")}):
                    with self.assertRaises(ValueError):
                        chrome.main()
            self.assertEqual(state.read_bytes(), before)
            self.assertEqual(chrome.profiles(root), [("Private fixture name", "Profile 2")])

    def test_preload_hardware_policy_and_repeated_runs(self):
        state = {"enabled": True, "active": True}
        mutations = []

        def command(args, **kwargs):
            if args[0] == "sudo":
                state["active"] = state["enabled"] = args[2] == "enable"
                mutations.append(args)
                return subprocess.CompletedProcess(args, 0)
            present = state["active"] if args[1] == "is-active" else state["enabled"]
            return subprocess.CompletedProcess(args, 0 if present else 3)

        with patch.dict(os.environ, {"DOTFILES_PRELOAD": "auto"}), \
             patch.object(preload.shutil, "which", return_value="fixture"), \
             patch.object(preload, "rotational", return_value=False) as disk, \
             patch.object(preload.subprocess, "run", side_effect=command):
            preload.main()
            preload.main()
            self.assertEqual(len(mutations), 1)
            self.assertFalse(state["active"])
            disk.return_value = True
            preload.main()
            preload.main()
            self.assertEqual(len(mutations), 2)
            self.assertTrue(state["active"])
            with patch.dict(os.environ, {"DOTFILES_PRELOAD": "off"}):
                preload.main()
            self.assertFalse(state["active"])

    def test_rotational_ancestors_and_ssd(self):
        for rota, expected in ((True, True), (False, False)):
            result = json.dumps({"blockdevices": [{"rota": False, "children": [{"rota": rota}]}]})
            with patch.object(preload.subprocess, "run", side_effect=[
                subprocess.CompletedProcess([], 0, "/dev/mapper/root[/@]\n"),
                subprocess.CompletedProcess([], 0, result),
            ]) as command:
                self.assertEqual(preload.rotational(), expected)
                self.assertEqual(command.call_args_list[1].args[0][-1], "/dev/mapper/root")

    def test_screenshot_cancel_preserves_clipboard(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for name, body in (("flameshot", '[ "$CANCEL" = no ] || exit 1; printf fixture-image'),
                               ("wl-copy", 'cat > "$CLIPBOARD"'), ("xclip", 'exit 99')):
                path = root / name
                path.write_text("#!/bin/sh\n" + body + "\n")
                path.chmod(0o700)
            clipboard = root / "clipboard"
            clipboard.write_text("existing")
            env = dict(os.environ, PATH=work + os.pathsep + os.defpath, WAYLAND_DISPLAY="fixture",
                       CLIPBOARD=str(clipboard), CANCEL="yes")
            script = ["bash", str(ROOT / "local-bin/.local/bin/flameshot-gui")]
            subprocess.run(script, env=env, check=True)
            self.assertEqual(clipboard.read_text(), "existing")
            env["CANCEL"] = "no"
            subprocess.run(script, env=env, check=True)
            self.assertEqual(clipboard.read_text(), "fixture-image")

    def test_official_desktop_bootstrap_preserves_verification_and_rejects_drift(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            source = root / "official"
            source.write_text('verify_vendor_signatures\npacman --config "$temporary/pacman.conf" -Syu --needed "$package_name-bin"\n')
            for name, body in (("pacman-conf", "exit 1"),
                               ("curl", 'for last; do :; done; cp "$OFFICIAL_FIXTURE" "$last"'),
                               ("sudo", 'cp "$2" "$CAPTURED_SCRIPT"')):
                path = root / name
                path.write_text("#!/bin/sh\n" + body + "\n")
                path.chmod(0o700)
            captured = root / "captured"
            env = dict(os.environ, PATH=work + os.pathsep + os.defpath, OFFICIAL_FIXTURE=str(source), CAPTURED_SCRIPT=str(captured))
            command = ["bash", str(ROOT / "scripts/install-openai-desktop.sh")]
            subprocess.run(command, env=env, check=True)
            modified = captured.read_text()
            self.assertIn("verify_vendor_signatures\n", modified)
            self.assertIn("--noconfirm --ask=4", modified)
            captured.unlink()
            source.write_text("changed upstream invocation\n")
            result = subprocess.run(command, env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(captured.exists(), "changed bootstrap must not execute with sudo")


if __name__ == "__main__":
    unittest.main()
