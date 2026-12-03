#!/usr/bin/env bash
# Installs qvpn-gui, vpngate (attackframeOS/vpngate) and the app-menu entry.
# Kept for compatibility: qvpn-setup.sh does the work (any distro it supports).
set -e
exec "$(dirname "$(readlink -f "$0")")/qvpn-setup.sh" --no-run "$@"
