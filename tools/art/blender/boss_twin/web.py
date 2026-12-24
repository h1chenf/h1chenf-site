"""网页上转着看：把两个人和两把剑的 .glb 贴图缩小，摆好的几个架子算成每根骨头在哪，和 web/index.html 放在一起。
  TAILOR=裁缝那只的脚本目录 python web.py 成品目录 输出目录 [贴图边长]
画三维用的 three.js 头一回从 npm 取，放进输出目录的 lib/，网页不用再连别处。"""
import sys, os, io, base64, json, struct, shutil, tarfile, urllib.request, numpy as np, cv2
THREE = '0.187.0'; LIB = {f'build/{f}': f for f in ('three.module.js', 'three.core.js')} | {f'examples/jsm/{f}': f'addons/{f}' for f in ('controls/OrbitControls.js', 'loaders/GLTFLoader.js', 'utils/BufferGeometryUtils.js', 'utils/SkeletonUtils.js', 'environments/RoomEnvironment.js')}
WHO = dict(w='白衣碎壳女', m='黑衣面具男'); PART = {'身子': 'body', '拖尾': 'train', '头发': 'hair', '泡泡袖': 'puff', '碎瓷臂甲': 'bracer', '胯边碎片': 'shard', '半张白面具': 'mask', '外套': 'coat', '长后摆': 'train'}
POSE = dict(弓步='lunge', 后仰='lean', 抬手='reach', 屈肘='fold')
C = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0.]]); B_ = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]])      # 动作坐标 → 网页坐标；剑自己的坐标 → 网页坐标
def library(out):
    if all(os.path.exists(f'{out}/lib/{f}') for f in LIB.values()): return
    t = tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(f'https://registry.npmjs.org/three/-/three-{THREE}.tgz', timeout=60).read()))
    for a, b in LIB.items(): os.makedirs(os.path.dirname(f'{out}/lib/{b}'), exist_ok=True); open(f'{out}/lib/{b}', 'wb').write(t.extractfile('package/'+a).read())
def shrink(src, dst, side, q=86):
    """形状和骨头一个数不动，只把贴图缩小重压，名字换成英文的。存成 base64 文本：放网页的地方不一定肯把 .glb 发给打开网页的人，文本都肯。"""
    b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20+n]); B = b[20+n+8:]; out = bytearray(); im = {i['bufferView']: i for i in J['images']}
    for k, v in enumerate(J['bufferViews']):
        o = v.get('byteOffset', 0); d = B[o:o+v['byteLength']]
        if k in im: I = cv2.imdecode(np.frombuffer(d, np.uint8), cv2.IMREAD_COLOR); f = min(1., side/max(I.shape[:2])); I = cv2.resize(I, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else I; d = cv2.imencode('.jpg', I, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes(); im[k]['mimeType'] = 'image/jpeg'
        out += b'\0'*(-len(out) % 4); v['byteOffset'] = len(out); v['byteLength'] = len(d); out += d
    for i, m in enumerate(J['nodes']): t = m['name'].split('_')[-1]; m['name'] = PART.get(t, m['name'] if m['name'].isascii() else f'n{i}')
    for L in ('meshes', 'materials', 'images', 'skins'):
        for i, m in enumerate(J.get(L, [])): m['name'] = f'{L[:2]}{i}'
    out += b'\0'*(-len(out) % 4); J['buffers'][0]['byteLength'] = len(out); j = json.dumps(J, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4); h = struct.pack('<III', 0x46546C67, 2, 12+8+len(j)+8+len(out))+struct.pack('<II', len(j), 0x4E4F534A)+j+struct.pack('<II', len(out), 0x004E4942)
    open(dst, 'wb').write(base64.b64encode(h+bytes(out))); return {m['name'] for m in J['nodes']}
def poses(who, names):
    """每个架子里每根骨头怎么动：先转（四元数）再挪，都是相对站着的样子。"""
    from scipy.spatial.transform import Rotation as Ro
    from pose import Body, Sword, run
    import poses as ps
    B = Body(who, 256); S_ = Sword('白' if who == 'w' else '黑', 64); out = {}
    for n, S in (ps.W_ if who == 'w' else ps.M_).items():
        h, R = run(B, S); d = {}
        for k, b in enumerate(B.names):
            if b in names: Q = C@R[k]@C.T; t = C@h[k]-Q@(C@B.H[k]); d[b] = [round(float(v), 5) for v in (*Ro.from_matrix(Q).as_quat(), *t)]
        e = dict(bones=d)
        if S.get('fist') == 'R': i = B.i['hand_R']; F = R[i]@B.hf['R']; O = h[i]+F@(B.z['palm']*[-1, 1, 1]); Z = -F[:, 2]; X = F[:, 1]; M = np.stack([X, np.cross(Z, X), Z], 1); e['sword'] = [round(float(v), 5) for v in (*Ro.from_matrix(C@M@B_.T).as_quat(), *(C@O))]
        out[POSE[n]] = e
    return out
if __name__ == '__main__':
    src, out = sys.argv[1].rstrip('/'), sys.argv[2].rstrip('/'); side = int(sys.argv[3]) if len(sys.argv) > 3 else 2048; os.makedirs(out, exist_ok=True); library(out); J = {}
    for w, f in (('w', 'she'), ('m', 'he')): J[f] = poses(w, shrink(f'{src}/{WHO[w]}.glb', f'{out}/{f}.txt', side))
    shrink(src+'/针剑_瓷白.glb', out+'/sword-she.txt', 1024); shrink(src+'/针剑_暗银.glb', out+'/sword-he.txt', 1024); json.dump(J, open(out+'/poses.json', 'w'), separators=(',', ':')); shutil.copy(os.path.dirname(os.path.abspath(__file__))+'/web/index.html', out+'/index.html'); print({f: f'{os.path.getsize(out+"/"+f)/1e6:.2f}MB' for f in sorted(os.listdir(out)) if f != 'lib'})
