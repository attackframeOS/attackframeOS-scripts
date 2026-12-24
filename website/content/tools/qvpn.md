---
title: qvpn
description: A small GUI for finding and connecting to VPN Gate servers.
---
# qvpn

A small GUI for [VPN Gate](https://www.vpngate.net/) servers. Filter by country,
ping or score, connect in the background, and see your status, logs and public
IP in one window.

## Install

```bash
cd attackframe-qvpn
./qvpn-setup.sh                 # install, then launch
./qvpn-setup.sh --update        # update the vpngate binary only
./qvpn-setup.sh --uninstall
```

It supports Arch, Debian, Ubuntu and Kali, and also Fedora and openSUSE.

!!! warning "Volunteer servers"
    VPN Gate servers are run by volunteers. Treat them as untrusted, and don't
    send client data through them.
