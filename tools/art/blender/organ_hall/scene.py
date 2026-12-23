"""材质、灯光、雾、镜头，把各处的件搭进 Blender。画风还没定，这里只做到分得清：石头、灯骨、灯罩纸、银、蜡。
深浅按 docs/08 的 0–10 明度标尺写，要改颜色只改 MATS。
用法：[HALL_TONE=全白] scene.py 图.png [宽] [采样] [只要哪些件,逗号隔开|全] [x0,y0,x1,y1]
最后一项是只渲图上的一块，按 1344×768 的像素写；宽是整张图的宽，所以放大看局部时把宽写大。"""
import math, os, sys, time, numpy as np
import plan as p, kit as k
from kit import A
import bpy, look, stage_view as v
look.GLOW['much'] = 0                            # 晕光是裁缝戏台用的，这座殿不加
COOL, NEUT, WARM, WAX = (.972, .984, 1.065), (1, 1, 1), (1.04, .996, .962), (1.020, .996, .985)              # 偏一点点蓝紫，照概念图量的：红绿几乎一样多，蓝多半成
SKY = (.925, .980, 1.12)
# 名字: (明度, 偏色, 粗糙, 金属, 自发光倍数)
MATS = dict(石=(7.35, COOL, .62, 0, .12), 石阶=(8.2, COOL, .34, 0, 0), 骨=(6.8, COOL, .5, 0, .10), 纸=(7.8, COOL, .85, 0, .22), 银=(6.2, (.978, .985, 1.05), .30, .8, 0), 银线=(6.6, NEUT, .3, .6, 0), 窗棂=(6.5, COOL, .5, .2, 0), 窗光=(8.55, SKY, .9, 0, 1.0), 暗=(6.0, COOL, .9, 0, 0), 缝=(5.7, COOL, .8, 0, 0),
            地深=(6.5, (.945, .975, 1.11), .14, 0, 0), 地浅=(8.0, COOL, .16, 0, 0), 管=(7.4, (.972, .985, 1.06), .20, .9, 0), 管口=(1.6, COOL, .7, 0, 0), 管后=(2.6, COOL, .9, 0, 0), 架=(7.4, COOL, .5, 0, 0), 门=(3.6, (.955, .975, 1.085), .55, 0, 0), 龛=(6.9, COOL, .7, 0, 0),
            蜡=(7.9, WAX, .38, 0, 0), 烛=(7.7, WARM, .42, 0, 0), 芯=(1.0, NEUT, .9, 0, 0), 火=(9.7, (1.14, .98, .80), .5, 0, 1.0), 丝=(8.9, (.97, 1, 1.05), .22, .5, .65), 针=(5.0, NEUT, .22, .9, 0), 主角=(.5, NEUT, .8, 0, 0))
GRAIN = {n: ([((.8, .8, .22), .90, 1.07), ((5, 5, 1.4), .95, 1.04)], .06, 0) for n in ('石', '骨', '架', '龛')} | {'石阶': ([((.7, .7, .7), .93, 1.05)], .08, 0), '地深': ([((.55, 1.5, .5), .86, 1.14), ((3, 7, 3), .94, 1.06)], .05, 0), '地浅': ([((.55, 1.5, .5), .90, 1.05), ((3, 7, 3), .96, 1.03)], .05, 0), '纸': ([((1.2, 1.2, .2), .94, 1.05)], 0, 0), '管': ([((2.2, 2.2, .35), .88, 1.08)], .08, 0), '蜡': ([((1.1, 1.1, .35), .955, 1.03)], .08, 0)}
FOG = dict(color=(8.25, (.965, .984, 1.075)), start=20.0, half=24.0)
# 亮度有两档：默认压暗一档，人和出招的亮光都看得清；环境变量 HALL_TONE=全白 换成接近概念图的白
WHITE = dict(石=9.2, 石阶=9.3, 骨=8.6, 纸=9.3, 架=8.9, 龛=8.5, 门=6.0, 管=8.2, 蜡=9.05, 烛=8.95, 地深=7.6, 地浅=9.3, 暗=7.6, 缝=7.0, 窗棂=7.0, 银=7.4, 窗光=9.6)
if os.environ.get('HALL_TONE') == '全白': MATS |= {n: (x, *MATS[n][1:]) for n, x in WHITE.items()}; FOG |= dict(color=(9.4, (.970, .982, 1.07)), start=11.0, half=34.0)


def camera(name='主镜头'):
    c = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 36; c.lens = p.F / p.W * 36; c.clip_end = 250; o.location = p.CAM; o.rotation_euler = (math.pi / 2 + p.PITCH, 0, 0); return o


def materials():
    look.MATS.clear(); look.MATS.update(MATS); look.GRAIN.clear(); look.GRAIN.update(GRAIN); m = look.materials()
    b = next(x for x in m['窗光'].node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); [m['窗光'].node_tree.links.remove(q) for q in list(b.inputs['Base Color'].links)]; b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0
    for n in ('蜡', '烛'): b = next(x for x in m[n].node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Subsurface Weight'].default_value = .22; b.inputs['Subsurface Radius'].default_value = (1, .80, .60); b.inputs['Subsurface Scale'].default_value = .10
    x = next(q for q in m['火'].node_tree.nodes if q.type == 'MIX'); x.inputs[6].default_value, x.inputs[7].default_value = (1, .94, .78, 1), (1, .66, .30, 1)                  # 火：芯子是暖白，边上才发橙，照概念图压着暖色
    veins(m['地深'], .55, .020, 1.12, .035); veins(m['地浅'], .50, .022, .90, .025); veins(m['石阶'], .60, .016, .93, .02); m['光柱'] = shaft_material(); return m


def veins(ma, scale, width, k_, vary):
    """大理石的纹：一道道细线，每块砖各走各的，砖与砖之间深浅也差一点点。k_：线上乘几。"""
    N, K = ma.node_tree.nodes, ma.node_tree.links; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); src = b.inputs['Base Color'].links[0].from_socket; g = N.new('ShaderNodeNewGeometry').outputs['Random Per Island']; co = N.new('ShaderNodeTexCoord').outputs['Object']
    def math_(op, a, b_=0.0): n = N.new('ShaderNodeMath'); n.operation = op; [K.new(q, n.inputs[i]) if hasattr(q, 'links') else setattr(n.inputs[i], 'default_value', q) for i, q in enumerate((a, b_))]; return n.outputs[0]
    def map_(x, a, b_, c, d): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; [setattr(n.inputs[i], 'default_value', q) for i, q in ((1, a), (2, b_), (3, c), (4, d))]; K.new(x, n.inputs[0]); return n.outputs[0]
    v3 = N.new('ShaderNodeCombineXYZ'); [K.new(math_('MULTIPLY', g, q), v3.inputs[i]) for i, q in enumerate((97.0, 61.0, 43.0))]; ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; K.new(co, ad.inputs[0]); K.new(v3.outputs[0], ad.inputs[1]); fac = None
    for s, w, e in ((scale, width, 1.0), (scale * 2.7, width * .8, .5)):                             # 一层大的，一层细的岔出来
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = 5; n.inputs['Roughness'].default_value = .52; n.inputs['Distortion'].default_value = 1.4; K.new(ad.outputs[0], n.inputs['Vector']); x = map_(math_('ABSOLUTE', math_('SUBTRACT', n.outputs[0], .5)), 0, w, 1 + (k_ - 1) * e, 1); fac = x if fac is None else math_('MULTIPLY', fac, x)
    fac = math_('MULTIPLY', fac, map_(g, 0, 1, 1 - vary, 1 + vary)); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; K.new(src, x.inputs[6]); K.new(fac, x.inputs[7]); K.new(x.outputs[2], b.inputs['Base Color'])


def shaft_material(name='光柱', k_=.46):
    """光柱：薄薄一层，顶点色有多亮就加多少光，不挡后头的东西。"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; N.clear(); a = N.new('ShaderNodeVertexColor'); a.layer_name = 'tone'; f = N.new('ShaderNodeMath'); f.operation = 'MULTIPLY'; f.inputs[1].default_value = k_ / k.TONE_K; K.new(a.outputs['Color'], f.inputs[0]); t = N.new('ShaderNodeBsdfTransparent'); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*look.tint(9.3, SKY), 1); x = N.new('ShaderNodeMixShader'); K.new(f.outputs[0], x.inputs[0]); K.new(t.outputs[0], x.inputs[1]); K.new(e.outputs[0], x.inputs[2]); o = N.new('ShaderNodeOutputMaterial'); K.new(x.outputs[0], o.inputs[0]); return m


def rect_light(n, loc, at, sx, sy, power, col=(1, 1, 1), spread=170, glossy=True):
    o = v.area(loc, at, sx, power, col, n); o.data.shape = 'RECTANGLE'; o.data.size_y = sy; o.data.spread = math.radians(spread); o.visible_glossy = glossy; o.visible_camera = False; return o


def shine_on(light, names, rest=False):
    """这盏灯只照名字这样开头的东西；rest=True 反过来，照剩下的。"""
    c = bpy.data.collections.new('只照这些_' + light.name); [c.objects.link(o) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(names) != rest]; light.light_linking.receiver_collection = c


def lights(e=1.0):
    """光从高处的长窗和顶上的圆孔下来，左边比右边强，形体才有明暗两面；祭台、台阶、两角各补一点，免得发脏。"""
    cold, white, warm = (.915, .938, 1.0), (.985, .982, 1.0), (1, .84, .64); v.sky(.88 * e, (.955, .960, 1))
    for b in p.bays():
        o, z = b.o, 20.0
        if b.kind == '直' and o[1] < 0: continue
        w = (2600 if b.kind == '直' else 2300) * (.50 if o[0] < 0 else .26) * (.36 if o[1] < 9 else 1); c = b.o + b.ey * .3; rect_light('窗光_%d_%d' % (round(o[0]), round(o[1])), (c[0], c[1], z), (0, 13.0, 5.0), 3.6, 17, w * e, cold, 150, True)
    rect_light('圆孔光', (0, p.YC, 41.2), (0, 17.5, 10), 3.6, 3.6, 330 * e, white, 60, False)
    rect_light('正面补光', (-9, -7, 21), (0, 18, 15), 7, 7, 230 * e, white, 75, False)
    rect_light('祭台补光', (-2.5, 3.0, 10.5), (0, 16.5, 3.5), 5, 3, 130 * e, white, 80, False)
    o = rect_light('管子的高光', (-7, -13, 20), (0, 18, 20), 5, 26, 2400 * e, white, 170, True); o.visible_diffuse = False; shine_on(o, ('琴', '吊灯', '祭台', '塔尖'))                      # 只在银管和琴上的蜡上映出一条亮边，不照地砖，不然砖缝会闪白线
    for q, n in ((-1, '左'), (1, '右')):                                                             # 殿心两盏分开照：墙和柱子那盏往里挪，近处的柱子暗一点、远处亮，才显得深；琴和蜡那盏留在前头
        shine_on(rect_light('墙柱补光_' + n, (0, 8.5, 13), (q * 19, 19, 14), 9, 9, (1400 if q < 0 else 1080) * e, white, 130, False), p.HALL)
        shine_on(rect_light('琴前补光_' + n, (0, 3.5, 13), (q * 19, 13, 14), 9, 9, (1500 if q < 0 else 1150) * e, white, 130, False), p.HALL, True)
    rect_light('殿心补光_上', (0, 3.5, 19), (0, 17, 42), 9, 9, 700 * e, white, 130, False)                                        # 把穹顶托亮，不然发灰
    rect_light('地面补光', (0, -6, 16), (0, 2, 0), 8, 5, 240 * e, white, 100, False)
    for q in (-1, 1): rect_light('墙角补光_' + ('左' if q < 0 else '右'), (q * 4.5, -5.5, 7.5), (q * 10.5, 3.2, 2.2), 3, 3, (140 if q < 0 else 110) * e, white, 80, False)
    def dot(n, loc, w, r=.12): l = bpy.data.lights.new(n, 'POINT'); l.energy = w * e; l.color = warm; l.shadow_soft_size = r; l.use_shadow = False; o = bpy.data.objects.new(n, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.visible_glossy = False
    dot('针眼里的火', (0, 15.7, 6.0), 60); [dot('墙角烛光_%d' % i, q, 9, .5) for i, q in enumerate(((-9.4, 1.6, 2.6), (-11.0, 2.6, 4.6), (9.4, 1.6, 2.4), (11.0, 2.8, 4.2)))]; [dot('台上烛光_%d' % i, (q * 8.0, 13.4, 3.6), 16, .5) for i, q in enumerate((-1, 1))]


def add(P, mats, only=None):
    n = 0
    for name, (L, at) in P.items():
        if only and not any(name.startswith(x) for x in only): continue
        for m, ma in L:
            sm = 60 if ma in ('蜡', '烛', '火') else 35; me = k.to_mesh(f'{name}_{ma}', m, 180 if ma in ('蜡', '烛') else sm); me.materials.append(mats[ma]); n += len(me.polygons) * len(at)
            for i, (B, o) in enumerate(at):
                from mathutils import Matrix
                q = bpy.data.objects.new(f'{name}_{ma}' + (f'_{i + 1}' if len(at) > 1 else ''), me); bpy.context.scene.collection.objects.link(q); T = np.eye(4); T[:3, :3] = B; T[:3, 3] = o; q.matrix_world = Matrix(T.tolist())
                if ma == '光柱': q.visible_shadow = q.visible_diffuse = q.visible_glossy = False
    return n


def everything():
    import nave
    P = nave.parts()
    for n in ('organ', 'melt', 'props'):
        try: P |= __import__(n).parts()
        except ModuleNotFoundError as e:
            if e.name != n: raise
    return P


def setup(only=None, fog=True, e=1.0):
    import bake
    if os.environ.get('HALL_TONE') == '全白': e *= 1.30
    t = time.time(); s = v.reset(); s.cycles.max_bounces = 6; s.cycles.diffuse_bounces = 3; s.cycles.glossy_bounces = 2; s.cycles.transmission_bounces = 2; s.cycles.transparent_max_bounces = 12; s.cycles.min_transparent_bounces = 12; s.render.use_persistent_data = False
    ma = materials(); P = everything(); P = {n: q for n, q in P.items() if not only or any(n.startswith(x) for x in only)}; n = add(bake.apply(bake.refine(P)), ma); lights(e)
    if fog: look.FOG.update(FOG); look.fog()
    print('搭好', n, '面', round(time.time() - t, 1), 's', flush=True); return ma


if __name__ == '__main__':
    a = sys.argv[1:]; out = a[0]; w = int(a[1]) if len(a) > 1 else 672; spp = int(a[2]) if len(a) > 2 else 16; only = None if len(a) < 4 or a[3] == '全' else a[3].split(',')
    setup(only); r = bpy.context.scene.render
    if len(a) > 4: x0, y0, x1, y1 = map(float, a[4].split(',')); r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / p.W, x1 / p.W, 1 - y1 / p.H, 1 - y0 / p.H
    v.shot(out, camera(), w, round(w * p.H / p.W), spp)
