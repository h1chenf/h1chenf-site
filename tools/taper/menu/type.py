"""菜单那几页的字体：把两套开源字裁到用得上的那些字，写进 taper/ui/menu/。跑法见 menu.sh。
思源宋体（中等粗）写所有的话；朱雀仿宋只写名字和页头那几个字。都是 SIL OFL 1.1，许可证一起写过去。
开源那边按网页切成了一百多小块，这儿拼回一整份。"""
import glob
import sys
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

HERE = Path(__file__).resolve().parents[3]
OUT = HERE / "taper/ui/menu"
HEAD = "烛城设置"                                    # 用朱雀仿宋写的字，加字从这儿加
SIGNS = "，。、；：？！…—·「」『』“”‘’（）《》〈〉【】←→↑↓×－　"


class Source:
    def __init__(self, files):
        self.where, self.opened = {}, {}
        for f in files:
            t = TTFont(f, lazy=True)
            self.upm = t["head"].unitsPerEm
            for u, g in t.getBestCmap().items():
                self.where.setdefault(u, (f, g))

    def draw(self, ch):
        f, g = self.where[ord(ch)]
        if f not in self.opened:
            self.opened[f] = TTFont(f).getGlyphSet()
        gs = self.opened[f]
        rec, pen = DecomposingRecordingPen(gs), TTGlyphPen(None)
        gs[g].draw(rec)
        rec.replay(pen)
        return pen.glyph(), round(gs[g].width)


def build(src, chars, family, name):
    have = sorted(c for c in chars if ord(c) in src.where)
    lost = sorted(c for c in chars if ord(c) not in src.where and not c.isspace())
    order, cmap, glyf, wide = [".notdef"], {}, {".notdef": Glyph()}, {".notdef": src.upm}
    for c in have:
        n = "u%04X" % ord(c)
        glyf[n], wide[n] = src.draw(c)
        cmap[ord(c)] = n
        order.append(n)
    k = src.upm / 1000
    fb = FontBuilder(src.upm, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyf)
    fb.setupHorizontalMetrics({n: (w, getattr(glyf[n], "xMin", 0)) for n, w in wide.items()})
    fb.setupHorizontalHeader(ascent=round(880 * k), descent=round(-120 * k))
    fb.setupOS2(sTypoAscender=round(880 * k), sTypoDescender=round(-120 * k), sTypoLineGap=0, usWinAscent=round(1000 * k), usWinDescent=round(300 * k))
    fb.setupNameTable({"familyName": family, "styleName": "Regular", "licenseDescription": "SIL Open Font License 1.1"})
    fb.setupPost(keepGlyphNames=False)
    fb.font["head"].created = fb.font["head"].modified = 0          # 跑几遍都是同一个文件
    fb.font.recalcTimestamp = False
    fb.font.flavor = "woff2"
    fb.save(OUT / name)
    print(name, len(have), "个字", (OUT / name).stat().st_size // 1024, "KB", ("没有的字：" + "".join(lost)) if lost else "")


song, fang = Path(sys.argv[1]), Path(sys.argv[2])
common = {bytes([a, b]).decode("gb2312") for a in range(0xB0, 0xD8) for b in range(0xA1, 0xFF) if not (a == 0xD7 and b > 0xF9)}         # 最常用的 3755 个
used = {c for p in (HERE / "taper").rglob("*.gd") for c in p.read_text(encoding="utf-8") if ord(c) > 0x3000}
latin = set(map(chr, range(0x20, 0x7F)))
OUT.mkdir(exist_ok=True)
build(Source(sorted(glob.glob(str(song / "files/*-500-normal*.woff2")))), common | used | latin | set(SIGNS), "Taper Song", "song.woff2")
build(Source(sorted(glob.glob(str(fang / "fonts/*.woff2")))), set(HEAD), "Taper Fang", "fang.woff2")
(OUT / "字体许可.txt").write_text("song.woff2 裁自思源宋体（Noto Serif SC），fang.woff2 裁自朱雀仿宋（Zhuque Fangsong），只留了用得上的字，名字也换了。两份许可证原文：\n\n"
    + "\n\n----------------\n\n".join((p / "LICENSE").read_text(encoding="utf-8").strip() for p in (song, fang)) + "\n", encoding="utf-8")
