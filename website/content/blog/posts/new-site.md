---
date: 2026-12-24
slug: new-site
authors: [psibot]
categories: [Site]
pin: true
description: The OS docs, the tool docs and a blog now live in one place, with one search.
---
# AttackFrame has a new site

The OS docs, the tool docs and this blog now live in one place, with one search
across all of it. Until today they were five separate sites.

<!-- more -->

## What moved

The WarCarrier, afwifi and SDR docs keep the addresses they had. The
WarmachineV2 docs are now under [OS docs](../../os/index.md), and the
[Pico toolkit](../../picos/index.md) sits with the other tools.

The docs themselves still live beside the code they describe. The site collects
them when it builds, and the edit button on every page goes to the right repo.

## Why it isn't a fork

The old sites ran on Material for MkDocs, which reaches end of life on 5 May
2027. Forking it to keep the look was tempting. Then all the existing docs built
in Zensical, its successor from the same team, without changing a line. So the
only thing maintained here is a small theme: colours, fonts, icons and the home
page.

## What goes on the blog

Release notes, build logs and write-ups. There's an
[RSS feed](https://psibot.github.io/attackframeOS-scripts/feed_rss_created.xml)
if you'd like them to come to you.
