"""双影两个人的身子：成品的骨架、布、贴图，姿势用裁缝那套动作引擎编。

    python twin_rig.py unpack      从成品 .glb 里取出贴图和两把剑，只用做一次

use(谁) 把引擎里写死的尺寸换成这个人的，回他的 Rig；arm(谁) 是照他的肩宽、臂长摆手的函数；
姿势册里写的是裁缝的尺寸，high() 换胯的高低，toe() 换脚尖朝哪，REACH 换手离胯多远。谁 = 女 / 男。
"""
import io, json, math, os, struct, sys, numpy as np, where
os.environ.setdefault('TAILOR_DATA', where.DATA + 'tailor')
sys.path[:0] = [p for p in (where.HERE, where.TAILOR) if p not in sys.path]
sys.path.append(where.TWIN)      # 排在最后：那边也有 sword.py、pose.py
D = where.DATA + 'twin/'
NAME = {'女': '白衣碎壳女', '男': '黑衣面具男'}
SWORD = {'女': '针剑_瓷白', '男': '针剑_暗银'}
TIP = 1.4215                     # 握把当中到剑尖多长（米）
BOLT, LEG, ANKLE, STAND = .762, 1.337, .26, 1.632      # 裁缝的：肩到拳心、腿、脚踝高、站直时胯多高
REACH = {'女': 1.12, '男': 1.20}  # 手离胯多远：两个人的上身比裁缝长
_z = {}


def data(who):
    if who not in _z: _z[who] = dict(np.load(f'{D}骨架_{NAME[who]}.npz', allow_pickle=True))
    return _z[who]


def _size(who):
    z = data(who); i = {str(n): k for k, n in enumerate(z['bn'])}; H = z['H']; d = lambda a, b: float(np.linalg.norm(H[i[a]] - H[i[b]]))
    return dict(H=H, i=i, arm=d('uarm_L', 'farm_L') + d('farm_L', 'hand_L') + float(z['palm'][1]), leg=d('thigh_L', 'shin_L') + d('shin_L', 'foot_L'), half=float(H[i['uarm_L']][1]), ankle=float(H[i['foot_L']][2]), drop=float(H[i['hips']][2] - H[i['thigh_L']][2]))


def high(who, z):
    """胯多高：踩在地上的按腿长缩放，跳起来的只整个挪。"""
    q = _size(who); f = lambda v: q['ankle'] + (v - .03 - ANKLE) * q['leg'] / LEG + q['drop']
    return f(z) if z <= STAND else f(STAND) + z - STAND


def stride(who): return _size(who)['leg'] / LEG


def toe(who, sd):
    """这个人站着时脚尖本来就朝外多少，和裁缝差几度。"""
    z = data(who); v = z['tip'] - z['heel']; return (6.1 - math.degrees(math.atan2(v[1], v[0]))) * (1 if sd == 'L' else -1)


def arm(who):
    """和 moves_dance.arm 一样用：lift 抬多高，wide 往旁边开多少，far 伸多直。"""
    q = _size(who); L, half = .72 * q['arm'] / BOLT, q['half']
    def f(sd, lift, wide, far=.93):
        a, b, s, r = math.radians(lift), math.radians(wide), -1. if sd == 'R' else 1., L * far
        return r * math.cos(a) * math.cos(b), s * (half + r * math.cos(a) * math.sin(b)), r * math.sin(a)
    return f


def use(who):
    """之后 engine.Move / Body 都按这个人的尺寸算，布用成品那条串的 Drape。同一个进程里换人要再叫一次。"""
    import boots, engine
    from drape import Drape
    z = data(who); s = z['sole']
    engine.CHEST_REF, engine.PALM, engine.GRIP_Y = z['chest_ref'], z['palm'], 0.
    boots.HEEL, boots.SOLE, boots.TOE = s[s[:, 0] < -.09], s[(s[:, 0] >= -.09) & (s[:, 0] <= 0)], s[s[:, 0] >= 0]
    engine.Cloth = lambda rig, silk=0.: Drape(rig, silk, f'{D}骨架_{NAME[who]}.npz')
    r = engine.Rig(f'{D}骨架_{NAME[who]}.npz'); r.brow = z['brow']
    for sd, m in (('L', 1), ('R', -1)):
        ball, tip, heel = (z[k] * [1, m, 1] for k in ('ball', 'tip', 'heel')); b = ball * [1, 1, 0]
        r.geom[sd] = dict(ank=r.H[r.i['foot_' + sd]] - b, toe=tip * [1, 1, 0] - b, heel=heel - b, ballz=ball[2])
    return r


def skin(who, h, R):
    """每根骨头的位置和朝向 → 每个点在哪、法线朝哪。"""
    z = data(who); V, N = np.zeros_like(z['P'], float), np.zeros_like(z['P'], float)
    for c in range(4): k = z['wi'][:, c]; w = z['ww'][:, c, None]; V += w * (h[k] + np.einsum('nij,nj->ni', R[k], z['P'] - z['H'][k])); N += w * np.einsum('nij,nj->ni', R[k], z['N'])
    return V, N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]


def unpack():
    from PIL import Image
    kind = {5123: np.uint16, 5125: np.uint32, 5126: np.float32}; width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}; os.makedirs(D + 'tex', exist_ok=True)
    for who in '女男':
        for f, k, size in ((NAME[who], who, 2048), (SWORD[who], '剑' + who, 1024)):
            b = open(f'{D}{f}.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); raw = b[28 + n:]
            cut = lambda v, o=0, m=None: raw[v.get('byteOffset', 0) + o:v.get('byteOffset', 0) + (o + m if m else v['byteLength'])]
            for im in j['images']: Image.open(io.BytesIO(cut(j['bufferViews'][im['bufferView']]))).convert('RGB').resize((size, size), Image.LANCZOS).save(f"{D}tex/{k}_{im['name'].split('_')[-1]}.jpg", quality=95)
            if k == who: continue
            def acc(i): a = j['accessors'][i]; c = width[a['type']]; t = np.dtype(kind[a['componentType']]); return np.frombuffer(cut(j['bufferViews'][a['bufferView']], a.get('byteOffset', 0), a['count'] * c * t.itemsize), t).reshape(-1, c)
            p = j['meshes'][0]['primitives'][0]; a = p['attributes']; turn = [1, -1, -1]      # 换成：y 朝剑尖，z 是宽面
            np.savez(f'{D}{k}.npz', V=acc(a['POSITION']) * turn, N=acc(a['NORMAL']) * turn, UV=acc(a['TEXCOORD_0']) * [1, -1] + [0, 1], F=acc(p['indices']).reshape(-1, 3).astype('i4')); print(k, acc(a['POSITION']).shape)


if __name__ == '__main__' and sys.argv[1:] == ['unpack']: unpack()
