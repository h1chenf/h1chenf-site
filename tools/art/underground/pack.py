"""把算好光的网格存成游戏里直接读的一份：切成一块块（看不见的块不画），每个点带上光、光从哪来、深浅、湿不湿、自己亮不亮。
文件：名字.bin 是数，名字.json 是目录和这一间的镜头、雾、火苗、路。Godot 那边 stage.gd 读它。"""
import json, os, numpy as np
RANGE = 3.0          # 光最亮存到几（底色 1 的东西照在这儿有多亮）


def split(V, F, size):
    """按位置切块。返回一份份的面的下标。"""
    c = V[F].mean(1); q = np.floor((c - c.min(0)) / size).astype(np.int64); k = q[:, 0] * 100000000 + q[:, 1] * 10000 + q[:, 2]; o = np.argsort(k, kind='stable'); st = np.nonzero(np.diff(k[o], prepend=k[o][0] - 1))[0]; return np.split(o, st[1:])
def u8(x, g=None): return (np.clip(x, 0, 1) * 255 + (.5 if g is None else g.random(np.shape(x)))).clip(0, 255).astype(np.uint8)          # 给了 g：零头随机进位，暗处不出一圈圈的条
def turn(V): V = np.asarray(V, float); return np.stack([V[..., 0], V[..., 2], -V[..., 1]], -1)          # Z 朝上 → Godot 的 Y 朝上


def word(x, top):
    """三个 0..1 的数和一个 top 挤进一个小数的四个字节：引擎的兼容模式读不了四个字节一组的自定义通道。最高那个字节留在 1..126，免得碰上“不是数”。"""
    q = u8(x).astype(np.uint32); return (q[:, 0] | q[:, 1] << 8 | q[:, 2] << 16 | (1.5 + np.clip(top, 0, 1) * 125).astype(np.uint32) << 24).astype(np.uint32)
def save(path, items, meta, size=16.0, small=1500):
    """items：[dict(名, 材, V, N, F, 光, 向, 敞, 深浅, 湿, 亮, 暖, 纹)]。光：底色 1 的东西照在这儿有多亮。纹：顺着根、绕着根的坐标，只有根才带；纹2：裙子转开了以后颜色改从哪儿取。
    架：跟着哪根轴一起动，meta 的 rigs 里写着轴心，点就存成离轴心多远。合：(拉上以后的点, 那时照到的光)，只有幕布带。"""
    head, blob, at, tot, g = [], [], 0, [0, 0], np.random.default_rng(1)
    def push(a):
        nonlocal at
        b = np.ascontiguousarray(a).tobytes(); blob.append(b); r = (at, len(b)); at += len(b); return r
    for i in items:
        V, N, F, n = np.asarray(i['V'], float), np.asarray(i['N'], float), np.asarray(i['F'], np.int64), len(i['V']); V = V - meta['rigs'][i['架']]['轴'] if i.get('架') else V; full = lambda k, d: np.broadcast_to(np.asarray(i.get(k, d), float), (n,)); E = np.sqrt(np.clip(i.get('光', np.ones((n, 3))), 0, RANGE) / RANGE); C = u8(np.c_[E, full('敞', 1.0)], g); A = word(turn(i.get('向', np.zeros((n, 3)))) * .5 + .5, full('深浅', 1.0) / 2); B = word(np.c_[full('湿', 0.0), full('亮', 0.0), full('暖', 0.0)], full('杂', 0.0))
        for f in (split(V, F, i.get('块', size)) if len(F) > small else [np.arange(len(F))]):
            f = F[f]; u, q = np.unique(f, return_inverse=True); q = q.reshape(-1, 3)[:, [0, 2, 1]].astype(np.uint32); head.append(dict(name=i['名'], mat=i['材'], n=len(u), v=push(turn(V[u]).astype(np.float32)), nrm=push(turn(N[u]).astype(np.float32)), col=push(C[u]), a=push(A[u]), b=push(B[u]), idx=push(q))); i.get('纹') is None or head[-1].update(uv=push(np.asarray(i['纹'])[u].astype(np.float32))); i.get('纹2') is None or head[-1].update(uv2=push(np.asarray(i['纹2'])[u].astype(np.float32))); i.get('架') and head[-1].update(rig=i['架']); i.get('合') is None or head[-1].update(c2=push(turn(i['合'][0][u]).astype(np.float32)), c3=push(word(np.sqrt(np.clip(i['合'][1][u], 0, RANGE) / RANGE), np.ones(len(u))))); tot[0] += len(u); tot[1] += len(q)
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True); open(path + '.bin', 'wb').write(b''.join(blob)); json.dump(dict(range=RANGE, tris=tot[1], points=tot[0], parts=head, **plain(meta)), open(path + '.json', 'w'), ensure_ascii=False); print('存', path, len(head), '块', tot[1], '面', tot[0], '点', round(at / 1e6, 1), 'MB', flush=True)


def plain(meta):
    """轴心换成 Godot 的坐标再写进 json。"""
    return {**meta, 'rigs': {n: dict(at=turn(r['轴']).round(5).tolist(), axis=turn(r['绕']).round(5).tolist()) for n, r in meta['rigs'].items()}} if 'rigs' in meta else meta
def retouch(path, meta):
    """光和网格都不动，只换材质、雾、镜头、路。"""
    old = json.load(open(path + '.json')); json.dump({**{k: old[k] for k in ('range', 'tris', 'points', 'parts')}, **plain(meta)}, open(path + '.json', 'w'), ensure_ascii=False); print('只改了设置', path)


def lens(at, right, down, ahead, f, size=(1344, 768)):
    """镜头写进 json 的样子（Godot 坐标）。f：焦距，按 size 的像素算。"""
    return dict(at=turn(at).tolist(), right=turn(right).tolist(), down=turn(down).tolist(), ahead=turn(ahead).tolist(), lens=f / size[0], aspect=size[1] / size[0])
