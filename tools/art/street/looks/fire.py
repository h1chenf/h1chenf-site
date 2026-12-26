"""夜火：很大的一个夜，里头只有一处火。挨着火的地方由象牙黄到橙、到红、到暗红，一圈一圈退下去；火够不着的地方只剩灰蓝和黑，细处都收进去了。
圈和圈之间不是抹开的，是一粒一粒的，像蚀刻版画一层层腐蚀出来；夜里那一层带着木版竖着的丝。
用法：fire.py"""
from common import *


def paint(S, own=None, star=None, smoke=True, pale=0):
    """own：把每样东西的底色再改一道；star：换一片星星；smoke：灯顶上那缕烟画不画；pale：天上哪儿亮一点，好衬出远处的塔。改了底色的，灯苗自己另画。"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); near = lambda *q: S.named(*q); of = S.of; sky = ~S.hit; P = S.p; q = np.array(cam.lamp()); lx, ly = 2 * cam.view(q)[:2]; hexes = lambda s: np.stack([rgb(h) for h in s.split()]); upright = lambda c, s, o=1, st=1.0: noise(c, s, o, h=W, w=H, stretch=st).T

    # ---------- 一、火照到多少 ----------
    C = {'灰泥': 'e2c498', '灰泥_左二': 'f4dcb0', '石': 'b8a48c', '路': 'a89680', '土': '80684c', '木': '94523a', '瓦': '7c4a40', '玻璃': '6c707c', '铁': '40342c', '布': 'd8482c', '麻': 'dcc498', '皮': 'ffd8b0', '发': '2c1c14', '衣': 'a8583a', '裤': '6c5444', '靴': '3c281c', '巾': 'fff0d4', '树皮': '8c6448', '叶': '80804c', '屋里': '30180e', '牌': 'fff0cc', '字': '080404', '陶': 'b06a3c', '塔': '8c94a8', '水': '404c60', '亮': 'ffffff', '金': 'f0c070', '彩': 'ffffff'}
    T = np.ones((256, 3), np.float32) * .2
    for i, n in enumerate(S.names): T[i] = rgb(next(C[k] for k in (n[:5], n.split('_')[0]) if k in C))
    kind = np.where(S.hit, S.kind, 255); loc = T[kind] if own is None else own(T[kind]); val = loc.mean(-1); hue = loc / np.maximum(val, 1e-3)[..., None]; fire = blur(np.maximum(S.light['火'].mean(-1), 0), 1.0); l = np.float32(q) - P; away_ = np.linalg.norm(l, axis=-1); figure = near('皮_', '衣_', '巾_', '裤_', '发_', '靴_'); lum = fire * (.18 + 1.25 * val) * np.exp(-np.maximum(away_ - 1.6, 0) / 4.2) * np.where(near('巾_'), 1.7, np.where(figure, 2.5, 1))          # 烟气吃光，远一点就没了
    # 空气里的火光：从镜头看出去的每一条线上，烟气被照亮了多少（一条线离火越近越亮；火前头有东西挡着就少）
    c_, s_ = np.cos(np.radians(cam.YAW)), np.sin(np.radians(cam.YAW)); a, b = ((xx + .5) / 2 - 960) / cam.F, (540 + cam.SHIFT[1] * 1920 - (yy + .5) / 2) / cam.F; b = np.where(S.pool, -b, b); k = np.sqrt(1 + a * a + b * b); ez = np.where(S.pool, -.028 - cam.EYE[2], cam.EYE[2]); s = ((q[0] - cam.EYE[0]) * (a * c_ + s_) + (q[1] - cam.EYE[1]) * (c_ - a * s_) + (q[2] - ez) * b) / k; h = np.sqrt(np.maximum((q[0] - cam.EYE[0]) ** 2 + (q[1] - cam.EYE[1]) ** 2 + (q[2] - ez) ** 2 - s * s, 1e-5)); far = np.minimum(S.far, 40); air = ((np.arctan((far - s) / h) + np.arctan(s / h)) / (h + .02)).astype(np.float32)
    an = np.arctan2(yy - ly, xx - lx); rr = np.hypot(xx - lx, yy - ly); ray = np.interp(an, np.linspace(-np.pi, np.pi, 1441), np.convolve(np.random.default_rng(3).standard_normal(1443), [.25, .5, .25], 'valid')).astype(np.float32); air = air * (1 + .16 * ray * ss(60, 300, rr) * ~S.pool) * (1 + .30 * noise(210, 31, 3))
    n = S.n + np.stack([.05 * noise(30, 32, 2), .10 * noise(22, 33, 2, stretch=2), np.zeros((H, W), np.float32)], -1); v = np.float32(cam.EYE) - P; hv = v / np.linalg.norm(v, axis=-1, keepdims=True) + l / away_[..., None]; hv /= np.linalg.norm(hv, axis=-1, keepdims=True); wet = np.clip((n * hv).sum(-1) / np.linalg.norm(n, axis=-1), 0, 1) ** 90 * (of('路', '石') & (S.n[..., 2] > .6)) * ~S.pool * ss(.004, .03, fire) * np.exp(-np.maximum(away_ - 2.6, 0) / .7)          # 石板湿，映着火的一条路
    warm = np.log1p((lum + .010 * air + .30 * wet) * 80) / np.log1p(80 * 1.25); warm = np.where(S.pool, warm * .94, warm); say('火好了')

    # ---------- 二、一层一层腐蚀：每一圈的边歪一点、带颗粒 ----------
    g = flat(noise(3.2, 11) + .6 * noise(1.8, 12) + .35 * noise(8, 13)) - .5; wob = .22 * noise(170, 14, 3); R = hexes('0a0e16 1a141c 38161c 641c18 a03416 d8661e f2a044 fad692 fff6d8'); m = len(R) - 1
    def steps(x, R, soft=.15, amp=.66): n = len(R); u = np.clip(x, 0, .9999) * (n - 1) + wob * .4 + g * amp; i = np.floor(u); t = ss(.5 - soft, .5 + soft, u - i); i = i.astype(int); a = R[i.clip(0, n - 1)]; return a + (R[(i + 1).clip(0, n - 1)] - a) * t[..., None]
    glowing = steps(warm, R); glowing = glowing * (1 + .60 * (hue ** .7 - 1) * (ss(.20, .55, warm) * (1 - ss(.78, 1.0, warm)))[..., None])

    # ---------- 三、夜 ----------
    up = np.clip(S.n[..., 2], 0, 1); side = np.clip(.5 + .5 * S.n[..., 0], 0, 1); sk = S.light['天'].mean(-1); wood = upright(5, 21, 2, 60) * .6 + upright(2.2, 22, 1, 90) * .4
    tub = S.pool & (yy < 1670) & (xx < 800); night = np.clip((sk / .5) * (.35 + .95 * up + .25 * side) * (.40 + .75 * val), 0, 1.2); N = hexes('05080c 0a1016 131e28 1f303c 304650 486068'); cool = steps(np.clip(.15 + .66 * night + .02 * wood, 0, 1), N, .30, .5)
    v = np.clip(yy / 830, 0, 1.3) + .05 * noise(300, 23, 2, stretch=5); grade = lambda v, cs: np.stack([np.interp(v, np.linspace(0, 1, len(cs)), cs[:, i]) for i in range(3)], -1).astype(np.float32); heaven = grade(v + g * .06, hexes('0b1118 14202a 2a3f4c 48636e 5d7a82 3c525a')); heaven *= ((1 + .10 * wood) * (1 + 1.6 * pale))[..., None]
    r = np.random.default_rng(5); st = np.zeros((H, W), np.uint8)
    for x, y, z in zip(r.uniform(0, W, 1300), r.uniform(0, 700, 1300), r.exponential(1.0, 1300)): cv2.circle(st, (int(x * 16), int(y * 16)), int((1.0 + .7 * z) * 16), int(255 * min(.45 + .4 * z, 1)), -1, cv2.LINE_AA, 4)
    heaven = heaven + (rgb('f0ead8') - heaven) * (st.astype(np.float32) / 255 * ss(760, 300, yy) if star is None else star)[..., None]
    mist = grade(v, hexes('0b1118 131c24 1e2e38 30454f 435a63 34474f')) * (1 + .08 * wood)[..., None]; fog = (1 - np.exp(-np.maximum(np.minimum(S.far, 200) - 7, 0) / 15)) * S.hit * (.86 + .10 * noise(240, 24, 3, stretch=3)); cool = cool * (1 + .07 * wood)[..., None]; cool = cool + (mist - cool) * np.clip(fog, 0, .97)[..., None]; cool = np.where(near('塔_', '塔窗')[..., None], cool * .60, cool); dark = np.where(sky[..., None], heaven, cool)
    t = ss(.12, .34, warm + g * .10) * np.where(sky, .8, 1); out = dark * (1 - t)[..., None] + glowing * t[..., None]; out = np.where(near('字')[..., None], out * .10, out); out = np.where(tub[..., None], rgb('1c2a34') * (1 + .5 * g + .12 * wood)[..., None], out); say('夜好了')

    # ---------- 四、烟、火苗 ----------
    r = np.random.default_rng(9); e = np.linspace(0, 1, 60); mid = lx + 26 * np.sin(e * 9.5) * e ** .5 + 560 * e ** 2.1; top = ly - 84 - 930 * e; L = [[], []]          # 一缕烟：灯顶上起，先是一根，往上散成几根
    for k in range(15): p = r.uniform(0, 6.28); w = r.normal(0, 1); L[k % 2].append((np.c_[mid + w * (3 + 150 * e ** 1.5) + (4 + 60 * e ** 1.3) * np.sin(e * (7 + 4 * r.random()) + p) * r.uniform(.4, 1), top], (2.2 + 26 * e ** 1.4 * r.uniform(.4, 1.3)) * ss(1.02, .72, e)))
    veil = np.clip(.55 * blur(draw(L[0]), 5) + .55 * blur(draw(L[1]), 14), 0, 1) * (1 + .35 * noise(60, 41, 3)) * ss(1000, 420, np.abs(yy - ly)) * (S.far > 6.4) * smoke; veil = np.clip(veil, 0, 1); warm_ = .52 * np.exp(-rr / 330) + .10
    sm = steps(np.clip(warm_ + .12 * veil, 0, 1), R); cs = steps(np.clip(.30 + .55 * veil, 0, 1), hexes('0d141a 1c2830 36464f 5c6c72 8c9698'), .3, .4); sm = cs + (sm - cs) * ss(.12, .34, warm_ + g * .10)[..., None]; out = out + (sm - out) * (veil * .30 + .42 * ss(.25, .85, veil * 1.1 + g * .6))[..., None]
    fl = lambda dx, dy, w, h: ss(1.05, .75, np.hypot((xx - lx - dx - 5 * np.sin((yy - ly) / 26)) / (w * np.clip(.30 + .9 * ss(-h, h * .75, yy - ly - dy), .05, 1.2)), (yy - ly - dy) / h)); say('烟好了'); return out if own else mix(mix(out, rgb('ffd27a'), fl(0, -8, 15, 58)), rgb('fffbe8'), fl(0, 2, 9, 40))


if __name__ == '__main__': save(paint(Street()), '夜火')
