"""做网页用的字体：从开源字体里只挑用得上的字，拼成几个小文件。

用法：python3 site/tools/fonts.py [放下载包的文件夹]      （要装 fonttools brotli skia-pathops）
什么时候跑：build 提醒“字体里缺字”的时候。平时改设定不用跑：没收进来的字会先用 -more 那份，再不行用系统自带的宋体。

标题  朱雀仿宋      SIL OFL 1.1，npm 包 @free-fonts/zhuque-fangsong
正文  思源宋体      SIL OFL 1.1，npm 包 @fontsource/noto-serif-sc
字标  Noto Serif Display（Taper 从粗到细那几个字母），SIL OFL 1.1，npm 包 @fontsource/noto-serif-display
"""
import io
import json
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

import pathops
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

SITE = Path(__file__).resolve().parents[1]
ROOT = SITE.parent
OUT = SITE / "static/fonts"
PACKS = {"zhuque": ("@free-fonts/zhuque-fangsong", "1.0.0"), "serif": ("@fontsource/noto-serif-sc", "6.0.1"), "display": ("@fontsource/noto-serif-display", "6.0.1")}
ALWAYS = set(map(chr, range(0x20, 0x7F))) | set("，。、；：？！…—～·「」『』“”‘’（）《》〈〉【】〔〕①②③④⑤⑥⑦⑧⑨⑩○●◎■□▲△▼▽◆◇★☆※→←↑↓×÷±≤≥≈％℃°§№一二三四五六七八九十百千万〇ⅠⅡⅢⅣⅤ©")


def fetch(where):
    got = {}
    for key, (name, ver) in PACKS.items():
        d = where / key
        if not d.exists():
            url = f"https://registry.npmjs.org/{name}/-/{name.split('/')[1]}-{ver}.tgz"
            print("下载", url)
            with tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(url).read())) as t:
                t.extractall(d, filter="data")
        got[key] = d / "package"
    return got


class Source:
    """一堆切碎的 woff2 当一套字用：给一个字，找到它的轮廓和宽度"""

    def __init__(self, files):
        self.where, self.open = {}, {}
        for f in files:
            t = TTFont(f, lazy=True)
            for u, g in t.getBestCmap().items():
                self.where.setdefault(u, (f, g))
            self.upm, self.up, self.down = t["head"].unitsPerEm, t["hhea"].ascent, t["hhea"].descent

    def __contains__(self, ch):
        return ord(ch) in self.where

    def glyph(self, ch):
        f, g = self.where[ord(ch)]
        if f not in self.open:
            t = TTFont(f)
            self.open[f] = (t, t.getGlyphSet())
        return self.open[f][1], g


def build(src, chars, family, path):
    chars = sorted(c for c in chars if c in src)
    order, cmap, glyf, wide = [".notdef"], {}, {".notdef": Glyph()}, {".notdef": (src.upm, 0)}
    for c in chars:
        name = f"u{ord(c):04X}"
        gs, g = src.glyph(c)
        pen = TTGlyphPen(None)
        rec = DecomposingRecordingPen(gs)
        gs[g].draw(rec)
        rec.replay(pen)
        glyf[name] = pen.glyph()
        order.append(name)
        cmap[ord(c)] = name
        wide[name] = (round(gs[g].width), 0)
    fb = FontBuilder(src.upm, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyf)
    fb.setupHorizontalMetrics({n: (w, glyf[n].xMin if hasattr(glyf[n], "xMin") else 0) for n, (w, _) in wide.items()})
    fb.setupHorizontalHeader(ascent=880, descent=-120)
    fb.setupOS2(sTypoAscender=880, sTypoDescender=-120, sTypoLineGap=0, usWinAscent=1000, usWinDescent=300)
    fb.setupNameTable({"familyName": family, "styleName": "Regular"})
    fb.setupPost(keepGlyphNames=False)
    # 标点挤一挤：两个标点挨着时浏览器用这个特性收掉多出来的半格
    half = [f"pos {cmap[ord(c)]} <0 0 -500 0>;" for c in "，。、；：？！）》」』】〉〕”’" if ord(c) in cmap] + [f"pos {cmap[ord(c)]} <-500 0 -500 0>;" for c in "（《「『【〈〔“‘" if ord(c) in cmap]
    if half:
        addOpenTypeFeaturesFromString(fb.font, "languagesystem DFLT dflt;\nlanguagesystem hani dflt;\nfeature halt {\n" + "\n".join(half) + "\n} halt;")
    fb.font.flavor = "woff2"
    path.parent.mkdir(parents=True, exist_ok=True)
    fb.save(path)
    print(f"{path.name}  {len(chars)} 个字，{path.stat().st_size / 1024:.0f} KB")
    return set(chars)


def svg(path):
    pen = SVGPathPen(None, ntos=lambda v: f"{v:.0f}")
    path.draw(pen)
    return pen.getCommands()


def outline(src, ch, dx=0, dy=0, size=1.0):
    gs, g = src.glyph(ch)
    path = pathops.Path()
    gs[g].draw(TransformPen(path.getPen(glyphSet=gs), (size, 0, 0, -size, dx, dy)))
    path.simplify()
    return path, gs[g].width * size


def wordmark(zq, display, display_no):
    """字标：竖排的烛城，烛字的火旁单独一块，好上颜色；Taper 五个字母从最粗到最细"""
    zhu, _ = outline(zq, "烛", 0, 880)
    cheng, _ = outline(zq, "城", 0, 1920)
    blade = [(-50, -900), (471, -900), (471, -541), (458, -525), (447, -517), (440, -480), (440, -30), (340, -8), (340, 300), (-50, 300)]      # 火旁和虫字中间划一刀
    cut = pathops.Path()
    pen = cut.getPen()
    pen.moveTo((blade[0][0], blade[0][1] + 880))
    for x, y in blade[1:]:
        pen.lineTo((x, y + 880))
    pen.closePath()
    fire, rest = pathops.op(zhu, cut, pathops.PathOp.INTERSECTION), pathops.op(zhu, cut, pathops.PathOp.DIFFERENCE)
    x, taper = 0, []
    for ch, src, gap in zip("Taper", display, (-46, 6, 14, 20, 0)):
        p, w = outline(src, ch, x, 720)
        taper.append(svg(p))
        x += w + gap
    out = SITE / "templates/parts"
    out.mkdir(parents=True, exist_ok=True)
    (out / "mark.svg").write_text(f'<svg class="mark" viewBox="0 60 1000 1980" role="img" aria-label="烛城"><path class="fire" d="{svg(fire)}"/><path d="{svg(rest)}"/><path d="{svg(cheng)}"/></svg>\n', encoding="utf-8")
    (out / "taper.svg").write_text(f'<svg class="taper" viewBox="0 0 {x:.0f} 980" role="img" aria-label="Taper">' + "".join(f'<path d="{d}"/>' for d in taper) + "</svg>\n", encoding="utf-8")
    for n, src in enumerate(display_no, 1):        # 章节号 01 到 07，越往上越细
        a, w = outline(src, "0", 0, 720)
        b, v = outline(src, str(n), w + 8, 720)
        a.addPath(b)
        (out / f"no{n}.svg").write_text(f'<svg class="no" viewBox="0 0 {w + v + 8:.0f} 740" role="img" aria-label="0{n}"><path d="{svg(a)}"/></svg>\n', encoding="utf-8")
    x, word, flame = 0, pathops.Path(), ""         # 署名 h1chenf：1 是一根点着的蜡烛
    for ch in "h1chenf":
        p, w = outline(display[2], ch, x, 720)
        word.addPath(p)
        if ch == "1":
            m = (p.bounds[0] + p.bounds[2]) / 2 + 14
            flame = f"M{m:.0f} -262C{m + 62:.0f} -178 {m + 76:.0f} -136 {m + 76:.0f} -98a76 76 0 0 1-152 0C{m - 76:.0f} -136 {m - 62:.0f} -178 {m:.0f} -262Z"
        x += w + 4
    (out / "maker.svg").write_text(f'<svg class="sign" viewBox="0 -270 {x:.0f} 1000" aria-hidden="true"><path d="{svg(word)}"/><path class="fire" d="{flame}"/></svg>\n', encoding="utf-8")
    print("字标、署名和章节号写进 templates/parts/")


def main():
    packs = fetch(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/zhucheng-fonts"))
    docs = "".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "docs").glob("0[1-7]*.md")))
    ui = "".join(p.read_text(encoding="utf-8") for p in (SITE / "site.toml", *sorted((SITE / "templates").rglob("*.html")), *sorted((SITE / "js").glob("*.js"))))
    heads = "".join(re.findall(r"(?m)^#+ .*$", docs)) + "".join(re.findall(r"(?m)^\| ([^|]+)\|", docs)) + (SITE / "site.toml").read_text(encoding="utf-8") + "没有这一页构思中"      # 标题、表格头一列、首页的话
    common = {bytes([a, b]).decode("gb2312") for a in range(0xB0, 0xD8) for b in range(0xA1, 0xFF) if not (a == 0xD7 and b > 0xF9)}      # 国标一级 3755 个常用字

    zq = Source(sorted(packs["zhuque"].glob("fonts/*.woff2")))
    a = build(zq, set(heads) | ALWAYS, "Zhucheng Fangsong", OUT / "fangsong.woff2")
    build(zq, (set(docs) | common) - a, "Zhucheng Fangsong More", OUT / "fangsong-more.woff2")
    ss = Source(sorted(packs["serif"].glob("files/*-500-normal*.woff2")))
    b = build(ss, set(docs) | set(ui) | ALWAYS, "Zhucheng Serif", OUT / "serif.woff2")
    build(ss, common - b, "Zhucheng Serif More", OUT / "serif-more.woff2")
    stages = "".join(re.findall(r"(?m)^\| \d · ([^|]+)\|", docs))        # 越死越重：五个阶段的名字，一个比一个粗
    for w in (200, 300, 500, 700, 900):
        build(Source(sorted(packs["serif"].glob(f"files/*-{w}-normal*.woff2"))), set(stages) - {" "}, "Zhucheng Stage", OUT / f"stage-{w}.woff2")
    (SITE / "tools/chars.json").write_text(json.dumps({"fangsong": "".join(sorted(a)), "serif": "".join(sorted(b))}, ensure_ascii=False) + "\n", encoding="utf-8")      # build 拿它查缺字
    thick = {w: Source([packs["display"] / f"files/noto-serif-display-latin-{w}-normal.woff2"]) for w in range(100, 1000, 100)}
    wordmark(zq, [thick[w] for w in (900, 700, 500, 300, 100)], [thick[w] for w in (900, 800, 600, 400, 300, 200, 100)])


if __name__ == "__main__":
    main()
