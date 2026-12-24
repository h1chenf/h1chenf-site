"""少打几个字的节点小工具。材质、天、节点组都用它拼。"""
import bpy, numpy as np
def lin(V): s = V / 10; return ((s + .055) / 1.055) ** 2.4 if s > .04045 else s / 12.92          # 明度 0–10 → 线性
def tint(V, h=(1, 1, 1)): h = np.array(h, float); h = h / (h @ [.2126, .7152, .0722]); return tuple(float(x) for x in np.clip(h * lin(V), 0, 1))


class Nodes:
    def __init__(s, x):
        """x：材质、天，或者一个节点组。"""
        if hasattr(x, 'node_tree'): x.use_nodes = True; t = x.node_tree
        else: t = x
        s.ma, s.N, s.K = x, t.nodes, t.links; s.b = next((n for n in s.N if n.type == 'BSDF_PRINCIPLED'), None)
    def put(s, sock, q): s.K.new(q, sock) if hasattr(q, 'node') else setattr(sock, 'default_value', q)
    def new(s, kind, out=0, props=None, **inp):
        n = s.N.new(kind); [setattr(n, a, b) for a, b in (props or {}).items()]; [s.put(n.inputs[int(a[1:]) if a[0] == 'i' and a[1:].isdigit() else a.replace('_', ' ')], q) for a, q in inp.items()]; return n.outputs[out]
    def math(s, op, a, b=0.0, c=0.0): return s.new('ShaderNodeMath', props=dict(operation=op), i0=a, i1=b, i2=c)
    def add(s, *a): r = a[0]; [r := s.math('ADD', r, x) for x in a[1:]]; return r
    def mul(s, *a): r = a[0]; [r := s.math('MULTIPLY', r, x) for x in a[1:]]; return r
    def ramp(s, x, a, b, lo=0.0, hi=1.0): return s.new('ShaderNodeMapRange', props=dict(interpolation_type='SMOOTHSTEP'), i0=x, i1=a, i2=b, i3=lo, i4=hi)
    def mix(s, f, a, b, mode='MIX'): n = s.N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; s.put(n.inputs[0], f); [s.put(n.inputs[i], q if hasattr(q, 'node') else (*q, 1)) for i, q in ((6, a), (7, b))]; return n.outputs[2]
    def grey(s, v): return s.new('ShaderNodeCombineColor', i0=v, i1=v, i2=v)
    def noise(s, co, scale, detail=4, rough=.55, stretch=(1, 1, 1), dist=0.0): m = s.new('ShaderNodeMapping', i0=co, i3=stretch); return s.new('ShaderNodeTexNoise', Vector=m, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
    def pos(s): return s.new('ShaderNodeNewGeometry')
    def split(s, v): s.new('ShaderNodeSeparateXYZ', i0=v); return s.N[-1].outputs
    def normal(s): return s.pos().node.outputs['Normal']
    def attr(s, name, out='Fac'): n = s.N.new('ShaderNodeAttribute'); n.attribute_name = name; return n.outputs[out]
    def image(s, path, space, uv=None, ext='REPEAT'): n = s.N.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(path, check_existing=True); n.image.colorspace_settings.name = space; n.extension = ext; s.K.new(uv, n.inputs[0]) if uv else None; return n.outputs[0]
    def group(s, g, **inp): n = s.N.new('ShaderNodeGroup'); n.node_tree = g; [s.put(n.inputs[a], q) for a, q in inp.items()]; return n.outputs[0]
    def set(s, **q): [s.put(s.b.inputs[a.replace('_', ' ')], x) for a, x in q.items()]; return s


def new_group(name, inp=(), out=(('Color', 'NodeSocketColor'),)):
    """空的节点组：返回 (组, 小工具, 输入们, 接输出的函数)。"""
    g = bpy.data.node_groups.new(name, 'ShaderNodeTree'); [g.interface.new_socket(n, in_out='INPUT', socket_type=t) for n, t in inp]; [g.interface.new_socket(n, in_out='OUTPUT', socket_type=t) for n, t in out]
    q = Nodes(g); i = q.N.new('NodeGroupInput') if inp else None; o = q.N.new('NodeGroupOutput'); return g, q, {n: i.outputs[n] for n, _ in inp}, lambda x, k=0: q.K.new(x, o.inputs[k])
