"""查两样东西。
用法：check.py                     查模型：打斗的地方有没有东西伸进来，镜头和人之间有没有东西挡着
      check.py 图.png [图2.png...]  量主镜头出的图：各处的明度（docs/08 的 0–10）、主角走到哪儿身后有多亮、太黑和太亮的各占多少"""
import sys, numpy as np
import kit as k
# 各处在 1344×768 的图上圈一块：名字: 多边形
AREA = {
    '左门洞': [(40, 440), (105, 440), (105, 630), (40, 630)], '右门洞': [(1245, 440), (1300, 440), (1300, 630), (1245, 630)], '左门上的墙': [(0, 0), (110, 0), (110, 320), (0, 320)], '右门上的墙': [(1235, 0), (1344, 0), (1344, 320), (1235, 320)],
    '左黑幕': [(170, 60), (300, 60), (260, 250), (170, 300)], '右黑幕': [(1040, 60), (1170, 60), (1170, 300), (1090, 250)],
    '左白幕上半': [(395, 90), (440, 70), (380, 220), (330, 260)], '左白幕下半': [(225, 440), (280, 440), (275, 600), (230, 600)], '右白幕上半': [(880, 60), (960, 60), (1000, 240), (960, 260)], '右白幕下半': [(1050, 440), (1110, 440), (1110, 600), (1060, 600)],
    '前排左边的裙子': [(455, 250), (485, 250), (480, 420), (430, 420)], '前排右边的裙子': [(752, 340), (785, 340), (785, 470), (755, 470)],
    '后厅左': [(490, 330), (560, 330), (560, 480), (490, 480)], '后厅右': [(800, 330), (900, 330), (900, 480), (800, 480)], '大窗': [(625, 300), (725, 300), (725, 560), (625, 560)],
    '台心地面': [(420, 615), (920, 615), (920, 655), (420, 655)], '台沿': [(300, 680), (1050, 680), (1050, 760), (300, 760)]}


def light(path):
    """一张图 → 1344×768 的明度，0–10。"""
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB').resize((1344, 768), Image.BOX)).astype(np.float32) / 255; y = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]); return np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055) * 10


def measure(paths):
    from PIL import Image, ImageDraw
    P = [light(p) for p in paths]; row = lambda n, f: print(f'{n:　<8}', *(f(a) for a in P), sep='   '); mid = lambda q: f'{np.median(q):4.1f}'
    row('整张', mid); row('比0.5黑', lambda a: f'{(a < .5).mean() * 100:4.1f}%'); row('比8.8亮', lambda a: f'{(a > 8.8).mean() * 100:4.2f}%')
    for n, p in AREA.items(): im = Image.new('L', (1344, 768), 0); ImageDraw.Draw(im).polygon(p, fill=1); m = np.asarray(im) > 0; row(n, lambda a: mid(a[m]))
    for X in np.arange(-7.4, 7.41, 1.48): c = 672 + 72 * X; row(f'主角在{X:+.1f}米', lambda a: mid(a[519:643, int(max(0, c - 34)):int(c + 34)]))


def clear():
    """打斗的地方：X ±7.4 米、前后 0.9 米、离地 7 米以内。"""
    import build, shade
    bad = 0
    for n, p in build.parts(False).items():
        for m, x in p.meshes:
            for i in range(len(p.at) if p.at else 1):
                V = shade.world(p, m.arrays()[0], i); d = V[:, 1] + 16; X, Z = V[:, 0] / d * 16, 1.055 + (V[:, 2] - 1.055) / d * 16                      # 投到人走的那个面上，在哪
                for what, q in (('伸进打斗的地方', (np.abs(V[:, 0]) < 7.4) & (np.abs(V[:, 1]) < .9) & (V[:, 2] > .02) & (V[:, 2] < 7)), ('挡在人前面', (V[:, 1] < -.9) & (d > 1) & (np.abs(X) < 8.3) & (Z > .03) & (Z < 7))):
                    if q.any(): bad += 1; print(what, n, x, V[q].min(0).round(2), V[q].max(0).round(2))
    print('没有东西挡' if not bad else f'{bad} 处')


if __name__ == '__main__': measure(sys.argv[1:]) if len(sys.argv) > 1 else clear()
