"""Small async client for the parts of Kismet's REST API that WarCarrier reads."""

from __future__ import annotations

import json

import httpx

# Fields asked for per access point. [path, alias] renames a nested field in the reply.
AP_FIELDS = [
    "kismet.device.base.key",
    "kismet.device.base.macaddr",
    "kismet.device.base.commonname",
    "kismet.device.base.channel",
    "kismet.device.base.frequency",
    "kismet.device.base.crypt",
    "kismet.device.base.manuf",
    "kismet.device.base.first_time",
    "kismet.device.base.last_time",
    ["kismet.device.base.signal/kismet.common.signal.last_signal", "signal"],
    ["kismet.device.base.location/kismet.common.location.avg_loc/kismet.common.location.geopoint", "geopoint"],
    ["dot11.device/dot11.device.num_associated_clients", "clients"],
    ["dot11.device/dot11.device.last_beaconed_ssid_record/dot11.advertisedssid.ssid", "ssid"],
]

AP_VIEW = "phydot11_accesspoints"

# Kismet keeps Classic and Low Energy devices in one phy; kismet.device.base.type says which.
BT_FIELDS = [
    "kismet.device.base.key",
    "kismet.device.base.macaddr",
    "kismet.device.base.commonname",
    "kismet.device.base.type",
    "kismet.device.base.manuf",
    "kismet.device.base.first_time",
    "kismet.device.base.last_time",
    ["kismet.device.base.signal/kismet.common.signal.last_signal", "signal"],
    ["kismet.device.base.location/kismet.common.location.avg_loc/kismet.common.location.geopoint", "geopoint"],
    ["bluetooth.device/bluetooth.device.appearance_name", "appearance"],
    ["bluetooth.device/bluetooth.device.major_class", "major_class"],
]

BT_VIEW = "phy-Bluetooth"


class KismetError(Exception):
    """Kismet could not be reached or answered with an error."""


class KismetAuthError(KismetError):
    """Kismet refused the login (HTTP 401/403)."""


class KismetClient:
    def __init__(
        self,
        url: str,
        user: str | None = None,
        password: str | None = None,
        api_key: str | None = None,
        *,
        timeout: float = 4.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.url = url.rstrip("/")
        self._http = httpx.AsyncClient(
            base_url=self.url,
            auth=(user, password or "") if user else None,
            cookies={"KISMET": api_key} if api_key else None,
            timeout=timeout,
            transport=transport,
        )

    async def _request(self, method: str, path: str, **kw) -> object:
        try:
            r = await self._http.request(method, path, **kw)
        except httpx.HTTPError as e:
            raise KismetError(f"cannot reach Kismet at {self.url} ({e.__class__.__name__})") from e
        if r.status_code in (401, 403):
            raise KismetAuthError(f"Kismet at {self.url} refused the login (HTTP {r.status_code})")
        if r.status_code >= 400:
            raise KismetError(f"Kismet {path} answered HTTP {r.status_code}")
        try:
            return r.json()
        except ValueError as e:
            raise KismetError(f"Kismet {path} did not return JSON") from e

    async def status(self) -> dict:
        return await self._request("GET", "/system/status.json")

    async def datasources(self) -> list[dict]:
        return await self._request("GET", "/datasource/all_sources.json")

    async def access_points(self, since: float = 0) -> list[dict]:
        """Access points whose last-seen time is after `since` (Kismet's clock, seconds)."""
        path = f"/devices/views/{AP_VIEW}/last-time/{int(since)}/devices.json"
        data = await self._request("POST", path, data={"json": json.dumps({"fields": AP_FIELDS})})
        return data if isinstance(data, list) else []

    async def bt_devices(self, since: float = 0) -> list[dict]:
        """Bluetooth (Classic and LE) devices whose last-seen time is after `since`."""
        path = f"/devices/views/{BT_VIEW}/last-time/{int(since)}/devices.json"
        data = await self._request("POST", path, data={"json": json.dumps({"fields": BT_FIELDS})})
        return data if isinstance(data, list) else []

    async def aclose(self) -> None:
        await self._http.aclose()
