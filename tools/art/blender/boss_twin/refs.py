"""参考图：两个人的正、侧、背三视图，坐标换算、取轮廓、取样。
单位：1 = 单张视图（1024×1024）上的 1 像素。X 朝角色左手（正视图里画面右），角色脸朝 -Y，Z 向上，脚底 Z=0。
图放在 $TWIN/ref/ 下：w_front w_side w_back（白衣女）、m_front m_side m_back（黑衣男）、sword（针剑）。"""
import numpy as np, os, cv2
W = os.environ.get('TWIN', '/home/user/work/tw/')
REF = W+'ref/'; CACHE = W+'cache/'; os.makedirs(CACHE, exist_ok=True)
#        正视中线  背视中线  侧视零点  地面行   换成米的倍数
VIEW = {'w': dict(FX=510.5, BX=514.5, SX=420., GZ=950., M=2.50/888.),
        'm': dict(FX=517.5, BX=511.5, SX=465., GZ=947., M=2.60/883.)}
_im = {}
def image(c, v):
    k = f'{c}_{v}'
    if k not in _im: _im[k] = plate(c) if v == 'cloth' else cv2.cvtColor(cv2.imread(REF+k+'.png'), cv2.COLOR_BGR2RGB)
    return _im[k]
# 侧视图里小臂和手挡在布前面的那一块：[图上的边, 从多往下搬, 往右错多少（上沿、下沿）]
ARM = dict(w=([(434, 326), (434, 370), (432, 400), (431, 440), (423, 460), (412, 490), (411, 508), (430, 508), (433, 536), (448, 539), (465, 533), (467, 511), (481, 511), (480, 494), (472, 468), (469, 440), (468, 410), (474, 380), (482, 362), (482, 326)], 180, 24, 38), m=([(490, 312), (548, 312), (546, 334), (534, 372), (532, 388), (524, 402), (522, 424), (519, 435), (510, 440), (509, 470), (506, 492), (496, 503), (478, 509), (461, 509), (450, 498), (440, 472), (437, 452), (448, 428), (458, 415), (460, 402), (466, 380), (476, 350)], 180, 0, 50))
def plate(c):
    """没有手挡着的侧视图：从底下搬一块布上来，边上的明暗和周围接平，褶子接着往下走。"""
    from scipy import ndimage as ndi; import scipy.sparse as sp; from scipy.sparse.linalg import spsolve
    P, dy, a, b = ARM[c]; I = image(c, 'side'); M = cv2.fillPoly(np.zeros(I.shape[:2], np.uint8), [np.array(P, np.int32)], 1) > 0; sil = cv2.erode(mask(c, 'side').astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; ok = sil & ~M; i = ndi.distance_transform_edt(~ok, return_distances=False, return_indices=True); A = np.where((ok | M)[..., None], I, I[i[0], i[1]]).astype(np.float32)      # 布外头的底先拿最近的布盖住，免得灰底渗进来
    y, x = np.mgrid[0:I.shape[0], 0:I.shape[1]].astype(np.float32); S = cv2.remap(np.where(M[..., None], I[i[0], i[1]], A).astype(np.float32), x+np.interp(y, [min(p[1] for p in P), max(p[1] for p in P)], [a, b]).astype(np.float32), y+dy, cv2.INTER_LINEAR); n = int(M.sum()); k = -np.ones(M.shape, int); k[M] = np.arange(n); yy, xx = np.nonzero(M); R = np.zeros((n, 3)); r, q = [], []
    for u, v in ((0, 1), (0, -1), (1, 0), (-1, 0)): j = k[yy+u, xx+v]; m = j >= 0; r.append(np.flatnonzero(m)); q.append(j[m]); R[~m] += (A-S)[yy[~m]+u, xx[~m]+v]
    r, q = np.concatenate(r), np.concatenate(q); E = spsolve((sp.diags(np.full(n, 4.))-sp.csr_matrix((np.ones(len(r)), (r, q)), (n, n))).tocsc(), R); O = I.copy(); O[M] = np.clip(S[M]+E, 0, 255).astype(np.uint8); return O
def gray(c, v): return cv2.cvtColor(image(c, v), cv2.COLOR_RGB2GRAY).astype(np.float32)/255.
def project(c, P, v):
    """模型坐标 → 图上像素 (x, y)。right = 没有右侧面，镜过来用左侧图。"""
    k = VIEW[c]; X, Y, Z = P[..., 0], P[..., 1], P[..., 2]; y = k['GZ']-Z
    if v == 'front': return X+k['FX'], y
    if v == 'back': return k['BX']-X, y
    return Y+k['SX'], y
DIR = dict(front=(0, -1, 0), back=(0, 1, 0), side=(1, 0, 0), right=(-1, 0, 0))      # 从表面指向看的人
def sample(I, x, y):
    """双线性取样，I 是原图大小（像素中心在整数上）。"""
    return cv2.remap(I, np.asarray(x, np.float32).reshape(-1, 1), np.asarray(y, np.float32).reshape(-1, 1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(np.shape(x)+I.shape[2:]) if np.size(x) < 32000 else _big(I, x, y)
def _big(I, x, y):
    s = np.shape(x); x = np.asarray(x, np.float32).ravel(); y = np.asarray(y, np.float32).ravel(); n = len(x); w = 16384; h = (n+w-1)//w; p = w*h-n
    r = cv2.remap(I, np.pad(x, (0, p)).reshape(h, w), np.pad(y, (0, p)).reshape(h, w), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return r.reshape((-1,)+I.shape[2:])[:n].reshape(s+I.shape[2:])
def mask(c, v, t=4.2):
    """人物的剪影。先粗抠一遍，把人胀开一圈以外的都当底，用大半径的模糊把底色补到人身后，再拿原图去减。"""
    if v == 'cloth': return mask(c, 'side') | (cv2.fillPoly(np.zeros((1024, 1024), np.uint8), [np.array(ARM[c][0], np.int32)], 1) > 0)
    fn = CACHE+f'mask_{c}_{v}.png'
    if os.path.exists(fn): return cv2.imread(fn, 0) > 127
    from scipy import ndimage as ndi
    I = cv2.cvtColor(image(c, v), cv2.COLOR_RGB2LAB).astype(np.float32); h, w = I.shape[:2]; G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); D = lambda g: np.linalg.norm((G(I, .6)-g)*[1, 2, 2], axis=2)
    edge = np.abs(G(I[..., 0], 1.)-G(I[..., 0], 4.)) > 1.6; core = cv2.morphologyEx((edge | (np.abs(I[..., 0]-np.median(I[:40, :, 0])) > 26)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)); n, L, st, _ = cv2.connectedComponentsWithStats(core); core = ndi.binary_fill_holes(L == 1+np.argmax(st[1:, 4]))
    for it in range(3):
        far = (~cv2.dilate(core.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool)).astype(np.float32); g = G(I*far[..., None], 18)/np.maximum(G(far, 18), 1e-4)[..., None]; g2 = G(I*far[..., None], 60)/np.maximum(G(far, 60), 1e-4)[..., None]; b = np.clip(G(far, 18)/.06, 0, 1)[..., None]; g = g*b+g2*(1-b)
        M = (D(g) > (8 if it == 0 else t)).astype(np.uint8); M = cv2.morphologyEx(M, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)); M = cv2.morphologyEx(M, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); n, L, st, _ = cv2.connectedComponentsWithStats(M); core = L == 1+np.argmax(st[1:, 4])
        # 只填小洞，胳膊和身子之间的大空当留着
        H, nh = ndi.label(~core); sz = np.bincount(H.ravel()); sm = sz < (5000 if c == 'w' else 60); sm[0] = False; core = core | sm[H]
    cv2.imwrite(fn, core.astype(np.uint8)*255); return core
