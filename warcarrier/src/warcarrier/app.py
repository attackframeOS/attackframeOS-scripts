"""The helm screen: GPS, access points, security mix, channel use and activity on one page."""

from __future__ import annotations

import asyncio
import math
import time
from collections import deque
from collections.abc import AsyncIterator, Callable

from rich.text import Text
from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widget import Widget
from textual.widgets import DataTable, Footer, Sparkline, Static

from .config import af_web_file
from .kismet import KismetAuthError, KismetClient, KismetError
from .model import CRYPT_CLASSES, AccessPoint, GpsState, Survey, compact_crypt, fmt_coord

# attackframeOS palette (same as the af-* scripts)
CYAN, MAGENTA, YELLOW, GREEN, DIM = "#00f0ff", "#ff2bd6", "#f5ff3b", "#00ffb3", "#5a6e8c"
CRYPT_STYLE = {
    "WPA3": GREEN, "WPA2": CYAN, "WPA": YELLOW, "WEP": f"bold {MAGENTA}", "OPEN": f"bold {MAGENTA}", "OTHER": DIM,
}


def clean(text: str) -> str:
    """SSIDs are attacker-controlled: drop control characters before they reach the terminal."""
    return "".join(ch if ch.isprintable() else "·" for ch in text)


def short_device(path: str, width: int = 26) -> str:
    """'/dev/serial/by-id/usb-Prolific_..._port0' is too long for the panel: keep the name, trimmed."""
    name = path.rsplit("/", 1)[-1]
    return name if len(name) <= width else name[: width - 1] + "…"


def fmt_num(value: float | None, unit: str, scale: float = 1.0, digits: int = 0) -> str:
    return "—" if value is None else f"{value * scale:.{digits}f} {unit}"


class ChannelBars(Widget):
    """Vertical bars: how many live access points sit on each channel."""

    def __init__(self, bands: tuple[str, ...], fixed: list[int], **kw) -> None:
        super().__init__(**kw)
        self.bands = bands
        self.fixed = fixed
        self.counts: dict[tuple[str, int], int] = {}

    def set_counts(self, counts: dict[tuple[str, int], int]) -> None:
        self.counts = {k: n for k, n in counts.items() if k[0] in self.bands}
        self.refresh()

    def render(self) -> Text:
        keys = sorted({(self.bands[0], c) for c in self.fixed} | set(self.counts),
                      key=lambda k: (k[0], k[1]))
        if not keys:
            return Text("no access points on these bands", style=DIM)
        rows = max(self.size.height - 1, 1)  # last line holds the channel numbers
        peak = max(self.counts.values(), default=0)
        out = Text(no_wrap=True, overflow="crop")
        for row in range(rows, 0, -1):
            for k in keys:
                n = self.counts.get(k, 0)
                h = math.ceil(n / peak * (rows - 1)) if peak and n else 0  # leave room for the count
                if n and row == h + 1:
                    out.append(f"{n:^3} ", style="bold")
                elif row <= h:
                    out.append("███ ", style=GREEN if n < 3 else YELLOW if n < 6 else MAGENTA)
                else:
                    out.append("    ")
            out.append("\n")
        for band, ch in keys:
            out.append(f"{ch:>3} ", style=MAGENTA if band == "6" else CYAN)
        return out


class WarCarrier(App):
    TITLE = "WARCARRIER"
    CSS = f"""
    Screen {{ background: #0a0e14; }}
    #topbar {{ height: 1; background: #101824; color: {CYAN}; }}
    #status {{ height: auto; color: {YELLOW}; background: #1a1410; padding: 0 1; display: none; }}
    #status.shown {{ display: block; }}
    .panel {{ border: round {DIM}; border-title-color: {CYAN}; border-title-style: bold; padding: 0 1; }}
    #main {{ height: 1fr; }}
    #left {{ width: 40; }}
    #gps {{ height: 10; }}
    #sats {{ height: 1fr; }}
    #aps {{ width: 1fr; padding: 0; }}
    #crypt {{ width: 24; }}
    #bottom {{ height: 11; }}
    #ch24 {{ width: 58; }}
    #ch5 {{ width: 1fr; }}
    #activity {{ height: 5; border: round {DIM}; border-title-color: {CYAN}; }}
    #activity > .sparkline--max-color {{ color: {MAGENTA}; }}
    #activity > .sparkline--min-color {{ color: {CYAN}; }}
    DataTable > .datatable--header {{ color: {CYAN}; text-style: bold; }}
    """
    BINDINGS = [("q", "quit", "Quit"), ("g", "clear_graph", "Clear graph")]

    def __init__(
        self,
        kismet: KismetClient,
        gps_source: Callable[[], AsyncIterator[dict]] | None = None,
        *,
        window: float = 120.0,
        interval: float = 1.0,
    ) -> None:
        super().__init__()
        self.kismet = kismet
        self.gps_source = gps_source
        self.window = window
        self.interval = interval
        self.survey = Survey()
        self.gps = GpsState()
        self.history: deque[float] = deque(maxlen=240)
        self.kismet_ok = False
        self.kismet_error = ""
        self.sources = (0, 0)  # running, total

    # ---- layout -------------------------------------------------------------------------
    def compose(self) -> ComposeResult:
        yield Static(id="topbar")
        yield Static(id="status")
        with Horizontal(id="main"):
            with Vertical(id="left"):
                yield Static(id="gps", classes="panel")
                yield Static(id="sats", classes="panel")
            yield DataTable(id="aps", classes="panel", cursor_type="row", zebra_stripes=True)
            yield Static(id="crypt", classes="panel")
        with Horizontal(id="bottom"):
            yield ChannelBars(("2.4",), list(range(1, 14)), id="ch24", classes="panel")
            yield ChannelBars(("5", "6"), [], id="ch5", classes="panel")
        yield Sparkline([0], id="activity", summary_function=max)
        yield Footer()

    def on_mount(self) -> None:
        titles = {"gps": "Position", "sats": "Satellites", "aps": "Access points",
                  "crypt": "Security", "ch24": "2.4 GHz channels", "ch5": "5 / 6 GHz channels",
                  "activity": "Live access points"}
        for wid, title in titles.items():
            self.query_one(f"#{wid}").border_title = title
        table = self.query_one("#aps", DataTable)
        table.add_column("SSID", key="ssid", width=22)
        table.add_column("BSSID", key="bssid", width=17)
        table.add_column("CH", key="ch", width=3)
        table.add_column("dBm", key="dbm", width=4)
        table.add_column("Security", key="sec", width=16)
        table.add_column("Cli", key="cli", width=3)
        table.add_column("Vendor", key="vendor")
        self.update_gps_views()
        self.update_ap_views()
        self.update_topbar()
        self.set_interval(1.0, self.update_topbar)
        self.poll_kismet()
        if self.gps_source is not None:
            self.watch_gpsd()

    # ---- data loops ---------------------------------------------------------------------
    @work(exclusive=True, group="kismet")
    async def poll_kismet(self) -> None:
        since = 0.0
        tick = 0
        while True:
            try:
                records = await self.kismet.access_points(since)
                self.survey.update(records)
                if self.survey.newest:
                    # Kismet compares against device time; overlap a little so nothing slips
                    since = self.survey.newest - 2
                if tick % 5 == 0:
                    srcs = await self.kismet.datasources()
                    self.sources = (sum(1 for s in srcs if s.get("kismet.datasource.running")), len(srcs))
                self.kismet_ok, self.kismet_error = True, ""
                self.history.append(len(self.survey.live(self.window)))
            except KismetAuthError as e:
                self.kismet_ok = False
                self.kismet_error = (f"{e}. WarCarrier reads the login from {af_web_file()} "
                                     "(af-wardrive writes it) or WARCARRIER_KISMET_USER/_PASSWORD.")
            except KismetError as e:
                self.kismet_ok = False
                self.kismet_error = f"{e}. Start a session with: af-wardrive start"
            except Exception as e:  # keep the helm up mid-drive; show what went wrong
                self.kismet_ok = False
                self.kismet_error = f"Kismet poll failed: {e.__class__.__name__}: {e}"
            tick += 1
            self.update_ap_views()
            self.update_topbar()
            await asyncio.sleep(self.interval)

    @work(exclusive=True, group="gpsd")
    async def watch_gpsd(self) -> None:
        while True:
            try:
                async for msg in self.gps_source():
                    if not self.gps.connected:
                        self.gps.connected = True
                    self.gps.apply(msg)
                    if msg.get("class") in ("TPV", "SKY", "DEVICES"):
                        self.update_gps_views()
            except (OSError, asyncio.TimeoutError):
                pass
            except Exception as e:
                self.notify(f"gpsd: {e.__class__.__name__}: {e}", severity="warning")
            self.gps.connected = False
            self.update_gps_views()
            await asyncio.sleep(3)

    # ---- views --------------------------------------------------------------------------
    def update_topbar(self) -> None:
        live = self.survey.live(self.window)
        t = Text(" ◢ WARCARRIER ", style=f"bold {MAGENTA}")
        if self.kismet_ok:
            t.append(" kismet ", style=f"bold {GREEN}")
            t.append(f"{len(live)} live / {len(self.survey.aps)} session APs  ·  "
                     f"{self.sources[0]}/{self.sources[1]} sources")
        else:
            t.append(" kismet DOWN ", style=f"bold {MAGENTA}")
        t.append("   gps ", style=DIM)
        fix = self.gps.fix_text if self.gps_source else "OFF"
        t.append(fix, style=f"bold {GREEN if self.gps.mode >= 2 and self.gps.connected else YELLOW}")
        t.append("   " + time.strftime("%Y-%m-%d %H:%M:%S"), style=DIM)
        self.query_one("#topbar", Static).update(t)
        status = self.query_one("#status", Static)
        status.update(Text(self.kismet_error))
        status.set_class(bool(self.kismet_error), "shown")

    def update_gps_views(self) -> None:
        g = self.gps
        if self.gps_source is None:
            self.query_one("#gps", Static).update(Text("GPS disabled (--no-gps)", style=DIM))
            self.query_one("#sats", Static).update("")
            return
        rows = [
            ("Fix", f"{g.fix_text}  ({g.sats_used}/{len(g.satellites)} sats)"),
            ("Lat", fmt_coord(g.lat, "N", "S")),
            ("Lon", fmt_coord(g.lon, "E", "W")),
            ("Alt", fmt_num(g.alt, "m")),
            ("Speed", fmt_num(g.speed, "km/h", 3.6)),
            ("Track", fmt_num(g.track, "°")),
            ("Climb", fmt_num(g.climb, "m/s", digits=1)),
            ("Device", short_device(g.device) or ("no receiver" if g.connected else "gpsd not reachable")),
        ]
        t = Text(no_wrap=True, overflow="ellipsis")
        for label, value in rows:
            t.append(f"{label:<7}", style=DIM)
            style = f"bold {GREEN}" if label == "Fix" and g.mode >= 2 else ""
            t.append(f"{value}\n", style=style)
        self.query_one("#gps", Static).update(t)

        s = Text(no_wrap=True, overflow="crop")
        sats = sorted(g.satellites, key=lambda x: (not x.used, -(x.ss or 0)))
        if not sats:
            s.append("none in view", style=DIM)
        for sat in sats:
            s.append("● " if sat.used else "○ ", style=GREEN if sat.used else DIM)
            s.append(f"{sat.gnss:<4}{sat.prn:>3}  ")
            s.append(f"el {fmt_num(sat.el, '', digits=0):>4} az {fmt_num(sat.az, '', digits=0):>4}  ", style=DIM)
            s.append(f"{fmt_num(sat.ss, 'dB'):>6}\n")
        self.query_one("#sats", Static).update(s)

    def update_ap_views(self) -> None:
        live = self.survey.live(self.window)
        self._fill_table(live)

        session = Survey.crypt_counts(self.survey.aps.values())
        now = Survey.crypt_counts(live)
        c = Text(no_wrap=True)
        c.append(f"{'':<6}{'live':>6}{'total':>7}\n", style=DIM)
        for cls in CRYPT_CLASSES:
            c.append(f"{cls:<6}", style=CRYPT_STYLE[cls])
            c.append(f"{now[cls]:>6}{session[cls]:>7}\n")
        c.append(f"{"APs":<6}", style="bold")
        c.append(f"{len(live):>6}{len(self.survey.aps):>7}\n", style="bold")
        self.query_one("#crypt", Static).update(c)

        counts = Survey.channel_counts(live)
        self.query_one("#ch24", ChannelBars).set_counts(counts)
        self.query_one("#ch5", ChannelBars).set_counts(counts)
        self.query_one("#activity", Sparkline).data = list(self.history) or [0]

    def _fill_table(self, aps: list[AccessPoint]) -> None:
        table = self.query_one("#aps", DataTable)
        keep = None
        if table.row_count and table.cursor_row >= 0:
            try:
                keep = table.coordinate_to_cell_key(table.cursor_coordinate).row_key.value
            except Exception:
                keep = None
        table.clear()
        for ap in aps:
            ssid = Text(clean(ap.ssid)) if ap.ssid else Text("<hidden>", style=f"italic {DIM}")
            dbm = Text("—" if ap.signal is None else str(ap.signal), justify="right",
                       style=GREEN if (ap.signal or -100) > -60 else YELLOW if (ap.signal or -100) > -75 else DIM)
            ch = Text("" if ap.channel is None else str(ap.channel), justify="right",
                      style=MAGENTA if ap.band == "6" else "")
            table.add_row(
                ssid, Text(ap.mac), ch, dbm,
                Text(clean(compact_crypt(ap.crypt)), style=CRYPT_STYLE[ap.crypt_class]),
                Text(str(ap.clients) if ap.clients else "", justify="right"),
                Text(clean(ap.manuf), style=DIM),
                key=ap.key,
            )
        if keep is not None:
            try:
                table.move_cursor(row=table.get_row_index(keep), animate=False)
            except Exception:
                pass

    def action_clear_graph(self) -> None:
        self.history.clear()
        self.query_one("#activity", Sparkline).data = [0]
