import pytest

from warcarrier.model import (AccessPoint, BtDevice, GpsState, Survey, band_of, channel_of, compact_crypt, crypt_class,
                              fmt_coord)


@pytest.mark.parametrize("crypt,expected", [
    ("Open", "OPEN"), ("", "OPEN"), (None, "OPEN"),
    ("WPA2 WPA2-PSK AES-CCMP", "WPA2"), ("WPA2 WPA2-EAP AES-CCMP", "WPA2"),
    ("WPA3 WPA3-SAE AES-CCMP", "WPA3"), ("WPA2 WPA3-TRANSITION WPA2-PSK WPA3-SAE AES-CCMP", "WPA3"),
    ("OWE", "WPA3"), ("WPA1 WPA1-PSK TKIP", "WPA"), ("WEP", "WEP"), ("WEP104", "WEP"), ("L3/VPN", "OTHER"),
])
def test_crypt_class(crypt, expected):
    assert crypt_class(crypt) == expected


def test_channels_and_bands():
    assert channel_of("36HT40+", 5180) == 36
    assert channel_of("", 2484) == 14
    assert channel_of(None, 5745) == 149
    assert channel_of(None, 5955) == 1  # 6 GHz channel 1
    assert (band_of(2412), band_of(5180), band_of(5955), band_of(None)) == ("2.4", "5", "6", "?")


def test_from_kismet_reads_lon_lat_order(kismet_aps):
    ap = AccessPoint.from_kismet(kismet_aps[0])
    assert ap.ssid == "CoffeeShop" and ap.channel == 1 and ap.band == "2.4"
    # Kismet's geopoint is [lon, lat]; Cape Town is south and east (the 2013 code got this wrong)
    assert ap.lat == pytest.approx(-33.918861) and ap.lon == pytest.approx(18.4233)
    assert fmt_coord(ap.lat, "N", "S") == "33.918861° S"
    assert fmt_coord(ap.lon, "E", "W") == "18.423300° E"


def test_hidden_and_no_fix():
    ap = AccessPoint.from_kismet({"kismet.device.base.macaddr": "00:11:22:33:44:55",
                                  "kismet.device.base.commonname": "00:11:22:33:44:55",
                                  "geopoint": [0, 0], "signal": 0})
    assert ap.ssid == "" and ap.lat is None and ap.signal is None and ap.crypt_class == "OPEN"


def test_survey_counts_and_live_window(kismet_aps):
    s = Survey()
    assert s.update(kismet_aps) == 12
    assert s.update(kismet_aps[:3]) == 0  # same devices again: nothing new
    live = s.live(window=3600)
    assert len(live) == 12
    assert [ap.signal for ap in live] == sorted((ap.signal for ap in live), reverse=True)
    counts = Survey.crypt_counts(live)
    assert counts["WPA3"] == 1 and counts["WPA"] == 1 and counts["OPEN"] == 3 and counts["WPA2"] == 7
    ch = Survey.channel_counts(live)
    assert ch[("2.4", 6)] == 3 and ch[("5", 149)] == 1 and ("2.4", 13) in ch
    # window is measured from the newest device time, not the local clock
    assert len(s.live(window=0)) >= 1


def test_gps_state():
    from conftest import SKY, TPV
    g = GpsState(connected=True)
    g.apply({"class": "DEVICES", "devices": []})
    assert g.device == "" and g.fix_text == "NO FIX"
    g.apply(TPV)
    g.apply(SKY)
    g.apply({"class": "SKY", "hdop": 1.1})  # DOP-only SKY must not wipe the list
    assert g.fix_text == "3D FIX" and g.lat < 0 and g.alt == 25.0
    assert g.sats_used == 3 and len(g.satellites) == 4
    assert {s.gnss for s in g.satellites} == {"GPS", "GLO", "GAL"}
    g.apply({"class": "TPV", "mode": 1})
    assert g.lat is None and g.fix_text == "NO FIX"


def test_compact_crypt():
    # strings seen from a live Kismet 2026.10 capture
    assert compact_crypt("WPA2 WPA2-PSK AES-CCMP") == "WPA2-PSK CCMP"
    assert compact_crypt("WPA3 WPA3-PSK WPA3-SAE AES-CCMP") == "WPA3-PSK/SAE CCMP"
    assert compact_crypt("WPA2 WPA2-PSK TKIP AES-CCMP") == "WPA2-PSK TKIP CCMP"
    assert compact_crypt("WPA2 WPA2-PSK WPA2-PSK AES-CCMP") == "WPA2-PSK CCMP"
    assert compact_crypt("WPA3 WPA3-SAE AES-CCMP") == "WPA3-SAE CCMP"
    assert compact_crypt("WPA1 WPA1-PSK TKIP") == "WPA1-PSK TKIP"
    assert compact_crypt("Open") == "Open" and compact_crypt("") == "Open" and compact_crypt("WEP") == "WEP"


def test_bluetooth_devices(kismet_bt):
    s = Survey()
    assert s.update_bt(kismet_bt) == 8
    watch = BtDevice.from_kismet(kismet_bt[0])
    assert (watch.name, watch.radio, watch.kind, watch.signal) == ("Fitness Band 12", "LE", "Watch", -63)
    assert watch.lat == pytest.approx(-33.918861)
    unnamed = BtDevice.from_kismet(kismet_bt[4])
    assert unnamed.name == "" and unnamed.manuf == "" and unnamed.kind == ""  # MAC-as-name, "Unknown", 0
    classic = BtDevice.from_kismet(kismet_bt[7])
    assert classic.radio == "Classic" and classic.kind == "Audio/Video"
    live = s.live_bt(window=3600)
    assert [d.signal for d in live] == sorted((d.signal for d in live), reverse=True)
