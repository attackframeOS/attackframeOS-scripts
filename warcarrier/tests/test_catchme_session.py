import json
import os

from conftest import SKY, TPV

from warcarrier.catchme import Catchme, parse_targets
from warcarrier.model import GpsState, Survey
from warcarrier.session import SessionLog, af_session_dir, default_dir


def survey(aps, bt):
    s = Survey()
    s.update(aps)
    s.update_bt(bt)
    return list(s.aps.values()), list(s.bt.values())


def test_parse_targets():
    assert parse_targets(" HomeNet, aa:bb:cc ,, homenet ") == ["homenet", "aa:bb:cc"]
    assert parse_targets("") == []


def test_catchme_matches_once(kismet_aps, kismet_bt):
    aps, bt = survey(kismet_aps, kismet_bt)
    c = Catchme(parse_targets("homenet, 001122334407, earbuds, AA-00-00-00-00-08, nothing-here"))
    hits = c.check(aps, bt)
    found = sorted((h.target, h.kind, h.name or h.mac) for h in hits)
    assert found == [
        ("001122334407", "Wi-Fi", "Corp-Ent"),  # BSSID without separators
        ("aa-00-00-00-00-08", "Bluetooth", "AA:00:00:00:00:08"),  # MAC with dashes
        ("earbuds", "Bluetooth", "Earbuds LE"),
        ("homenet", "Wi-Fi", "HomeNet-2G"),
        ("homenet", "Wi-Fi", "HomeNet-5G"),
    ]
    assert c.check(aps, bt) == []  # each device alerts once per target
    assert Catchme().check(aps, bt) == []


def test_af_session_dir(tmp_path):
    home = tmp_path
    drive = tmp_path / "wardrive" / "my drive"
    drive.mkdir(parents=True)
    state = home / ".config/attackframe/wardrive.state"
    state.parent.mkdir(parents=True)
    # af-wardrive writes DIR with printf %q
    state.write_text(f"PID={os.getpid()}\nDIR={str(drive).replace(' ', chr(92) + ' ')}\nSTARTED=1\n")
    assert af_session_dir(env={}, home=home) == drive
    assert default_dir(env={}, home=home) == drive
    state.write_text(f"PID=999999999\nDIR={drive}\n")  # session ended
    assert af_session_dir(env={}, home=home) is None
    assert default_dir(env={}, home=home).name.startswith("warcarrier-")


def test_session_log_writes(tmp_path, kismet_aps, kismet_bt):
    g = GpsState(connected=True)
    g.apply(TPV)
    g.apply(SKY)
    log = SessionLog(tmp_path / "drive")
    assert not (tmp_path / "drive").exists()  # nothing written until something is recorded
    wp = log.waypoint(g, "north gate")
    assert wp["n"] == 1 and wp["lat"] < 0 and wp["note"] == "north gate"
    log.waypoint(GpsState(), "")
    lines = (tmp_path / "drive/waypoints.jsonl").read_text().splitlines()
    assert len(lines) == 2 and json.loads(lines[1])["lat"] is None

    s = Survey()
    s.update(kismet_aps)
    s.update_bt(kismet_bt)
    txt = log.snapshot(g, s.live(3600), s.live_bt(3600))
    body = txt.read_text()
    assert "33.918861° S" in body and "WPA3-SAE CCMP" in body and "Fitness Band 12" in body
    data = json.loads(txt.with_suffix(".json").read_text())
    assert len(data["access_points"]) == 12 and len(data["bluetooth"]) == 8

    log.catchme("homenet", "Wi-Fi HomeNet-2G (00:11:22:33:44:02, -52 dBm)", g)
    assert "match 'homenet'" in (tmp_path / "drive/catchme.log").read_text()
