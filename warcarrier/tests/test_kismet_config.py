import httpx
import pytest
from conftest import kismet_transport

from warcarrier.config import load_creds
from warcarrier.gpsd import parse_hostport
from warcarrier.kismet import KismetAuthError, KismetClient, KismetError


async def test_access_points_incremental(kismet_aps):
    seen = []
    k = KismetClient("http://k:2501", "u", "p", transport=kismet_transport(kismet_aps, seen=seen))
    assert len(await k.access_points()) == 12
    assert await k.access_points(1700000055) == []
    method, path, body = seen[0]
    assert method == "POST" and path.endswith("/last-time/0/devices.json")
    assert b"dot11.advertisedssid.ssid" in body
    await k.aclose()


async def test_errors(kismet_aps):
    k = KismetClient("http://k:2501", transport=kismet_transport(kismet_aps, status=401))
    with pytest.raises(KismetAuthError):
        await k.status()

    def boom(req):
        raise httpx.ConnectError("refused")
    k = KismetClient("http://k:2501", transport=httpx.MockTransport(boom))
    with pytest.raises(KismetError, match="cannot reach"):
        await k.datasources()


def test_creds_precedence(tmp_path):
    home = tmp_path
    (home / ".config/attackframe").mkdir(parents=True)
    (home / ".config/attackframe/kismet-web.txt").write_text(
        "url=http://localhost:2501\nuser=attackframe\npassword=fromaf\n")
    (home / ".kismet").mkdir()
    (home / ".kismet/kismet_httpd.conf").write_text("httpd_username=kis\nhttpd_password=fromkis\n")

    c = load_creds(env={}, home=home)
    assert (c.user, c.password) == ("attackframe", "fromaf") and c.source.endswith("kismet-web.txt")

    c = load_creds(env={"WARCARRIER_KISMET_USER": "x", "WARCARRIER_KISMET_PASSWORD": "y"}, home=home)
    assert (c.user, c.password, c.source) == ("x", "y", "environment")

    c = load_creds(user="kis", env={}, home=home)  # --user picks the matching file
    assert c.password == "fromkis"

    (home / ".config/attackframe/kismet-web.txt").unlink()
    c = load_creds(url="http://10.0.0.5:2501", env={}, home=home)
    assert c.url == "http://10.0.0.5:2501" and c.user == "kis"

    c = load_creds(env={}, home=tmp_path / "empty")
    assert c.url == "http://localhost:2501" and c.user is None


def test_parse_hostport():
    assert parse_hostport("127.0.0.1:2947") == ("127.0.0.1", 2947)
    assert parse_hostport("gps.local") == ("gps.local", 2947)
    assert parse_hostport("[::1]:3000") == ("::1", 3000)
