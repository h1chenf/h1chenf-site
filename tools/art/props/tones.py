"""贴图深浅对不对，不用拍照先量一遍：tones.py 套名 [套名…]（自己刚烘的），或 tones.py 模型.glb 颜色图 糙度图
朝镜头的、朝天的、朝右的三种面各有多亮（线性反照率 × 缝里的暗，面积加权），五档：最暗的一成、四分之一、一半、四分之三、最亮的一成。
背光里朝镜头的面只吃天光：残石古亭那种片子里，这一栏中间那档 0.08 上下拍出来是 1.3 格，0.03 拍出来就是死黑。"""
import json, os, struct, sys
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
KIT = os.path.join(os.environ.get('TAPER_PROPS', '/tmp/taper-props'), 'kit')

def read(path):
	b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); o = 20 + n + 8
	def acc(i):
		a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
		return np.frombuffer(b, t, a['count'] * k, o + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
	for m in g['meshes']:
		if m['name'].endswith('_shell'): continue
		p = m['primitives'][0]; yield m['name'], acc(p['attributes']['POSITION']), acc(p['attributes']['TEXCOORD_0']), acc(p['indices']).reshape(-1, 3)

def tell(glb, alb, arm):
	A = np.asarray(Image.open(alb).convert('RGB'), np.float32) / 255; A = np.where(A <= 0.04045, A / 12.92, ((A + 0.055) / 1.055) ** 2.4) @ np.float32([0.2126, 0.7152, 0.0722])
	R = np.asarray(Image.open(arm).convert('RGB').resize(A.shape[::-1], Image.BILINEAR), np.float32) / 255; h, w = A.shape; g = np.random.default_rng(1)
	for name, v, uv, t in read(glb):
		c = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); s = np.linalg.norm(c, axis=1); n = c / np.maximum(s, 1e-12)[:, None]
		k = g.choice(len(t), 60000, p=s / s.sum()); r = np.sqrt(g.random((60000, 1))); q = g.random((60000, 1)); f = uv[t[k]]; q = f[:, 0] * (1 - r) + f[:, 1] * r * (1 - q) + f[:, 2] * r * q
		x = np.clip((q[:, 0] % 1 * w).astype(int), 0, w - 1); y = np.clip((q[:, 1] % 1 * h).astype(int), 0, h - 1); a = A[y, x]; o = R[y, x, 0]
		print(name)
		for word, m in (('朝镜头', n[k, 2] > 0.75), ('朝天　', n[k, 1] > 0.75), ('朝右　', n[k, 0] > 0.65)):
			if m.sum() > 50: print('  %s %2d%%　颜色 %s　乘上缝里的暗 %s' % (word, 100 * m.mean(), ' '.join('%.3f' % z for z in np.percentile(a[m], [10, 25, 50, 75, 90])), ' '.join('%.3f' % z for z in np.percentile((a * o)[m], [10, 25, 50, 75, 90]))))

if sys.argv[1].endswith('.glb'): tell(*sys.argv[1:4])
else:
	for s in sys.argv[1:]: tell(f'{KIT}/models/{s}.glb', f'{KIT}/tex/{s}_alb.jpg', f'{KIT}/tex/{s}_arm.jpg')
