"""天、雾、火边上的光晕：全写在 Blender 里，打开文件就是出图的样子。
天有多亮是照用户的图量的（SKY 那张表），存成一张 360 度的图。雾越远越厚、越贴地越厚；雾的颜色就是那个方向上贴着地平线的天，所以远处的东西总是化进天里，不会剩一圈边。
要整体压暗：节点组“天色”里“天多亮”从 1 改成 .49，再把几盏灯乘 .84。
用法：air.py      存 WORK/天.exr"""
import os, sys, numpy as np
import plan as p
from plan import ss
FILE = f'{p.WORK}/天.exr'
# 天有多亮（0–10）。行 = 仰角的正切，列 = 偏左偏右的正切（正前方是 0，左负右正）
EL = np.array([558, 535, 500, 480, 440, 400, 360, 320, 280, 240, 200, 160, 120, 80, 40, 4]); EL = (562 - EL) / 1152
AZ = np.array([-2.2, -.566, -.323, -.193, .024, .11, .53, .571, 2.5])
SKY = np.array([[9.0, 8.93, 8.82, 8.80, 8.56, 8.45, 8.40, 8.30, 7.2], [9.0, 8.92, 8.82, 8.80, 8.62, 8.52, 8.30, 8.22, 7.1], [9.0, 8.88, 8.74, 8.64, 8.50, 8.45, 8.22, 8.14, 7.0], [8.95, 8.86, 8.66, 8.59, 8.42, 8.38, 8.05, 8.0, 6.8], [8.85, 8.74, 8.48, 8.28, 8.13, 8.06, 7.76, 7.72, 6.5], [8.75, 8.62, 8.32, 8.10, 7.90, 7.78, 7.34, 7.30, 6.2], [8.5, 8.34, 8.02, 7.90, 7.54, 7.36, 6.84, 6.74, 5.9], [8.25, 8.05, 7.80, 7.58, 7.06, 6.98, 6.44, 6.28, 5.6], [8.0, 7.83, 7.54, 7.28, 6.84, 6.72, 6.10, 5.94, 5.4],
    [7.85, 7.64, 7.24, 6.94, 6.56, 6.48, 5.86, 5.66, 5.2], [7.6, 7.32, 6.90, 6.60, 6.24, 6.18, 5.62, 5.46, 5.0], [7.2, 6.92, 6.54, 6.36, 5.98, 5.86, 5.34, 5.24, 4.9], [6.8, 6.50, 6.18, 5.96, 5.66, 5.55, 5.16, 5.04, 4.8], [6.4, 6.10, 5.76, 5.68, 5.36, 5.30, 5.02, 4.94, 4.7], [5.9, 5.66, 5.46, 5.40, 5.12, 5.12, 4.92, 4.84, 4.6], [5.6, 5.42, 5.28, 5.22, 5.08, 5.04, 4.84, 4.74, 4.5]])
FOG = dict(start=20.0, rho=.0030, low=.0125, H=2.6)          # 从离镜头多远起雾、哪儿都有的、贴地多出来的、贴地那层有多高
HAZE = (1.004, 1.0, .994)
def lin(V): s = np.asarray(V, float) / 10; return np.where(s > .04045, (np.maximum(s, 0) + .055) ** 2.4 / 1.055 ** 2.4, s / 12.92)


def sky(D):
    """某个方向的天有多亮（0–10）。镜头背后左右两边接上，不留缝。"""
    from scipy.interpolate import RegularGridInterpolator as R
    from skin import noise
    d = D / np.linalg.norm(D, axis=-1, keepdims=True); hz = np.hypot(d[..., 0], d[..., 1]); az = np.arctan2(d[..., 0], d[..., 1]); t = np.where(np.abs(az) < 1.2, np.tan(np.clip(az, -1.2, 1.2)), np.sign(az) * 2.5); el = np.clip(d[..., 2] / np.maximum(hz, 1e-6), EL[0], EL[-1]); f = R((EL, AZ), SKY); at = lambda t: f(np.stack([el, np.clip(t, AZ[0], AZ[-1])], -1)); V = at(t); far = ss(1.2, np.pi, np.abs(az)); V = V * (1 - far) + far * (at(0 * el - 9) + at(0 * el + 9)) / 2
    q = np.stack([np.sin(az) * 3.0, el * 8.5 + np.sin(az) * .8, np.cos(az) * 3 + .3], -1); return V + (.17 * noise(q, 1, 5, 4) + .20 * noise(q * [.35, .8, 1], 1, 6, 3)) * ss(.02, .20, el)          # 一层很淡的云，不抢
def save(W=4096):
    import OpenEXR
    a = (.5 - (np.arange(W) + .5) / W) * 2 * np.pi; e = (.5 - (np.arange(W // 2) + .5) / (W // 2)) * np.pi; A, E = np.meshgrid(a, e); D = np.stack([np.cos(A) * np.cos(E), np.sin(A) * np.cos(E), np.sin(E)], -1); L = lin(sky(D)).astype(np.float16)
    with OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'Y': L}) as f: f.write(FILE)


# ---------- 节点 ----------
def groups():
    """三个节点组：天色（给方向，出颜色）、雾色（从镜头看过去那个方向的雾）、雾（套在材质最外头）。"""
    import bpy
    from nodes import new_group
    if '雾' in bpy.data.node_groups: return
    if not os.path.exists(FILE): save()
    g1, q, i, out = new_group('天色', [('方向', 'NodeSocketVector')]); n = q.N.new('ShaderNodeTexEnvironment'); n.image = bpy.data.images.load(FILE); n.image.colorspace_settings.name = 'Non-Color'; q.K.new(i['方向'], n.inputs[0]); v = q.N.new('ShaderNodeValue'); v.label = v.name = '天多亮'; v.outputs[0].default_value = 1.0; m = q.mul(n.outputs[0], v.outputs[0]); out(q.new('ShaderNodeCombineColor', i0=q.mul(m, HAZE[0]), i1=q.mul(m, HAZE[1]), i2=q.mul(m, HAZE[2])))
    g2, q, i, out = new_group('雾色'); s = q.split(q.new('ShaderNodeNewGeometry', 'Incoming')); x, y, z = (q.mul(a, -1.0) for a in s); h = q.math('SQRT', q.add(q.mul(x, x), q.mul(y, y))); out(q.group(g1, 方向=q.new('ShaderNodeCombineXYZ', i0=x, i1=y, i2=q.math('MAXIMUM', z, q.mul(h, .004)))))
    g3, q, i, out = new_group('雾', [('材质', 'NodeSocketShader')], [('材质', 'NodeSocketShader')]); d = q.new('ShaderNodeCameraData', 'View Distance'); P = q.split(q.pos()); I = q.split(q.new('ShaderNodeNewGeometry', 'Incoming')); H = FOG['H']; z0 = q.math('MAXIMUM', q.add(P[2], q.mul(I[2], d)), 0.0); z = q.math('MAXIMUM', P[2], 0.0); dz = q.add(z, q.mul(z0, -1.0), .0005); e = lambda a: q.math('EXPONENT', q.mul(a, -1 / H)); k = q.mul(q.math('DIVIDE', q.math('SUBTRACT', e(z0), e(z)), dz), H)          # 从镜头到这一点，一路上贴地那层雾平均有多厚
    t = q.mul(q.math('MAXIMUM', q.add(d, -FOG['start']), 0.0), q.add(q.mul(k, FOG['low']), FOG['rho'])); f = q.math('SUBTRACT', 1.0, q.math('EXPONENT', q.mul(t, -1.0))); lp = q.N.new('ShaderNodeLightPath'); see = q.math('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray']); mx = q.N.new('ShaderNodeMixShader'); q.put(mx.inputs[0], q.mul(f, see)); q.K.new(i['材质'], mx.inputs[1]); q.K.new(q.new('ShaderNodeEmission', Color=q.group(g2)), mx.inputs[2]); out(mx.outputs[0])          # 只有镜头和倒影看得见雾，雾不照亮别的东西
def fog(ma):
    """给材质套上雾。带透明的（烟、火舌、雾片）在自己那儿套，这里跳过。"""
    import bpy
    from nodes import Nodes
    q = Nodes(ma); o = next(n for n in q.N if n.type == 'OUTPUT_MATERIAL'); s = o.inputs[0].links[0].from_socket; q.K.new(q.group(bpy.data.node_groups['雾'], 材质=s), o.inputs[0])
def world(light):
    """镜头和倒影看见的是那张天；真正照亮东西的是另一套更有方向的光（左边亮、右边暗），light 是它的几个数。"""
    import bpy
    from nodes import Nodes
    w = bpy.context.scene.world; q = Nodes(w); q.N.clear(); D = q.new('ShaderNodeTexCoord'); x, _, z = q.split(D); up = q.math('MAXIMUM', z, 0.0); L = q.mul(q.add(light['top'], q.mul(q.math('POWER', q.math('SUBTRACT', 1.0, up), 2.2), light['low']), q.mul(q.math('EXPONENT', q.math('DIVIDE', up, -.13)), light['band'])), q.ramp(x, -1.0, 1.0, *light['side']))
    lp = q.N.new('ShaderNodeLightPath'); see = q.math('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray']); m = q.N.new('ShaderNodeMixShader'); q.put(m.inputs[0], see); q.K.new(q.new('ShaderNodeBackground', Strength=L), m.inputs[1]); q.K.new(q.new('ShaderNodeBackground', Color=q.group(bpy.data.node_groups['天色'], 方向=D)), m.inputs[2]); o = q.N.new('ShaderNodeOutputWorld'); q.K.new(m.outputs[0], o.inputs[0])
def glow():
    """火和烧着的边往外晕一点光：只取自己发亮、比 .95 还亮的地方，糊三层叠上去。雾和白瓷不参加，所以不是全屏泛光。"""
    import bpy
    from nodes import Nodes
    s = bpy.context.scene; s.view_layers[0].use_pass_emit = True; t = bpy.data.node_groups.new('光晕', 'CompositorNodeTree'); t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); q = Nodes(t); r = q.N.new('CompositorNodeRLayers'); o = q.N.new('NodeGroupOutput')
    def each(op, a, b): x = q.N.new('ShaderNodeVectorMath'); x.operation = op; [q.put(x.inputs[i], v if hasattr(v, 'node') else (v,) * 3) for i, v in enumerate((a, b))]; return x.outputs[0]
    e = each('MINIMUM', each('MAXIMUM', each('SUBTRACT', r.outputs['Emission'], .95), 0.0), 5.0); out = r.outputs['Image']
    for w, a in ((2.2, .35), (9, .50), (30, .55)): px = q.N.new('CompositorNodeRelativeToPixel'); px.data_type, px.reference_dimension = 'FLOAT', 'X'; next(i for i in px.inputs if i.type == 'VALUE').default_value = 3 * w / 1344; b = q.N.new('CompositorNodeBlur'); q.K.new(r.outputs['Image'], px.inputs['Image']); q.K.new(next(o for o in px.outputs if o.type == 'VALUE'), b.inputs['Size']); q.K.new(e, b.inputs['Image']); out = each('ADD', out, each('MULTIPLY', b.outputs[0], a))          # 1344 宽时糊几个像素；图放大，光晕跟着放大
    q.K.new(out, o.inputs[0]); s.compositing_node_group = t; s.render.compositor_device = 'CPU'


if __name__ == '__main__': save(); print(FILE, os.path.getsize(FILE) >> 10, 'KB')
