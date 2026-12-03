"""warcarrier: live wardriving helm for attackframeOS, on top of Kismet and gpsd.

  warcarrier                 open the helm (Kismet must be running: af-wardrive start)
  warcarrier doctor          check Kismet, its login, gpsd and the Python bits

Only collect from networks and areas you are permitted to survey.
"""

from __future__ import annotations

import argparse
import asyncio
import shutil
import subprocess
import sys

from . import __version__
from .config import load_creds
from .gpsd import gpsd_reports, parse_hostport
from .kismet import KismetAuthError, KismetClient, KismetError

C, M, Y, G, R = "\033[38;2;0;240;255m", "\033[38;2;255;43;214m", "\033[38;2;245;255;59m", "\033[38;2;0;255;179m", "\033[0m"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="warcarrier", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", nargs="?", default="run", choices=["run", "doctor"])
    p.add_argument("--url", help="Kismet web address (default: from af-wardrive, else http://localhost:2501)")
    p.add_argument("--user", help="Kismet login name (password: WARCARRIER_KISMET_PASSWORD)")
    p.add_argument("--gpsd", default="127.0.0.1:2947", metavar="HOST[:PORT]", help="gpsd address (default %(default)s)")
    p.add_argument("--no-gps", action="store_true", help="don't read gpsd")
    p.add_argument("--window", type=float, default=120, metavar="SECS",
                   help="an access point counts as live if heard in the last SECS seconds (default %(default)s)")
    p.add_argument("--interval", type=float, default=1.0, metavar="SECS", help="Kismet poll interval (default %(default)s)")
    p.add_argument("--version", action="version", version=f"warcarrier {__version__}")
    return p


def make_client(args) -> tuple[KismetClient, str]:
    creds = load_creds(args.url, args.user)
    return KismetClient(creds.url, creds.user, creds.password, creds.api_key), creds.source


async def _doctor(args) -> int:
    ok = True

    def good(msg): print(f"{G}ok{R}  {msg}")

    def bad(msg, hint=""):
        nonlocal ok
        ok = False
        print(f"{M}!!{R}  {msg}" + (f"\n    {hint}" if hint else ""))

    def note(msg): print(f"{Y}--{R}  {msg}")

    import httpx
    import textual
    good(f"warcarrier {__version__}, Python {sys.version.split()[0]}, textual {textual.__version__}, httpx {httpx.__version__}")

    kbin = shutil.which("kismet")
    if kbin:
        ver = subprocess.run([kbin, "--version"], capture_output=True, text=True).stdout.strip().splitlines()
        good(f"{ver[0] if ver else 'kismet'} ({kbin})")
    else:
        bad("kismet is not installed", "run ./install.sh, or install the kismet package")

    client, source = make_client(args)
    note(f"Kismet login from: {source}")
    try:
        status = await client.status()
        good(f"Kismet API at {client.url}: {status.get('kismet.system.devices.count', '?')} devices")
        srcs = await client.datasources()
        running = [s.get("kismet.datasource.name", "?") for s in srcs if s.get("kismet.datasource.running")]
        if running:
            good(f"capture sources running: {', '.join(running)}")
        else:
            bad("Kismet has no running capture sources", "af-wardrive start -i <monitor-capable wlan>")
    except KismetAuthError as e:
        bad(str(e), "af-wardrive writes the login to ~/.config/attackframe/kismet-web.txt; "
                    "or set WARCARRIER_KISMET_USER and WARCARRIER_KISMET_PASSWORD")
    except KismetError as e:
        bad(str(e), "start a session first: af-wardrive start")
    finally:
        await client.aclose()

    if args.no_gps:
        note("gpsd check skipped (--no-gps)")
    else:
        host, port = parse_hostport(args.gpsd)
        mode, devices, reachable = 0, None, True
        try:
            async with asyncio.timeout(6):
                async for msg in gpsd_reports(host, port):
                    if msg.get("class") == "DEVICES":
                        devices = [d.get("path", "?") for d in msg.get("devices", [])]
                    if msg.get("class") == "TPV":
                        mode = msg.get("mode", 0)
                        break
        except TimeoutError:
            pass  # connected, but no position report within 6 s
        except OSError as e:
            reachable = False
            bad(f"gpsd not reachable at {host}:{port} ({e.strerror or e})", "af-gps setup")
        if reachable:
            if devices == []:
                note("gpsd is running but has no GPS receiver: plug one in, then run af-gps setup")
            elif mode >= 2:
                good(f"gpsd {host}:{port}: {mode}D fix ({', '.join(devices or [])})")
            else:
                note(f"gpsd {host}:{port}: receiver present, no fix yet ({', '.join(devices or ['?'])})")

    print(f"\n{C}>>{R} " + ("all good" if ok else "fix the items marked !! and run warcarrier doctor again"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "doctor":
        return asyncio.run(_doctor(args))

    from .app import WarCarrier

    client, _ = make_client(args)
    gps_source = None
    if not args.no_gps:
        host, port = parse_hostport(args.gpsd)
        gps_source = lambda: gpsd_reports(host, port)  # noqa: E731
    WarCarrier(client, gps_source, window=args.window, interval=args.interval).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
