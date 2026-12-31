# -*- coding: utf-8 -*-
"""画图的小工具：往 SVG 里添线添字，套上字体，写成网页。截图在 shoot.js。"""
import html, os
FONTS = os.environ.get("BASE_SANS", "")                    # npm 的 @fontsource/noto-sans-sc 解开后的 files 文件夹；没有就用系统里的中文字
CSS = "".join('@font-face{font-family:Z;font-weight:%d;src:url("file://%s/noto-sans-sc-%s-%d-normal.woff2") format("woff2");%s}' % (w, FONTS, s, w, r)
              for w in (400, 500, 700) for s, r in (("chinese-simplified", ""), ("latin", "unicode-range:U+0020-007E,U+00B0-00B7,U+2013-2014")) if FONTS) + "*{box-sizing:border-box}html,body{margin:0}body{font-family:Z,'Noto Sans SC','Noto Sans CJK SC',sans-serif;font-weight:500}svg{display:block}"
PAPER, INK, SOFT, FAINT, LAMP, BLUE, RED = "#f3f1ea", "#1b1e21", "#6d7378", "#b9bcbb", "#d57b1f", "#2f6d9a", "#b0402b"


class Svg:
    def __init__(s, w, h): s.w, s.h, s.o, s.defs = w, h, [], []
    def raw(s, t): s.o.append(t)
    def line(s, pts, c=INK, w=2.0, dash="", op=1.0, close=False, fill="none", cap="butt"):
        s.o.append('<path d="M%s%s" fill="%s" stroke="%s" stroke-width="%s"%s%s stroke-linejoin="round" stroke-linecap="%s"/>' % (" L".join("%.1f,%.1f" % tuple(p[:2]) for p in pts), " Z" if close else "", fill, c, w, ' stroke-dasharray="%s"' % dash if dash else "", ' opacity="%s"' % op if op < 1 else "", cap))
    def rect(s, x0, y0, x1, y1, c=INK, w=2.0, fill="none", dash="", op=1.0):
        s.o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="%s" stroke-width="%s"%s%s/>' % (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0), fill, c, w, ' stroke-dasharray="%s"' % dash if dash else "", ' opacity="%s"' % op if op < 1 else ""))
    def text(s, x, y, t, size=24, c=INK, a="middle", w=500, halo=None, rot=0):
        s.o.append('<text x="%.1f" y="%.1f" font-size="%s" fill="%s" text-anchor="%s" font-weight="%d"%s%s>%s</text>' % (x, y, size, c, a, w, ' stroke="%s" stroke-width="%.1f" paint-order="stroke" stroke-linejoin="round"' % (halo, size * .28) if halo else "", ' transform="rotate(%s %.1f %.1f)"' % (rot, x, y) if rot else "", html.escape(t)))
    def dot(s, x, y, r, c, stroke="none", w=0): s.o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="%s"/>' % (x, y, r, c, stroke, w))
    def tag(s, x, y, n, r=19, c=INK, ink="#fff"): s.dot(x, y, r, c); s.text(x, y + r * .42, str(n), r * 1.15, ink, w=700)
    def arrow(s, a, b, c=INK, w=3.0, head=13):
        import math
        t = math.atan2(b[1] - a[1], b[0] - a[0]); q = (b[0] - math.cos(t) * head * .7, b[1] - math.sin(t) * head * .7); s.line([a, q], c, w)
        s.line([b, (b[0] - head * math.cos(t - .45), b[1] - head * math.sin(t - .45)), (b[0] - head * math.cos(t + .45), b[1] - head * math.sin(t + .45))], c, .5, close=True, fill=c)
    def out(s): return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d"><defs>%s</defs>%s</svg>' % (s.w, s.h, s.w, s.h, "".join(s.defs), "".join(s.o))


def hatch(name, c, gap=12, w=2.0, ang=45): return '<pattern id="%s" width="%s" height="%s" patternUnits="userSpaceOnUse" patternTransform="rotate(%s)"><line x1="0" y1="0" x2="0" y2="%s" stroke="%s" stroke-width="%s"/></pattern>' % (name, gap, gap, ang, gap, c, w)


def page(path, body, css="", bg=PAPER):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write('<!DOCTYPE html><meta charset="utf-8"><style>%s html,body{background:%s}%s</style>%s' % (CSS, bg, css, body))
