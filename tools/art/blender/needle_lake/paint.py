"""材质。每样东西什么颜色、多糙，都在这儿改。明度按 docs/08 的 0–10 写。"""
import math, numpy as np
import bpy
import plan as p, air, water
from nodes import Nodes, tint
HALO = tuple(.92 * c for c in (.70, .87, 1.0))          # 针尖光晕的颜色
STONE, COLD, PEARL = (1.0, 1.0, .985), (.88, .98, 1.18), (1.0, .998, 1.0)


def flat(n, V, h, rough, lo=.8, hi=1.15, scale=1.0, bump=0.0, stretch=(1, 1, 1), streak=0.0):
    """底色乘一层大小两重的花，再乘顶点色。streak：雨水和潮气往下淌的印子。"""
    q = Nodes(bpy.data.materials.new(n)); co = q.pos(); f = q.ramp(q.add(q.mul(q.noise(co, scale, stretch=stretch), .6), q.mul(q.noise(co, scale * 5.1, 5, .62, stretch), .4)), .30, .70, lo, hi)
    if streak: f = q.mul(f, q.ramp(q.noise(co, scale * 1.6, 5, .6, (1, 1, .12)), .35, .62, 1 - streak, 1.05))
    q.set(Base_Color=q.mix(1.0, tint(V, h), q.grey(q.mul(f, q.attr('tone'))), 'MULTIPLY'), Roughness=rough)
    if bump: q.set(Normal=q.new('ShaderNodeBump', Strength=.8, Distance=bump, Height=q.add(q.mul(q.noise(co, scale * 1.7, 7, .66, stretch), .7), q.mul(q.noise(co, scale * 7, 4, .6, stretch), .3))))
    return q


def needle():
    """白针：珠白，缝里发灰紫，棱上反着冷光；越往下自己越亮，最后一截全白。水里的倒影再提一点，图上那条就是亮的。"""
    q = flat('白针', 7.9, PEARL, .22, .80, 1.10, .7, .06, (1, 1, .35)); P = q.pos(); z = q.split(P)[2]; v = q.noise(P, .55, 4, .6, (1, 1, .3)); col = q.b.inputs['Base Color'].links[0].from_socket; col = q.mix(1.0, col, q.mix(q.ramp(v, .35, .65), (.99, .955, 1.035), (1.02, 1.015, .945)), 'MULTIPLY'); q.set(Base_Color=col, Subsurface_Weight=.25, Subsurface_Scale=.25, Specular_IOR_Level=.8); q.b.inputs['Subsurface Radius'].default_value = (1, .92, .9)
    e = q.add(q.mul(q.ramp(z, 7.5, .6), .62), q.mul(q.ramp(z, 3.6, .3), .75), .035, q.mul(q.new('ShaderNodeLightPath', 'Is Glossy Ray'), .20)); q.set(Emission_Color=q.mix(q.ramp(z, 1.0, 6.0), (.93, .97, 1.0), (.96, .94, 1.0)), Emission_Strength=e); return q.ma
def shell():
    """空壳：旧蜡，一片片往下淌过，裂纹和剥落的地方发黄发褐；眼窝和肚子里是褐的，不是死黑。"""
    q = flat('空壳', 7.9, (1.03, 1.0, .955), .24, .78, 1.10, 1.1, .030); co = q.pos(); w = q.ramp(q.math('ABSOLUTE', q.add(q.noise(co, 1.5, 5, .62, (1, 1, .55), 1.1), -.5)), .035, .0); stain = q.ramp(q.noise(co, 1.15, 6, .66, (1, 1, .6), .8), .56, .70); col = q.b.inputs['Base Color'].links[0].from_socket
    col = q.mix(q.add(q.mul(w, .34), q.mul(stain, .26)), col, tint(4.8, (1.12, 1.0, .80))); q.set(Base_Color=q.mix(1.0, col, q.mix(q.ramp(q.attr('tone'), .40, .92), (1.11, 1.0, .85), (1, 1, 1)), 'MULTIPLY'), Specular_IOR_Level=.7); return q.ma
def wax():
    """碎蜡：像敲碎的冰糖，边上透一点光。"""
    q = flat('碎蜡', 8.2, (1.03, 1.0, .96), .22, .74, 1.14, 1.6, .05); q.set(Subsurface_Weight=.35, Subsurface_Scale=.12, Specular_IOR_Level=.7); q.b.inputs['Subsurface Radius'].default_value = (1, .95, .9); return q.ma
def stone():
    """旧城的白石：一块块砌的，深浅不一，缝里黑；潮气往下淌出一道道印子。"""
    q = flat('白石', 6.6, STONE, .8, .72, 1.18, .45, .08, streak=.38); P = q.pos(); x, y, z = q.split(P); N = q.split(q.normal()); side = q.math('GREATER_THAN', q.math('ABSOLUTE', N[0]), .7); u = q.add(q.mul(y, side), q.mul(x, q.math('SUBTRACT', 1.0, side))); b = q.N.new('ShaderNodeTexBrick'); q.K.new(q.new('ShaderNodeCombineXYZ', i0=u, i1=z), b.inputs['Vector']); b.offset = .5
    for i, v in dict(Color1=(1.08,) * 3 + (1,), Color2=(.84,) * 3 + (1,), Mortar=(.70,) * 3 + (1,), Scale=1.0).items(): b.inputs[i].default_value = v
    for i, v in {'Mortar Size': .035, 'Mortar Smooth': .3, 'Brick Width': 1.15, 'Row Height': .52}.items(): b.inputs[i].default_value = v
    col = q.b.inputs['Base Color'].links[0].from_socket; q.set(Base_Color=q.mix(.8, col, b.outputs[0], 'MULTIPLY')); return q.ma
def lake():
    """黑水：几乎全黑，只剩倒影；冻在蜡皮里的涟漪和裂缝自己发一点白。"""
    ma = bpy.data.materials.new('湖面'); q = Nodes(ma); m = q.new('ShaderNodeMapping', props=dict(vector_type='TEXTURE'), i0=q.pos(), i1=(water.X0, water.Y0, 0), i3=(water.SIZE, water.SIZE, 1)); line = q.image(f'{p.WORK}/水_线.png', 'Non-Color', m, 'CLIP'); m2 = q.new('ShaderNodeMapping', props=dict(vector_type='TEXTURE'), i0=q.pos(), i1=(*water.NEAR[:2], 0), i3=(*water.NEAR[2:], 1)); crack = q.image(f'{p.WORK}/水_裂.png', 'Non-Color', m2, 'CLIP'); h = q.image(f'{p.WORK}/水_起伏.png', 'Non-Color', m, 'MIRROR'); q.set(Base_Color=(*tint(.55, (.55, .92, 1.7)), 1), Roughness=.045, IOR=1.95, Normal=q.new('ShaderNodeBump', Strength=1.0, Distance=.075, Height=h))
    x, y, _ = q.split(q.pos()); d = q.new('ShaderNodeVectorMath', 'Value', props=dict(operation='DISTANCE'), i0=q.pos(), i1=(p.axis(0), p.NY, 0)); a = q.add(q.mul(line, q.ramp(d, 0, 16, 1.35, .30)), q.mul(crack, .13))
    # 针尖那几张光晕是立着的薄片，插进水里会切出一道横线。水面这边照“视线穿过水面接着往下，打在那张薄片的哪一点”自己亮，两边就接上了
    e = q.N.new('ShaderNodeCombineXYZ'); e.name = e.label = '镜头在哪'; ex, ey, ez = q.split(e.outputs[0]); f = q.math('DIVIDE', q.math('SUBTRACT', GLOW, ey), q.math('MAXIMUM', q.math('SUBTRACT', y, ey), .5)); u = q.add(ex, q.mul(q.math('SUBTRACT', x, ex), f), -.1); v = q.add(ez, q.mul(ez, f, -1.0)); shine = q.mul(glow(u, v, q), q.math('LESS_THAN', y, GLOW))
    # 人身后那片水面浮着一层雾：黑影子站在黑水前头才看得见。人脚底下往前就没有了，还是他图上的黑水
    m, streak = haze(q); s = q.N.new('ShaderNodeMixShader'); o = next(n for n in q.N if n.type == 'OUTPUT_MATERIAL'); b = o.inputs[0].links[0].from_socket; q.put(s.inputs[0], m); q.K.new(b, s.inputs[1]); q.K.new(q.new('ShaderNodeEmission', Color=q.mix(q.ramp(y, 15, 71), tint(*MIST['near']), tint(*MIST['far'])), Strength=streak), s.inputs[2])
    for c, k in (((.80, .92, 1.0), a), (HALO, shine)): g = q.N.new('ShaderNodeAddShader'); q.K.new(s.outputs[0], g.inputs[0]); q.K.new(q.new('ShaderNodeEmission', Color=(*c, 1), Strength=k), g.inputs[1]); s = g          # 涟漪、裂纹、光晕都加在雾上头，从雾里透出来
    q.K.new(s.outputs[0], o.inputs[0]); return ma
def haze(q):
    """水面那层雾：（多厚，横着一道道的深浅）。"""
    P = q.pos(); y = q.split(P)[1]; m = q.mul(q.ramp(q.add(y, q.mul(q.add(q.noise(P, .30, 5, .6, (1, 2.0, 1)), -.5), 9.0)), *MIST['from_']), q.ramp(q.noise(P, .17, 6, .62, (.55, 2.4, 1), .6), .30, .64, *MIST['thick'])); return m, q.ramp(q.noise(P, .95, 5, .62, (.22, 1.9, 1), .5), .32, .68, .62, 1.38)
def haze_map():
    """把上面两样涂成颜色：红是多厚，绿是深浅的一半。view.py 水雾 用它俯拍一张给游戏。"""
    q = Nodes(bpy.data.materials.new('水雾')); m, k = haze(q); o = next(n for n in q.N if n.type == 'OUTPUT_MATERIAL'); q.K.new(q.new('ShaderNodeEmission', Color=q.new('ShaderNodeCombineColor', i0=m, i1=q.mul(k, .5), i2=0.0)), o.inputs[0]); return q.ma
GLOW = 19.35                                            # 针尖光晕那张薄片立在多深（针跟前二十五厘米）
MIST = dict(from_=(-4.2, 5.5), thick=(.30, .88), near=(3.0, (.72, .95, 1.33)), far=(2.4, (.68, .94, 1.38)))          # 水面的雾：从哪淡入到哪、多厚、近处和远处多亮什么色
def glow(u, v, ops=np):
    """针尖四周的光晕，离针尖横着 u 米、竖着 v 米的地方有多亮。薄片（view.cards）和水面（lake）用同一个式子。"""
    if ops is np: P, E, A, H = np.power, np.exp, np.abs, lambda a, b: np.hypot(a, b); mx = np.maximum
    else: P = lambda a, b: ops.math('POWER', a, b); E = lambda a: ops.math('EXPONENT', a); A = lambda a: ops.math('ABSOLUTE', a); H = lambda a, b: ops.math('SQRT', ops.add(ops.mul(a, a), ops.mul(b, b))); mx = lambda a, b: ops.math('MAXIMUM', a, b)
    add = (lambda *a: sum(a)) if ops is np else ops.add; mul = (lambda *a: math.prod(a)) if ops is np else ops.mul
    r = mx(add(1.0, mul(H(mul(u, 1 / 7.5), mul(add(v, -.5), 1 / 4.2)), -1.0)), 0.0); a = mul(u, 1 / 7.2); b = mul(add(v, -.02), 1 / .77)
    return add(mul(P(r, 3.2), .26), mul(P(r, 12.0), .8), mul(E(mul(a, a, -1.0)), E(mul(b, b, -1.0)), .10))
def halo(n, col, e):
    """光晕、薄雾：对着镜头的薄片，顶点色存浓淡。add：只加亮不挡后头。"""
    ma = bpy.data.materials.new(n); q = Nodes(ma); q.N.clear(); a = q.attr('tone'); o = q.N.new('ShaderNodeOutputMaterial')
    if n in ('光晕', '冷晕'): s = q.N.new('ShaderNodeAddShader'); q.K.new(q.new('ShaderNodeEmission', Color=(*col, 1), Strength=q.mul(a, e)), s.inputs[0]); q.K.new(q.new('ShaderNodeBsdfTransparent'), s.inputs[1])
    else: s = q.N.new('ShaderNodeMixShader'); q.put(s.inputs[0], a); q.K.new(q.new('ShaderNodeBsdfTransparent'), s.inputs[1]); q.K.new(q.new('ShaderNodeEmission', Color=(*col, 1), Strength=e), s.inputs[2])
    q.K.new(s.outputs[0], o.inputs[0]); return ma


def materials(fog=True):
    """fog=False：不套雾。烘光用，雾在游戏里现算。"""
    air.groups(); M = dict(白针=needle(), 空壳=shell(), 碎蜡=wax(), 白石=stone(), 岩=flat('岩', 3.5, COLD, .50, .55, 1.35, 1.1, .34, (1, 1, .45)).ma, 岸=flat('岸', 3.6, STONE, .85, .6, 1.3, .3, .30).ma, 湖面=lake(), 主角=Nodes(bpy.data.materials.new('主角')).set(Base_Color=(*tint(.5), 1), Roughness=.8).ma)
    [air.fog(m) for n, m in M.items() if fog and n != '主角']; M.update(光晕=halo('光晕', HALO, 1.0), 冷晕=halo('冷晕', (.40, .67, 1.0), 1.0), 薄雾=halo('薄雾', tint(2.8, (.66, .93, 1.42)), 1.0)); return M
WHICH = {'白针': '白针', '大空壳_左': '空壳', '大空壳_右': '空壳', '小空壳': '空壳', '碎蜡礁': '碎蜡', '岸边碎块': '碎蜡', '旧城_房': '白石', '旧城_塔': '白石', '旧城_柱': '白石', '岸': '岸', '穹顶': '岩', '石钟乳': '岩', '岩幕': '岩', '石柱': '岩'}
