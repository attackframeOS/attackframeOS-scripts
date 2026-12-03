"""Where WarCarrier finds Kismet and its login.

First match wins, per value:
  1. command-line flags (--url, --user)
  2. environment: WARCARRIER_KISMET_URL, _USER, _PASSWORD, _APIKEY
  3. ~/.config/attackframe/kismet-web.txt   (written by `af-wardrive start`)
  4. ~/.kismet/kismet_httpd.conf             (Kismet's own login file)
  5. http://localhost:2501 with no login
Secrets are never taken from the command line, where other users can read them in `ps`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_URL = "http://localhost:2501"


@dataclass
class KismetCreds:
    url: str
    user: str | None
    password: str | None
    api_key: str | None
    source: str  # where the login came from, for `warcarrier doctor`


def _read_kv(path: Path) -> dict[str, str]:
    try:
        text = path.read_text()
    except OSError:
        return {}
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip()
    return out


def af_web_file(env=os.environ, home: Path | None = None) -> Path:
    home = home or Path.home()
    cfg = Path(env.get("XDG_CONFIG_HOME") or home / ".config")
    return cfg / "attackframe" / "kismet-web.txt"


def load_creds(url: str | None = None, user: str | None = None, env=os.environ, home: Path | None = None) -> KismetCreds:
    home = home or Path.home()
    af = af_web_file(env, home)
    af_kv = _read_kv(af)
    k_conf = home / ".kismet" / "kismet_httpd.conf"
    k_kv = _read_kv(k_conf)

    creds = KismetCreds(
        url=url or env.get("WARCARRIER_KISMET_URL") or af_kv.get("url") or DEFAULT_URL,
        user=user or env.get("WARCARRIER_KISMET_USER"),
        password=env.get("WARCARRIER_KISMET_PASSWORD"),
        api_key=env.get("WARCARRIER_KISMET_APIKEY"),
        source="environment",
    )
    if creds.api_key or (creds.user and creds.password):
        return creds
    for kv, ukey, pkey, src in ((af_kv, "user", "password", str(af)),
                                (k_kv, "httpd_username", "httpd_password", str(k_conf))):
        if kv.get(pkey) and (not creds.user or creds.user == kv.get(ukey)):
            creds.user = creds.user or kv.get(ukey)
            creds.password = kv[pkey]
            creds.source = src
            return creds
    creds.source = "none (no login found)"
    return creds
