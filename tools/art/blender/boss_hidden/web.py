"""网页上转着看：把整身 .glb 和三块碎壳的贴图缩小，配上拆开时往哪飞的数，和 web/index.html 放在一起。
  python web.py 成品目录 输出目录 [贴图边长]
画三维用的 three.js 头一回从 npm 取，放进输出目录的 lib/，网页不用再连别处。"""
import sys, os, io, base64, json, struct, shutil, tarfile, urllib.request, numpy as np, cv2
THREE = '0.187.0'; LIB = {f'build/{f}': f for f in ('three.module.js', 'three.core.js')} | {f'examples/jsm/{f}': f'addons/{f}' for f in ('controls/OrbitControls.js', 'loaders/GLTFLoader.js', 'utils/BufferGeometryUtils.js', 'utils/SkeletonUtils.js', 'environments/RoomEnvironment.js')}
def library(out):
    if all(os.path.exists(f'{out}/lib/{f}') for f in LIB.values()): return
    t = tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen(f'https://registry.npmjs.org/three/-/three-{THREE}.tgz', timeout=60).read()))
    for a, b in LIB.items(): os.makedirs(os.path.dirname(f'{out}/lib/{b}'), exist_ok=True); open(f'{out}/lib/{b}', 'wb').write(t.extractfile('package/'+a).read())
def shrink(src, dst, side, q=86):
    """形状一个点不动，只把贴图缩小重压；名字换成 p0、p1…（网页另有对照表）。返回原名。
    存成 base64 文本：放网页的地方不一定肯把 .glb 发给打开网页的人，文本都肯。"""
    b = open(src, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20+n]); B = b[20+n+8:]; out = bytearray(); im = {i['bufferView']: i for i in J['images']}
    for k, v in enumerate(J['bufferViews']):
        o = v.get('byteOffset', 0); d = B[o:o+v['byteLength']]
        if k in im:
            I = cv2.imdecode(np.frombuffer(d, np.uint8), cv2.IMREAD_COLOR); f = min(1., side/max(I.shape[:2])); I = cv2.resize(I, None, fx=f, fy=f, interpolation=cv2.INTER_AREA) if f < 1 else I; ok, e = cv2.imencode('.jpg', I, [cv2.IMWRITE_JPEG_QUALITY, q]); d = e.tobytes(); im[k]['mimeType'] = 'image/jpeg'
        out += b'\0'*(-len(out) % 4); v['byteOffset'] = len(out); v['byteLength'] = len(d); out += d
    names = []
    for m in J['nodes']: names.append(m['name']); m['name'] = f'p{len(names)-1}'
    for L in ('meshes', 'materials', 'images'):
        for i, m in enumerate(J[L]): m['name'] = f'{L[0]}{i}'
    out += b'\0'*(-len(out) % 4); J['buffers'][0]['byteLength'] = len(out); j = json.dumps(J, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4); h = struct.pack('<III', 0x46546C67, 2, 12+8+len(j)+8+len(out))+struct.pack('<II', len(j), 0x4E4F534A)+j+struct.pack('<II', len(out), 0x004E4942)
    open(dst, 'wb').write(base64.b64encode(h+bytes(out))); return names
if __name__ == '__main__':
    src, out = sys.argv[1].rstrip('/'), sys.argv[2].rstrip('/'); side = int(sys.argv[3]) if len(sys.argv) > 3 else 2048; sys.argv = sys.argv[:1]; from show import FLY; from export import M
    os.makedirs(out, exist_ok=True); library(out); N = shrink(src+'/隐藏BOSS_整身.glb', out+'/body.txt', side); P = json.load(open(src+'/拼装位置.json'))['部件']; R = []
    for i, n in enumerate(N):
        if n not in P: continue
        p = P[n]; x, y, z = FLY.get(n, (0, 0, 0)); R.append(dict(id=f'p{i}', name=n, part=p['部位'], size=p['大小_米'], tris=p['三角面'], fly=[round(x*M, 4), round(z*M, 4), round(-y*M, 4)]))
    S = []
    for k, n in enumerate(('肩弧碎壳', '胸甲碎壳', '锐片碎壳')): f = f'shard{k+1}.txt'; shrink(f'{src}/单片/碎壳/{n}.glb', f'{out}/{f}', 1024); S.append(dict(file=f, name=n))
    json.dump(dict(parts=R, shards=S), open(out+'/parts.json', 'w'), ensure_ascii=False, separators=(',', ':')); shutil.copy(os.path.dirname(os.path.abspath(__file__))+'/web/index.html', out+'/index.html'); print({f: f'{os.path.getsize(out+"/"+f)/1e6:.2f}MB' for f in sorted(os.listdir(out)) if f != 'lib'})
