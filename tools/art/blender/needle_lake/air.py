"""雾：越远越厚；贴着水的地方雾亮（发蓝灰），高处的雾几乎是黑的，所以洞顶沉下去、水边浮起来。套在每种材质最外头，Godot 里用同一个式子。"""
from nodes import tint
FOG = dict(start=50.0, half=95.0, low=(1.45, (.62, .94, 1.46)), high=(.38, (.58, .90, 1.70)), top=26.0)          # 从多远起、再走多远淡掉一半、水边和高处的雾多亮什么色、多高算高处


def groups():
    import bpy
    from nodes import new_group
    if '雾' in bpy.data.node_groups: return
    g, q, i, out = new_group('雾', [('材质', 'NodeSocketShader')], [('材质', 'NodeSocketShader')]); P = q.pos(); e = q.N.new('ShaderNodeCombineXYZ'); e.name = e.label = '镜头在哪'
    d = q.new('ShaderNodeVectorMath', 'Value', props=dict(operation='DISTANCE'), i0=P, i1=e.outputs[0]); f = q.math('SUBTRACT', 1.0, q.math('POWER', .5, q.math('DIVIDE', q.math('MAXIMUM', q.add(d, -FOG['start']), 0.0), FOG['half']))); z = q.math('ABSOLUTE', q.split(P)[2]); c = q.mix(q.ramp(z, 0, FOG['top']), tint(*FOG['low']), tint(*FOG['high']))
    lp = q.N.new('ShaderNodeLightPath'); see = q.math('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray']); m = q.N.new('ShaderNodeMixShader'); q.put(m.inputs[0], q.mul(f, see)); q.K.new(i['材质'], m.inputs[1]); q.K.new(q.new('ShaderNodeEmission', Color=c), m.inputs[2]); out(m.outputs[0])
def eye(loc):
    """雾按离哪个镜头多远算。换镜头出图前都要叫一次。"""
    import bpy
    [setattr(n.inputs[i], 'default_value', float(loc[i])) for n in (bpy.data.node_groups['雾'].nodes['镜头在哪'], bpy.data.materials['湖面'].node_tree.nodes['镜头在哪']) for i in range(3)]
def fog(ma):
    import bpy
    from nodes import Nodes
    q = Nodes(ma); o = next(n for n in q.N if n.type == 'OUTPUT_MATERIAL'); s = o.inputs[0].links[0].from_socket; q.K.new(q.group(bpy.data.node_groups['雾'], 材质=s), o.inputs[0]); return ma
