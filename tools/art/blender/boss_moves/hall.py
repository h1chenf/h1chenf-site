"""白蜡双拱大殿的底图：把那条串烘好的轻量模型照它的着色器搬进 Cycles（光已经在贴图里，只发光不受光，地面带倒影）。
跑法：python hall.py 镜头x 宽(米) 出图宽 出图高 地面线 名字。一次出两张：名字_亮、名字_暗。"""
import sys, json, numpy as np, bpy, where
sys.path.insert(0, where.HERE); import stage as S
D = where.DATA + 'hall/'; J = json.load(open(where.HALL)); N = J['night']
DIST, CZ = 8.04, 1.426

def build(night):
    """night: 0 全亮，1 天光收掉只剩蜡烛。"""
    fog = N['fog'] if night else J['fog']; air = N['air'] if night else J['air']
    for m in list(bpy.data.materials):
        k = m.name.split('.')[0]
        if k not in ('图0', '图1', '条', '光柱', '火', '天', '光团', '冷雾', '烛晕', '线'): continue
        T = m.node_tree; T.nodes.clear(); nd = T.nodes.new; ln = T.links.new; out = nd('ShaderNodeOutputMaterial')
        cam = nd('ShaderNodeCameraData')
        def M(op, a, b=None, c=None):
            n = nd('ShaderNodeMath'); n.operation = op
            for i, v in enumerate((a, b, c)):
                if v is None: continue
                if isinstance(v, (int, float)): n.inputs[i].default_value = v
                else: ln(v, n.inputs[i])
            return n.outputs[0]
        def V(op, a, b):
            n = nd('ShaderNodeVectorMath'); n.operation = op
            for i, v in enumerate((a, b)):
                if isinstance(v, (tuple, list)): n.inputs[i].default_value = v
                else: ln(v, n.inputs[i])
            return n.outputs[0]
        def mix(f, a, b):
            n = nd('ShaderNodeMix'); n.data_type = 'RGBA'; n.clamp_result = False
            for s, v in ((n.inputs[0], f), (n.inputs[6], a), (n.inputs[7], b)):
                if isinstance(v, (int, float)): s.default_value = v
                elif isinstance(v, (tuple, list)): s.default_value = (*v[:3], 1)
                else: ln(v, s)
            return n.outputs[2]
        haze = M('SUBTRACT', 1., M('POWER', 2., M('MULTIPLY', M('MAXIMUM', M('SUBTRACT', cam.outputs['View Distance'], J['fog_start']), 0.), -1. / J['fog_half'])))
        def emit(c, a=None):
            e = nd('ShaderNodeEmission'); ln(c, e.inputs[0]) if not isinstance(c, (tuple, list)) else setattr(e.inputs[0], 'default_value', (*c, 1))
            if a is None: return e.outputs[0]
            t = nd('ShaderNodeBsdfTransparent'); x = nd('ShaderNodeMixShader'); ln(a, x.inputs[0]); ln(t.outputs[0], x.inputs[1]); ln(e.outputs[0], x.inputs[2]); return x.outputs[0]
        def tint(c, uv):
            if not night: return c
            s = nd('ShaderNodeSeparateXYZ'); ln(uv, s.inputs[0]); w = [nd('ShaderNodeCombineXYZ') for _ in range(2)]
            a = V('MULTIPLY', tuple(N['cool']), gray(s.outputs[0])); b = V('MULTIPLY', tuple(N['warm']), gray(M('SUBTRACT', 1., s.outputs[1]))); return V('MULTIPLY', c, V('ADD', a, b))
        def gray(v): n = nd('ShaderNodeCombineXYZ'); [ln(v, n.inputs[i]) for i in range(3)]; return n.outputs[0]
        def srgb(c):
            n = nd('ShaderNodeSeparateXYZ'); ln(c, n.inputs[0]); o = nd('ShaderNodeCombineXYZ')
            for i in range(3): ln(M('POWER', M('DIVIDE', M('ADD', n.outputs[i], .055), 1.055), 2.4), o.inputs[i])
            return o.outputs[0]
        if k in ('图0', '图1'):
            im = nd('ShaderNodeTexImage'); im.image = bpy.data.images.load(D + k + '.png', check_existing=True); c = im.outputs[0]
            if night:
                q = nd('ShaderNodeTexImage'); q.image = bpy.data.images.load(D + k + '暗.png', check_existing=True); q.image.colorspace_settings.name = 'Non-Color'
                c = V('MULTIPLY', c, V('MULTIPLY', V('MULTIPLY', q.outputs[0], q.outputs[0]), (N['top'],) * 3))
            info = nd('ShaderNodeObjectInfo'); c = V('MULTIPLY', c, gray(M('ADD', 1., M('MULTIPLY', info.outputs['Object Index'], J['room']['地_'] - 1.))))       # 地面存的时候除过 2.2
            e = emit(mix(haze, c, fog)); g1 = nd('ShaderNodeBsdfGlossy'); g1.inputs['Roughness'].default_value = .02; g2 = nd('ShaderNodeBsdfGlossy'); g2.inputs['Roughness'].default_value = .16
            f = nd('ShaderNodeFresnel'); f.inputs[0].default_value = 1.5; x = nd('ShaderNodeMixShader'); y = nd('ShaderNodeMixShader')
            ln(M('MULTIPLY', M('MULTIPLY', f.outputs[0], info.outputs['Object Index']), .62), x.inputs[0]); ln(e, x.inputs[1]); ln(g2.outputs[0], x.inputs[2])
            ln(M('MULTIPLY', M('MULTIPLY', f.outputs[0], info.outputs['Object Index']), .42), y.inputs[0]); ln(x.outputs[0], y.inputs[1]); ln(g1.outputs[0], y.inputs[2]); r = y.outputs[0]
        elif k in ('条', '线'):
            v = nd('ShaderNodeVertexColor'); v.layer_name = 'Color'; uv = nd('ShaderNodeUVMap'); c = srgb(V('MULTIPLY', v.outputs[0], (J['bar_room'] if k == '条' else 1.,) * 3))
            if k == '条': c = tint(c, uv.outputs[0])
            elif night: c = V('MULTIPLY', c, (.30, .31, .34))
            r = emit(mix(haze, c, fog))
        elif k == '火': r = emit((1., .72, .30))
        elif k == '天': r = emit(mix(haze, N['sky'] if night else (1.6, 1.615, 1.645), fog))
        else:
            v = nd('ShaderNodeVertexColor'); v.layer_name = 'Color'; s = nd('ShaderNodeSeparateXYZ'); ln(v.outputs[0], s.inputs[0]); a = M('MINIMUM', M('DIVIDE', s.outputs[0], .6), 1.); r = emit(tuple(air[k]), a)
        ln(r, out.inputs[0])

def shot(cx, wm, W, H, gy, name, spp=24):
    sc = S.reset(W, H, spp); bpy.ops.import_scene.gltf(filepath=D + '白蜡双拱大殿_轻量.glb')
    for o in bpy.data.objects:
        if o.type == 'MESH': o.pass_index = 1 if o.name.startswith('地_') or o.name.startswith('矮台') else 0
    ppm = W / wm; hor = gy * H - CZ * ppm; S.camera((cx, -DIST, CZ), (cx, 0, CZ), lens=36 * DIST / wm, shift=(0, (hor - H / 2) / W)); sc.render.film_transparent = False
    sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 24; sc.cycles.glossy_bounces = 1; sc.cycles.diffuse_bounces = 0
    for night, t in ((0, '亮'), (1, '暗')):
        build(night); S.world(tuple(N['fog'] if night else J['fog']), 1.); S.render(D + f'{name}_{t}.png')

if __name__ == '__main__': a = sys.argv; shot(float(a[1]), float(a[2]), int(a[3]), int(a[4]), float(a[5]), a[6], int(a[7]) if len(a) > 7 else 24)
