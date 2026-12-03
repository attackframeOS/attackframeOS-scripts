#!/usr/bin/env bash
# install.sh -- install WarCarrier (Kismet + gpsd wardriving helm) on attackframeOS.
#
#   ./install.sh              Kismet, gpsd and Python venv tools from the distro (pacman,
#                             apt, dnf or zypper), then WarCarrier into /opt/warcarrier
#                             with /usr/local/bin/warcarrier and an app-menu entry
#   ./install.sh --user       WarCarrier into ~/.local instead (no sudo for that part)
#   ./install.sh --no-deps    skip the distro packages (Kismet/gpsd already set up)
#   ./install.sh --uninstall  remove WarCarrier (leaves Kismet and gpsd alone)
#
# Re-running is safe; it upgrades in place. Check the result with: warcarrier doctor
set -euo pipefail

SRC="$(dirname "$(readlink -f "$0")")"
USER_MODE=0 DEPS=1 UNINSTALL=0
for a in "$@"; do
  case $a in
    --user) USER_MODE=1 ;;
    --no-deps) DEPS=0 ;;
    --uninstall) UNINSTALL=1 ;;
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) echo "unknown option: $a (see --help)" >&2; exit 2 ;;
  esac
done

C=$'\e[38;2;0;240;255m' Y=$'\e[38;2;245;255;59m' M=$'\e[38;2;255;43;214m' R=$'\e[0m'
say()  { printf '%s>>%s %s\n' "$C" "$R" "$*"; }
warn() { printf '%s!!%s %s\n' "$Y" "$R" "$*" >&2; }
die()  { printf '%s!!%s %s\n' "$M" "$R" "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }
SUDO=; ((EUID)) && SUDO=sudo

if ((USER_MODE)); then
  PREFIX=${WARCARRIER_PREFIX:-${XDG_DATA_HOME:-$HOME/.local/share}/warcarrier}
  BIN=$HOME/.local/bin APPS=${XDG_DATA_HOME:-$HOME/.local/share}/applications RUN=
else
  PREFIX=${WARCARRIER_PREFIX:-/opt/warcarrier}
  BIN=/usr/local/bin APPS=/usr/share/applications RUN=$SUDO
fi

if ((UNINSTALL)); then
  say "removing $PREFIX, $BIN/warcarrier and the app-menu entry"
  $RUN rm -rf "$PREFIX"
  $RUN rm -f "$BIN/warcarrier" "$APPS/warcarrier.desktop"
  exit 0
fi

# ---- distro packages ------------------------------------------------------------------
pkg_install() {   # try each package on its own so one missing name doesn't block the rest
  local p
  for p in "$@"; do
    if   have pacman;  then $SUDO pacman -S --needed --noconfirm "$p"
    elif have apt-get; then $SUDO DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$p"
    elif have dnf;     then $SUDO dnf install -y "$p"
    elif have zypper;  then $SUDO zypper -n install "$p"
    else return 1; fi || warn "could not install $p"
  done
}

if ((DEPS)); then
  if   have pacman;  then say "Arch-based system (pacman)"; py=(python); gps=(gpsd)
  elif have apt-get; then say "Debian/Ubuntu/Kali system (apt)"; $SUDO apt-get update -qq
                          py=(python3 python3-venv); gps=(gpsd gpsd-clients)
  elif have dnf;     then say "Fedora/RHEL system (dnf)"; py=(python3); gps=(gpsd gpsd-clients)
  elif have zypper;  then say "openSUSE system (zypper)"; py=(python3); gps=(gpsd)
  else die "no pacman, apt-get, dnf or zypper: install Python 3.11+, Kismet and gpsd yourself, then use --no-deps"
  fi
  pkg_install "${py[@]}"
  if have kismet; then say "Kismet already installed: $(kismet --version 2>/dev/null | head -1)"
  else
    pkg_install kismet
    have kismet || warn "Kismet is not in your distro's repositories: see https://www.kismetwireless.net/packages/"
  fi
  if have gpsd; then say "gpsd already installed"; else pkg_install "${gps[@]}"; fi
fi

# ---- WarCarrier itself ----------------------------------------------------------------
have python3 || die "python3 not found"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || die "WarCarrier needs Python 3.11 or newer"

say "WarCarrier -> $PREFIX"
$RUN mkdir -p "$PREFIX" "$BIN"
[[ -x $PREFIX/venv/bin/python ]] || $RUN python3 -m venv "$PREFIX/venv" \
  || die "could not create a venv (Debian/Ubuntu: apt install python3-venv)"
$RUN "$PREFIX/venv/bin/pip" install -q --upgrade pip
$RUN "$PREFIX/venv/bin/pip" install -q --upgrade "$SRC"
$RUN ln -sf "$PREFIX/venv/bin/warcarrier" "$BIN/warcarrier"

$RUN mkdir -p "$APPS"
$RUN tee "$APPS/warcarrier.desktop" >/dev/null <<EOF
[Desktop Entry]
Type=Application
Name=WarCarrier
Comment=Live wardriving helm (Kismet + GPS)
Exec=$BIN/warcarrier
Terminal=true
Icon=network-wireless
Categories=Network;Security;
EOF

say "installed $("$BIN/warcarrier" --version)"
if ((USER_MODE)); then
  case ":$PATH:" in *":$BIN:"*) ;; *) echo "    add to your shell rc:  export PATH=\"$BIN:\$PATH\"" ;; esac
fi
cat <<EOF

  start a session   af-wardrive start        (or run Kismet yourself)
  open the helm     warcarrier
  check the setup   warcarrier doctor

  Only collect from networks and areas you are permitted to survey.
EOF
