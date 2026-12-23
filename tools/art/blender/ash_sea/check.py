"""查两样东西。
用法：check.py                    查模型：打斗的地方有没有东西伸进来，镜头和人之间有没有东西挡着
      check.py 图.png [图2.png..]  量主镜头出的图：各处的明度（docs/08 的 0–10）、主角走到哪儿身后有多亮、太黑和太亮的各占多少。第一列总是用户那张图"""
import os, sys, numpy as np
import plan as p
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tailor_stage')]
# 各处在 1344×768 的图上圈一块：左,上,右,下
AREA = {'天_左上': (20, 20, 200, 100), '天_右上': (1240, 20, 1330, 200), '天_当中': (500, 200, 700, 300), '雾_左': (20, 440, 200, 480), '雾_当中': (480, 470, 620, 520), '壳_左片': (850, 330, 885, 400), '壳_正面上': (1030, 190, 1090, 260), '壳_正面中': (960, 300, 1060, 345), '壳_右边影子里': (1170, 300, 1225, 420), '壳_脚下右': (1100, 490, 1200, 540), '大裂口': (915, 290, 935, 330), '洞里': (870, 500, 915, 530), '灰丘': (820, 562, 1100, 582), '灰山_左': (720, 505, 770, 540), '海_远': (100, 585, 700, 605), '海_人脚下': (100, 630, 1240, 650), '海_近': (100, 670, 1240, 690), '海_更近': (150, 710, 1080, 730), '最底下': (150, 745, 1080, 765), '左下角石头': (0, 715, 45, 765), '右下大石': (1130, 715, 1200, 750)}


def light(path):
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB').resize((1344, 768), Image.BOX)).astype(np.float32) / 255; y = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]); return np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055) * 10
def measure(paths):
    P = [light(q) for q in paths]; row = lambda n, f: print(f'{n:　<8}', *(f(a) for a in P), sep='   '); mid = lambda q: f'{np.median(q):4.2f}'; row('整张', mid); row('比0.5黑', lambda a: f'{(a < .5).mean() * 100:4.1f}%'); row('比8.8亮', lambda a: f'{(a > 8.8).mean() * 100:4.1f}%')
    for n, (x0, y0, x1, y1) in AREA.items(): row(n, lambda a: mid(a[y0:y1, x0:x1]) + f'±{a[y0:y1, x0:x1].std():3.1f}')
    for X in np.arange(-7.4, 7.41, 1.85): c = 672 + 72 * X; row(f'人在{X:+.1f}米', lambda a: mid(a[512:638, int(max(0, c - 34)):int(c + 34)]))
def clear():
    """打斗的地方：X ±7.4 米、前后 0.9 米、离地 7 米以内。"""
    import land; bad = 0
    for f in ('四周.npz', '针线.npz'):
        for n, m in land.load(f'{p.WORK}/{f}').items():
            V = m.arrays()[0]; d = V[:, 1] + p.D; X, Z = V[:, 0] / d * p.D, p.HC + (V[:, 2] - p.HC) / d * p.D
            for what, q in (('伸进打斗的地方', (abs(V[:, 0]) < 7.4) & (abs(V[:, 1]) < .9) & (V[:, 2] > .03) & (V[:, 2] < 7)), ('挡在人前面', (V[:, 1] < -.9) & (d > 1) & (abs(X) < 9.2) & (Z > .03) & (Z < 7))):
                if q.any(): bad += 1; print(what, n, V[q].min(0).round(2), V[q].max(0).round(2))
    print('没有东西挡' if not bad else f'{bad} 处')


if __name__ == '__main__': measure([f'{p.WORK}/concept.png', *sys.argv[1:]]) if len(sys.argv) > 1 else clear()
