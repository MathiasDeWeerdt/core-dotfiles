# Installed environment and defaults

This describes full `./install.sh`, not a config-only deployment. Package managers
also install dependencies. Existing native agent/Bun installations are reused;
they retain their own update mechanism. Native logins and keys are per-device.

## Desktop shortcuts

| Keys | Default |
|---|---|
| Ctrl+Alt+T | Alacritty, maximized |
| Ctrl+Shift+A | Select a region in Flameshot; copy PNG to clipboard; Escape preserves the old clipboard |
| Ctrl+Alt+G | Choose a Chrome profile, then open a new window |
| Ctrl+F9 | Clipboard Indicator history (extension default) |
| Alt+Tab | Individual windows |
| Super+Tab | Application groups |

The first three are registered by config deployment as well as full installation.
Existing conflicting bindings for these requested combinations are deactivated;
unrelated shortcuts remain intact. Reruns do not add duplicate entries.
Chrome's normal desktop launcher also uses the chooser. Cancelling opens nothing;
existing Chrome windows stay running. Profile names are read locally, never
copied into the repository. The system default browser is preserved.

## Desktop and development applications

| Application | Install / launch |
|---|---|
| Alacritty | Arch package; `alacritty` |
| Chrome, Chromium, Firefox | AUR Chrome; Arch Chromium/Firefox |
| Claude desktop GUI | `claude-desktop` from AUR, repackaging Anthropic's official Linux beta |
| ChatGPT / Codex desktop GUI | `chatgpt-bin` from the signed official OpenAI Arch repository; `chatgpt` |
| Codex CLI | `@openai/codex` when no native installation exists |
| Claude Code CLI | `claude-code` AUR package |
| OpenCode 2 CLI | `opencode-beta`, the current upstream-documented Arch channel; v1 `opencode-bin` is replaced |
| Pi CLI | `@earendil-works/pi-coding-agent` when no native installation exists |
| DeepSeek Harness | Official `@deepseek-ai/dsh` in an isolated user npm prefix; `dsh web` |
| VS Code | `visual-studio-code-bin` |
| Discord, Telegram | Arch packages |
| Burp Suite Community, ZAP | AUR Burp; Arch ZAP |
| Burp Suite Professional launcher | Launcher only; user supplies the licensed JAR privately |
| VM tooling | QEMU, virt-manager, Quickemu; guest images are an explicit separate lab step |

[OpenAI's official Linux instructions](https://learn.chatgpt.com/docs/linux/linux-app)
provide the signed Arch repository and GUI with Codex. Its bootstrap verifies the
published key fingerprints and package/database signatures. The wrapper only adds
noninteractive transaction answers; changed upstream transaction syntax blocks
execution until reviewed. Normal full package upgrades update the installed app.

[Claude's Linux beta](https://code.claude.com/docs/en/desktop-linux) officially
supports Debian/Ubuntu; the Arch GUI package is a community repackaging of the
official binary, not an Anthropic-supported Arch repository. It includes the VM
runtime dependencies. Cowork requires hardware virtualization enabled in firmware
and KVM/vhost-vsock access; installation adds the kvm group when needed. New group
membership requires logout/login. App accounts, subscriptions and login stay private.

OpenCode 1 and 2 are different release channels. The verifier requires CLI major
version 2 or newer, not just an executable named `opencode`. Upstream documents
[`opencode-beta`](https://opencode.ai/docs/) for Arch. Existing user auth and
project data are preserved. V1 plugins may need upstream migration.

## Runtimes, shells, and agent skills

- Zsh: Oh My Zsh, Powerlevel10k, fzf-tab, autosuggestions and syntax highlighting;
  shell integrations include Git, Docker, npm/nvm, .NET, SSH, tmux, extract and encode64.
- Tmux: `Ctrl+A` prefix, TPM plugins, private project list for the dev session.
- Node: nvm-managed current LTS, default alias `lts/*`. Existing system Node may
  remain as a package dependency. Bun and NestJS CLI are included.
- Python: system Python, pip, pipx and uv. NetExec uses upstream main resolved to
  a full commit, with pipx and uv-managed Python 3.12. DonPAPI and mitm6 use pipx.
- Go, Rust stable via rustup, .NET SDK, Maven, JDK 8/11/17/21 and the latest JDK;
  the latest installed OpenJDK becomes the default. Versioned runtimes are intentional.
- Managed skills: Impeccable from its stable upstream skill releases, plus every
  reviewed public `skills/custom/*/SKILL.md` (currently DeHashed, mail, 5SIM, and
  security tooling). Private manifests can add private skills outside Git.
  Canonical skills live under `~/.agents/skills`; Claude gets native discovery links.

## Configuration and defaults

| Destination | What is configured |
|---|---|
| `~/.zshrc`, `~/.zshenv` | Zsh plugins, paths, keychain agent integration, private secrets-file reference |
| `~/.p10k.zsh` | Powerlevel10k prompt |
| `~/.config/alacritty/alacritty.toml` | MesloLGS NF 14pt, maximized, compatible xterm-256color TERM, clipboard paste binding |
| `~/.config/xdg-terminals.list` | Alacritty as preferred terminal |
| GNOME dconf | Three managed shortcuts; Alacritty default; Nautilus terminal; flat mouse acceleration; window/app switching; clipboard extension |
| `~/.local/share/applications/google-chrome.desktop` | Profile chooser for Chrome app-menu/dock launches, preserving the system browser selection |
| `~/.tmux.conf`, `~/.config/tmux/` | Multiplexer and project-aware dev launcher |
| `~/.gitconfig` | Public Git template; host conflicts are backed up, never adopted |
| `~/.local/share/fonts/` | MesloLGS NF font files |
| `~/.config/flameshot/flameshot.ini` | Flameshot appearance; wrapper handles region-to-clipboard capture |
| `~/.local/bin/` | Chrome chooser, screenshot wrapper, expose tools, skill/sync/update commands and optional Pro launcher |
| `/usr/local/bin/expose`, `expose-online` | Matching verified builds from repo sources |
| `~/.memory.md`, optional `.memory.local.md` | Private agent memory, preserved; a public starter is copied only when missing |
| Harness-global instruction files | Shared memory reference; custom private instructions retained |
| `~/.config/core-dotfiles/` | Private optional settings, secrets and skill manifests, outside Git |
| `~/.config/systemd/user/` | Enabled reviewed-commit sync timer; opt-in journal-only update-check timer |

Conflicting configurations and retired launchers are backed up under private
`~/.local/state/core-dotfiles/backups/`. Stow never adopts host files into Git.
The full installer also configures a wallpaper slideshow, Orchis-Dark when
installed, and the performance power profile when available (otherwise balanced).
The performance profile can increase laptop power consumption.

Docker starts automatically and the user joins the docker group. UFW is enabled
with deny-incoming / allow-outgoing defaults on first activation; existing active
firewall rules are preserved. The installer preserves the current hostname unless
overridden, creates an SSH key if missing, and sets Zsh as the login shell.

Background sync fetches/fast-forwards clean checkouts and pushes explicit reviewed
commits. It never auto-commits, runs system upgrades, or shows desktop alerts.
Dirty/diverged checkouts stop safely and write to the journal. Private credentials,
browser profiles, agent account state and machine/customer memory are not synced.

## Startup speed and preload

Preload is installed but uses `DOTFILES_PRELOAD=auto`: enabled for rotational root
storage, disabled for SSD/NVMe or unknown storage. `on` and `off` override this.
This is a conservative policy, not a benchmarked speed guarantee. Linux already
has a page cache; preload cannot remove CPU, browser-extension or network delays.
No extra cache daemon, speculative kernel tuning, or browser security relaxation
is added. Compare actual cold launches before opting in on an SSD.

```bash
DOTFILES_PRELOAD=on ./install.sh   # Explicit opt-in
DOTFILES_PRELOAD=off ./update.sh  # Explicit opt-out
python3 scripts/verify-tools.py  # Fresh-login CLI/package/GUI-launcher checks
./check.sh                      # Private credential presence and permissions
```

## Exact direct package manifests

These are the tracked install lists; dependencies are resolved by pacman/yay.

### Arch repositories

```text
zsh git curl wget zenity alacritty tmux fzf fd ripgrep jq zoxide htop fastfetch ncdu
wl-clipboard stow keychain tree rsync aria2 lsof go dotnet-sdk python python-pip python-pipx
python-setuptools uv nvm python-flask dnsmasq jdk17-openjdk jdk21-openjdk jdk-openjdk docker
docker-buildx docker-compose qemu-desktop virt-manager base-devel cmake gcc github-cli
noto-fonts noto-fonts-cjk ttf-dejavu discord telegram-desktop msmtp chromium firefox nmap
smbclient hashcat impacket proxychains-ng openbsd-netcat gawk nano vim lm_sensors binwalk
bettercap aircrack-ng socat maven metasploit wireshark-qt tcpdump wireshark-cli openssl libxml2
syft trivy openscap zaproxy flameshot xclip orchis-theme wireguard-tools gnome-shell-extensions
gnome-shell-extension-appindicator ufw gufw nautilus-python
```

### AUR

```text
claude-code claude-desktop opencode-beta jdk8-openjdk jdk11-openjdk google-chrome bettercap-ui
quickemu burpsuite semgrep-bin visual-studio-code-bin gnome-shell-extension-no-overview
gnome-shell-extension-clipboard-indicator gdm-settings preload nautilus-open-any-terminal
```

### npm-managed tools

```text
@deepseek-ai/dsh @openai/codex bun @nestjs/cli @earendil-works/pi-coding-agent
```

### Other channels

- Official OpenAI Arch repository: `chatgpt-bin` (GUI includes Codex).
- pipx: NetExec from reviewed upstream, DonPAPI, mitm6.
- nvm: Node.js LTS; rustup: Rust stable.
- Git: Oh My Zsh, Powerlevel10k, three custom Zsh plugins, TPM and selected tmux plugins.
- Managed skill sources: `skills/manifest.json` and public `skills/custom/`.
