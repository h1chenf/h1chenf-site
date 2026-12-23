"""做一个能在网页里转着看的白骑士：五个姿势，27 格玻璃点一格碎一格，能看骨头，能叫主角站旁边比个头。
  ../../bin/blender-py web.py 成品目录 输出目录 [主角.glb]
成品目录里要有 骨架.npz（rig.py 出的）和贴图。画三维用的 three.js 头一回从 npm 取，放进输出目录的 lib/，网页不用再连别处。
网页里的坐标是 x 他的左手、y 朝上、z 他的正前方，米。"""
import sys, os, io, base64, json, shutil, tarfile, urllib.request, numpy as np
THREE = '0.187.0'; LIB = {'build/three.module.js': 'three.module.js', 'build/three.core.js': 'three.core.js', 'examples/jsm/controls/OrbitControls.js': 'OrbitControls.js'}
SHOW = (('静止', '照图站着'), ('站架', '站架'), ('架盾', '架盾'), ('突刺', '突刺'), ('举盾', '举盾'))
C = [1, 2, 0]      # 动作用的 (前, 左, 上) 换成网页的 (左, 上, 前)
def library(out):
    if all(os.path.exists(f'{out}/lib/{f}') for f in LIB.values()): return
    t = tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(f'https://registry.npmjs.org/three/-/three-{THREE}.tgz', timeout=60).read())); os.makedirs(out+'/lib', exist_ok=True)
    for a, b in LIB.items(): open(f'{out}/lib/{b}', 'wb').write(t.extractfile('package/'+a).read())
class Pack:
    """把数组接成一长条，存成 base64 文本（放网页的地方不一定肯发二进制文件，文本都肯）；index 记每个数组在哪、什么类型、一个点几个数、乘多少还原。"""
    def __init__(s): s.b = bytearray(); s.index = {}
    def add(s, name, a, k=1.): s.b += b'\0'*(-len(s.b) % 4); a = np.ascontiguousarray(a); s.index[name] = [len(s.b), a.dtype.name, a.shape[1] if a.ndim > 1 else 1, len(a), k]; s.b += a.tobytes()
    def pos(s, name, P): m = float(np.abs(P).max())*1.001; s.add(name, np.round(P/m*32767).astype(np.int16), m/32767)
    def unit(s, name, N): s.add(name, np.round(N/np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)*127).astype(np.int8), 1/127)
    def uv(s, name, U): s.add(name, np.round(np.clip(U, 0, 1)*65535).astype(np.uint16), 1/65535)
def bytes4(w):
    """四个权重压成字节，和正好 255。"""
    q = np.floor(w*255).astype(int); d = 255-q.sum(1); o = np.argsort(-(w*255-q), 1); r = np.arange(len(w))
    for k in range(4): j = d > k; q[r[j], o[j, k]] += 1
    return q.astype(np.uint8)
def quat(R):
    """旋转矩阵变四元数 (x, y, z, w)。"""
    m = R; w = np.sqrt(np.maximum(0, 1+m[:, 0, 0]+m[:, 1, 1]+m[:, 2, 2]))/2; x = np.sqrt(np.maximum(0, 1+m[:, 0, 0]-m[:, 1, 1]-m[:, 2, 2]))/2; y = np.sqrt(np.maximum(0, 1-m[:, 0, 0]+m[:, 1, 1]-m[:, 2, 2]))/2; z = np.sqrt(np.maximum(0, 1-m[:, 0, 0]-m[:, 1, 1]+m[:, 2, 2]))/2
    x, y, z = np.copysign(x, m[:, 2, 1]-m[:, 1, 2]), np.copysign(y, m[:, 0, 2]-m[:, 2, 0]), np.copysign(z, m[:, 1, 0]-m[:, 0, 1]); q = np.stack([x, y, z, w], 1); return q/np.linalg.norm(q, axis=1, keepdims=True)
def model(r, K):
    """身子和盾框合成一件；每格的玻璃、细铅条各自一件，点写成离盾握把多远，再记每个点属于哪一片。"""
    from export import islands
    s = r.i['shield']; body, cells = [], {}
    for j, n in enumerate(r.parts): k, _, c = n.partition('_'); (cells.setdefault(c, {}).__setitem__(k, j) if k in ('玻璃', '窗芯') else body.append(j))
    tri = lambda j: r.F[(r.F[:, 0] >= r.off[j]) & (r.F[:, 0] < r.off[j+1])]-r.off[j]; at = lambda j: slice(r.off[j], r.off[j+1])
    P, N, U, wi, ww, F, b = [], [], [], [], [], [], 0
    for j in body: q = at(j); P.append(r.P[q]); N.append(r.N[q]); U.append(r.UV[q]); wi.append(r.wi[q]); ww.append(r.ww[q]); F.append(tri(j)+b); b += r.off[j+1]-r.off[j]
    K.pos('p', np.vstack(P)[:, C]); K.unit('n', np.vstack(N)[:, C]); K.uv('u', np.vstack(U)); K.add('j', np.vstack(wi).astype(np.uint16)); K.add('w', bytes4(np.vstack(ww)), 1/255); K.add('f', np.vstack(F).astype(np.uint32)); names = []
    for i, c in enumerate(sorted(cells)):
        names.append(c)
        for k, t in (('玻璃', 'g'), ('窗芯', 'c')):
            if k not in cells[c]: continue
            j = cells[c][k]; q = at(j); f = tri(j); V = r.P[q]; weld = np.unique(np.round(V, 5), axis=0, return_inverse=True)[1].ravel(); lb = islands(weld[f], weld.max()+1)[weld]; lb = np.unique(lb, return_inverse=True)[1].ravel(); K.pos(f'{t}p{i}', (V-r.H[s])[:, C]); K.unit(f'{t}n{i}', r.N[q][:, C]); K.uv(f'{t}u{i}', r.UV[q]); K.add(f'{t}s{i}', lb.astype(np.uint16)); K.add(f'{t}f{i}', f.astype(np.uint16))
    print('整件', b, '点', sum(map(len, F)), '面；窗', len(names), '格'); return names
def stand(r, n):
    """一个姿势：每根骨头离父骨多远、比父骨多转多少（两个姿势之间就能顺着过渡）。"""
    import pose
    h, R, _ = pose.drape(r, {**pose.rest(r), **pose.poses(r)[n]}) if n != '静止' else pose.solve(r, pose.rest(r)); V = r.skin(h, R)[:, C]; h = h[:, C]; R = R[:, C][:, :, C]; p = np.array(r.par); t, q = h.copy(), R.copy(); k = p >= 0; t[k] = np.einsum('nji,nj->ni', R[p[k]], h[k]-h[p[k]]); q[k] = np.einsum('nji,njk->nik', R[p[k]], R[k]); return np.c_[t, quat(q)].astype(np.float32), [round(float(x), 2) for x in (*V.min(0), *V.max(0))]
def hero(K, fn):
    """主角的影子，1.75 米，朝 +z 站。"""
    import bpy, hall
    bpy.ops.wm.read_factory_settings(use_empty=True); V, F, _ = hall.hero(bpy, bpy.context.scene.collection, fn, None, False); F = np.array([(f[0], f[i], f[i+1]) for f in F for i in range(1, len(f)-1)]); V, i = np.unique(np.round(V, 4), axis=0, return_inverse=True); F = i.ravel()[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    if len(F) > 16000: import fast_simplification as fs; V, F = fs.simplify(V.astype(np.float32), F.astype(np.int32), target_count=14000)
    V = np.asarray(V, float); a = V[F]; g = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); N = np.zeros_like(V); [np.add.at(N, F[:, k], g) for k in range(3)]; m = lambda q: np.stack([-q[:, 1], q[:, 2], q[:, 0]], 1); K.pos('hp', m(V)); K.unit('hn', m(N)); K.add('hf', np.asarray(F).astype(np.uint16)); print('主角', len(V), '点', len(F), '面', V.min(0).round(2), V.max(0).round(2))
def pictures(src, out):
    from PIL import Image
    for a, b in (('底色', 'color'), ('法线', 'normal'), ('遮挡粗糙金属', 'orm')):
        I = Image.open(f'{src}/白骑士_{a}.jpg').convert('RGB'); I.resize((2048, 2048), Image.LANCZOS).save(f'{out}/body_{b}.jpg', quality=88); shutil.copy(f'{src}/白骑士_{a}.jpg', f'{out}/body_{b}_4k.jpg')      # 先用小的，电脑上再换成原大的
    for a, b in (('法线', 'normal'), ('遮挡粗糙金属', 'orm'), ('自发光', 'glow')): Image.open(f'{src}/彩窗_{a}.jpg').convert('RGB').save(f'{out}/glass_{b}.jpg', quality=88)
    Image.open(f'{src}/彩窗_底色.png').convert('RGBA').save(f'{out}/glass_color.webp', quality=90, method=6, exact=True)
if __name__ == '__main__':
    src, out = sys.argv[1].rstrip('/'), sys.argv[2].rstrip('/'); hf = sys.argv[3] if len(sys.argv) > 3 else None; import pose; os.makedirs(out, exist_ok=True); library(out); r = pose.Rig(src+'/骨架.npz'); K = Pack(); names = model(r, K); K.pos('H', r.H[:, C])
    box = []
    for i, (n, _) in enumerate(SHOW): a, b = stand(r, n); K.add(f'pose{i}', a); box.append(b)
    if hf: hero(K, hf)
    pictures(src, out); json.dump(dict(cells=names, poses=[b for _, b in SHOW], parent=[int(p) for p in r.par], body=r.nb, shield=r.i['shield'], box=box, arrays=K.index), open(out+'/model.json', 'w'), ensure_ascii=False, separators=(',', ':')); open(out+'/model.txt', 'wb').write(base64.b64encode(bytes(K.b)+b'\0'*(-len(K.b) % 3)))
    shutil.copy(os.path.dirname(os.path.abspath(__file__))+'/web/index.html', out+'/index.html'); print({f: f'{os.path.getsize(out+"/"+f)/1e6:.2f}MB' for f in sorted(os.listdir(out)) if f != 'lib'})
