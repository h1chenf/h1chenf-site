"""游戏的图标：针塔顶上的针眼，里头一点火，塔脚埋在雾里。塔的样子还没挑定，这儿只画一根针，不照哪一座画。
写三个文件：taper/icon.png（256，别的系统的窗口用）；taper/icon.ico（从 16 到 256，打成包以后双击的那个文件用）；taper/window.ico（到 64 为止，Windows 上窗口、任务栏用：引擎只挑 16 的和最大的那张，给它 256 的，缩下来就糊了）。
小的那几张不是缩出来的：越小针越粗、眼越开、火越大，不然任务栏上糊成一团。跑法见 menu.sh。"""
from pathlib import Path

import numpy as np
import skia
from PIL import Image

OUT = Path(__file__).resolve().parents[3] / "taper"
SIZES = (256, 128, 64, 48, 40, 32, 24, 20, 16)
BONE, DARK, MIST = np.array([.64, .645, .64]), np.array([.045, .048, .060]), np.array([.36, .385, .42])


def col(c, a=1.0): return skia.Color4f(float(c[0]), float(c[1]), float(c[2]), float(a))


def path(*p):
    """[(x, y), (x1, y1, x2, y2, x, y), …]：先落笔，后面一段一段弯过去。"""
    o = skia.Path(); o.moveTo(*p[0])
    for q in p[1:]: o.cubicTo(*q)
    o.close(); return o


def draw(n):
    """画一张 n 见方的，单位是图标的边长，左上角是 (0, 0)。"""
    k = 8 if n < 64 else 4                                                   # 画大几倍再缩
    b = float(np.interp(n, (16, 32, 64, 256), (1.0, .72, .30, .0)))           # 小的要粗多少
    s = skia.Surface(n * k, n * k); c = s.getCanvas(); c.clear(0); c.scale(n * k, n * k)
    c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeWH(1, 1), .15, .15), True)
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, 1)], [col(DARK * .85).toColor(), col(DARK * 1.4).toColor(), col(MIST * .62).toColor()], [0, .50, 1])))      # 上头暗，底下是雾
    w = .138 + .100 * b; top = .040 - .012 * b; low = .84 - .04 * b; neck = .088 + .062 * b                  # 针头半宽、尖儿、眼底下收到哪儿、针身半宽
    e = w - (.066 + .034 * b); hi, lo = top + .185 - .02 * b, .655 + .005 * b                               # 针眼半宽、上下
    X = lambda x: .5 + x
    needle = path((X(0), top), (X(w * .24), top + .085, X(w * .98), top + .17, X(w), .375), (X(w), .60, X(neck), low - .16, X(neck), low), (X(neck), .90, X(neck * 1.04), .96, X(neck * 1.10), 1.03),
                  (X(neck * .4), 1.03, X(-neck * .4), 1.03, X(-neck * 1.10), 1.03), (X(-neck * 1.04), .96, X(-neck), .90, X(-neck), low), (X(-neck), low - .16, X(-w), .60, X(-w), .375), (X(-w * .98), top + .17, X(-w * .24), top + .085, X(0), top))
    eye = skia.Path(); eye.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(X(-e), hi, X(e), lo), e, e * 1.35))
    ring = skia.Op(needle, eye, skia.PathOp.kDifference_PathOp)
    fire = (.5, lo - .100 - .015 * b)
    glow = lambda r, a, at=fire: skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(at, r, [col((1, .66, .30), a).toColor(), col((1, .60, .24), a * .35).toColor(), col((1, .55, .2), 0).toColor()], [0, .45, 1]))
    c.drawPaint(glow(.42, .16))                                              # 火把周围的雾照出来一点
    c.drawPath(ring, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear([(X(-w), 0), (X(w), 0)], [col(BONE * .56).toColor(), col(BONE * .86).toColor(), col(BONE * 1.10).toColor(), col(BONE * .74).toColor()], [0, .36, .72, 1])))
    c.save(); c.clipPath(ring, True)
    if n >= 48:                                                              # 蜡一条一条往下淌，长短不齐，头上是圆的：左边一道暗、右边挨着一道亮
        for x, y0, y1, r in ((-.74, .33, .73, .010), (.76, .27, .56, .011), (-.30, .72, .95, .010), (.12, .69, .81, .012), (.60, .66, .90, .010)):
            wide = lambda y: float(np.interp(y, (top, top + .16, .375, .52, low, 1.03), (0, w * .72, w, w * .93, neck, neck * 1.10)))
            g = skia.Path(); ys = np.linspace(y0, y1, 24); g.moveTo(X(x * wide(ys[0])), ys[0]); [g.lineTo(X(x * wide(y)), y) for y in ys[1:]]
            for d, v, a in ((-r * .55, .30, .50), (r * .35, 1.32, .42)):
                c.save(); c.translate(d, 0); c.drawPath(g, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join, StrokeWidth=r * 1.3, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, .0032), Color4f=col(np.minimum(BONE * v, .95), a))); c.restore()
    warm = glow(.30, .95 if n >= 48 else .55); warm.setBlendMode(skia.BlendMode.kSoftLight if n >= 48 else skia.BlendMode.kSrcOver); c.drawCircle(*fire, .40, warm)          # 火照着针眼里头那一圈
    c.drawPath(eye, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=.026, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, .008), Shader=skia.GradientShader.MakeRadial(fire, .26, [col((1, .76, .44), .95).toColor(), col((1, .62, .26), 0).toColor()])))
    c.restore()
    c.save(); c.clipPath(eye, True)
    c.drawPaint(skia.Paint(Color4f=col(DARK * .50))); c.drawPaint(glow(.19, .62))
    c.restore()
    c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, .72), (0, 1)], [col(MIST, 0).toColor(), col(MIST * .80, .80 - .45 * b).toColor()])))                # 塔脚埋在雾里
    h, r = .225 + .035 * b, .040 + .034 * b                                    # 火苗多高、半宽
    y = lo - .030 + .004 * b
    flame = lambda m: path((.5, y - h * m), (.5 + r * .30 * m, y - h * .62 * m, .5 + r * m, y - h * .42 * m, .5 + r * m, y - h * .20 * m), (.5 + r * .92 * m, y - .002, .5 + r * .45 * m, y, .5, y), (.5 - r * .45 * m, y, .5 - r * .92 * m, y - .002, .5 - r * m, y - h * .20 * m), (.5 - r * m, y - h * .42 * m, .5 - r * .30 * m, y - h * .62 * m, .5, y - h * m))
    c.drawPath(flame(1.0), skia.Paint(AntiAlias=True, Color4f=col((1.0, .66, .27))))
    c.drawPath(flame(.62), skia.Paint(AntiAlias=True, Color4f=col((1.0, .93, .74))))
    im = np.array(s.toarray(colorType=skia.kRGBA_8888_ColorType)).astype(np.float32)
    im[..., :3] *= im[..., 3:] / 255
    small = im.reshape(n, k, n, k, 4).mean((1, 3))
    small[..., :3] = np.where(small[..., 3:] > 0, small[..., :3] / np.maximum(small[..., 3:], 1e-3) * 255, 0)
    return Image.fromarray((small + .5).clip(0, 255).astype(np.uint8), "RGBA")


def pack(name, sizes):
    all_ = [draw(n) for n in sizes]
    all_[0].save(OUT / name, sizes=[(n, n) for n in sizes], append_images=all_[1:], bitmap_format="bmp")
    print(name, "、".join(str(n) for n in sizes), (OUT / name).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    draw(256).save(OUT / "icon.png", optimize=True)
    pack("icon.ico", SIZES)
    pack("window.ico", [n for n in SIZES if n <= 64])
