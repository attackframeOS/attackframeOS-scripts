from conftest import SKY, TPV, fake_gpsd, kismet_transport
from textual.widgets import DataTable, Static

from warcarrier.app import ChannelBars, WarCarrier
from warcarrier.kismet import KismetClient


def text_of(app, wid):
    return str(app.query_one(wid, Static).render())


async def test_helm_shows_kismet_and_gps(kismet_aps):
    k = KismetClient("http://k:2501", "u", "p", transport=kismet_transport(kismet_aps))
    app = WarCarrier(k, fake_gpsd(TPV, SKY), interval=0.05, window=3600)
    async with app.run_test(size=(180, 50)) as pilot:
        await pilot.pause(0.4)
        table = app.query_one("#aps", DataTable)
        assert table.row_count == 12
        first = table.get_row_at(0)
        assert str(first[0]) == "CoffeeShop" and str(first[3]) == "-48"
        assert "33.918861° S" in text_of(app, "#gps") and "3D FIX" in text_of(app, "#gps")
        assert "GLO" in text_of(app, "#sats")
        assert "ttyACM0" in text_of(app, "#gps")
        crypt = text_of(app, "#crypt")
        assert "WPA3" in crypt and "APs       12     12" in crypt
        top = text_of(app, "#topbar")
        assert "12 live / 12 session APs" in top and "1/1 sources" in top
        bars = str(app.query_one("#ch5", ChannelBars).render())
        assert "149" in bars and " 36" in bars
        assert not app.query_one("#status").has_class("shown")
        await pilot.press("g")
        await pilot.press("q")


async def test_helm_survives_kismet_down(kismet_aps):
    k = KismetClient("http://k:2501", transport=kismet_transport(kismet_aps, status=401))
    app = WarCarrier(k, None, interval=0.05)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause(0.3)
        assert app.query_one("#status").has_class("shown")
        assert "refused the login" in text_of(app, "#status")
        assert "kismet DOWN" in text_of(app, "#topbar")
        assert "disabled" in text_of(app, "#gps")


async def test_hostile_ssid_is_inert(kismet_aps):
    evil = dict(kismet_aps[0], ssid="[bold red]x[/]\x1b[2J\x07", **{"kismet.device.base.key": "evil"})
    k = KismetClient("http://k:2501", transport=kismet_transport([evil]))
    app = WarCarrier(k, None, interval=0.05, window=3600)
    async with app.run_test(size=(160, 40)) as pilot:
        await pilot.pause(0.3)
        cell = str(app.query_one("#aps", DataTable).get_row_at(0)[0])
        assert cell == "[bold red]x[/]·[2J·"


def test_short_device():
    from warcarrier.app import short_device
    assert short_device("/dev/ttyUSB0") == "ttyUSB0"
    long = short_device("/dev/serial/by-id/usb-Prolific_Technology_Inc._USB-Serial_Controller_D-if00-port0")
    assert long.startswith("usb-Prolific") and long.endswith("…") and len(long) == 26
