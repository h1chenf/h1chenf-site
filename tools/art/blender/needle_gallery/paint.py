"""材质、灯、雾。深浅按 docs/08 的 0–10 明度标尺写：改颜色只改 MATS，改雾只改 FOG。
明度照概念图一块块对的：天 7.5 到 8.7，地 7.2，柱子 5，拱顶 3，蜡 7.4。
光只有一处：外头那片银灰的风暴云。两边敞着，所以柱子朝外的一面亮、朝里的一面暗，拱顶最暗；地磨得亮，把天和柱子都映出来。
唯一的暖色是吊灯上几点烛火。"""
import math
import os

import numpy as np
import bpy

import plan as p
import kit as k
import weather
COOL, NEUT, WAX, IVORY = (.97, .99, 1.05), (1, 1, 1), (1.085, 1.0, .885), (1.070, 1.0, .885)
# 名字: (明度, 偏色, 粗糙, 金属, 自发光)
MATS = dict(石=(7.5, (.995, 1.0, 1.015), .50, 0, 0), 暗=(4.0, COOL, .8, 0, 0), 凹=(6.2, (.99, 1.0, 1.02), .6, 0, 0), 花格=(7.3, (.985, 1.0, 1.030), .30, .50, 0), 拱面=(3.7, COOL, .85, 0, 0), 顶花=(5.6, (.985, 1.0, 1.030), .5, 0, 0), 肋=(5.8, (.99, 1.0, 1.02), .55, 0, 0),
            地=(9.0, (.985, 1.0, 1.030), .10, 0, .13), 钢=(9.3, (.985, 1.0, 1.030), .22, .25, .22), 银枝=(9.5, (.975, 1.0, 1.045), .22, .20, .25), 旧铁=(8.0, (.99, 1.0, 1.02), .30, .30, .08), 灰线=(4.4, COOL, .6, 0, 0), 黑线轴=(2.3, COOL, .42, 0, 0), 线轴线=(9.2, (.995, 1.0, 1.015), .34, 0, .08), 牙白=(8.9, IVORY, .40, 0, 0), 白线=(8.4, NEUT, .5, 0, 0), 黑线=(1.9, COOL, .55, 0, 0),
            坠子=(8.2, (.985, 1.0, 1.030), .12, .30, 0), 蜡=(8.7, WAX, .24, 0, .05), 火=(9.85, (1.12, .99, .80), .5, 0, 1.0), 碎屑=(9.2, NEUT, .6, 0, .35), 主角=(.5, NEUT, .8, 0, 0))
FOG = dict(color=(8.05, (.940, 1.0, 1.150)), start=24.0, scale=46.0, power=1.6)                    # 雾：颜色、从几米开始、多远浓起来、起得多陡
SKY = 1.62                                                                                      # 天当光源时的倍数
KNEE, TOP = 8.3, 8.8                                                                             # 比 KNEE 亮的慢慢收住，到不了 TOP：再亮的留给火和招式（规范 7.4 第 4 条）
FROM, FAR_SIDE = (.30, .80, .52), .40                                                            # 天光从哪边来得多；背着那边剩几成
SHADE, WAX_SHADE = np.array([.93, .98, 1.10]), np.array([1.10, 1.0, .82])                         # 缝里往这个颜色偏：石头偏冷，蜡透着光，偏暖


def lin(V):
    return float(weather.lin(V))


def shoulder(C):
    """把太亮的收住。C：(..., 3) 线性颜色。做细版在合成里做同一件事（fog）。"""
    a, b = lin(KNEE), lin(TOP)
    L = C @ np.array([.2126, .7152, .0722], C.dtype)
    return C * (np.where(L > a, a + (b - a) * (1 - np.exp(-(np.maximum(L, a) - a) / (b - a))), L) / np.maximum(L, 1e-6))[..., None].astype(C.dtype)


def tint(V, h=NEUT):
    h = np.array(h, float)
    h = h / (h @ [.2126, .7152, .0722])
    return tuple(float(x) for x in np.clip(h * lin(V), 0, 1))


def node(N, K, t, a=(), **kw):
    """建一个节点；a：依次接到输入口上的东西（接口或数）。"""
    x = N.new(t)
    for i, j in kw.items():
        setattr(x, i, j)
    for i, q in enumerate(a):
        if q is None:
            continue
        if hasattr(q, 'node'):
            K.new(q, x.inputs[i])
        else:
            x.inputs[i].default_value = q
    return x


class Net:
    """一种材质的节点，几样常用的接法。"""

    def __init__(s, ma):
        s.N, s.K = ma.node_tree.nodes, ma.node_tree.links
        s.b = next(x for x in s.N if x.type == 'BSDF_PRINCIPLED')
        s.co = s.N.new('ShaderNodeTexCoord').outputs['Object']

    def __call__(s, t, *a, **kw):
        return node(s.N, s.K, t, a, **kw)

    def m(s, op, *a):
        return s('ShaderNodeMath', *a, operation=op).outputs[0]

    def noise(s, co, scale, detail=5, rough=.6, dist=0.0):
        q = s('ShaderNodeMapping', co)
        q.inputs['Scale'].default_value = scale
        x = s('ShaderNodeTexNoise')
        s.K.new(q.outputs[0], x.inputs['Vector'])
        for n, v in (('Scale', 1), ('Detail', detail), ('Roughness', rough), ('Distortion', dist)):
            x.inputs[n].default_value = v
        return x.outputs[0]

    def ramp(s, f, a, b, lo, hi):
        return s('ShaderNodeMapRange', f, a, b, lo, hi, interpolation_type='SMOOTHSTEP').outputs[0]

    def times(s, f, lo=(0, 0, 0), hi=(1, 1, 1)):
        """底色乘一层：f 从 0 到 1，对应 lo 到 hi。"""
        src = s.b.inputs['Base Color'].links[0].from_socket
        g = s.N.new('ShaderNodeMix')
        g.data_type = 'RGBA'
        s.K.new(f, g.inputs[0])
        g.inputs[6].default_value, g.inputs[7].default_value = (*lo, 1), (*hi, 1)
        x = s.N.new('ShaderNodeMix')
        x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'
        x.inputs[0].default_value = 1
        s.K.new(src, x.inputs[6])
        s.K.new(g.outputs[2], x.inputs[7])
        s.K.new(x.outputs[2], s.b.inputs['Base Color'])

    def bump(s, h, strength, dist):
        u = s('ShaderNodeBump')
        u.inputs['Strength'].default_value, u.inputs['Distance'].default_value = strength, dist
        s.K.new(h, u.inputs['Height'])
        old = s.b.inputs['Normal'].links
        if old:
            s.K.new(old[0].from_socket, u.inputs['Normal'])
        s.K.new(u.outputs[0], s.b.inputs['Normal'])


def base(name, V, h, rough, metal, emit):
    """底色乘上顶点色里存的深浅。"""
    ma = bpy.data.materials.new(name)
    ma.use_nodes = True
    N, K = ma.node_tree.nodes, ma.node_tree.links
    b = next(x for x in N if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = rough, metal
    a = N.new('ShaderNodeVertexColor')
    a.layer_name = 'tone'
    x = N.new('ShaderNodeMix')
    x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'
    x.inputs[0].default_value = 1
    c = tint(V, h)
    x.inputs[7].default_value = (*(min(1, q / k.TONE_K) for q in c), 1)
    K.new(a.outputs['Color'], x.inputs[6])
    K.new(x.outputs[2], b.inputs['Base Color'])
    if emit:
        b.inputs['Emission Strength'].default_value = emit
        K.new(x.outputs[2], b.inputs['Emission Color']) if name != '火' else None
        if name == '火':
            b.inputs['Emission Color'].default_value = (*c, 1)
    ma.diffuse_color = (*c, 1)
    return ma


def floor(q):
    """地：斜铺的大块淡白石板，磨得像镜子，沿边一道直的压边；石纹在每块里错开；缝是暗的一线。湿的地方更亮，倒影被细波竖着拉长。"""
    m = q.m
    s = q('ShaderNodeSeparateXYZ', q.co)
    x, y = s.outputs[0], s.outputs[1]
    r = 1 / math.sqrt(2)
    size = 1.42
    u = m('DIVIDE', m('MULTIPLY', m('ADD', x, y), r), size)
    v = m('DIVIDE', m('MULTIPLY', m('SUBTRACT', x, y), r), size)
    side = m('GREATER_THAN', m('ABSOLUTE', y), 2.55)                                              # 压边：靠栏杆两条，直着铺
    u2, v2 = m('DIVIDE', x, 1.75), m('DIVIDE', y, 5.1)
    pick = lambda a, b: m('ADD', m('MULTIPLY', a, m('SUBTRACT', 1.0, side)), m('MULTIPLY', b, side))
    U, V = pick(u, u2), pick(v, v2)
    edge = lambda a: m('SUBTRACT', .5, m('ABSOLUTE', m('SUBTRACT', m('FRACT', a), .5)))
    d1 = m('MINIMUM', m('MULTIPLY', edge(u), size), m('MULTIPLY', edge(v), size))
    d2 = m('MULTIPLY', edge(u2), 1.75)
    d = m('MINIMUM', pick(d1, d2), m('ABSOLUTE', m('SUBTRACT', m('ABSOLUTE', y), 2.55)))
    cell = q('ShaderNodeCombineXYZ', m('FLOOR', U), m('FLOOR', V), side).outputs[0]
    rnd = q('ShaderNodeTexWhiteNoise', cell, noise_dimensions='3D').outputs
    shift = q('ShaderNodeVectorMath', rnd['Color'], (13.0, 13.0, 13.0), operation='MULTIPLY').outputs[0]
    co = q('ShaderNodeVectorMath', q.co, shift, operation='ADD').outputs[0]
    cloud = q.noise(co, (.55, .9, 1), 6, .62, 1.4)
    q.times(q.ramp(cloud, .34, .66, 0, 1), (.80, .815, .85), (1.06, 1.06, 1.05))
    w = q.noise(co, (.8, 1.5, 1), 7, .62, 2.4)
    q.times(q.ramp(m('ABSOLUTE', m('SUBTRACT', w, .5)), 0, .020, 0, 1), (.74, .765, .82))         # 细的灰纹
    w2 = q.noise(co, (.45, .8, 1), 5, .6, 1.6)
    q.times(q.ramp(m('ABSOLUTE', m('SUBTRACT', w2, .52)), 0, .012, 0, 1), (.84, .86, .90))
    q.times(q.ramp(rnd['Value'], 0, 1, 0, 1), (.90, .905, .92), (1.05, 1.05, 1.045))
    q.times(q.ramp(d, .003, .010, 0, 1), (.42, .44, .50))
    wet = q.noise(q.co, (.32, .55, 1), 5, .62, .8)
    R = q.ramp(wet, .40, .62, .050, .16)
    q.K.new(m('ADD', R, m('MULTIPLY', q.ramp(d, .004, .016, 1, 0), .3)), q.b.inputs['Roughness'])
    q.bump(q.noise(q.co, (1.0, 5.0, 1), 3, .55, .3), .30, .004)
    q.b.inputs['IOR'].default_value = 2.1


def floor_tone(side):
    """地面的深浅用哪一份：侧面看时靠镜头那排藏了，脚下不留它们压出来的暗（depth.py）。"""
    next(x for x in bpy.data.materials['地'].node_tree.nodes if x.type == 'VERTEX_COLOR').layer_name = 'tone侧' if side else 'tone'


def materials(plain=False):
    out = {}
    for n, spec in MATS.items():
        ma = out[n] = base(n, *spec)
        if plain:
            continue
        q = Net(ma)
        b = q.b
        if n in ('石', '肋', '拱面', '凹', '顶花'):
            q.times(q.ramp(q.noise(q.co, (.9, .9, .25), 5), .34, .66, 0, 1), (.84, .85, .88), (1.06, 1.06, 1.05))
            q.times(q.ramp(q.noise(q.co, (7, 7, 1.2), 4), .3, .7, 0, 1), (.90, .905, .92), (1.04, 1.04, 1.04))
            q.bump(q.noise(q.co, (9, 9, 2.2), 4), .25, .012)
        if n in ('花格', '顶花'):
            q.times(q.ramp(q.noise(q.co, (3, 3, 3), 4), .3, .7, 0, 1), (.78, .79, .83), (1.06, 1.06, 1.05))
            q.K.new(q.ramp(q.noise(q.co, (14, 14, 14), 2), .35, .65, .22, .52), b.inputs['Roughness'])
        if n == '蜡':
            b.inputs['Subsurface Weight'].default_value, b.inputs['Subsurface Scale'].default_value = .35, .10
            b.inputs['Subsurface Radius'].default_value = (1, .80, .62)
            b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value = .5, .12
            q.bump(q.noise(q.co, (9, 9, 1.5), 4, .55, .5), .45, .030)                                # 顺着淌的方向一丝丝的
            q.bump(q.noise(q.co, (26, 26, 5.0), 3, .6, .6), .40, .012)
            q.times(q.ramp(q.noise(q.co, (5, 5, .9), 5, .6, .4), .30, .62, 0, 1), (.74, .73, .71), (1.05, 1.05, 1.05))
        if n in ('线轴线', '黑线轴'):                                                                          # 一道道缠着的线：绕着轴走，略略斜着，几道里有一道陷下去
            z = q('ShaderNodeSeparateXYZ', q.co).outputs[2]
            w = q.noise(q.co, (3, 3, 9), 3)
            z = q.m('ADD', z, q.m('MULTIPLY', w, .035))
            f = q.m('PINGPONG', q.m('MULTIPLY', z, 96.0), 1.0)
            q.times(q.ramp(f, .0, .75, 0, 1), (.66, .67, .70), (1.05, 1.05, 1.04))
            q.times(q.ramp(q.noise(q.co, (1.5, 1.5, 30), 3), .36, .60, 0, 1), (.74, .755, .80), (1.05, 1.05, 1.05))
            q.bump(f, .6, .005)
            b.inputs['Sheen Weight'].default_value = .25
            b.inputs['Anisotropic'].default_value = .6
        if n in ('钢', '银枝', '花格'):                                                                    # 四下都是白天，真反光照不出棱；一道道明暗按从镜头里看横着的方向画上去
            to = lambda v, t, kind: q('ShaderNodeVectorTransform', v, vector_type=kind, convert_from=t, convert_to='CAMERA').outputs[0]
            nn = q('ShaderNodeVectorMath', to(q.N.new('ShaderNodeNewGeometry').outputs['Normal'], 'WORLD', 'NORMAL'), operation='NORMALIZE').outputs[0]
            if n == '钢':                                                                          # 针：横着看，一道窄的亮线，边上压一道暗的
                axis = q.N.new('ShaderNodeAttribute')
                axis.attribute_name = '轴'
                side = q('ShaderNodeVectorMath', to(axis.outputs['Vector'], 'WORLD', 'VECTOR'), (0, 0, 1), operation='CROSS_PRODUCT').outputs[0]
                side = q('ShaderNodeVectorMath', side, operation='NORMALIZE').outputs[0]
                stop = [(-1, 5.0), (-.86, 6.4), (-.66, 5.9), (-.45, 4.0), (-.05, 3.6), (.22, 4.4), (.30, 9.3), (.50, 9.3), (.58, 5.0), (.80, 4.1), (1, 5.6)]
            else:                                                                                  # 枝：上头偏左一道亮，底下压暗；花格淡一些，只为看得出是圆的、不是剪纸
                side = tuple(k.unit(np.array([-.72, .70, 0] if n == '银枝' else [-.45, .85, 0])))
                stop = [(-1, 3.4), (-.35, 4.2), (.05, 5.6), (.34, 6.8), (.44, 9.5), (.62, 9.5), (.72, 7.4), (1, 7.6)] if n == '银枝' else [(-1, 5.0), (-.5, 5.9), (0, 7.2), (.40, 7.8), (.62, 9.3), (.85, 9.0), (1, 8.4)]
            f = q('ShaderNodeVectorMath', nn, side, operation='DOT_PRODUCT').outputs['Value']
            r = q('ShaderNodeValToRGB', q.m('MULTIPLY_ADD', f, .5, .5))
            e = r.color_ramp.elements
            while len(e) < len(stop):
                e.new(.5)
            for i, (d, v) in enumerate(stop):
                e[i].position = d / 2 + .5
            for i, (d, v) in enumerate(stop):
                c = lin(v) / lin(MATS[n][0])
                e[i].color = (c, c, c, 1)
            q.times(r.outputs[0])
        if n in ('钢', '旧铁'):
            q.times(q.ramp(q.noise(q.co, (5, 5, 5), 4), .3, .7, 0, 1), (.72, .73, .76), (1.05, 1.05, 1.05))
        if n == '地':
            floor(q)
        if n == '火':
            b.inputs['Base Color'].links and q.K.remove(b.inputs['Base Color'].links[0])
            b.inputs['Base Color'].default_value = (0, 0, 0, 1)
            lp = q.N.new('ShaderNodeLightPath').outputs['Is Glossy Ray']
            q.K.new(q('ShaderNodeMath', lp, 5.0, 1.0, operation='MULTIPLY_ADD').outputs[0], b.inputs['Emission Strength'])
        e = b.inputs['Emission Color'].links                                                       # 自发光跟着最后的底色走，不然画上去的明暗会被冲平
        if e and n != '火':
            q.K.new(b.inputs['Base Color'].links[0].from_socket, b.inputs['Emission Color'])
    return out


# ---------- 天和光 ----------
def sky_image():
    im = bpy.data.images.get('天')
    if im:
        return im
    if not os.path.exists(weather.FILE):
        weather.paint()
    C = np.load(weather.FILE)
    h, w = C.shape[:2]
    im = bpy.data.images.new('天', w, h, float_buffer=True, alpha=False)
    im.colorspace_settings.name = 'Linear Rec.709'
    im.pixels.foreach_set(np.concatenate([C, np.ones((h, w, 1), np.float32)], -1)[::-1].ravel())
    im.pack()
    return im


def sky_material():
    ma = bpy.data.materials.new('天')
    ma.use_nodes = True
    N, K = ma.node_tree.nodes, ma.node_tree.links
    N.clear()
    g = N.new('ShaderNodeNewGeometry')
    d = node(N, K, 'ShaderNodeVectorMath', (g.outputs['Position'],), operation='NORMALIZE').outputs[0]
    e = N.new('ShaderNodeTexEnvironment')
    e.image = sky_image()
    K.new(d, e.inputs[0])
    o = node(N, K, 'ShaderNodeEmission', (e.outputs[0],))
    K.new(o.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0])
    return ma


def world():
    """天当光源：颜色比看见的天淡（石头才是灰的，不是蓝的）；左后上方来得多，镜头这边来得少，柱子才是逆着光的。"""
    s = bpy.context.scene
    w = s.world = bpy.data.worlds.new('天')
    w.use_nodes = True
    N, K = w.node_tree.nodes, w.node_tree.links
    N.clear()
    d = N.new('ShaderNodeTexCoord').outputs['Generated']
    e = N.new('ShaderNodeTexEnvironment')
    e.image = sky_image()
    K.new(d, e.inputs[0])
    g = node(N, K, 'ShaderNodeRGBToBW', (e.outputs[0],)).outputs[0]
    x = N.new('ShaderNodeMix')
    x.data_type = 'RGBA'
    x.inputs[0].default_value = .62
    K.new(e.outputs[0], x.inputs[6])
    K.new(g, x.inputs[7])
    t = node(N, K, 'ShaderNodeVectorMath', (d, tuple(k.unit(np.array(FROM)))), operation='DOT_PRODUCT').outputs['Value']
    f = node(N, K, 'ShaderNodeMapRange', (t, -.65, .55, FAR_SIDE * SKY, 1.12 * SKY), interpolation_type='SMOOTHSTEP').outputs[0]
    b = node(N, K, 'ShaderNodeBackground', (x.outputs[2], f))
    K.new(b.outputs[0], N.new('ShaderNodeOutputWorld').inputs[0])


def area(name, loc, at, sx, sy, power, col=(1, 1, 1), spread=160, glossy=False):
    from mathutils import Vector
    l = bpy.data.lights.new(name, 'AREA')
    l.shape, l.size, l.size_y, l.energy, l.color, l.spread = 'RECTANGLE', sx, sy, power, col, math.radians(spread)
    o = bpy.data.objects.new(name, l)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = loc, (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera, o.visible_glossy = False, glossy
    return o


def lights(fires=()):
    """天光之外只补两处：每盏吊灯下一点暖光；尽头的雾里透过来的一片白。"""
    world()
    from mathutils import Vector
    l = bpy.data.lights.new('云缝里的光', 'SUN')
    l.energy, l.color, l.angle = 1.68, (.99, .995, 1.0), math.radians(20)
    o = bpy.data.objects.new(l.name, l)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector((-.22, -.80, -.62)).to_track_quat('-Z', 'Y').to_euler()
    if len(fires):
        F = np.asarray(fires, float)
        for x in np.unique(np.round(F[:, 0] / 3)):
            q = F[np.round(F[:, 0] / 3) == x].mean(0)
            l = bpy.data.lights.new(f'烛光_{int(x)}', 'POINT')
            l.energy, l.color, l.shadow_soft_size = 16, (1.0, .72, .46), .35
            o = bpy.data.objects.new(l.name, l)
            bpy.context.scene.collection.objects.link(o)
            o.location = (q[0], 0, q[2] + .35)
            o.visible_camera = o.visible_glossy = False


# ---------- 雾 ----------
def fog(on=True, glow=True):
    """雾做在合成里（按离镜头多远混一层淡灰），材质本身是干净的。背景的天单独一层，垫在最底下，不上雾。"""
    s = bpy.context.scene
    vl = s.view_layers['物']
    vl.use_pass_mist = True
    far = 120.0
    w = s.world.mist_settings
    w.start, w.depth, w.falloff = 0, far, 'LINEAR'
    s.render.film_transparent = True
    s.render.image_settings.color_mode = 'RGB'
    t = bpy.data.node_groups.new('雾', 'CompositorNodeTree')
    t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N, K = t.nodes, t.links
    r, y = N.new('CompositorNodeRLayers'), N.new('CompositorNodeRLayers')
    r.layer, y.layer = '物', '天'
    o = N.new('NodeGroupOutput')
    al = r.outputs['Alpha']

    def m(op, *a):
        return node(N, K, 'ShaderNodeMath', a, operation=op).outputs[0]

    def mix(f, a, b):
        x = N.new('ShaderNodeMix')
        x.data_type = 'RGBA'
        for i, q in ((0, f), (6, a), (7, b)):
            if hasattr(q, 'node'):
                K.new(q, x.inputs[i])
            else:
                x.inputs[i].default_value = q
        return x.outputs[2]
    d = m('MULTIPLY', m('DIVIDE', m('SUBTRACT', r.outputs['Mist'], m('SUBTRACT', 1.0, al)), m('MAXIMUM', al, .05)), far)
    f = m('SUBTRACT', 1.0, m('EXPONENT', m('MULTIPLY', m('POWER', m('DIVIDE', m('MAXIMUM', m('SUBTRACT', d, FOG['start']), 0.0), FOG['scale']), FOG['power']), -1.0)))
    col = (*tint(*FOG['color']), 1)
    res = mix(f, r.outputs['Image'], mix(al, (0, 0, 0, 1), col)) if on else r.outputs['Image']
    x = N.new('ShaderNodeMix')                                                                    # 底下垫天：物 + 天 × (1 − 不透明)
    x.data_type, x.blend_type = 'RGBA', 'ADD'
    x.inputs[0].default_value = 1
    K.new(res, x.inputs[6])
    K.new(mix(al, y.outputs['Image'], (0, 0, 0, 1)), x.inputs[7])
    res = x.outputs[2]
    L = N.new('CompositorNodeRGBToBW')                                                             # 太亮的收住（shoulder）；火比什么都暖，认得出来，不收
    K.new(res, L.inputs[0])
    L, S, a, b = L.outputs[0], N.new('CompositorNodeSeparateColor'), lin(KNEE), lin(TOP)
    K.new(res, S.inputs[0])
    over = m('MAXIMUM', m('SUBTRACT', L, a), 0.0)
    keep = m('DIVIDE', m('ADD', m('MINIMUM', L, a), m('MULTIPLY', m('SUBTRACT', 1.0, m('EXPONENT', m('DIVIDE', over, a - b))), b - a)), m('MAXIMUM', L, 1e-6))
    warm = m('GREATER_THAN', S.outputs['Red'], m('MULTIPLY', S.outputs['Blue'], 1.3))
    res = mix(m('MAXIMUM', keep, warm), (0, 0, 0, 1), res)
    if glow:
        g = N.new('CompositorNodeGlare')
        for n, q in (('Type', 'Bloom'), ('Threshold', .95), ('Smoothness', .3), ('Strength', .10), ('Size', .35)):
            g.inputs[n].default_value = q
        K.new(res, g.inputs['Image'])
        res = g.outputs['Image']
    K.new(res, o.inputs[0])
    s.compositing_node_group = t
    s.render.compositor_device = 'CPU'
