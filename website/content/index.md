---
title: AttackFrame
template: home.html
hide: [navigation, toc, footer]
lede: A penetration-testing OS with Kali, BlackArch and a full radio stack in one image, plus the field tools built for it.
actions:
  - { label: Build the ISO, url: get/ }
  - { label: Read the docs, url: os/ }
stack:
  title: Two tool distros, one host, no broken libraries
  text: >-
    Kali uses apt and BlackArch uses pacman, and they can't share a root
    filesystem. AttackFrame gives each its own container and keeps the radio
    tools on the host, where they can reach USB devices directly.
  link: { label: How the layers fit together, url: os/architecture/ }
  layers:
    - { name: Host, text: "DragonOS Resolute (Ubuntu 26.04 LTS) with GNOME" }
    - { name: Radio, text: "SDR, SIGINT and wardriving tools, running natively" }
    - { name: Kali, text: "kali-rolling in a Docker box, core tools baked in" }
    - { name: BlackArch, text: "Arch and BlackArch in a second box, around 2,800 tools" }
desktop:
  title: Your target stays in the top bar
  text: >-
    Run <code>target 10.10.11.5</code> once and the address shows in the top bar and your
    prompt, and is ready as <code>$TGT</code>. LAN and VPN addresses sit beside it, and a
    click copies any of them.
  link: { label: Commands and examples, url: os/usage/ }
  alt: AttackFrame desktop showing LAN, VPN and target addresses in the top bar and the neon wallpaper
tools:
  title: Tools
  list:
    - { name: WarCarrier, icon: wireless, url: warcarrier/, text: "GPS, access points and channel use on one screen while you drive." }
    - { name: afwifi, icon: sniff, url: afwifi/, text: "Switch Wi-Fi adapters to monitor mode and install or launch audit tools." }
    - { name: SDR bench, icon: sdr, url: sdr/, text: "Calibrate your SDR cards and check the health of the whole set." }
    - { name: Pico toolkit, icon: usb, url: picos/, text: "Back up and restore Pico W boards, and run AtomDucky on them." }
    - { name: recce, icon: recon, url: tools/recce/, text: "Self-hosted recon with scope enforced in the worker." }
    - { name: lanrecce, icon: lan, url: tools/lanrecce/, text: "The same idea for internal networks, from a web console or CLI." }
    - { name: qvpn, icon: vpn, url: tools/qvpn/, text: "Pick and connect to VPN Gate servers from a small GUI." }
blog_title: From the blog
---
