"""网页上看活的：绑好骨架的人、站着和五套招的动作、身上的火，打成一包，和 web/index.html 放在一起。
  python web.py 成品目录 输出目录 [贴图边长]
成品目录里要有 拼装位置.json 和 单片/碎壳/（export.py 出的）；骨架、贴图、火苗.jpg 从 HB_PACK 里取。
画三维用的 three.js 头一回从 npm 取，放进输出目录的 lib/，网页不用再连别处。"""
import sys, os, io, base64, gzip, json, struct, shutil, tarfile, urllib.request, numpy as np, cv2
THREE = '0.187.0'; LIB = {f'build/{f}': f for f in ('three.module.js', 'three.core.js')} | {f'examples/jsm/{f}': f'addons/{f}' for f in ('controls/OrbitControls.js', 'loaders/GLTFLoader.js', 'utils/BufferGeometryUtils.js', 'utils/SkeletonUtils.js', 'environments/RoomEnvironment.js')}
SPAN, REACH = 2.5, 8.                          # 顶点、骨头的位置存成 16 位整数，满格是多少米
TIP = np.array([.262, -.408, .004])               # 站着时剑尖点在哪（米，人站在原点，朝 x）
CLIPS = (('idle', '站着'), ('cuzhu', '蹴烛'), ('zouzhen', '走针'), ('fuxian', '伏线'), ('pankou', '盘扣'), ('tiaodeng', '挑灯'))
def library(out):
    if all(os.path.exists(f'{out}/lib/{f}') for f in LIB.values()): return
    t = tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(f'https://registry.npmjs.org/three/-/three-{THREE}.tgz', timeout=60).read()))
    for a, b in LIB.items(): os.makedirs(os.path.dirname(f'{out}/lib/{b}'), exist_ok=True); open(f'{out}/lib/{b}', 'wb').write(t.extractfile('package/'+a).read())
def shrink(src, dst, side, q=86):
    """碎壳：形状一个点不动，只把贴图缩小重压。
    存成 base64 文本：放网页的地方不一定肯把 .glb 发给打开网页的人，文本都肯。"""
    b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20+n]); B = b[20+n+8:]; out = bytearray(); im = {i['bufferView']: i for i in J['images']}
    for k, v in enumerate(J['bufferViews']):
        o = v.get('byteOffset', 0); d = B[o:o+v['byteLength']]
        if k in im: d = jpg(cv2.imdecode(np.frombuffer(d, np.uint8), cv2.IMREAD_COLOR), side, q); im[k]['mimeType'] = 'image/jpeg'
        out += b'\0'*(-len(out) % 4); v['byteOffset'] = len(out); v['byteLength'] = len(d); out += d
    for L in ('nodes', 'meshes', 'materials', 'images'):
        for i, m in enumerate(J[L]): m['name'] = f'{L[0]}{i}'
    out += b'\0'*(-len(out) % 4); J['buffers'][0]['byteLength'] = len(out); j = json.dumps(J, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4); h = struct.pack('<III', 0x46546C67, 2, 12+8+len(j)+8+len(out))+struct.pack('<II', len(j), 0x4E4F534A)+j+struct.pack('<II', len(out), 0x004E4942); open(dst, 'wb').write(base64.b64encode(h+bytes(out)))
def jpg(I, side, q): f = min(1., side/max(I.shape[:2])); I = cv2.resize(I, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else I; return cv2.imencode('.jpg', I, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()
AX = [1, 2, 0]                                  # 引擎坐标（前、左、上）→ 网页坐标（他的左、上、前）
def quat(R):
    """一串转动 → 四元数 (x, y, z, w)，换到网页坐标。"""
    from scipy.spatial.transform import Rotation
    return Rotation.from_matrix(R.reshape(-1, 3, 3)).as_quat().reshape(*R.shape[:-2], 4)[..., AX+[3]]
def standing(n=512, keep=128, over=24):
    """站着不动的一段：剑尖朝下、刀面朝前，喘气，披风和长衣被风轻轻带着。最后 over 格慢慢换成开头前面那几格，首尾就接上了。"""
    import rig, skills5
    ring = rig.Body.RING; rig.Body.RING = dict(ring, face=0., spin=0., back=.44); step = rig.Drape.step; tick = [0]
    def blow(s, *a, **k):
        p = tick[0]*2*np.pi/keep; tick[0] += 1; z = np.clip(1-s.rest[:, 2], 0, 1); f = s.rest[:, 1]*3.1; s.wind[:, 0] = -z*(.25+.7*np.sin(p+f)+.5*np.sin(2*p+1+f*1.7)); s.wind[:, 1] = z*(.7+.9*np.sin(p+1.2+f)); return step(s, *a, **k)
    rig.Drape.step = blow
    try:
        s = skills5.stage('hidden', '站', n); s.foot('R', .098, -.19, -4).plant(n); s.foot('L', .092, .19, 5).plant(n); q = dict(pel=s.ppel((.006, 0, .8975)), grip=(.113, -.357, -.50), th=-82., n=np.array([0, -1., .05]), lean=0, kneeR=-30., kneeL=-30.); s.ready(0, **q); s.ready(n, **q); s.breath(-20, n+20, period=64., dz=.002); hold = s.m.control      # 腿几乎站直，膝盖不顶长衣
        def rest(t, *a, **k):      # 剑尖点在长衣前面的地上不动，人喘气时手带着柄轻轻起落
            c = hold(t, *a, **k); d = rig.unit(TIP-c['G']); e = np.array([0, -1., 0]); c['d'], c['e'] = d, rig.unit(e-d*(e@d)); c['G'] = TIP-d*s.r.blade_tip; return c
        s.m.control = rest; s.build()
    finally: rig.Drape.step = step; rig.Body.RING = ring
    f = s.m.frames[n-64-keep-over:n-64]; g = f[over:]
    for k in range(over):
        w = (k+1)/(over+1); a, b = g[keep-over+k], f[k]; a['head'] = a['head']*(1-w)+b['head']*w; U, _, V = np.linalg.svd(a['Rw']*(1-w)+b['Rw']*w); a['Rw'] = U@V; a['sword_o'], a['sword_R'] = a['head'][s.r.i['sword']], a['Rw'][s.r.i['sword']]
    return s, g
def clips(r):
    """每段动作：每格 1/60 秒，每根骨头的位置和朝向；转了身收招的记一笔 180 度。"""
    import stage; stage.join(); import skills5
    out = []
    for m, zh in CLIPS:
        f = standing()[1] if m == 'idle' else skills5.perform(m, 'hidden', player=True).m.frames; H = np.stack([x['head'] for x in f]); Q = quat(np.stack([x['Rw'] for x in f])); Q *= np.where(np.cumprod(np.where(np.r_[np.ones((1, Q.shape[1])), (Q[1:]*Q[:-1]).sum(-1)] < 0, -1, 1), 0)[..., None] < 0, -1, 1); out.append((m, zh, len(f), 180*int(f[-1]['Rw'][r.i['hips']][0, 0] < 0), np.concatenate([np.round(H[..., AX]/REACH*32767), np.round(Q*32767)], -1).astype('<i2'))); print(' ', zh, len(f), '格', flush=True)
    return out
def pack(src, out, side):
    """一个文件：开头一段说明（JSON），后面接顶点、面、动作。整个压过再存成文本。"""
    from bind import parts
    from fire import FPS, GROUP, RISE, SEG, COL, FINE, spots
    from flame import RAMP
    from rig import Rig, DATA
    from show import FLY
    from export import GLOW, M
    r = Rig(); V = r.V.copy(); V[r.under] -= r.N[r.under]*.003; one = lambda n, k: (np.tile([r.i[k], 0, 0, 0], (n, 1)), np.tile([1., 0, 0, 0], (n, 1))); P = ((V, r.N, r.UV, r.wi, r.ww), (r.SV, r.SN, r.SUV, *one(len(r.SV), 'sword')), (r.RV, r.RN, r.RUV, *one(len(r.RV), 'ring'))); J = json.load(open(src+'/拼装位置.json'))['部件']; R = []; buf = bytearray(); vn = fn = 0; streams = [[] for _ in range(6)]
    for i, (n, F, q, m) in enumerate(parts(r)):
        k, f = np.unique(F, return_inverse=True); A = P[q]; w = np.round(A[4][k]*255).astype(int); w[np.arange(len(w)), w.argmax(1)] += 255-w.sum(1); p = J.get(n) or dict(部位='剑和线环', 大小_米=np.ptp(A[0], 0)[[1, 0, 2]].round(3).tolist()); x, y, z = FLY.get(n, (0, 0, 0))
        for s, a in zip(streams, (np.c_[np.round(A[0][k][:, AX]/SPAN*32767), np.zeros(len(k))].astype('<i2'), np.c_[np.round(A[1][k][:, AX]*127), np.zeros(len(k))].astype('i1'), np.round(np.clip(A[2][k]*[1, -1]+[0, 1], 0, 1)*65535).astype('<u2'), A[3][k].astype('u1'), w.astype('u1'), f.astype('<u2').ravel())): s.append(a)
        assert len(k) < 65536 and np.abs(A[0][k]).max() < SPAN; R.append(dict(id=f'p{i}', name=n, part='缝线' if n.startswith('缝线_') else p['部位'], size=p['大小_米'], tris=len(F), v=[vn, len(k)], f=[fn, 3*len(F)], tex=('body', 'sword', 'ring')[q], fly=[round(x*M, 4), round(z*M, 4), round(-y*M, 4)])); vn += len(k); fn += 3*len(F)
    C = clips(r); D = [np.concatenate(s).tobytes() for s in streams]+[c[4].tobytes() for c in C]; at = []
    for d in D: buf += b'\0'*(-len(buf) % 4); at.append(len(buf)); buf += d
    o = spots(r); o['p'], o['n'] = o['p'][:, AX], o['n'][:, AX]; fire = dict(fps=FPS, rise=RISE, seg=SEG, col=COL, fine=FINE, groups=GROUP, ramp=RAMP.tolist(), **{k: np.round(v, 5).tolist() for k, v in o.items()})
    head = dict(span=SPAN, reach=REACH, at=at, verts=vn, idx=fn, rest=np.round(r.rh[:, AX], 5).tolist(), ring=r.i['ring'], hips=r.i['hips'], glow={'body': GLOW['整身'], 'sword': GLOW['剑'], 'ring': GLOW['线环']}, parts=R, clips=[dict(id=m, name=zh, n=n, turn=t) for m, zh, n, t, _ in C], fire=fire); S = []
    for k, n in enumerate(('肩弧碎壳', '胸甲碎壳', '锐片碎壳')): f = f'shard{k+1}.txt'; shrink(f'{src}/单片/碎壳/{n}.glb', f'{out}/{f}', 1024); S.append(dict(file=f, name=n))
    head['shards'] = S; h = json.dumps(head, ensure_ascii=False, separators=(',', ':')).encode(); h += b' '*(-len(h) % 4); open(out+'/body.txt', 'wb').write(base64.b64encode(gzip.compress(struct.pack('<I', len(h))+h+bytes(buf), 9))); K = os.path.dirname(DATA)+'/'
    for zh, en, q in (('整身', 'body', side), ('剑', 'sword', 1024), ('线环', 'ring', 512)):
        for a, b, big, ql in (('底色', 'color', 1.5, 85), ('法线', 'normal', 1, 84), ('遮挡粗糙金属', 'orm', 1, 80), ('自发光', 'glow', 1, 86)): open(f'{out}/{en}_{b}.jpg', 'wb').write(jpg(cv2.imread(f'{K}{zh}_{a}.jpg'), int(q*big), ql))
    shutil.copy(K+'火苗.jpg', out+'/flame.jpg')
if __name__ == '__main__':
    src, out = sys.argv[1].rstrip('/'), sys.argv[2].rstrip('/'); side = int(sys.argv[3]) if len(sys.argv) > 3 else 2048; sys.argv = sys.argv[:1]; here = os.path.dirname(os.path.abspath(__file__)); os.makedirs(out, exist_ok=True); library(out); pack(src, out, side); shutil.copy(here+'/web/index.html', out+'/index.html'); print({f: f'{os.path.getsize(out+"/"+f)/1e6:.2f}MB' for f in sorted(os.listdir(out)) if f != 'lib'})
