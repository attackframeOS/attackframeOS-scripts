# AttackFrame theme

The shared look for AttackFrame docs: colours, self-hosted fonts, home page
template and hex icons. It works with Zensical, and docs pages also build with
Material for MkDocs. Nothing in here depends on the rest of the site, so it can
move to its own repo whenever another project needs it.

To use it in another docs site, copy this folder in and add:

```yaml
theme:
  name: material
  variant: classic      # Zensical only
  custom_dir: theme
  font: false
  logo: assets/af/logo.svg
  palette:
    - { scheme: slate, primary: custom, accent: custom }
extra_css:
  - assets/attackframe.css
```

Fonts: JetBrains Mono and Barlow, both under the SIL Open Font License
(`assets/fonts/LICENSE.txt`). Scene and icons come from the AttackFrameOS artwork.
