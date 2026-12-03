"""Plain data for the helm screen: access points from Kismet, position and satellites from gpsd.

Nothing here does I/O, so it is easy to test and to reuse in reports later.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Order matters: strongest first. Used for the counters panel and for sorting.
CRYPT_CLASSES = ("WPA3", "WPA2", "WPA", "WEP", "OPEN", "OTHER")

GNSS_NAMES = {0: "GPS", 1: "SBAS", 2: "GAL", 3: "BDS", 4: "IMES", 5: "QZSS", 6: "GLO", 7: "NavIC"}


def crypt_class(crypt: str | None) -> str:
    """Reduce Kismet's crypt string ("WPA2 WPA2-PSK AES-CCMP", "Open", ...) to one bucket."""
    text = (crypt or "").upper()
    if not text or text in ("OPEN", "NONE"):
        return "OPEN"
    if "WPA3" in text or "SAE" in text or "OWE" in text:
        return "WPA3"
    if "WPA2" in text:
        return "WPA2"
    if "WPA" in text:  # Kismet says "WPA1" for the original WPA
        return "WPA"
    if "WEP" in text:
        return "WEP"
    if text.startswith("OPEN"):
        return "OPEN"
    return "OTHER"


def compact_crypt(crypt: str | None) -> str:
    """Short form of Kismet's crypt string for the table.

    'WPA2 WPA2-PSK AES-CCMP'          -> 'WPA2-PSK CCMP'
    'WPA3 WPA3-PSK WPA3-SAE AES-CCMP' -> 'WPA3-PSK/SAE CCMP'   (WPA3 transition mode)
    'WPA2 WPA2-PSK WPA2-PSK AES-CCMP' -> 'WPA2-PSK CCMP'
    """
    words = (crypt or "").split()
    if len(words) > 1 and any(w.startswith(words[0] + "-") for w in words[1:]):
        words = words[1:]  # drop the family word Kismet puts first
    out: list[str] = []
    for w in dict.fromkeys(words):  # de-duplicate, keep order
        w = w.removeprefix("AES-")
        fam, dash, akm = w.partition("-")
        if dash and out and out[-1].split("-", 1)[0] == fam and "-" in out[-1]:
            out[-1] += "/" + akm  # WPA3-PSK + WPA3-SAE -> WPA3-PSK/SAE
        else:
            out.append(w)
    return " ".join(out) or "Open"


def band_of(freq_mhz: int | None) -> str:
    if not freq_mhz:
        return "?"
    if 2400 <= freq_mhz < 2500:
        return "2.4"
    if 5150 <= freq_mhz < 5925:
        return "5"
    if 5925 <= freq_mhz <= 7125:
        return "6"
    return "?"


def channel_of(channel: str | int | None, freq_mhz: int | None) -> int | None:
    """Kismet's channel field is a string and may carry suffixes ("36HT40+"); fall back to frequency."""
    if isinstance(channel, int):
        return channel
    m = re.match(r"\s*(\d+)", channel or "")
    if m:
        return int(m.group(1))
    if not freq_mhz:
        return None
    if freq_mhz == 2484:
        return 14
    if 2412 <= freq_mhz <= 2472:
        return (freq_mhz - 2407) // 5
    if 5150 <= freq_mhz < 5925:
        return (freq_mhz - 5000) // 5
    if 5950 <= freq_mhz <= 7125:
        return (freq_mhz - 5950) // 5
    return None


@dataclass
class AccessPoint:
    key: str
    mac: str
    ssid: str  # "" when hidden
    channel: int | None
    freq_mhz: int | None
    band: str
    signal: int | None  # dBm, None when Kismet has no reading
    crypt: str
    crypt_class: str
    manuf: str
    first_seen: float
    last_seen: float
    clients: int
    lat: float | None
    lon: float | None

    @classmethod
    def from_kismet(cls, d: dict) -> AccessPoint:
        """Build from one record of KismetClient.access_points() (see kismet.AP_FIELDS)."""
        freq_khz = d.get("kismet.device.base.frequency") or 0
        freq = int(round(freq_khz / 1000)) if freq_khz else None
        mac = d.get("kismet.device.base.macaddr", "")
        ssid = d.get("ssid")
        if ssid is None:  # no beacon record: Kismet's display name, unless that is just the MAC
            name = d.get("kismet.device.base.commonname") or ""
            ssid = "" if name.upper() == mac.upper() else name
        signal = d.get("signal")
        # Kismet reports geopoint as [lon, lat]; [0, 0] means "no fix when seen".
        point = d.get("geopoint") or [0, 0]
        lon, lat = (point[0], point[1]) if len(point) >= 2 else (0, 0)
        has_pos = bool(lat or lon)
        crypt = d.get("kismet.device.base.crypt") or ""
        return cls(
            key=d.get("kismet.device.base.key") or mac,
            mac=mac,
            ssid=ssid,
            channel=channel_of(d.get("kismet.device.base.channel"), freq),
            freq_mhz=freq,
            band=band_of(freq),
            signal=signal if isinstance(signal, int) and signal != 0 else None,
            crypt=crypt,
            crypt_class=crypt_class(crypt),
            manuf=d.get("kismet.device.base.manuf") or "",
            first_seen=float(d.get("kismet.device.base.first_time") or 0),
            last_seen=float(d.get("kismet.device.base.last_time") or 0),
            clients=int(d.get("clients") or 0),
            lat=lat if has_pos else None,
            lon=lon if has_pos else None,
        )


@dataclass
class BtDevice:
    key: str
    mac: str
    name: str  # "" when the device doesn't advertise one
    radio: str  # "LE" or "Classic"
    kind: str  # e.g. "Watch", "Audio/Video"; "" when unknown
    manuf: str
    signal: int | None
    first_seen: float
    last_seen: float
    lat: float | None
    lon: float | None

    @classmethod
    def from_kismet(cls, d: dict) -> BtDevice:
        """Build from one record of KismetClient.bt_devices() (see kismet.BT_FIELDS)."""
        mac = d.get("kismet.device.base.macaddr", "")
        name = d.get("kismet.device.base.commonname") or ""
        if name.upper() == mac.upper():
            name = ""
        # Kismet sends 0 for fields a device doesn't have
        kind = next((v for v in (d.get("appearance"), d.get("major_class")) if isinstance(v, str) and v), "")
        typ = d.get("kismet.device.base.type") or ""
        signal = d.get("signal")
        point = d.get("geopoint") or [0, 0]
        lon, lat = (point[0], point[1]) if len(point) >= 2 else (0, 0)
        has_pos = bool(lat or lon)
        manuf = d.get("kismet.device.base.manuf") or ""
        return cls(
            key=d.get("kismet.device.base.key") or mac,
            mac=mac,
            name=name,
            radio="LE" if "LE" in typ.upper() else "Classic",
            kind=kind,
            manuf="" if manuf == "Unknown" else manuf,
            signal=signal if isinstance(signal, int) and signal != 0 else None,
            first_seen=float(d.get("kismet.device.base.first_time") or 0),
            last_seen=float(d.get("kismet.device.base.last_time") or 0),
            lat=lat if has_pos else None,
            lon=lon if has_pos else None,
        )


class Survey:
    """Every access point seen this session, keyed by Kismet's device key.

    "Live" is measured against the newest last-seen time Kismet has reported, not the local
    clock: Kismet stamps devices with packet time, which is what you want when replaying a
    capture and is the same thing as wall time when driving.
    """

    def __init__(self) -> None:
        self.aps: dict[str, AccessPoint] = {}
        self.newest: float = 0.0
        self.bt: dict[str, BtDevice] = {}
        self.newest_bt: float = 0.0

    def update(self, records: list[dict]) -> int:
        """Merge Kismet records; return how many access points are new this session."""
        new = 0
        for rec in records:
            ap = AccessPoint.from_kismet(rec)
            if ap.key not in self.aps:
                new += 1
            self.aps[ap.key] = ap
            self.newest = max(self.newest, ap.last_seen)
        return new

    def update_bt(self, records: list[dict]) -> int:
        """Merge Kismet Bluetooth records; return how many devices are new this session."""
        new = 0
        for rec in records:
            dev = BtDevice.from_kismet(rec)
            if dev.key not in self.bt:
                new += 1
            self.bt[dev.key] = dev
            self.newest_bt = max(self.newest_bt, dev.last_seen)
        return new

    def live_bt(self, window: float) -> list[BtDevice]:
        """Bluetooth devices heard in the last `window` seconds, strongest first, named ones first on ties."""
        cutoff = self.newest_bt - window
        devs = [d for d in self.bt.values() if d.last_seen >= cutoff]
        devs.sort(key=lambda d: (d.signal is None, -(d.signal or 0), not d.name, d.name.lower()))
        return devs

    def live(self, window: float) -> list[AccessPoint]:
        """Access points heard in the last `window` seconds, strongest first."""
        cutoff = self.newest - window
        aps = [ap for ap in self.aps.values() if ap.last_seen >= cutoff]
        aps.sort(key=lambda ap: (ap.signal is None, -(ap.signal or 0), ap.ssid.lower()))
        return aps

    @staticmethod
    def crypt_counts(aps) -> dict[str, int]:
        counts = dict.fromkeys(CRYPT_CLASSES, 0)
        for ap in aps:
            counts[ap.crypt_class] += 1
        return counts

    @staticmethod
    def channel_counts(aps) -> dict[tuple[str, int], int]:
        counts: dict[tuple[str, int], int] = {}
        for ap in aps:
            if ap.channel is not None and ap.band != "?":
                k = (ap.band, ap.channel)
                counts[k] = counts.get(k, 0) + 1
        return counts


@dataclass
class Satellite:
    gnss: str
    prn: int
    el: float | None
    az: float | None
    ss: float | None
    used: bool


@dataclass
class GpsState:
    connected: bool = False
    device: str = ""
    mode: int = 0  # gpsd: 0 unknown, 1 no fix, 2 2D, 3 3D
    lat: float | None = None
    lon: float | None = None
    alt: float | None = None  # metres above mean sea level when gpsd gives it
    speed: float | None = None  # m/s
    track: float | None = None  # degrees true
    climb: float | None = None  # m/s
    time: str = ""
    satellites: list[Satellite] = field(default_factory=list)

    def apply(self, msg: dict) -> None:
        """Feed one gpsd JSON report (TPV, SKY, DEVICES, ...)."""
        cls = msg.get("class")
        if cls == "TPV":
            self.mode = int(msg.get("mode") or 0)
            self.device = msg.get("device", self.device)
            self.time = msg.get("time", self.time)
            if self.mode >= 2:
                self.lat, self.lon = msg.get("lat"), msg.get("lon")
            else:
                self.lat = self.lon = None
            alt = msg.get("altMSL", msg.get("alt"))
            self.alt = alt if self.mode >= 3 else None
            self.speed = msg.get("speed")
            self.track = msg.get("track")
            self.climb = msg.get("climb")
        elif cls == "SKY" and "satellites" in msg:
            # gpsd also sends SKY reports with only DOP values; keep the last satellite list then.
            self.satellites = [
                Satellite(
                    gnss=GNSS_NAMES.get(s.get("gnssid", 0), "?"),
                    prn=int(s.get("svid", s.get("PRN", 0))),
                    el=s.get("el"),
                    az=s.get("az"),
                    ss=s.get("ss"),
                    used=bool(s.get("used")),
                )
                for s in msg["satellites"]
            ]
        elif cls == "DEVICES":
            devs = msg.get("devices") or []
            self.device = devs[0].get("path", "") if devs else ""

    @property
    def sats_used(self) -> int:
        return sum(1 for s in self.satellites if s.used)

    @property
    def fix_text(self) -> str:
        if not self.connected:
            return "NO GPSD"
        return {2: "2D FIX", 3: "3D FIX"}.get(self.mode, "NO FIX")


def fmt_coord(value: float | None, pos: str, neg: str) -> str:
    """Signed decimal degrees with a hemisphere letter (the 2013 code dropped the sign)."""
    if value is None:
        return "—"
    return f"{abs(value):.6f}° {pos if value >= 0 else neg}"
