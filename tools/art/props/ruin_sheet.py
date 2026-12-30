#!/usr/bin/env python3
"""给主美看形的那一张，灰的带黑影子：ruin_sheet.py 出.jpg ruin_corner:3.0 ruin_prop:3.0 …（冒号后头是一格竖着几米）
一件三格：正面、转过去 35 度、正面涂黑。黑影子边上那根细杆是 1.75 米，主角的身高。只看大形，不磕碰、不上细处。
出过的格子存在 /tmp/taper-props/sheet/，没改过形的下回直接用。"""
import hashlib, os, sys
os.environ['TAPER_FORM'] = '1'
from PIL import Image, ImageDraw, ImageFont
from lib import *

W, H, TILT = 720, 470, 0.055
keep = os.path.join(OUT, 'sheet'); os.makedirs(keep, exist_ok=True)
F20 = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 22)
NAMES = dict(ruin_corner='塌了的墙角', ruin_prop='撑着的墙', ruin_stack='没砌完的石料垛', ruin_trough='断了的石槽', ruin_quern='滑开的小磨', ruin_slip='让土埋了半截的墙', ruin_sweep='汲水的吊杆', ruin_breach='乱石矮墙塌口', ruin_heap='碎石堆', ruin_mill='石碾子', ruin_well='井圈')


def cells(name, view):
    key = hashlib.md5((open(name + '.cpp', encoding='utf8').read() + big_shape(name + '.cpp', set()) + str((view, W, H))).encode()).hexdigest()[:10]
    path = os.path.join(keep, '%s-%s.png' % (name, key))
    if os.path.exists(path):
        return Image.open(path)
    s = Shape(name)
    v, f = s.mesh(40000, min(0.016, view / 160), thick=True, least=0.0004, window={1: (-0.06, float(s.hi[1]))})
    x0, x1 = v[:, 0].min(), v[:, 0].max()
    at = [float((x0 + x1) / 2), view * 0.38, float((v[:, 2].min() + v[:, 2].max()) / 2)]
    rows = [s.look(W, H, at, view, q, TILT, False, 1) for q in (0.0, 35.0)]
    out = Image.new('RGB', (W * 3, H), (205, 205, 205))
    for i, r in enumerate(rows):
        save(r, os.path.join(keep, 'one.png')); out.paste(Image.open(os.path.join(keep, 'one.png')).convert('RGB'), (W * i, 0))
    k, d = H / view, ImageDraw.Draw(out)
    p = v - np.float32(at)
    X, Y = W * 2.5 + p[:, 0] * k, H / 2 - (p[:, 1] * np.cos(TILT) - p[:, 2] * np.sin(TILT)) * k
    for a, b, c in f:
        d.polygon([(X[a], Y[a]), (X[b], Y[b]), (X[c], Y[c])], fill=(14, 14, 14))
    foot = H / 2 + at[1] * k
    d.rectangle([W * 2 + 14, foot - 1.75 * k, W * 2 + 17, foot], fill=(14, 14, 14))
    out.paste(out.crop((W * 2, 0, W * 3, H)), (W * 2, 0))
    out.save(path)
    print(name, '宽 %.2f 高 %.2f 厚 %.2f' % tuple(v.max(0) - v.min(0) * [1, 0, 1]), flush=True)
    return out


if __name__ == '__main__':
    want = [x.split(':') for x in sys.argv[2:]]
    if sys.argv[1] == '-':                                   # 只出格子，不拼
        for n, q in want: cells(n, float(q))
        raise SystemExit
    got = [(n, cells(n, float(q))) for n, q in want]
    S = Image.new('RGB', (W * 3, (H + 34) * len(got)), (24, 24, 24)); d = ImageDraw.Draw(S)
    for i, (n, c) in enumerate(got):
        S.paste(c, (0, i * (H + 34))); d.text((10, i * (H + 34) + H + 5), NAMES.get(n, n), font=F20, fill=(215, 215, 215))
    S.save(sys.argv[1], quality=92); print(sys.argv[1], S.size)
