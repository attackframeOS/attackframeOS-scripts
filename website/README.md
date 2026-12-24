# AttackFrame website

Home page, docs and blog in one [Zensical](https://zensical.org) site,
published at <https://psibot.github.io/attackframeOS-scripts/>.

## Preview it

```bash
cd website
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
./build.py --serve        # http://localhost:8000
./build.py                # one-off strict build into site/
```

`--serve` reloads for changes in `.build/docs`. After editing `content/` or a
tool's docs, stop it and run it again.

## Where things live

| To change | Edit |
| --- | --- |
| Home page text | front matter in `content/index.md` |
| Download, tools and blog pages | `content/` |
| A tool's docs | that tool's own `docs/` folder or repo |
| Which docs are included | `sources.yml`, then add `"@name"` to `nav` in `mkdocs.yml` |
| Colours, fonts, icons, home layout | `theme/` (see [THEME.md](THEME.md)) |

Each tool's nav comes from its own `mkdocs.yml`, so a page added there shows up
here on the next build.

## Write a post

Add a file to `content/blog/posts/`:

```markdown
---
date: 2027-01-15
slug: my-post
authors: [psibot]
categories: [Tools]
description: One line for the home page and RSS feed.
draft: true
---
# My post

The intro shown in the blog list.

<!-- more -->

The rest.
```

Remove `draft: true` to publish it.

## Publishing

`.github/workflows/docs.yml` builds and deploys on every push to the default
branch that touches the site or a tool's docs. Docs kept in other repos don't
trigger it, so it also rebuilds nightly. To publish one straight away, run the
workflow by hand from the Actions tab.
