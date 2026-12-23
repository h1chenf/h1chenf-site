"""量图：和用户那张图按同一批方块比明暗（docs/08 的 0–10）。
用法：check.py 图.png [并排.png]      印两张表（他的、我的）和差；给了第二个名字就存一张上下并排的图
      check.py 模型                  查里外朝反的（整块的、敞口的皮都查）、挡在镜头和人当中的东西"""
import sys, numpy as np
from PIL import Image
import plan as p
def light(path, size=(1344, 768)):
    a = np.asarray(Image.open(path).convert('RGB').resize(size, Image.BOX)).astype(np.float32) / 255; y = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) @ np.array([.2126, .7152, .0722]); return np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055) * 10
def blocks(L, f=np.median): return np.array([[f(L[y:y + 64, x:x + 112]) for x in range(0, 1344, 112)] for y in range(0, 768, 64)])
def model():
    import kit as k
    for f in ('针', '洞', '城', '壳'):
        for n, (V, F, C, N) in k.load(f'{p.WORK}/{f}.npz').items():
            V = V.astype(float); l = k.lumps(V, F); m = l.max() + 1; v = k.volumes(V, F, l); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); c = V[F].mean(1); q = p.px(c); on = (np.abs(q[:, 0] - 672) < 672) & (np.abs(q[:, 1] - 384) < 384) & (c[:, 1] > -p.D + .5); a = np.linalg.norm(f, axis=1); toward = a[on & (((p.EYE - c) * f).sum(1) > 0)].sum() / max(a[on].sum(), 1e-9); lane = (np.abs(V[:, 0]) < 11) & (V[:, 1] > -p.D) & (V[:, 1] < .9) & (V[:, 2] > .05) & (V[:, 2] < 9); print(f'{n:　<7}{len(F):7d} 面 {m:5d} 块  朝反的 {int((v < 0).sum()):4d} 块', '  ！整张皮朝反了' if toward < .4 else '', f'  挡在人跟前 {int(lane.sum())} 点，最高 {V[lane, 2].max():.2f}' if lane.any() else '')


if __name__ == '__main__':
    if sys.argv[1] == '模型': model(); sys.exit()
    a, b = light(p.REF), light(sys.argv[1]); A, B = blocks(a), blocks(b); print('整张中位', round(float(np.median(a)), 2), round(float(np.median(b)), 2), ' 平均', round(float(a.mean()), 2), round(float(b.mean()), 2), ' 黑过0.5', f'{(a < .5).mean():.0%} {(b < .5).mean():.0%}', ' 亮过8.8', f'{(a > 8.8).mean():.2%} {(b > 8.8).mean():.2%}')
    for i in range(12): print(f'{i * 64:4d}', ' '.join(f'{x:4.1f}' for x in A[i]), '  |', ' '.join(f'{x:4.1f}' for x in B[i]), '  |', ' '.join(f'{x:+4.1f}' for x in B[i] - A[i]))
    if len(sys.argv) > 2: r, m = Image.open(p.REF).convert('RGB'), Image.open(sys.argv[1]).convert('RGB').resize((1344, 768), Image.LANCZOS); o = Image.new('RGB', (1344, 1544), (200, 200, 200)); o.paste(r, (0, 0)); o.paste(m, (0, 776)); o.save(sys.argv[2])
