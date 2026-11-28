#!/usr/bin/env python3
"""Configure managed GNOME launchers and select Alacritty as the terminal."""
import ast
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
import tempfile


def get(schema, key):
    result = subprocess.run(["gsettings", "get", schema, key], check=True, capture_output=True, text=True)
    return ast.literal_eval(result.stdout.strip().removeprefix("@as "))


def set_value(schema, key, value):
    subprocess.run(["gsettings", "set", schema, key, value], check=True, capture_output=True)


def configure():
    if Path.home().resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError()
    root = "org.gnome.settings-daemon.plugins.media-keys"
    prefix = "org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:"
    managed = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/core-dotfiles-terminal/"
    paths = get(root, "custom-keybindings")
    launchers = (
        ("terminal", "Terminal", "<Control><Alt>t", "alacritty"),
        ("screenshot", "Region screenshot", "<Control><Shift>a", shlex.join([str(Path.home() / ".local/bin/flameshot-gui")])),
        ("chrome", "Chrome — choose profile", "<Control><Alt>g", shlex.join([str(Path.home() / ".local/bin/chrome-profile")])),
    )
    base = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/core-dotfiles-"
    managed_paths = {base + slug + "/" for slug, *_ in launchers}

    def binding_id(value):
        mods = frozenset(m.lower().replace("primary", "control") for m in re.findall(r"<([^>]+)>", value))
        return mods, re.sub(r"<[^>]+>", "", value).lower()

    requested_bindings = {binding_id(row[2]) for row in launchers}
    updated = []
    for path in paths:
        schema = prefix + path
        command = get(schema, "command")
        if path not in managed_paths and binding_id(get(schema, "binding")) in requested_bindings:
            # Retain the old settings record but deactivate conflicting hotkeys.
            continue
        try:
            words = shlex.split(command)
        except ValueError:
            words = []
        if words and Path(words[0]).name in {"foot", "footclient"}:
            arguments = words[1:]
            while arguments and arguments[0] in {"-m", "--maximized"}:
                arguments.pop(0)
            if arguments and not arguments[0].startswith("-"):
                arguments.insert(0, "-e")
            # Preserve explicit commands and their arguments inside the terminal.
            set_value(schema, "command", shlex.join(["alacritty", *arguments]))
            if get(schema, "binding") in {"<Control><Alt>t", "<Primary><Alt>t"} and path != managed:
                continue
        if path not in updated:
            updated.append(path)
    # GNOME releases grabs asynchronously. Removing old bindings and adding
    # replacements in one change can leave replacements permanently ungrabbed.
    # Release requested combinations first; preserve every unrelated shortcut.
    released = [path for path in updated if path not in managed_paths]
    refreshed = released != paths
    if refreshed:
        set_value(root, "custom-keybindings", repr(released))
        time.sleep(1)
    for slug, name, binding, command in launchers:
        path = base + slug + "/"
        for key, value in (("name", name), ("binding", binding), ("command", command)):
            set_value(prefix + path, key, value)
        if path not in updated:
            updated.append(path)
    if refreshed or updated != paths:
        set_value(root, "custom-keybindings", repr(updated))
    set_value("org.gnome.desktop.default-applications.terminal", "exec", "alacritty")
    set_value("org.gnome.desktop.default-applications.terminal", "exec-arg", "")

    schemas = subprocess.run(["gsettings", "list-schemas"], check=True, capture_output=True, text=True).stdout.splitlines()
    nautilus = "com.github.stunkymonkey.nautilus-open-any-terminal"
    if nautilus in schemas:
        set_value(nautilus, "terminal", "alacritty")
        set_value(nautilus, "use-generic-terminal-name", "true")
    favorites = get("org.gnome.shell", "favorite-apps")
    preferred = []
    for entry in favorites:
        entry = "Alacritty.desktop" if entry in {"foot.desktop", "footclient.desktop", "org.codeberg.dnkl.foot.desktop"} else entry
        if entry not in preferred:
            preferred.append(entry)
    if preferred != favorites:
        set_value("org.gnome.shell", "favorite-apps", repr(preferred))
    # The dock/app-menu Chrome launcher uses the same chooser. No browser
    # profile files, defaults, or user credentials are changed.
    desktop = Path.home() / ".local/share/applications/google-chrome.desktop"
    content = ('[Desktop Entry]\nType=Application\nName=Google Chrome\n'
               'Comment=Choose a profile, then open Google Chrome\n'
               'Exec=' + json.dumps(str(Path.home() / '.local/bin/chrome-profile'), ensure_ascii=False).replace('%', '%%') + ' %U\n'
               'Icon=google-chrome\nTerminal=false\nStartupWMClass=Google-chrome\n'
               'Categories=Network;WebBrowser;\nMimeType=text/html;x-scheme-handler/http;x-scheme-handler/https;\n')
    if not desktop.exists() or desktop.read_text() != content:
        if desktop.exists():
            backup = Path.home() / '.local/state/core-dotfiles/backups' / ('chrome-launcher-' + str(time.time_ns()))
            backup.mkdir(parents=True, mode=0o700)
            shutil.copyfile(desktop, backup / desktop.name)
            (backup / desktop.name).chmod(0o600)
        desktop.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(dir=desktop.parent)
        try:
            with os.fdopen(fd, 'w') as output:
                output.write(content)
            os.chmod(temporary, 0o644)
            os.replace(temporary, desktop)
        finally:
            Path(temporary).unlink(missing_ok=True)
        if shutil.which('update-desktop-database'):
            subprocess.run(['update-desktop-database', str(desktop.parent)], check=True, capture_output=True)
    print("GNOME shortcuts configured: Ctrl+Alt+T terminal, Ctrl+Shift+A region capture, Ctrl+Alt+G Chrome profile chooser.")


if __name__ == "__main__":
    try:
        configure()
    except (OSError, ValueError, subprocess.SubprocessError):
        print("Could not configure the default terminal; private desktop values withheld.", file=sys.stderr)
        sys.exit(1)
