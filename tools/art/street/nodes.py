"""拿算式写 Blender 的材质：n = Net(材质)，n.noise(...)、n.img(...) 出来的数能直接加减乘除，最后 n.done(颜色, 粗糙, 高低=…)。"""
import bpy
hexed = lambda h: tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))          # 'c8a050' → 线性


class V:
    """材质里的一个数（vec=False）或者三个数。"""
    def __init__(s, n, o, vec=False): s.n, s.o, s.vec = n, o, vec
    def __add__(s, b): return s.n.op('ADD', s, b)
    def __sub__(s, b): return s.n.op('SUBTRACT', s, b)
    def __rsub__(s, b): return s.n.op('SUBTRACT', b, s)
    def __mul__(s, b): return s.n.op('MULTIPLY', s, b)
    def __truediv__(s, b): return s.n.op('DIVIDE', s, b)
    __radd__, __rmul__ = __add__, __mul__


class Net:
    def __init__(s, m):
        m.use_nodes = True; s.T = m.node_tree; s.N = s.T.nodes; s.N.clear(); s.end = s.node('OutputMaterial') if isinstance(m, bpy.types.Material) else None
        if s.end: g = s.node('NewGeometry'); s.P, s.facing = V(s, g.outputs['Position'], True), V(s, g.outputs['Normal'], True); s.x, s.y, s.z = s.split(s.P); u = s.attr('量'); s.u, s.v, _ = s.split(u); s.id = s.attr('块', False); s.tone = s.attr('深浅', False)
    def node(s, kind, **k):
        n = s.N.new('ShaderNode' + kind)
        for a, v in k.items(): setattr(n, a, v)
        return n
    def set(s, sock, v):
        if isinstance(v, V): s.T.links.new(v.o, sock)
        elif isinstance(v, tuple): sock.default_value = (*v, 1.0)[:len(sock.default_value)]
        else: sock.default_value = [v] * 3 if sock.type == 'VECTOR' else (v, v, v, 1) if sock.type == 'RGBA' else v
    def op(s, name, *a):
        vec = any(isinstance(x, tuple) or isinstance(x, V) and x.vec for x in a); n = s.node('VectorMath' if vec else 'Math', operation=name); [s.set(n.inputs[i], x) for i, x in enumerate(a)]; one = name in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE'); return V(s, n.outputs['Value' if one or not vec else 'Vector'], vec and not one)
    def ss(s, a, b, x): n = s.node('MapRange', interpolation_type='SMOOTHSTEP'); s.set(n.inputs['Value'], x); s.set(n.inputs['From Min'], a); s.set(n.inputs['From Max'], b); return V(s, n.outputs[0])
    def mix(s, a, b, t): return s.op('ADD', a, s.op('MULTIPLY', s.op('SUBTRACT', b, a), t))
    def join(s, x, y, z=0.0): n = s.node('CombineXYZ'); [s.set(i, q) for i, q in zip(n.inputs, (x, y, z))]; return V(s, n.outputs[0], True)
    def split(s, v): n = s.node('SeparateXYZ'); s.set(n.inputs[0], v); return [V(s, o) for o in n.outputs]
    def attr(s, name, vec=True): n = s.node('Attribute', attribute_name=name); return V(s, n.outputs['Vector' if vec else 'Fac'], vec)
    def noise(s, p, scale=1.0, detail=3.0, rough=.5, warp=0.0, seed=0.0, vec=False): n = s.node('TexNoise'); s.set(n.inputs['Vector'], p + (seed * 13.7, seed * -7.1, seed * 3.3) if seed else p); s.set(n.inputs['Scale'], scale); s.set(n.inputs['Detail'], detail); s.set(n.inputs['Roughness'], rough); s.set(n.inputs['Distortion'], warp); return V(s, n.outputs[1 if vec else 0], vec)
    def cells(s, p, scale=1.0, what='F1', color=False): n = s.node('TexVoronoi', feature=what); s.set(n.inputs['Vector'], p); s.set(n.inputs['Scale'], scale); return V(s, n.outputs['Color' if color else 'Distance'], color)
    def rnd(s, k=0, vec=False): n = s.node('TexWhiteNoise', noise_dimensions='1D'); s.set(n.inputs['W'], s.id * 1.37 + .5 + k * 91.7); return V(s, n.outputs[1 if vec else 0], vec)
    def pick(s, colors, r):          # 从几个颜色里挑一个
        n = s.node('ValToRGB'); e = n.color_ramp; e.interpolation = 'CONSTANT'; q = [hexed(c) for c in colors.split()]
        while len(e.elements) < len(q): e.elements.new(.5)
        for i, c in enumerate(q): e.elements[i].position = i / len(q); e.elements[i].color = (*c, 1)
        s.set(n.inputs[0], r); return V(s, n.outputs[0], True)
    def img(s, path, u, v, wrap='EXTEND', alpha=False): n = s.node('TexImage', extension=wrap, interpolation='Cubic'); n.image = bpy.data.images.load(path, check_existing=True); s.set(n.inputs[0], s.join(u, v)); return (V(s, n.outputs[0], True), V(s, n.outputs[1])) if alpha else V(s, n.outputs[0], True)
    def soft(s, r, samples=4): n = s.node('Bevel', samples=samples); s.set(n.inputs['Radius'], r); return V(s, n.outputs[0], True)          # 棱角磨圆以后的朝向
    def bump(s, h, base=None, k=1.0):          # h：高低，米
        n = s.node('Bump'); s.set(n.inputs['Height'], h); s.set(n.inputs['Distance'], 1.0); s.set(n.inputs['Strength'], k)
        if base: s.set(n.inputs['Normal'], base)
        return V(s, n.outputs[0], True)
    def shade(s, kind, **k): n = s.node(kind); [s.set(n.inputs[a.replace('_', ' ')], v) for a, v in k.items()]; return n.outputs[0]
    def body(s, color, rough=.8, h=None, base=None, **k):
        n = s.node('BsdfPrincipled'); s.set(n.inputs['Base Color'], color); s.set(n.inputs['Roughness'], rough)
        if h is not None or base: s.set(n.inputs['Normal'], s.bump(h, base) if h is not None else base)
        for a, v in k.items(): s.set(n.inputs[{'metal': 'Metallic', 'spec': 'Specular IOR Level', 'coat': 'Coat Weight', 'coat_rough': 'Coat Roughness', 'sheen': 'Sheen Weight', 'sheen_tint': 'Sheen Tint', 'sss': 'Subsurface Weight', 'sss_far': 'Subsurface Scale', 'ior': 'IOR'}[a]], v)
        return n.outputs[0]
    def blend(s, a, b, t): n = s.node('MixShader'); s.set(n.inputs[0], t); s.T.links.new(a, n.inputs[1]); s.T.links.new(b, n.inputs[2]); return n.outputs[0]
    def plus(s, a, b): n = s.node('AddShader'); s.T.links.new(a, n.inputs[0]); s.T.links.new(b, n.inputs[1]); return n.outputs[0]
    def done(s, sh): s.T.links.new(sh, s.end.inputs['Surface'])
