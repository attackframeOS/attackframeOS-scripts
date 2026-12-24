---
date: 2026-12-24
slug: kali-and-blackarch-together
authors: [psibot]
categories: [OS]
description: Why AttackFrame puts Kali and BlackArch in containers and leaves the radio tools on the host.
---
# Running Kali and BlackArch on one machine

Kali has the packages everyone expects. BlackArch has around 2,800 tools, many
of them hard to find elsewhere. Wanting both on one laptop is reasonable, and
installing both on one root filesystem will break it.

<!-- more -->

## The problem

Kali is Debian underneath: `.deb` packages and apt. BlackArch is Arch: pacman
and its own library versions. Each expects to own the system libraries, so one
upgrade on either side can take the other down.

## The answer: a box each

AttackFrame keeps a clean host and gives each distro its own Docker container
through distrobox. Both boxes use the host network, raw sockets, your home
folder and your display, so tools behave as if they were installed normally.

Common tools get a small launcher on the host. You type `nmap` or `katana` and
the right box answers. For anything else, name the box:

```bash
kali nmap -sV target
blackarch rustscan -a host
```

## What stays on the host

Radio tools don't go in a box. They need USB radios, GPS and low latency, so
the SDR, SIGINT and wardriving layer runs natively. When a tool exists in both
places, the native one wins.

## The trade-offs

- **Disk:** both images are baked into the ISO, so building it needs about
  100 GB free.
- **RAM on a live USB:** the first run copies an image into memory. The
  [post-install guide](../../os/post-install.md) covers this.
- **Isolation:** the boxes keep packages apart. They are not a security
  boundary, because they share your network and home folder.

The full design is on the [architecture page](../../os/architecture.md).
