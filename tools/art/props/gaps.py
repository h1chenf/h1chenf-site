"""背面有没有露出来：gaps.py 套名 [套名…] [--at=x,y,z 摆在哪儿] [--cams=-14,-7,0,7,14] [--out 图]。
引擎不画背对镜头的面。holes.py 只认轮廓里头的洞；缺口要是开在轮廓边上（石头侧面没做到、底面让减面剪掉了），它看不出来，进了引擎就是凭空少一块、看得见天。
这里照游戏里的镜头站几处，把朝前的面和背对着的面各画一遍：背对的画到了、朝前的没盖住的地方，就是引擎里会漏天的地方。小于 6 厘米见方的不报。"""
import json, os, struct, sys
import numpy as np
from scipy.ndimage import label
KIT = os.path.join(os.environ.get('TAPER_PROPS', '/tmp/taper-props'), 'kit')

def read(path):
	b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); o = 20 + n + 8
	def acc(i):
		a = g['accessors'][i]; w = g['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
		return np.frombuffer(b, t, a['count'] * k, o + w.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
	for m in g['meshes']:
		p = m['primitives'][0]; yield m['name'], acc(p['attributes']['POSITION']).astype(float), acc(p['indices']).reshape(-1, 3)

def cover(c, t, w, h, way):
	m = np.zeros((h, w), bool); a, b, d = c[t[:, 0]], c[t[:, 1]], c[t[:, 2]]
	if way < 0: b, d = d, b
	z = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]); lo = np.floor(np.minimum(np.minimum(a, b), d)).astype(int); hi = np.ceil(np.maximum(np.maximum(a, b), d)).astype(int)
	for i in np.flatnonzero(z > 1e-9):
		A, B, D = a[i], b[i], d[i]; Y, X = np.mgrid[lo[i, 1]:hi[i, 1] + 1, lo[i, 0]:hi[i, 0] + 1]; e = 1e-6 * z[i] + 0.02 * np.sqrt(z[i])
		m[lo[i, 1]:hi[i, 1] + 1, lo[i, 0]:hi[i, 0] + 1] |= ((B[0] - A[0]) * (Y - A[1]) - (B[1] - A[1]) * (X - A[0]) >= -e) & ((D[0] - B[0]) * (Y - B[1]) - (D[1] - B[1]) * (X - B[0]) >= -e) & ((A[0] - D[0]) * (Y - D[1]) - (A[1] - D[1]) * (X - D[0]) >= -e)
	return m

opt = {a.split('=')[0][2:]: a.split('=')[1] for a in sys.argv[1:] if a.startswith('--')}
at = np.array([float(v) for v in opt.get('at', '0,0,-4.2').split(',')]); cams = [float(v) for v in opt.get('cams', '-14,-7,0,7,14').split(',')]
PX = 0.02; bad = 0
for s in [a for a in sys.argv[1:] if not a.startswith('--')]:
	m = list(read(f'{KIT}/models/{s}.glb')); o = np.cumsum([0] + [len(k[1]) for k in m]); v = np.concatenate([k[1] for k in m]) + at; t = np.concatenate([k[2].astype(np.int64) + n for k, n in zip(m, o)]); out = []
	for x in cams:
		eye = np.array([x, 3.74, 29.8]); r = v - eye; q = r[:, :2] * (eye[2] - at[2])[None] / -r[:, 2:3] + eye[:2]
		lo = q.min(0); w, h = np.ceil((q.max(0) - lo) / PX).astype(int) + 3; c = (q - lo) / PX + 1
		f, b = cover(c, t, w, h, 1), cover(c, t, w, h, -1); g = b & ~f; L, n = label(g)
		for i in range(1, n + 1):
			Y, X = np.nonzero(L == i); area = len(Y) * PX * PX; thick = area / (max(np.ptp(X), np.ptp(Y), 1) * PX)
			if area > 0.0036 and thick > 0.03: out.append((area, x, X.mean() * PX + lo[0] - at[0], Y.mean() * PX + lo[1] - at[1]))
	out.sort(reverse=True); bad += len(out); print('%s　%s' % (s, '背面没露' if not out else '%d 处露背面：' % len(out)))
	for a, x, X, Y in out[:14]: print('   镜头在 x %+.0f：在 x %+.2f  y %+.2f，约 %.0f 厘米见方' % (x, X, Y, 100 * np.sqrt(a)))
sys.exit(bad > 0)
