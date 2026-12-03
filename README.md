# attackframeOS-scripts

Tools and installers for attackframeOS.

| Directory | What |
|---|---|
| [`warcarrier/`](warcarrier/) | Live wardriving helm: GPS, access points, security mix and channel use on one terminal screen (Kismet + gpsd) |
| [`recce/`](recce/) | Self-hosted recon framework: bash core, Go hot paths, FastAPI web/API |
| [`lanrecce/`](lanrecce/) | Local network assessment, the internal-network sibling of recce |
| [`attackframe-qvpn/`](attackframe-qvpn/) | VPN GUI and installer for VPN Gate servers |
| [`vpngate/`](vpngate/) | attackframeOS fork of davegallant/vpngate (submodule) |
| [`attackframe-qvpn-old/`](attackframe-qvpn-old/) | Previous qvpn version, kept for reference |
| [`attackframe-blackarch-pacman-fix/`](attackframe-blackarch-pacman-fix/) | Notes for fixing pacman on BlackArch |

## Cloning

`vpngate/` is a git submodule ([attackframeOS/vpngate](https://github.com/attackframeOS/vpngate)). Clone with:

```bash
git clone --recurse-submodules https://github.com/attackframeOS/attackframeOS-scripts.git
```

or, in an existing checkout: `git submodule update --init --remote vpngate`
