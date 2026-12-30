"""正面有没有漏洞：holes.py 套名 [套名…]。照游戏里的镜头（三十米外、左中右各站一次）把朝前的面画一遍，
轮廓里头没盖住的地方就是洞：背光、封在后头的黑壳会从那儿露出来。轮廓外头单独一粒、跟大块不挨着的，画面上就是一块悬在半空的石头，也报。
印出每处在哪儿（米）、多大；比 3 厘米见方小的不算。"""
import json, os, struct, sys
import numpy as np
from scipy.ndimage import binary_fill_holes, label
KIT = os.path.join(os.environ.get('TAPER_PROPS', '/tmp/taper-props'), 'kit')

def read(path):
	b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); o = 20 + n + 8
	def acc(i):
		a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
		return np.frombuffer(b, t, a['count'] * k, o + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
	for m in g['meshes']:
		p = m['primitives'][0]; yield m['name'], acc(p['attributes']['POSITION']).astype(float), acc(p['indices']).reshape(-1, 3)

PX = 0.012
bad = 0
for s in sys.argv[1:]:
	name, all_ = s, list(read(f'{KIT}/models/{s}.glb')); at = np.cumsum([0] + [len(m[1]) for m in all_])             # 后头的粗壳也算：洞里补过的黑里子朝着前头
	for v, t in [(np.concatenate([m[1] for m in all_]), np.concatenate([m[2].astype(np.int64) + k for m, k in zip(all_, at)]))]:
		back = 'cliff_b' in s or 'cliff_c' in s
		seen, loose = [], []
		for x in (-6.0, 0.0, 6.0):
			eye = np.array([x, 3.7 + (0.6 if back else 0), 29.8 + (8.0 if back else 0)]); r = v - eye; k = eye[2] / -r[:, 2]; q = r[:, :2] * k[:, None] + eye[:2]        # 投到 z = 0 那张平面上
			lo = q.min(0); w, h = np.ceil((q.max(0) - lo) / PX).astype(int) + 3; m = np.zeros((h, w), bool); c = (q - lo) / PX + 1
			a, b, d = c[t[:, 0]], c[t[:, 1]], c[t[:, 2]]; z = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0])
			for i in np.flatnonzero(z > 1e-9):
				A, B, D = a[i], b[i], d[i]; x0, y0 = np.floor(np.minimum(np.minimum(A, B), D)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(A, B), D)).astype(int)
				Y, X = np.mgrid[y0:y1 + 1, x0:x1 + 1]; e = 1e-6 * z[i] + 0.02 * np.sqrt(z[i])
				u = (B[0] - A[0]) * (Y - A[1]) - (B[1] - A[1]) * (X - A[0]); p = (D[0] - B[0]) * (Y - B[1]) - (D[1] - B[1]) * (X - B[0]); g = (A[0] - D[0]) * (Y - D[1]) - (A[1] - D[1]) * (X - D[0])
				m[y0:y1 + 1, x0:x1 + 1] |= (u >= -e) & (p >= -e) & (g >= -e)
			L, n = label(binary_fill_holes(m) & ~m)
			for i in range(1, n + 1):
				Y, X = np.nonzero(L == i); area = len(Y) * PX * PX
				if area > 0.0009: seen.append((area, x, *(np.array([X.mean(), Y.mean()]) * PX + lo)))
			L, n = label(m, np.ones((3, 3))); size = np.bincount(L.ravel())[1:] * PX * PX
			for i in np.flatnonzero((size > 0.0009) & (size < 0.08 * size.max())) + 1:
				Y, X = np.nonzero(L == i); loose.append((size[i - 1], x, *(np.array([X.mean(), Y.mean()]) * PX + lo)))
		bad += len(seen) + len(loose); seen.sort(reverse=True); loose.sort(reverse=True)
		print('%s　%s' % (name, '没有洞' if not seen else '%d 处漏：' % len(seen)))
		for area, x, X, Y in seen[:12]: print('   镜头在 x %+.0f：洞在 x %+.2f  y %+.2f，约 %.0f 厘米见方' % (x, X, Y, 100 * np.sqrt(area)))
		for area, x, X, Y in loose[:12]: print('   镜头在 x %+.0f：悬着一粒，在 x %+.2f  y %+.2f，约 %.0f 厘米见方' % (x, X, Y, 100 * np.sqrt(area)))
sys.exit(bad > 0)
