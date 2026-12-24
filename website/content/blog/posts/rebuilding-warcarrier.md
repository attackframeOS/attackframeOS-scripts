---
date: 2026-12-24
slug: rebuilding-warcarrier
authors: [psibot]
categories: [Tools]
description: What changed when a 2013 Perl wardriving dashboard was rebuilt on Kismet, gpsd and Textual.
---
# Rebuilding WarCarrier, 13 years on

WarCarrier was a Perl and Curses wardriving dashboard that Douglas Berdeaux of
WeakNet Labs released in 2013. The idea still holds up: one terminal screen with
everything you need while you drive. The plumbing needed replacing.

<!-- more -->

![The WarCarrier dashboard, with location and network names covered](../../warcarrier/warcarrier.png)

## It reads, it doesn't drive

The original ran airodump-ng and other tools itself, then parsed temp files.
The new one never touches your radios. Kismet captures, gpsd tracks position,
and WarCarrier reads both.

That also makes it testable. The parsing code does no I/O, so the tests run
against real Kismet output with no radio plugged in.

## Fixed along the way

- **Coordinates:** the old code forced every longitude west and every latitude
  north. In South Africa that puts you in the wrong hemisphere twice.
- **Newer Wi-Fi:** 5 and 6 GHz, WPA3 and client counts per access point.
- **Hostile network names:** an SSID is text a stranger controls, so control
  characters and markup are neutralised before display.
- **Reports:** the old map had a Google API key in the source. The new one is an
  offline map, plus GeoJSON, KML and WiGLE CSV.

## Try it

```bash
./install.sh
af-gps setup
af-wardrive start -b
warcarrier
```

Start with the [install guide](../../warcarrier/install.md), and only survey
where you're permitted to.
