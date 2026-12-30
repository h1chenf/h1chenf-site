"""生成完自己查一遍：死链接、剧透词、没处理完的模板、字体里缺的字。前三样有一个就停下。"""
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

from content import SPOILER


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.images, self.text, self.skip = [], set(), [], [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            if a["id"] in self.ids:
                raise SystemExit(f"id 重复了：{a['id']}")
            self.ids.add(a["id"])
        self.links += [a[k] for k in ("href", "src", "data-run", "data-stand", "data-hero", "data-folk", "data-poster") if a.get(k)]
        if tag == "img" and "alt" not in a:
            self.images.append(a.get("src"))
        self.skip += tag in ("script", "style")

    def handle_endtag(self, tag):
        self.skip -= tag in ("script", "style")

    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)


def run(site):
    out, bad = site.out, []
    pages = {}
    for f in sorted(out.rglob("*.html")):
        pages[f] = p = Page()
        p.feed(f.read_text(encoding="utf-8"))

    def file_of(page, link):
        """链接指到哪个文件"""
        path = unquote(link.split("#")[0].split("?")[0])
        if not path:
            return page
        f = out / path.lstrip("/") if path.startswith("/") else (page.parent / path)
        f = Path(*f.resolve().parts)
        return f / "index.html" if f.is_dir() else f

    for f, p in pages.items():
        name = f.relative_to(out).as_posix()
        for link in p.links:
            if re.match(r"(https?:|data:|mailto:)", link):
                continue
            to = file_of(f, link)
            if not to.is_file():
                bad.append(f"{name}：链接 {link} 指的文件不存在")
            elif "#" in link and to in pages and unquote(link.split("#", 1)[1]) not in pages[to].ids:
                bad.append(f"{name}：链接 {link} 指的那一节不存在")
        bad += [f"{name}：图片没写 alt：{x}" for x in p.images]
        raw = f.read_text(encoding="utf-8")
        bad += [f"{name}：模板没处理完：{x}" for x in re.findall(r"\{[{%].{0,40}", raw)]
    for s in json.loads((out / "search.json").read_text(encoding="utf-8")):
        if s["i"] not in pages[out / s["c"] / "index.html"].ids:
            bad.append(f"search.json：{s['c']}#{s['i']} 不存在")
    for f in [*pages, out / "search.json"]:
        bad += [f"{f.relative_to(out)}：有剧透词 {w}" for w in SPOILER if w in f.read_text(encoding="utf-8")]
    if bad:
        raise SystemExit("网站有问题，没过检查：\n  " + "\n  ".join(bad))

    have = json.loads((Path(__file__).parent / "tools/chars.json").read_text(encoding="utf-8"))
    used = {c for p in pages.values() for c in "".join(p.text) if c > " "}
    lost = sorted(used - set(have["serif"]))
    if lost:
        print(f"提醒：字体里缺 {len(lost)} 个字，会退回系统字体：{''.join(lost)}。跑一次 python3 site/tools/fonts.py 补上")
    size = {k: sum(f.stat().st_size for f in out.rglob(k)) / 1024 for k in ("*.html", "*.js", "*.css", "*.woff2", "*.webp")}
    print(f"好了：{len(pages)} 页，{sum(len(c.sections) for c in site.chapters)} 个小节，链接都通。" + "，".join(f"{k[2:]} {v:.0f} KB" for k, v in size.items()))
