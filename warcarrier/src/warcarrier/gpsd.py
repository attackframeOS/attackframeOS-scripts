"""Read gpsd's JSON stream directly (TPV for position, SKY for satellites)."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator

WATCH = b'?WATCH={"enable":true,"json":true};\n'


def parse_hostport(value: str, default_port: int = 2947) -> tuple[str, int]:
    """'host', 'host:port' or '[v6]:port'."""
    if value.startswith("["):
        host, _, rest = value[1:].partition("]")
        return host, int(rest.lstrip(":") or default_port)
    if value.count(":") == 1:
        host, port = value.split(":")
        return host or "127.0.0.1", int(port)
    return value or "127.0.0.1", default_port


async def gpsd_reports(host: str = "127.0.0.1", port: int = 2947, timeout: float = 4.0) -> AsyncIterator[dict]:
    """Yield gpsd reports until the connection drops. Raises OSError if gpsd is not there."""
    reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout)
    try:
        writer.write(WATCH)
        await writer.drain()
        while True:
            line = await reader.readline()
            if not line:
                return
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            if isinstance(msg, dict):
                yield msg
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except OSError:
            pass
