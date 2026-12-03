"""Catchme: raise an alert when a device you are looking for shows up.

Targets are plain text, not regular expressions, matched case-insensitively against Wi-Fi SSIDs
and BSSIDs and Bluetooth names and MACs. MACs also match without separators, so "aabbcc",
"aa:bb:cc" and "AA-BB-CC" are the same target. Each device alerts once per target.
"""

from __future__ import annotations

from dataclasses import dataclass

from .model import AccessPoint, BtDevice


def _norm_mac(s: str) -> str:
    return s.lower().replace(":", "").replace("-", "").replace(".", "")


def parse_targets(text: str) -> list[str]:
    """'HomeNet, aa:bb:cc ,  ' -> ['homenet', 'aa:bb:cc']"""
    return list(dict.fromkeys(t.strip().lower() for t in text.split(",") if t.strip()))


@dataclass(frozen=True)
class Hit:
    target: str
    key: str
    kind: str  # "Wi-Fi" or "Bluetooth"
    name: str
    mac: str
    signal: int | None

    def describe(self) -> str:
        sig = "" if self.signal is None else f", {self.signal} dBm"
        return f"{self.kind} {self.name or '<no name>'} ({self.mac}{sig})"


class Catchme:
    def __init__(self, targets: list[str] | None = None) -> None:
        self.targets: list[str] = list(targets or [])
        self._seen: set[tuple[str, str]] = set()

    def set_targets(self, text: str) -> None:
        self.targets = parse_targets(text)

    def _matches(self, target: str, name: str, mac: str) -> bool:
        if target in name.lower() or target in mac.lower():
            return True
        t = _norm_mac(target)
        return len(t) >= 4 and all(c in "0123456789abcdef" for c in t) and t in _norm_mac(mac)

    def check(self, aps: list[AccessPoint], bt: list[BtDevice]) -> list[Hit]:
        """New hits since the last call."""
        hits = []
        if not self.targets:
            return hits
        devices = [("Wi-Fi", a.key, a.ssid, a.mac, a.signal) for a in aps]
        devices += [("Bluetooth", b.key, b.name, b.mac, b.signal) for b in bt]
        for target in self.targets:
            for kind, key, name, mac, signal in devices:
                if (target, key) not in self._seen and self._matches(target, name, mac):
                    self._seen.add((target, key))
                    hits.append(Hit(target, key, kind, name, mac, signal))
        return hits
