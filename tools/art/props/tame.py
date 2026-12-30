#!/usr/bin/env python3
"""只改明暗，不重烘：tame.py zc_rock_stack --from <资产库> --to <出到哪> [--with rough=0.7,tone=0.95]
做好的件放进总图一比，太亮、死黑的，照 sets/ 里这一套写的 after 改贴图；形状、面数、展开都不动。make.py 烘完自己会照 after 改一遍，重烘不会丢。
after 是一串，一行管一处：
  piece  一套几块的只改哪一块（'_b'），不写就整套
  rough  往糙里抬几成：0.7 = 离最糙差的那截补上七成。湿面上白得过 8 的一片一片，靠它压，压的是反光，本色不动
  tone   本色乘几：0.8 压暗两成，1.25 提亮
  cave   缝里的暗松掉几成：正面死黑、木纹看不见的才用，松到看得出木纹就停，别提成灰的
  turn   整件绕竖轴转几度（只能管整套）：一大片平面正迎着光、灰成一块的，转开比压黑好；转几度在看样台里试着看
改过的在贴图和 .glb 里留一句话，不会叠着改两遍。"""
import argparse, json, struct
from lib import *
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation

NOTE = 'tame '


def words(d):
    return ' '.join('%s=%s' % (k, d[k]) for k in ('piece', 'rough', 'tone', 'cave', 'turn') if k in d)


def glb(path):
    b = bytearray(open(path, 'rb').read())
    k = struct.unpack('<I', b[12:16])[0]
    return b, json.loads(b[20:20 + k]), 28 + k


def array(b, g, base, i):
    """.glb 里的一列数，直接指在原来的字节上，改它就是改文件"""
    c = g['accessors'][i]
    v = g['bufferViews'][c['bufferView']]
    t = np.dtype({5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[c['componentType']])
    m = {'VEC4': 4, 'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[c['type']]
    return np.ndarray((c['count'], m), t, b, base + v.get('byteOffset', 0) + c.get('byteOffset', 0), (v.get('byteStride', m * t.itemsize), t.itemsize))


def where(path, piece, h, w):
    """这一块在贴图上占哪些地方，往外多让六个像素（远处取小图的时候会沾到边上）"""
    if not piece:
        return np.ones((h, w, 1), bool)
    b, g, base = glb(path)
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    got = [m for m in g['meshes'] if m['name'].endswith(piece)]
    assert got, '%s 里没有 %s 这一块' % (path, piece)
    for m in got:
        for q in m['primitives']:
            uv = array(b, g, base, q['attributes']['TEXCOORD_0']).astype(float) * (w, h)
            for t in uv[array(b, g, base, q['indices']).reshape(-1, 3)]:
                d.polygon([tuple(p) for p in t], fill=255)
    return binary_dilation(np.asarray(im) > 0, iterations=6)[..., None]


def spin(src, dst, deg):
    b, g, base = glb(src)
    r = np.radians(deg)
    R = np.array([[np.cos(r), 0, np.sin(r)], [0, 1, 0], [-np.sin(r), 0, np.cos(r)]])
    seen = {}
    for m in g['meshes']:
        for q in m['primitives']:
            for key in ('POSITION', 'NORMAL', 'TANGENT'):
                i = q['attributes'].get(key)
                if i is not None and i not in seen:
                    seen[i] = key
                    a = array(b, g, base, i)
                    a[:, :3] = (a[:, :3].astype(float) @ R.T).astype(np.float32)
    at = [i for i, k in seen.items() if k == 'POSITION']
    lo, hi = np.min([array(b, g, base, i).min(0) for i in at], 0), np.max([array(b, g, base, i).max(0) for i in at], 0)
    for i in at:                                              # 转完了还让原点在脚下正中
        a = array(b, g, base, i)
        a -= np.float32([(lo[0] + hi[0]) / 2, 0, (lo[2] + hi[2]) / 2])
        g['accessors'][i]['min'], g['accessors'][i]['max'] = [float(x) for x in a.min(0)], [float(x) for x in a.max(0)]
    g['asset']['generator'] += '，%sturn=%s' % (NOTE, deg)
    js = json.dumps(g, separators=(',', ':'), ensure_ascii=False).encode()
    js += b' ' * (-len(js) % 4)
    rest = bytes(b[base - 8:])
    with open(dst, 'wb') as h:
        h.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + len(rest)) + struct.pack('<I4s', len(js), b'JSON') + js + rest)
    return hi - lo


def tame(name, after, src, dst, sub=('models', 'tex')):
    """src、dst 是文件夹，sub 是里头放模型、放贴图的两个小文件夹叫什么（资产库里叫 模型、贴图）"""
    at = lambda root, k, tail: os.path.join(root, sub[k], name + tail)
    for k in (0, 1):
        os.makedirs(os.path.join(dst, sub[k]), exist_ok=True)
    mesh = at(src, 0, '.glb')
    if NOTE in glb(mesh)[1]['asset']['generator']:
        raise SystemExit('%s 转过了，从没转过的那份来' % name)
    done = []
    for tail, keys in (('_arm.jpg', ('rough', 'cave')), ('_alb.jpg', ('tone',))):
        todo = [{k: d[k] for k in ('piece',) + keys if k in d} for d in after if any(k in d for k in keys)]      # 糙和缝在一张图上，颜色在另一张，各管各的
        if not todo:
            continue
        im = Image.open(at(src, 1, tail))
        if im.info.get('comment', b'').startswith(NOTE.encode()):
            raise SystemExit('%s%s 改过了（%s），从没改过的那份来' % (name, tail, im.info['comment'].decode()))
        a = np.asarray(im.convert('RGB')).astype(np.float32) / 255
        for d in todo:
            m = where(mesh, d.get('piece'), *a.shape[:2])
            n = a.copy()
            if 'rough' in d:
                n[..., 1] += (1 - a[..., 1]) * d['rough']
            if 'cave' in d:
                n[..., 0] = 1 - (1 - a[..., 0]) * (1 - d['cave'])
            if 'tone' in d:
                n = srgb(np.clip(linear(a) * d['tone'], 0, 1))
            a = np.where(m, n, a)
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(at(dst, 1, tail), quality=95, subsampling=0, comment=(NOTE + '; '.join(words(d) for d in todo)).encode())
        done.append(name + tail)
    turn = [d['turn'] for d in after if 'turn' in d]
    if turn:
        done.append('%s.glb，转过以后宽 %.2f 高 %.2f 厚 %.2f 米' % (name, *spin(mesh, at(dst, 0, '.glb'), turn[0])))
    return done


if __name__ == '__main__':
    from make import read_sets
    a = argparse.ArgumentParser()
    a.add_argument('sets', nargs='+'); a.add_argument('--from', dest='src', required=True); a.add_argument('--to', required=True); a.add_argument('--with', dest='how')
    o = a.parse_args()
    SETS = read_sets()
    lib = ('模型', '贴图') if os.path.isdir(os.path.join(o.src, '模型')) else ('models', 'tex')
    for s in o.sets:
        after = [{k: v if k == 'piece' else float(v) for k, v in (x.split('=') for x in one.split(','))} for one in o.how.split(';')] if o.how else SETS[s].get('after')
        assert after, '%s 没写 after，也没给 --with' % s
        print(s, '　'.join(words(d) for d in after), '改了', tame(s, after, o.src, o.to, lib))
