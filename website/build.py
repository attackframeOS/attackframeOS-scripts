#!/usr/bin/env python3
"""Build the AttackFrame website.

    pip install -r requirements.txt
    ./build.py              build into website/site (strict)
    ./build.py --serve      live preview on http://localhost:8000
    ./build.py --refresh    re-clone the docs that live in other repos first

It copies content/ and every docs folder in sources.yml into .build/docs, adds
each tool's nav to the site nav, lists the newest posts on the home page, then
runs Zensical. Nothing in .build/, .cache/ or site/ is meant to be edited.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
BUILD, CACHE = HERE / ".build", HERE / ".cache"
DOCS = BUILD / "docs"
FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)


class PyName(str):
    """A !!python/name:... value, carried through untouched."""


class Loader(yaml.SafeLoader):
    pass


class Dumper(yaml.SafeDumper):
    pass


NAME_TAG = "tag:yaml.org,2002:python/name:"
Loader.add_multi_constructor(NAME_TAG, lambda ld, suffix, node: PyName(suffix))
Dumper.add_representer(PyName, lambda d, v: d.represent_scalar(NAME_TAG + v, ""))


def load(path):
    return yaml.load(path.read_text("utf-8"), Loader)


def split(text):
    """Return (front matter dict, body)."""
    m = FRONT.match(text)
    return (yaml.safe_load(m[1]) or {}, text[m.end():]) if m else ({}, text)


def join(meta, body):
    head = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True)
    return f"---\n{head}---\n{body}"


def locate(name, src):
    """Folder holding a source's mkdocs.yml, cloning its repo if needed."""
    if "repo" not in src:
        return REPO / src["path"]
    dest = CACHE / src["repo"].split("/")[1]
    if not dest.exists():
        CACHE.mkdir(exist_ok=True)
        print(f">> fetching {src['repo']}")
        subprocess.run(
            ["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse",
             f"https://github.com/{src['repo']}", str(dest)], check=True)
        subprocess.run(["git", "-C", str(dest), "sparse-checkout", "set", "docs"], check=True)
    return dest / src["path"]


def prefix(nav, name):
    if isinstance(nav, str):
        return nav if "://" in nav else f"{name}/{nav}"
    if isinstance(nav, list):
        return [prefix(n, name) for n in nav]
    return {k: prefix(v, name) for k, v in nav.items()}


def collect(name, src):
    """Copy one source's docs in and return its nav, landing page first."""
    root = locate(name, src)
    conf = load(root / "mkdocs.yml")
    shutil.copytree(root / conf.get("docs_dir", "docs"), DOCS / name)
    for page in (DOCS / name).rglob("*.md"):
        meta, body = split(page.read_text("utf-8"))
        meta["edit_url"] = src["edit"] + page.relative_to(DOCS / name).as_posix()
        page.write_text(join(meta, body), "utf-8")
    nav = prefix(conf["nav"], name)
    # A bare path makes the section heading itself open the overview page.
    return [next(iter(n.values())) if n in ({"Home": f"{name}/index.md"},
            {"Overview": f"{name}/index.md"}) else n for n in nav]


def expand(nav, navs):
    if isinstance(nav, str):
        return navs[nav[1:]] if nav.startswith("@") else nav
    if isinstance(nav, list):
        return [expand(n, navs) for n in nav]
    return {k: expand(v, navs) for k, v in nav.items()}


def latest_posts(count=3):
    posts = []
    for path in (HERE / "content/blog/posts").glob("*.md"):
        meta, body = split(path.read_text("utf-8"))
        if meta.get("draft"):
            continue
        title = re.search(r"^# (.+)$", body, re.M)[1]
        posts.append({"title": title, "date": str(meta["date"]),
                      "text": meta.get("description", ""),
                      "url": f"blog/{meta['slug']}/"})
    # Same-day posts fall back to alphabetical order.
    posts.sort(key=lambda p: p["title"])
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts[:count]


def prepare():
    shutil.rmtree(BUILD, ignore_errors=True)
    shutil.copytree(HERE / "content", DOCS)
    navs = {n: collect(n, s) for n, s in load(HERE / "sources.yml").items()}

    home = DOCS / "index.md"
    meta, body = split(home.read_text("utf-8"))
    meta["posts"] = latest_posts()
    home.write_text(join(meta, body), "utf-8")

    conf = load(HERE / "mkdocs.yml")
    conf["nav"] = expand(conf["nav"], navs)
    conf["docs_dir"] = "docs"
    conf["site_dir"] = "site"
    conf["theme"]["custom_dir"] = "../theme"
    (BUILD / "mkdocs.yml").write_text(
        yaml.dump(conf, Dumper=Dumper, sort_keys=False, allow_unicode=True), "utf-8")


def main():
    if "--refresh" in sys.argv:
        shutil.rmtree(CACHE, ignore_errors=True)
    prepare()
    cmd = ["serve"] if "--serve" in sys.argv else ["build", "--clean", "--strict"]
    code = subprocess.run([sys.executable, "-m", "zensical", *cmd], cwd=BUILD).returncode
    if code == 0 and "--serve" not in sys.argv:
        shutil.rmtree(HERE / "site", ignore_errors=True)
        shutil.move(BUILD / "site", HERE / "site")
    sys.exit(code)


if __name__ == "__main__":
    main()
