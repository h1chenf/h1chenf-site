"""两头接缝上被一刀切断的水洼，只重算那一小块：reends.py 名字… [--from 夹子] [--out 夹子]（夹子里头是 models/ 和 tex/，压过亮的还有 raw/）

水是一件一件各自往里灌的。以前左头多留了四十来厘米的地，水洼能一直漫到接缝上，隔壁那截却是干的，凑近看是一条直边。
water.hpp 里拦住了（POND_ENDS），往后烘的都不会再有；已经烘好的拿这个补：
  找出碰着两头的水洼，照新的水面把那几块重烘一遍（石头、泥该是什么样还是什么样），水边照 hem.py 的办法收，别处一个像素不动。
压过亮的件（raw/ 里有原样）补在原样上，再照 sets/ 里的 quiet 重压一遍。只动贴图，不动模型。"""
import argparse, shutil, time
from scipy import ndimage as nd
from lib import *
from make import read_sets
import hem as H_

NEAR, GROW = 0.06, 8                                                      # 离接缝几米以内沾着就算碰着；往外多重烘几个像素


def ends(name, S, src, dst, rays=8):
    t0 = time.time(); p = S['pieces'][0]; fine = 2
    V, N, T, U, F = H_.read_glb('%s/models/%s.glb' % (src, name)); V = V - np.float32(p.get('shift', [0, 0, 0]))
    raw = os.path.exists('%s/raw/%s_arm.jpg' % (src, name)) and S.get('quiet')
    rd = lambda k: np.asarray(Image.open('%s/%s/%s_%s' % (src, 'raw' if raw else 'tex', name, k)).convert('RGB')).astype(np.float32) / 255
    alb, arm, nor = rd('alb.jpg'), rd('arm.jpg'), rd('nor.png'); h, w = arm.shape[:2]
    water = (arm[:, :, 1] < 0.24) & (arm[:, :, 2] > 0.86)
    core = (np.abs(U - U[0]).max(1) < 1e-6); g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); up = g[:, 1] > 0.6 * np.linalg.norm(g, axis=1)
    f = F[up & ~core[F].all(1)]
    tri, ba = H_.raster(U, f, w, h); at = np.flatnonzero((tri >= 0) & water.ravel())
    if not len(at):
        print(name, '走的面上没有水'); return False
    b = ba[at]; b = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1); P = np.einsum('ij,ijk->ik', b, V[f[tri[at]]])
    long = 8.0 if name.startswith(('zc_verge', 'zc_inner')) else 4.0
    q = 0.010; ix = ((P[:, [0, 2]] - P[:, [0, 2]].min(0)) / q).astype(int); m = np.zeros(ix.max(0) + 3, bool); m[ix[:, 0] + 1, ix[:, 1] + 1] = True
    lab, n = nd.label(nd.binary_dilation(m)); own = lab[ix[:, 0] + 1, ix[:, 1] + 1]
    hit = np.unique(own[(P[:, 0] < NEAR) | (P[:, 0] > long - NEAR)]); hit = hit[hit > 0]
    if not len(hit):
        print(name, '没有碰着两头的水洼'); return False
    sel = np.zeros(h * w, bool); sel[at[np.isin(own, hit)]] = True
    on = (tri >= 0).reshape(h, w); R = nd.binary_dilation(sel.reshape(h, w), iterations=GROW) & on
    # 那几块重烘：先按两倍大烘，再缩回来
    s = Shape(p['src'], False); s.rain(*p.get('rain', ()))
    big = np.kron(R, np.ones((fine, fine), bool)); tri2, ba2 = H_.raster(U, f, w * fine, h * fine)
    a2 = np.flatnonzero(big.ravel() & (tri2 >= 0)); lot = a2 // (w * fine) // fine * w + a2 % (w * fine) // fine
    order = np.argsort(lot, kind='stable'); a2, lot = a2[order], lot[order]
    run = np.concatenate([[0], np.flatnonzero(np.diff(lot)) + 1, [len(a2)]]).astype(np.int32)
    b = ba2[a2]; b = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1); ft = f[tri2[a2]]
    mix = lambda x: np.einsum('ij,ijk->ik', b, x[ft]); unit = H_.unit
    p3, n3, t3 = mix(V), unit(mix(N)), unit(mix(T[:, :3])); b3 = unit(mix(np.cross(N, T[:, :3]) * T[:, 3:4]))
    out = np.zeros((len(a2), 12), np.float32)
    s.L.bake(len(run) - 1, run, p3.astype(np.float32).copy(), n3.astype(np.float32).copy(), max(p.get('reach', 0.03), 0.05), 0.0009, rays, p['far'], out)
    k = np.linalg.solve(np.stack([t3, b3, n3], 2).astype(np.float64), out[:, 1:4].astype(np.float64)[:, :, None])[:, :, 0]; k[:, 2] = np.maximum(k[:, 2], 0.04); out[:, 1:4] = unit(k)
    one = np.add.reduceat(out, run[:-1], 0) / np.diff(run)[:, None]; px = lot[run[:-1]]
    alb.reshape(-1, 3)[px] = srgb(one[:, 5:8]); nor.reshape(-1, 3)[px] = unit(one[:, 1:4]) * 0.5 + 0.5; arm.reshape(-1, 3)[px] = np.stack([one[:, 4], one[:, 8], one[:, 9]], 1)
    old, new = water & R, (arm[:, :, 1] < 0.24) & (arm[:, :, 2] > 0.86) & R
    # 水边收一圈，只收重烘的那几块（别处烘的时候收过了）
    if S.get('calm') and new.any():
        a0, n0 = arm.copy(), nor.copy(); tmp = '/tmp/reends_%s' % name; os.makedirs(tmp + '/tex', exist_ok=True); os.makedirs(tmp + '/models', exist_ok=True)
        shutil.copyfile('%s/models/%s.glb' % (src, name), '%s/models/%s.glb' % (tmp, name)); save3(tmp + '/tex', name, alb, arm, nor); H_.hem(name, tmp, tmp)
        e = lambda k: np.asarray(Image.open('%s/tex/%s_%s' % (tmp, name, k)).convert('RGB')).astype(np.float32) / 255
        arm, nor = np.where(R[:, :, None], e('arm.jpg'), a0), np.where(R[:, :, None], e('nor.png'), n0); shutil.rmtree(tmp)
    os.makedirs(dst + '/tex', exist_ok=True); os.makedirs(dst + '/models', exist_ok=True)
    if raw:
        os.makedirs(dst + '/raw', exist_ok=True); save3(dst + '/raw', name, alb, arm, nor)
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.copyfile('%s/models/%s.glb' % (src, name), '%s/models/%s.glb' % (dst, name))
        from quiet import quiet
        quiet(name, dst, dst, S['quiet'], tex='raw')
    else:
        save3(dst + '/tex', name, alb, arm, nor)
    print('%s 碰着两头的水洼 %d 汪，重烘 %d 个像素，水从 %d 个剩 %d 个　%.0f 秒%s' % (name, len(hit), len(px), old.sum(), new.sum(), time.time() - t0, '（补在没压亮的那份上，又压了一遍）' if raw else ''), flush=True)
    return True


def save3(folder, name, alb, arm, nor):
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
    for k, a in (('alb.jpg', alb), ('arm.jpg', arm), ('nor.png', nor)):
        Image.fromarray(u8(a)).save('%s/%s_%s' % (folder, name, k), **(dict(compress_level=6) if k == 'nor.png' else dict(quality=95, subsampling=0)))


if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('names', nargs='+'); A.add_argument('--from', dest='src', default='/tmp/taper-props/kit'); A.add_argument('--out', default=''); o = A.parse_args()
    sets = read_sets()
    for name in o.names:
        ends(name, sets[name], o.src, o.out or o.src)
