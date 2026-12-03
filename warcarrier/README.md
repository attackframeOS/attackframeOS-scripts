# WarCarrier

A live wardriving "helm" for attackframeOS: one terminal screen showing where you are,
what's on the air around you and how it's secured, while Kismet does the capturing.

![dashboard](warcarrier.png)

It's a rebuild of WarCarrier by Douglas Berdeaux (WeakNet Labs, 2013), a Perl/Curses
dashboard for Wi-Fi, Bluetooth and GPS. The idea is kept; the plumbing is new. The
original code is kept for reference in [`legacy/`](legacy/).

> Only collect from networks and areas you are permitted to survey.

```
 ◢ WARCARRIER  kismet 12 live / 12 session APs · 1/1 sources   gps 3D FIX   2026-12-03 21:43:42
╭ Position ─────────────╮╭ Access points ──────────────────────────────────────────╮╭ Security ──╮
│ Fix    3D FIX (3/4)   ││ SSID         BSSID              CH  dBm Security   Cli  ││      live  │
│ Lat    33.918861° S   ││ CoffeeShop   00:11:22:33:44:01   1  -47 Open           ││ WPA3    1  │
│ Lon    18.423300° E   ││ HomeNet-2G   00:11:22:33:44:02   6  -52 WPA2-PSK…   3  ││ WPA2    7  │
╰───────────────────────╯╰─────────────────────────────────────────────────────────╯╰────────────╯
╭ 2.4 GHz channels ──────────────────╮╭ 5 / 6 GHz channels ─────────────────────────────────╮
```

## What it shows

| Panel | From | What |
|---|---|---|
| Position | gpsd | fix (2D/3D), signed lat/lon with hemisphere, altitude, speed, track, climb, receiver |
| Satellites | gpsd | every constellation gpsd reports (GPS, GLONASS, Galileo, BeiDou, ...), elevation, azimuth, signal, used |
| Access points | Kismet | live APs, strongest first: SSID, BSSID, channel, dBm, security, clients, vendor |
| Bluetooth | Kismet | live Classic and Low Energy devices: name, MAC, radio, dBm, kind (watch, audio, ...), vendor |
| Security | Kismet | WPA3 / WPA2 / WPA / WEP / Open counts, live and for the whole session |
| Recorder | WarCarrier | where recordings go, waypoint and snapshot counts, Catchme targets and hits |
| Channels | Kismet | APs per channel, 2.4 GHz (1–13) and 5 / 6 GHz (6 GHz numbers in magenta) |
| Live access points | Kismet | sparkline of how many APs are live, over time |

A device is "live" if Kismet heard it in the last 120 seconds (`--window`).

The Bluetooth panel needs a Bluetooth source in Kismet: `af-wardrive start -b` adds the
built-in adapter (`hci0`).

## Keys

| Key | |
|---|---|
| `w` | waypoint: asks for a note, saves it with the current position |
| `s` | snapshot: saves everything on the helm right now (position, live APs and Bluetooth, satellites) |
| `c` | Catchme: set what to watch for (see below) |
| `g` | clear the activity graph |
| `q` | quit |
| arrows, PgUp/PgDn | scroll the tables |

## Catchme

Press `c` (or start with `--catch`) and give a comma-separated list of things to watch for:
network names, BSSIDs, Bluetooth device names or MACs. Matching is plain text, not case
sensitive, and MACs match with or without separators (`aa:bb:cc`, `AABBCC`, `aa-bb-cc`).
When one shows up WarCarrier beeps, plays a sound (`--no-sound` to skip it), shows an alert
and writes a line to `catchme.log`. Each device alerts once per target. Devices already seen
this session count too, so setting a target can alert straight away.

## Recordings

Waypoints, snapshots and Catchme hits go into the running af-wardrive session folder, next
to Kismet's logs, so one drive stays in one place. Without a running session they go to
`~/wardrive/warcarrier-<time>/`; `--out DIR` picks the folder. Nothing is written until you
record something.

```
waypoints.jsonl                 one JSON object per waypoint: n, time, note, lat, lon, alt, fix
catchme.log                     one line per hit: time, target, device, position
snapshots/snapshot-<time>.txt   readable
snapshots/snapshot-<time>.json  the same data, for tools
```

## Quick start

```bash
./install.sh            # Kismet, gpsd and WarCarrier (pacman, apt, dnf or zypper)
af-gps setup            # once per GPS receiver
af-wardrive start -b    # Kismet on your monitor-capable Wi-Fi radios, plus Bluetooth
warcarrier              # open the helm
```

`warcarrier doctor` checks Kismet, its login, the capture sources and gpsd, and says what to
fix. It exits non-zero if something is wrong.

Kismet doesn't need to be started by `af-wardrive`; anything that runs Kismet works.
WarCarrier never starts or stops Kismet and never touches your radios.

## Options and login

```
warcarrier [run|doctor] [--url URL] [--user NAME] [--gpsd HOST[:PORT]] [--no-gps]
                        [--window SECS] [--interval SECS] [--out DIR] [--catch TARGETS]
                        [--no-sound]
```

WarCarrier finds Kismet's address and login in this order:

1. `--url`, `--user`
2. `WARCARRIER_KISMET_URL`, `WARCARRIER_KISMET_USER`, `WARCARRIER_KISMET_PASSWORD`,
   `WARCARRIER_KISMET_APIKEY`
3. `~/.config/attackframe/kismet-web.txt` (written by `af-wardrive start`)
4. `~/.kismet/kismet_httpd.conf` (Kismet's own login file)
5. `http://localhost:2501`

Passwords and API keys are only read from the environment or files, never from the command
line, where other users could see them in `ps`.

## Install options

```bash
./install.sh --user       # into ~/.local/share/warcarrier and ~/.local/bin
./install.sh --no-deps    # skip distro packages
./install.sh --uninstall
```

The default installs a venv in `/opt/warcarrier`, links `/usr/local/bin/warcarrier` and adds
an app-menu entry. Needs Python 3.11+.

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install -e '.[test]'
.venv/bin/pytest
```

`tests/fixtures/kismet_aps.json` is real Kismet 2026.10 output for a synthetic capture, so
the parser is tested against what Kismet actually sends (for example, `geopoint` is
`[lon, lat]`). `tests/fixtures/kismet_bt.json` copies the shape of real Bluetooth output
with made-up names and MACs, so no real nearby device ends up in the repo.

## Layout

```
src/warcarrier/
  cli.py      argument parsing, `doctor`
  app.py      the Textual screen
  kismet.py   Kismet REST client (access points, Bluetooth, sources, status)
  gpsd.py     gpsd JSON stream
  model.py    access points, Bluetooth devices, survey counts, GPS state: no I/O
  catchme.py  Catchme target matching
  session.py  where recordings go, and writing them
  config.py   where the Kismet login comes from
```

## Roadmap

1. **Done:** helm screen with GPS, access points, security counts, channel use, activity.
2. **Done:** Bluetooth Classic and LE panel, Catchme alerts, waypoints, snapshots.
3. Reports: GeoJSON, KML and WiGLE CSV, plus an offline Leaflet/OpenStreetMap HTML map
   (no API key).
4. Spectrum view (`ubertooth-specan`, `hackrf_sweep`), Arch and Debian packages.

## What changed from the 2013 version

- Kismet replaces airodump-ng, Net::Bluetooth and spectool_raw as the sensor; no temp files,
  `ps | grep` or `killall`.
- Python and Textual replace Perl and Curses::UI; the screen adapts to the terminal size.
- Coordinates keep their sign (the old code forced every longitude west and latitude north).
- 5 and 6 GHz, WPA3 and per-AP client counts; Bluetooth Low Energy as well as Classic.
- Catchme matches plain text instead of a raw regular expression, and covers Bluetooth.
- SSIDs are treated as hostile: control characters and markup are neutralised.
- The old Google Maps report is gone (it had an API key in the source); an offline map
  comes back in phase 3.
