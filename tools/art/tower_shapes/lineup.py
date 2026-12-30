import os, sys, numpy as np, cv2
from towers import *
from plate import *
from PIL import Image, ImageDraw, ImageFont
SC = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5          # 先出半幅的看
PM = 1.9 * SC; PW = int(640 * SC); W = PW * 6; YT, YB = 655.0, -165.0; H = int((YT - YB) * PM)
X0, X1 = 0.0, W / PM; hz = 60.0
CX = [(i + .5) * PW / PM for i in range(6)]
yy = np.linspace(YT, YB, H, endpoint=False)[:, None]; xx = np.linspace(X0, X1, W, endpoint=False)[None]
lum = sky(W, H, X0, X1, YB, YT, hz, 2.3, [(c, 300., 150., 330., .10) for c in CX] + [((X0 + X1) / 2, 70., 1400., 90., .12)])
mist = field(W, H, X0, X1, YB, YT, 260., 42., 3.1, 8.2, 5, .6)
def lay(prof, val, foot, rise, lum):
    a = np.clip((prof[None] - yy) * PM + .5, 0, 1) * (yy > foot - 40)
    m = smooth(foot, foot + rise, yy + (mist - .5) * rise * 1.2)
    k = a * m
    return lum * (1 - k) + lum * val * k
lum = lay(ridge(W, X0, X1, 11, 15, 70, 175, 13, 30, 58), .87, 74., 90., lum)
lum = lay(ridge(W, X0, X1, 29, 12, 40, 120, 14, 32, 54), .76, 64., 66., lum)
lum = lay(ridge(W, X0, X1, 41, 9, 14, 52, 24, 60, 46), .66, 50., 40., lum)
# 地平线底下先铺一片亮的平水：映着天
g = np.clip((hz - yy) / (hz - YB), 0, 1)
water = 0.56 - 0.50 * g ** .62
wb = smooth(hz + 16, hz - 26, yy); lum = lum * (1 - wb) + (water + (mist - .5) * .10 * (1 - g)) * wb
fog = np.exp(-((yy - 52) / 26.) ** 2) * (.45 + .9 * mist); fog = np.clip(fog, 0, .92)
lum = lum * (1 - fog) + .64 * fog
# 塔
tw = np.zeros((H, W), np.float32); tv = np.zeros((H, W), np.float32); fires = []
L = np.array([.78, .30, -.50]); L /= np.linalg.norm(L)
for n in range(1, 7):
    w2, h2 = PW * 2, H * 2; hw = PW / PM / 2; cx = MID[n]
    if n == 1: x0, x1 = cx - hw, cx + hw
    dep, nor, ao, pos, mat, th = take(n, w2, h2, cx, hz, 1600., cx - hw, cx + hw, YB, YT)
    a = (dep < 1e8).astype(np.float32)
    rim = np.clip(nor @ L, 0, 1) ** 1.3
    v = .010 + .24 * rim + .030 * ao * np.clip(nor[..., 1] * .4 + .6, 0, 1)
    if th is not None:
        a = np.where(mat == 0, a * (1 - np.exp(-th * 2.4)), a); v = np.where(mat == 0, .012 + .20 * np.exp(-th * .42) + .16 * rim, v)
    v = np.where(mat == 1, .004, v); v = np.where(mat == 2, .006 + .07 * rim, v)
    a2 = cv2.resize(a, (PW, H), interpolation=cv2.INTER_AREA); v2 = cv2.resize(a * v, (PW, H), interpolation=cv2.INTER_AREA) / np.maximum(a2, 1e-4)
    s = slice((n - 1) * PW, n * PW); tw[:, s] = np.maximum(tw[:, s], a2); tv[:, s] = v2
    f = fire(n)
    if n == 4: q = wisp()[-1].mean(0); f = (float(q[0]) + 1.5, float(q[1]) + 1.5, 0.)
    fires.append(((f[0] - cx + hw) * PM + (n - 1) * PW, (YT - f[1]) * PM))
# 隔着空气，塔自己淡一点；脚下让雾淹住一截
air = .035; tone = tv * (1 - air) + .55 * air
sink = np.clip(.80 * np.exp(-np.clip(yy + 2, 0, None) / 30.) * (.35 + 1.1 * mist), 0, .9); tone = tone * (1 - sink) + .60 * sink
above = np.where(yy >= 0, tw, 0)
lum = lum * (1 - above) + tone * above
# 5 号：门那头只有光，漏到水上
xg = xx - (CX[4] - MID[5]); gap = (np.abs(xg) < 36) * (yy > 1.5) * (yy < 563) * (1 - tw)
hot = cv2.GaussianBlur(gap.astype(np.float32), (0, 0), 3.5 * SC * 2) * .34 + cv2.GaussianBlur(gap.astype(np.float32), (0, 0), 16 * SC * 2) * .30
lum = lum * (1 - gap) + 1.02 * gap; lum = lum + hot * (1 - gap)
# 塔脚边的镇子
spots = [(CX[0] + 78, 40), (CX[1] - 88, 34), (CX[1] + 104, 26), (CX[2] + 24, 46), (CX[3] - 82, 36), (CX[3] + 70, 44), (CX[4] - 104, 30), (CX[4] + 112, 38), (CX[5] + 82, 40)]
town_a = np.zeros((H, W), np.float32)
for hs, val, ft, bs in zip(town(W, H, X0, X1, YB, YT, 3, spots, -3.0), (.34, .20, .075), (.62, .46, .26), (6, 3, 0)):
    f = np.clip(np.exp(-np.clip(yy - bs, 0, None) / 7.) * ft * (.4 + 1.1 * mist), 0, .95); t = val * (1 - f) + lum * f
    lum = lum * (1 - hs) + t * hs; town_a = np.maximum(town_a, hs * (1 - f) * .8)
# 倒影：照着 y=0 翻过来，越近晃得越厉害
z = int(round(YT * PM)); n = H - z
A = np.maximum(tw, town_a)[max(z - n, 0):z][::-1]; m = A.shape[0]; d = np.arange(m)[:, None] / m
wob = (field(W, m, X0, X1, 0, 100, 40., 1.7, 1., 4., 3, 0.) - .5) * (2 + 34 * d) * SC * 2
up = (field(W, m, X0, X1, 0, 100, 60., 2.4, 7., 1., 3, 0.) - .5) * 30 * d * SC * 2
mx = (np.arange(W)[None] + wob).astype(np.float32); my = (np.arange(m)[:, None] + up).astype(np.float32)
A = cv2.remap(A.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
A = cv2.GaussianBlur(A, (0, 0), 1.0 * SC * 2, sigmaY=2.4 * SC * 2)
gl = field(W, m, X0, X1, 0, 100, 90., 1.5, 3., 9., 4, .3)
lum[z:z + m] *= 1 + (gl - .5) * (.25 + .75 * d)
lum[z:z + m] *= 1 - A * (.86 - .30 * d)
G = cv2.remap(gap[max(z - n, 0):z][::-1].astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); G = cv2.GaussianBlur(G, (0, 0), 1.6 * SC * 2, sigmaY=4 * SC * 2)
lum[z:z + m] += G * (.55 - .30 * d) * (.6 + .8 * gl)
sh = np.exp(-((yy + .5) / 3.0) ** 2) * (.10 + .55 * mist); lum = lum * (1 - sh) + .60 * sh
# 近处的崖和人
rg = np.random.default_rng(4); q = 2; fg = np.zeros((H * q, W * q), np.uint8); u = SC * 2 * q
x = np.arange(0, int(300 * u)); e = np.array([fbm(a / (26. * u), .4, .2, 4) + .22 * fbm(a / (5. * u), 3.4, .2, 3) for a in x])
top = H * q - (58 + 34 * (e - .6)) * u * (1 - smooth(196 * u, 292 * u, x)) - 0
cv2.fillPoly(fg, [np.array([[0, H * q]] + [[int(a), int(b)] for a, b in zip(x, top)] + [[int(x[-1]), H * q]], np.int32)], 255)
hm = cv2.imread('hero_mask.png', 0); hh = int(50 * u); hm = cv2.resize(hm, (int(hm.shape[1] * hh / hm.shape[0]), hh), interpolation=cv2.INTER_AREA)
hx = int(96 * u); foot = int(top[hx + int(hm.shape[1] * .25)] + 1.5 * u); s = fg[foot - hh:foot, hx:hx + hm.shape[1]]; np.maximum(s, hm, out=s)
for gx, gh, gn in ((16, 30, 26), (44, 17, 14), (150, 14, 12), (186, 22, 20), (214, 12, 9)):
    grass(fg, gx * u, top[int(gx * u)] + 3 * u, gh * u, gn, rg, .30, max(1, int(round(.5 * u))))
fg = cv2.resize(fg, (W, H), interpolation=cv2.INTER_AREA) / 255.
lum = lum * (1 - fg) + .004 * fg
im = np.repeat(lum[..., None], 3, 2)
# 火：每座只有一点，别的都没颜色
warm = np.array([.36, .68, 1.0])
for x, y in fires:
    r = np.sqrt((np.arange(W)[None] - x) ** 2 + (np.arange(H)[:, None] - y) ** 2) / (SC * 2)
    im += (np.exp(-(r / 5.) ** 2) * .9 + .22 * np.exp(-(r / 17.) ** 1.4))[..., None] * warm
    im = np.where((r < 3.2)[..., None], np.array([.75, .93, 1.0]), im)
im = np.clip(im, 0, 1) ** (1 / 1.75); im = im * (.50 + .60 * smooth(.08, .74, im))
rg = np.random.default_rng(1); g = cv2.GaussianBlur(rg.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .7 * max(SC, .6)) * .022
im = np.clip(im + g[..., None] * (.4 + im), 0, 1)
im = (im * 255).astype(np.uint8)
# 底下一条：缩到拇指大
TH = int(300 * SC); strip = np.full((TH, W, 3), 214, np.uint8); hpx = int(150 * SC)
for i in range(6):
    s = slice(i * PW, (i + 1) * PW); a = tw[:z, s]; k = hpx / (600 * PM)
    small = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); hh, ww = small.shape
    ox = (PW - ww) // 2; oy = TH - int(64 * SC) - hh; r = strip[oy:oy + hh, i * PW + ox:i * PW + ox + ww].astype(np.float32)
    strip[oy:oy + hh, i * PW + ox:i * PW + ox + ww] = (r * (1 - small[..., None]) + 18 * small[..., None]).astype(np.uint8)
    fx = (fires[i][0] - i * PW) * k + ox + i * PW; fy = fires[i][1] * k + oy
    cv2.circle(strip, (int(fx * 8), int(fy * 8)), int(4.2 * SC * 8), (40, 140, 255), -1, cv2.LINE_AA, 3)
im = np.vstack([im, strip])
pil = Image.fromarray(im[..., ::-1]); dr = ImageDraw.Draw(pil); F = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
f1, f2, f3 = (ImageFont.truetype(F, int(a * SC)) for a in (92, 46, 34))
for i in range(6):
    n = i + 1; t = NAME[n]; w1 = dr.textlength(str(n), f1); w2 = dr.textlength(t, f2); g = 22 * SC; x = (i + .5) * PW - (w1 + g + w2) / 2 + (40 * SC if i == 0 else 0); y = H - 118 * SC
    dr.text((x, y), str(n), (255, 255, 255), f1); dr.text((x + w1 + g, y + 40 * SC), t, (226, 226, 226), f2)
dr.text((26 * SC, H + 18 * SC), "缩到拇指大", (70, 70, 70), f3)
im = np.asarray(pil)[..., ::-1]
os.makedirs('out', exist_ok=True); cv2.imwrite('out/lineup.png', im); print(im.shape)
