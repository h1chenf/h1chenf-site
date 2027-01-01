"""太亮的面压下去：quiet.py 名字… [--cap 5.2] [--from 夹子] [--out 夹子]（夹子里头是 models/ 和 tex/）

主美定的：路和石阶朝天的面留在 4 到 5 格，石阶不能比天还亮（天 5.2 到 6）。烘好的贴图里，湿的、又正好冲着逆光的那些面会窜到六七格。
这里照看样台那盏逆光、那套算法（surface.gdshaderinc 的 light()）把每个像素在平时镜头里有多亮算出来，过线的往回收：
朝向往镜头这边歪一点（不接直射光、不照天）、糙一点、干一点、深一点，四样一起，收到刚好压住为止；没过线的不动。
算的时候先把贴图糊两三个像素（平时镜头里一个像素盖住五个贴图像素），近看的细纹还在。
--under -0.1 只压走的面往下 0.1 米再往下的（断口里的碎石、往下走的踏步），在现在的贴图上接着压。--spot 0.45,0.35,0.4 只压那一个圈里头的（x、z、半径），好几个圈拿分号隔开，也是接着压。--pale 0.11 把泛白的石皮收深（底色本来就浅的，光歪朝向压不住）。
--cap 是最亮让到几格（平时镜头里；贴近看一粒一粒的反光让到再高一格半，不过 6.8）。只动贴图，不动模型。sets/ 里写 quiet=5.2，make.py 烘完自己就压；没压过的留在 raw/ 里，换个数重压加 --again。"""
import sys, os, shutil, argparse, numpy as np
from PIL import Image
from scipy import ndimage as nd
from hem import read_glb, raster, unit

SUN = np.array([0.45, 0.55, -0.70]); SUN /= np.linalg.norm(SUN)
POWER, WET = 1.7, 0.5                                                          # 看样台那盏逆光多亮、件淋湿几成
# 算出来的亮 → 照片上几格：把贴图上每一点投到照片里，一点一点对出来的（两截石阶，压前压后各一张，一万多个点）
CURVE = np.array([[0.0, 0.0], [0.03, 0.8], [0.05, 1.6], [0.075, 2.6], [0.10, 3.3], [0.135, 3.9], [0.17, 4.35], [0.215, 4.85], [0.27, 5.4], [0.35, 6.0], [0.50, 6.8], [0.70, 7.4], [1.0, 8.0], [1.6, 9.0]])


def shine(w, alb, rough, damp, views=(-0.2,)):
    """w 朝向，alb 颜色（线性的），rough、damp 贴图里的数。回来的是平时镜头里有多亮。views 是件在画面里偏哪边：同一件挪到右边（负的）比在左边亮一点，照偏右算，别的地方只会再暗一点"""
    wet = WET * damp; c = alb * (1 - 0.48 * wet); r = np.clip(rough * (1 - 0.58 * wet), 0.03, 1); a = np.maximum(r * r, 8e-4)
    nl = np.clip(w @ SUN.astype(np.float32), 0, 1); best = 0
    for x in views:
        V = np.array([x, 0.092, 1.0]); V /= np.linalg.norm(V); H = SUN + V; H /= np.linalg.norm(H)
        nh, nv, lh = np.clip(w @ H.astype(np.float32), 0, 1), np.maximum(w @ V.astype(np.float32), 0.02), float(SUN @ H)
        q = nh * a; k = a / (1 - nh * nh + q * q); D = k * k / np.pi; G = 0.5 / ((1 - a) * 2 * nl * nv + a * (nl + nv) + 1e-6); F = 0.04 + 0.62 * (1 - lh) ** 5
        # 天光：从背后贴着地平线来的一片，面越躺平、越滑，照见得越多
        m = np.clip(1 - nv, 0, 1); env = (0.04 + (np.maximum(1 - r, 0.04) - 0.04) * m ** 5) * (1 - 0.55 * r)
        best = np.maximum(best, POWER * nl * (c + np.pi * D * G * F) + 0.17 * c * (0.6 + 0.4 * w[..., 1]) + 0.20 * env)
    return best


def keep(name, out):
    """没压过的贴图留一份在 raw/ 里：想换个数重压，加 --again 从这一份来"""
    os.makedirs(out + '/raw', exist_ok=True)
    for e in ('alb.jpg', 'arm.jpg', 'nor.png'):
        shutil.copyfile('%s/tex/%s_%s' % (out, name, e), '%s/raw/%s_%s' % (out, name, e))


def quiet(name, src, dst, cap=5.2, log=True, tex='tex', under=None, spot=None, pale=None):
    V, N, T, U, Fc = read_glb('%s/models/%s.glb' % (src, name))
    rd = lambda k: np.asarray(Image.open('%s/%s/%s_%s' % (src, tex, name, k)).convert('RGB')).astype(np.float32) / 255
    alb, arm, nor = rd('alb.jpg'), rd('arm.jpg'), rd('nor.png'); H, W = arm.shape[:2]
    tri, ba = raster(U, Fc, W, H); at = np.flatnonzero(tri >= 0); f = Fc[tri[at]]; b = ba[at]; b = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1)
    n = unit(np.einsum('ij,ijk->ik', b, N[f])).astype(np.float32); t = np.einsum('ij,ijk->ik', b, T[f][:, :, :3]); t = unit(t - n * (t * n).sum(1, keepdims=True)).astype(np.float32); s = (np.cross(n, t) * np.sign(T[f[:, 0], 3:4])).astype(np.float32)
    m = nor.reshape(-1, 3)[at] * 2 - 1; w = unit(t * m[:, :1] + s * m[:, 1:2] + n * m[:, 2:3]).astype(np.float32)
    c, r, d = np.where(alb <= 0.04045, alb / 12.92, ((alb + 0.055) / 1.055) ** 2.4).reshape(-1, 3)[at] @ np.array([0.2126, 0.7152, 0.0722], np.float32), arm.reshape(-1, 3)[at, 1], arm.reshape(-1, 3)[at, 2]
    water = (r < 0.24) & (d > 0.86); on = np.zeros(H * W, np.float32); on[at] = 1                       # 水不动：水亮不亮另有说法
    gate = np.ones(len(at), np.float32) if under is None else np.clip((under + 0.015 - np.einsum('ij,ij->i', b, V[f][:, :, 1])) / 0.03, 0, 1).astype(np.float32)          # 只压低过这个高度的：断口里的碎石、往下走的踏步
    if spot is not None:                                                       # 只压这几个圈里头的：x, z, 半径
        px, pz = np.einsum('ij,ij->i', b, V[f][:, :, 0]), np.einsum('ij,ij->i', b, V[f][:, :, 2])
        gate = gate * np.max([np.clip((r_ + 0.04 - np.hypot(px - x_, pz - z_)) / 0.08, 0, 1) for x_, z_, r_ in spot], 0).astype(np.float32)
    if pale is not None:                                                       # 泛白的石皮（白碱、白脉）压不下去，是底色太浅：浅过 pale 的收到它跟前
        dim = np.where(c > pale, (pale + (c - pale) * 0.10) / np.maximum(c, 1e-4), 1.0).astype(np.float32); dim = 1 - (1 - dim) * gate; alb.reshape(-1, 3)[at] *= (dim ** (1 / 2.2))[:, None]; c = c * dim
    LEAN, DEEP, DRY, TO = 0.95, 0.34, 0.70, np.array([-0.12, 0.0, 1.0], np.float32); deep = np.ones(len(at), np.float32); told = []
    grade = lambda x: np.interp(x, CURVE[:, 0], CURVE[:, 1]); light = lambda x: float(np.interp(x, CURVE[:, 1], CURVE[:, 0]))
    def pressed(w, c, r, d, k):
        return unit(w + (LEAN * k)[:, None] * TO).astype(np.float32), c * (1 - DEEP * k), r + (np.maximum(r, 0.90) - r) * k, d * (1 - DRY * k)
    # 两遍：先糊两三个像素（平时镜头），整片整片地压到 cap；再糊不到一个像素（贴近看），一粒一粒的反光压到 cap 往上一格半，不过 6.8
    for blur, line in ((2.2, cap), (0.7, min(cap + 1.6, 6.8))):
        full = nd.gaussian_filter(on.reshape(H, W), blur).ravel()[at] + 1e-6                            # 没有石头的地方不掺进来
        def soft(x):
            g = np.zeros(H * W, np.float32); g[at] = x; return nd.gaussian_filter(g.reshape(H, W), blur).ravel()[at] / full
        q = [unit(np.stack([soft(w[:, i]) for i in range(3)], 1)).astype(np.float32), soft(c), soft(r), soft(d)]
        top = light(line); knee = 0.62 * top if blur > 1 else 0.85 * top; now = shine(*q); left = np.flatnonzero((now > knee) & ~water); k = np.zeros(len(at), np.float32)
        want = np.where(now > knee, knee + (top - knee) * (1 - np.exp(-(now - knee) / (top - knee))), now)
        for step in np.linspace(0, 1, 13)[1:]:
            if not len(left):
                break
            z = shine(*pressed(*[x[left] for x in q], np.full(len(left), step, np.float32))); k[left] = step; left = left[z > want[left]]
        k = np.where(water, 0, soft(k)) * gate; up = (q[0][:, 1] > 0.55) & ~water & (now > light(3.4)) & (gate > 0.5); then = shine(*pressed(*q, k))
        if up.any():
            told.append('中位 %.1f → %.1f，九成 %.1f → %.1f，最亮百分之一 %.1f → %.1f' % sum(((np.percentile(grade(now[up]), p), np.percentile(grade(then[up]), p)) for p in (50, 90, 99)), ()))
        w, c, r, d = pressed(w, c, r, d, k); deep *= 1 - DEEP * k
    hit = np.flatnonzero(deep < 0.999); w, t, s, n = w[hit], t[hit], s[hit], n[hit]
    m2 = np.stack([(w * t).sum(1), (w * s).sum(1), (w * n).sum(1)], 1); m2[:, 2] = np.maximum(m2[:, 2], 0.05)
    nor.reshape(-1, 3)[at[hit]] = unit(m2) * 0.5 + 0.5; arm.reshape(-1, 3)[at[hit], 1] = r[hit]; arm.reshape(-1, 3)[at[hit], 2] = d[hit]; alb.reshape(-1, 3)[at[hit]] *= (deep[hit] ** (1 / 2.2))[:, None]
    # 展开的一片和一片当中的空地方照最近的那个像素补，缩小了看不会渗进没压过的
    far, near = nd.distance_transform_edt(on.reshape(H, W) < 0.5, return_indices=True); rim = (far > 0) & (far < 9); iy, ix = near[0][rim], near[1][rim]
    for a in (alb, arm, nor):
        a[rim] = a[iy, ix]
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8); os.makedirs(dst + '/tex', exist_ok=True)
    for e, a in (('alb.jpg', alb), ('arm.jpg', arm), ('nor.png', nor)):
        p = '%s/tex/%s_%s' % (dst, name, e)
        if os.path.islink(p):
            os.remove(p)
        Image.fromarray(u8(a)).save(p, **(dict(quality=95, subsampling=0) if e.endswith('jpg') else dict(compress_level=6)))
    if log and told:
        print('%s 朝天的亮面　平时镜头：%s　贴近看：%s　动了 %.0f%% 的像素' % (name, told[0], told[-1], 100 * len(hit) / len(at)), flush=True)


if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('names', nargs='+'); A.add_argument('--from', dest='src', default='/tmp/taper-props/kit'); A.add_argument('--out', default=''); A.add_argument('--cap', type=float, default=5.2); A.add_argument('--again', action='store_true'); A.add_argument('--under', type=float); A.add_argument('--spot', help='x,z,半径；几个圈用分号隔开'); A.add_argument('--pale', type=float); o = A.parse_args(); spot = [tuple(map(float, c.split(','))) for c in o.spot.split(';')] if o.spot else None
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    for name in o.names:
        if not o.again and not o.out and not ((o.under is not None or spot) and os.path.exists('%s/raw/%s_alb.jpg' % (o.src, name))):          # 只补压一小块的，raw/ 里那份最早的别盖掉
            keep(name, o.src)
        quiet(name, o.src, o.out or o.src, o.cap, tex='raw' if o.again else 'tex', under=o.under, spot=spot, pale=o.pale)
