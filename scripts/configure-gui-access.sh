#!/usr/bin/env bash
# Claude Cowork needs KVM/vhost-vsock access; hardware virtualization is a BIOS setting.
set -euo pipefail
if command -v claude-desktop >/dev/null && getent group kvm >/dev/null; then
    if ! id -nG | tr ' ' '\n' | grep -qx kvm; then
        sudo usermod -aG kvm "$(id -un)"
        printf 'Added KVM access for Claude Cowork; log out and back in to activate it.\n'
    fi
fi
