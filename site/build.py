"""生成整个网站：docs/ 的设定 + site/ 的模板、样式、脚本、图片 → public/。

用法：python3 site/build.py                    生成到 public/
      python3 site/build.py --out 文件夹 --files  生成一份能离线点开的（链接都带 index.html），拿来预览
生成完会自己检查一遍：死链接、剧透词、字体里缺的字。有问题就停下，不会把坏的推上去。
"""
import argparse
import hashlib
import json
import re
import shutil
import tomllib
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup, escape

import check
import content

SITE = Path(__file__).resolve().parent
ROOT = SITE.parent


def stamp(*files):
    h = hashlib.sha256()
    for f in files:
        h.update(f.read_bytes())
    return h.hexdigest()[:8]


class Assets:
    """图片、字体按内容改名，样式和脚本放进一个按内容命名的文件夹。文件没变，地址就不变，浏览器可以一直存着"""

    def __init__(self, out):
        self.out, self.names, self.sizes = out, {}, {}
        for f in sorted((SITE / "static").rglob("*")):
            if f.is_file() and f.parent != SITE / "static":
                key = f.relative_to(SITE / "static").as_posix()
                self.put(f, f"assets/{key.rsplit('.', 1)[0]}.{stamp(f)}{f.suffix}", key)
        code = sorted([*(SITE / "css").glob("*.css"), *(SITE / "js").rglob("*.js")])
        home = f"assets/code.{stamp(*code)}"
        for f in code:
            key = f.relative_to(SITE).as_posix()
            text = f.read_text(encoding="utf-8")
            if f.suffix == ".css":                 # css 里写 url(images/x.webp)，换成改过名的
                text = re.sub(r"url\(((?:images|fonts)/[^)]+)\)", lambda m: f"url(../../../{self.names[m.group(1)]})", text)
            (out / home / key).parent.mkdir(parents=True, exist_ok=True)
            (out / home / key).write_text(text, encoding="utf-8")
            self.names[key] = f"{home}/{key}"

    def put(self, src, to, key):
        (self.out / to).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, self.out / to)
        self.names[key] = to


def image_size(f):
    """只认 webp、png：读文件头里的宽高，省得装 pillow"""
    b = f.read_bytes()[:40]
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(b[16:20]), int.from_bytes(b[20:24])
    kind = b[12:16]
    if kind == b"VP8X":
        return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
    if kind == b"VP8L":
        n = int.from_bytes(b[21:25], "little")
        return (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1
    return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF


class Site:
    def __init__(self, out, files=False):
        self.out, self.files = out, files
        self.config = tomllib.loads((SITE / "site.toml").read_text(encoding="utf-8"))
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        self.assets = Assets(out)
        self.env = Environment(loader=FileSystemLoader(SITE / "templates"), autoescape=True, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
        self.env.filters["keycaps"] = lambda t: Markup(re.sub(r"[上下](?= ?\+)|攻击", r"<kbd>\g<0></kbd>", t))
        self.env.filters["soft"] = lambda t: Markup(str(escape(t)).replace("|", "<wbr>"))      # site.toml 里的 | ：一行放不下就从这里断
        self.env.filters["svg"] = lambda name: Markup((SITE / "templates/parts" / f"{name}.svg").read_text(encoding="utf-8").strip())

    def up(self, page):
        """从这一页回到网站根的路。404 可能出现在任何地址上，只能写死从根开始"""
        return "/" if page == "404" and not self.files else "" if page in ("", "404") else "../"

    def url(self, to, anchor="", page=""):
        """站内链接。to 是章节 id，空的是首页"""
        path = f"{to}/" if to else ""
        path = (self.up(page) + path + ("index.html" if self.files else "")) or "./"
        return ("" if to == page and anchor else path) + (f"#{anchor}" if anchor else "")

    def render(self, template, page, to, **more):
        def asset(key):
            return self.up(page) + self.assets.names[key]

        def picture(key):
            w, h = image_size(SITE / "static/images" / key)
            return {"src": asset(f"images/{key}"), "w": w, "h": h}
        text = self.env.get_template(template).render(
            site=self.config, page=page, chapters=self.chapters, root=self.up(page) or "./",
            url=lambda to, anchor="": self.url(to, anchor, page), asset=asset, picture=picture, **more)
        (self.out / to).parent.mkdir(parents=True, exist_ok=True)
        (self.out / to).write_text(text, encoding="utf-8")

    def section_html(self, chapter, s):
        """正文 → html；有配图的插图，该换摆法的表格换摆法"""
        at = f"{chapter.id}/{s.title}"
        special = next((x for x in self.config["special"] if x["at"] == at), None)
        found = content.table(s.source) if special else None
        if special and found and found[1] == special["columns"]:
            before, _, rows, after = found
            block = self.env.get_template(f"blocks/{special['as']}.html").render(rows=rows, block=special, picture=self.picture_from(chapter.id))
            s.html = content.to_html(before) + block + content.to_html(after)
        else:
            if special:
                print(f"提醒：{at} 的表头和 site.toml 里写的对不上，按普通表格放了")
            s.html = content.to_html(s.source)
        for f in self.config["figure"]:
            if f["at"] == at:
                s.html = self.env.get_template("blocks/figure.html").render(f=f, picture=self.picture_from(chapter.id)) + s.html

    def picture_from(self, page):
        def picture(key):
            w, h = image_size(SITE / "static/images" / key)
            return {"src": self.up(page) + self.assets.names[f"images/{key}"], "w": w, "h": h}
        return picture

    def build(self):
        self.chapters = content.load(ROOT / "docs", self.config)
        known = {f"{c.id}/{s.title}" for c in self.chapters for s in c.sections}
        lost = [x["at"] for x in (*self.config["figure"], *self.config["special"]) if x["at"] not in known]
        if lost:
            raise SystemExit(f"site.toml 里写的小节在 docs 里找不到：{lost}")
        for c in self.chapters:
            for s in c.sections:
                self.section_html(c, s)
        for x in content.link_refs(self.chapters, self.url):
            print("提醒：引用的小节没上网页或者不存在：", x)

        old = {f"{c.id}-{n}": self.url(c.id, s.id) for c in self.chapters for n, s in enumerate(c.sections, 1)} | {c.id: self.url(c.id) for c in self.chapters}
        self.render("home.html", "", "index.html", old=old)
        for i, c in enumerate(self.chapters):
            self.render("chapter.html", c.id, f"{c.id}/index.html", chapter=c, before=self.chapters[i - 1] if i else None, after=self.chapters[i + 1] if i + 1 < len(self.chapters) else None)
        self.render("404.html", "404", "404.html")

        index = [{"c": c.id, "n": c.no, "h": c.title, "i": s.id, "t": s.title, "d": 2 if s.idea else 1 if s.draft else 0, "x": s.text} for c in self.chapters for s in c.sections]
        (self.out / "search.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        site = self.config["url"]
        (self.out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{site}/{p}</loc></url>\n" for p in ["", *(c.id + "/" for c in self.chapters)]) + "</urlset>\n", encoding="utf-8")
        for f in (SITE / "static").iterdir():      # 要待在网站根上的：图标、robots.txt、_headers
            if f.is_file():
                shutil.copyfile(f, self.out / f.name)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=ROOT / "public")
    p.add_argument("--files", action="store_true")
    a = p.parse_args()
    site = Site(a.out.resolve(), a.files)
    site.build()
    check.run(site)
