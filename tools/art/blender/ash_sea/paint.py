"""材质。每种东西什么颜色、多糙、积多厚的灰，都在这儿改。最外头都套着雾（air.py）。"""
import os, sys, numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tailor_stage'))
import bpy
import kit as k, plan as p
import air, ash
from nodes import Nodes, tint
W = p.WORK
WARM, COOL = (1.02, 1.0, .965), (.985, 1.0, 1.03)
#        明度  偏色            多糙 金属 花的深浅    花多大 积灰
MATS = dict(焦线=(1.5, WARM, .85, 0, .7, 1.4, 3.0, 0), 乌银=(4.6, COOL, .36, .75, .55, 1.25, 2.4, 0), 断口=(3.6, (1, 1, .985), .85, 0, .70, 1.3, 1.9, .5), 灰山=(7.2, WARM, .95, 0, .80, 1.1, .10, 0), 焦块=(1.45, (1, 1, 1), .50, 0, .55, 1.6, 4.0, .26), 巨针=(3.2, COOL, .55, .35, .6, 1.4, .9, .5), 碎碴=(4.0, WARM, .85, 0, .75, 1.2, 1.6, .85), 孤门=(3.6, WARM, .9, 0, .75, 1.2, .8, .75), 蜃楼=(3.2, COOL, 1, 0, .95, 1.05, .05, 0), 小凳和线轴=(1.9, WARM, .75, 0, .7, 1.4, 6.0, .25), 灰壳板=(5.0, COOL, .60, 0, .75, 1.2, 1.5, .85), 小针=(3.0, COOL, .45, .55, .6, 1.5, 3.0, 0))
BUMP = dict(灰壳板=.05, 焦块=.05, 碎碴=.12, 断口=.10, 孤门=.08, 巨针=.05)          # 坑洼有多深（米）


def flat(n, V, h=(1, 1, 1), rough=.8, metal=0.0, lo=.85, hi=1.12, scale=1.2, dust=0.0, bump=0.0, tone=True):
    """底色乘一层大小两重的花，再乘顶点色 tone。dust：没有风，灰直直往下落，朝天的面上积多厚一层白灰。"""
    q = Nodes(bpy.data.materials.new(n)); co = q.pos(); f = q.ramp(q.add(q.mul(q.noise(co, scale), .65), q.mul(q.noise(co, scale * 5.3), .35)), .30, .70, lo, hi); f = q.mul(f, q.math('DIVIDE', q.attr('tone'), k.TONE_K)) if tone else f; col = q.mix(1.0, tint(V, h), q.grey(f), 'MULTIPLY')
    if dust: z = q.split(q.normal())[2]; w = q.mul(q.ramp(q.add(z, q.mul(q.add(q.noise(co, scale * 2.6, 5, .65), -.5), .9)), .52, .86), dust); col = q.mix(w, col, tint(8.4, WARM)); rough = q.ramp(w, 0, 1, rough, .92)
    if bump: q.set(Normal=q.new('ShaderNodeBump', Strength=.9, Distance=bump, Height=q.noise(co, scale * 2.2, 7, .68)))
    return q.set(Base_Color=col, Roughness=rough, Metallic=metal)


def shell():
    """外皮用贴图；断口和里面是焦灰，靠外皮的地方有一圈白釉；烧着的边发一点光。"""
    q = Nodes(bpy.data.materials.new('瓷')); uv = q.new('ShaderNodeUVMap', props=dict(uv_map='uv')); col, hgt = q.image(f'{W}/壳_颜色.png', 'sRGB', uv), q.image(f'{W}/壳_起伏.png', 'Non-Color', uv); deep, heat = q.attr('皮下'), q.attr('烧'); co = q.pos(); g = q.ramp(q.noise(co, 1.7, 5, .6), .3, .7, .70, 1.35); inner = q.mix(1.0, tint(3.9, (1.0, 1.0, .985)), q.grey(g), 'MULTIPLY'); m = q.ramp(deep, .05, .15); q.set(Base_Color=q.mix(m, col, inner), Roughness=q.ramp(m, 0, 1, .40, .85))
    bump = q.new('ShaderNodeBump', Strength=q.ramp(m, 0, 1, 1.0, 0.0), Distance=.40, Height=hgt); n2 = q.new('ShaderNodeBump', Strength=.55, Distance=.10, Height=q.noise(co, 3.0, 6, .62), Normal=bump); mx = q.N.new('ShaderNodeMix'); mx.data_type = 'VECTOR'; q.put(mx.inputs[0], m); q.K.new(bump, mx.inputs[4]); q.K.new(n2, mx.inputs[5]); q.set(Normal=mx.outputs[1])
    line = q.math('ABSOLUTE', q.add(q.noise(co, .9, 6, .68, dist=.4), -.5)); f = q.mul(q.ramp(heat, .25, .60), q.ramp(line, .030, .004)); q.set(Emission_Color=q.mix(f, (1.0, .60, .28), (1.0, .86, .64)), Emission_Strength=q.mul(f, 2.4)); return q.ma          # 阴燃：断口上爬着的细亮线，像烧着边的纸


def sea(n):
    """灰海：贴图见 ash.py。上了岸（顶点色）就换成松灰，不反光。“边”是外头一圈，借“远”那张贴图镜像着铺出去。"""
    q = Nodes(bpy.data.materials.new('灰海' + n)); src = '近' if n == '近' else '远'; x0, x1, y0, y1, _ = ash.BOX[src]; co = q.pos(); m = q.new('ShaderNodeMapping', props=dict(vector_type='TEXTURE'), i0=co, i1=(x0, y0, 0), i3=(x1 - x0, y1 - y0, 1)); tex = lambda f, cs: q.image(f'{W}/灰海{src}_{f}.png', cs, m, 'MIRROR' if n == '边' else 'EXTEND')
    land = q.ramp(q.attr('tone'), .15, .55); s = q.ramp(q.noise(co, .55, 6, .62), .3, .7, .84, 1.08); z = q.split(q.normal())[2]; hard = q.ramp(q.add(z, q.mul(q.add(q.noise(co, 1.6, 6, .66), -.5), .34)), .93, .80); grit = q.mul(q.ramp(q.noise(co, 7.5, 3, .6), .60, .68), q.ramp(q.noise(co, .8, 4, .6), .40, .62)); dull = q.ramp(q.noise(co, .33, 5, .62), .46, .66); loose = q.mix(q.mul(hard, .85), q.mix(dull, tint(8.55, WARM), tint(7.65)), tint(5.2)); loose = q.mix(1.0, q.mix(q.mul(grit, .60), loose, tint(3.6)), q.grey(s), 'MULTIPLY'); c = tex('颜色', 'sRGB')
    if n == '边': c = q.mix(q.ramp(q.split(co)[1], -7.7, -11.2), c, tint(3.0))
    less = q.math('SUBTRACT', 1.0, q.mul(q.N.new('ShaderNodeLightPath').outputs['Is Diffuse Ray'], .5))          # 灰地太白，弹到壳上的光减一半，壳背光那面才暗得下去
    q.set(Base_Color=q.mix(1.0, q.mix(land, c, loose), q.grey(less), 'MULTIPLY'), Roughness=q.math('MAXIMUM', tex('粗糙', 'Non-Color'), land), Specular_IOR_Level=q.ramp(land, 0, 1, .5, .1)); q.set(Normal=q.new('ShaderNodeBump', Strength=1.0, Distance=.12 * (.6 if n == '近' else .3), Height=q.mul(tex('起伏', 'Non-Color'), q.math('SUBTRACT', 1.0, land)))); return q.ma


def shard():
    """掉下来的壳片：跟大壳一样有细裂纹，脏一点。"""
    q = flat('壳片', 7.9, WARM, .5, lo=.80, hi=1.06, scale=.9); co = q.pos(); wob = q.new('ShaderNodeVectorMath', props=dict(operation='ADD'), i0=co, i1=q.new('ShaderNodeVectorMath', props=dict(operation='SCALE'), i0=q.N.new('ShaderNodeTexNoise').outputs[1], Scale=.5)); vor = q.N.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; q.K.new(wob, vor.inputs['Vector']); vor.inputs['Scale'].default_value = 1.5
    ln = q.mul(q.ramp(vor.outputs[0], .035, .012), q.ramp(q.noise(co, .7, 4, .6), .42, .58)); old = q.b.inputs['Base Color'].links[0].from_socket; dirt = q.ramp(q.noise(co, 1.1, 6, .7), .50, .72, 0, .55); q.set(Base_Color=q.mix(q.mul(ln, .8), q.mix(dirt, old, tint(5.6, WARM)), tint(2.6))); return q.ma


def light(n, col, e, alpha=False, front=False):
    """自己发亮的：余烬、火舌、烟、雾片。col 不写就是那个方向上雾的颜色。alpha：顶点色是浓淡，雾只套在发亮的那一半。front：只有从主镜头那一面看才有，绕到侧面、背后就淡掉。"""
    ma = bpy.data.materials.new(n); q = Nodes(ma); q.N.clear(); c = q.math('DIVIDE', q.attr('tone'), k.TONE_K); c = q.mul(c, q.ramp(q.split(q.new('ShaderNodeNewGeometry', 'Incoming'))[1], -.25, -.75)) if front else c; m = q.new('ShaderNodeEmission', Color=(*col, 1) if col else q.group(bpy.data.node_groups['雾色']), Strength=e if alpha else q.mul(c, e)); m = q.group(bpy.data.node_groups['雾'], 材质=m); o = q.N.new('ShaderNodeOutputMaterial')
    if alpha: x = q.N.new('ShaderNodeMixShader'); q.put(x.inputs[0], c); q.K.new(q.new('ShaderNodeBsdfTransparent'), x.inputs[1]); q.K.new(m, x.inputs[2]); m = x.outputs[0]
    q.K.new(m, o.inputs[0]); return ma


def ember():
    """没灭的炭：焦黑的一小块，顶上蒙着白灰，亮的只是缝里和底下。"""
    q = Nodes(bpy.data.materials.new('余烬')); co = q.pos(); z = q.split(q.normal())[2]; hot = q.ramp(q.add(q.noise(co, 24, 4, .6), q.mul(z, -.10)), .44, .58); q.set(Base_Color=q.mix(q.ramp(z, .35, .85), tint(1.8), tint(6.8, WARM)), Roughness=.95, Emission_Color=q.mix(hot, (1.0, .42, .16), (1.0, .76, .46)), Emission_Strength=q.mul(hot, 1.9)); return q.ma
def card(n):
    """火舌、烟：贴图只管浓淡（smoke.py），颜色在这儿。火心白金、边上暖；烟底下被火映着，往上是被日头照亮的灰白。"""
    ma = bpy.data.materials.new(n); q = Nodes(ma); q.N.clear(); uv = q.new('ShaderNodeUVMap', props=dict(uv_map='uv')); q.image(f'{W}/{n}.png', 'sRGB', uv, 'CLIP'); a = q.mul(q.N[-1].outputs['Alpha'], q.attr('tone')); up = q.attr('多高')
    if n == '火舌': m = q.new('ShaderNodeEmission', Color=q.mix(q.ramp(a, .15, .80), (1.0, .66, .36), (1.0, .90, .72)), Strength=q.ramp(a, .1, .9, 1.2, 3.4)); a = q.math('MINIMUM', q.mul(a, 1.5), 1.0)
    else: m = q.new('ShaderNodeEmission', Color=q.mix(q.ramp(up, .30, .0), tint(8.5, WARM), (1.0, .84, .64)), Strength=q.ramp(up, .28, .0, 1.0, 2.1))
    m = q.group(bpy.data.node_groups['雾'], 材质=m); x = q.N.new('ShaderNodeMixShader'); q.put(x.inputs[0], a); q.K.new(q.new('ShaderNodeBsdfTransparent'), x.inputs[1]); q.K.new(m, x.inputs[2]); q.K.new(x.outputs[0], q.N.new('ShaderNodeOutputMaterial').inputs[0]); return ma


def materials():
    air.groups(); M = {n: flat(n, *a, bump=BUMP.get(n, 0)).ma for n, a in MATS.items()}; M.update(瓷=shell(), 灰海近=sea('近'), 灰海远=sea('远'), 灰海边=sea('边'), 壳片=shard(), 余烬=ember(), 主角=Nodes(bpy.data.materials.new('主角')).set(Base_Color=(*tint(.5), 1), Roughness=.8).ma, 白瓷人=flat('白瓷人', 8.2, WARM, .4, lo=1, hi=1).ma)
    [air.fog(m) for m in M.values()]; M.update(飘灰=light('飘灰', tint(8.7, WARM), 1.0), 火舌=card('火舌'), 烟=card('烟'), 雾片=light('雾片', None, 1.0, True, True)); return M
WHICH = {'灰地_边': '灰海边', '灰山_远': '灰山', '焦屑': '焦块', '壳片断口': '断口'}
def stuff(n): return next((m for a, m in (('巨针', '巨针'), ('针线', '焦线'), ('缝线', '焦线'), ('断线头', '焦线'), ('壳里的线', '焦线'), ('珠针', '乌银')) if n.startswith(a)), WHICH.get(n, n))
