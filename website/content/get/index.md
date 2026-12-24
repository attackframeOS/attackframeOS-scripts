---
title: Get AttackFrame
description: Which AttackFrame edition to build, and how to build it.
---
# Get AttackFrame

You build the AttackFrame ISO yourself, in a container, from a public repo. If
you're not sure which edition you want, build **WarmachineV2**. It's the
official one, and the [OS docs](../os/index.md) are written for it.

## Build WarmachineV2

You need Docker with the Compose plugin and about 100 GB of free disk.

```bash
git clone https://github.com/psibot/attackframeOS-WarmachineV2.git
cd attackframeOS-WarmachineV2
./build.sh
```

The ISO and its `.sha256` land in `out/`. To install it, boot the ISO and follow
[Installing to disk](../os/install.md). Build options are in
[Building the ISO](../os/build.md).

## All editions

| Edition | Host system | Kali tools | BlackArch tools | Free disk to build |
| --- | --- | --- | --- | --- |
| [WarmachineV2](https://github.com/psibot/attackframeOS-WarmachineV2) (official) | DragonOS Resolute, Ubuntu 26.04 LTS | Docker box | Docker box | about 100 GB |
| [Kali](https://github.com/psibot/attackframeOS-Kali) | kali-rolling | native | Docker box | about 60 GB |
| [Ubuntu](https://github.com/psibot/attackframeOS-Ubuntu) | Ubuntu 24.04 LTS | Docker box | Docker box | about 60 GB |
| [Arch](https://github.com/psibot/attackframeOS) | Arch Linux | container | native | about 40 GB |

Only WarmachineV2 has the native SDR, SIGINT and wardriving layer.

!!! warning "Secure Boot"
    WarmachineV2 and Ubuntu boot with Secure Boot on. For the Kali edition,
    turn it off in your firmware first, because Kali's kernel isn't signed for it.

## Just want the tools?

You don't need the OS to use them:

```bash
git clone https://github.com/psibot/attackframeOS-scripts.git
```

Then pick one from the [tools page](../tools/index.md).
