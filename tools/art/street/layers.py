"""把这条街拆成一层一层的数，哪种画风都从这儿接着画。
用法：layers.py 形      每个像素是哪一块、哪样东西、朝哪边、在哪儿、顺着哪个方向（3840×2160，不带抗锯齿）；水里倒着的那一份另存
      layers.py 天|日|灯|火|月 [采=48]      一盏光一份：全白的东西照成什么样（1920×1080，线性）；水当镜子。火 是同一盏灯，只是灯壳不挡光，采 16 就够
存在 STREET_WORK/层/。读：import layers; A = layers.load()"""
import glob, json, math, os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); WORK = os.path.expanduser(os.environ.get('STREET_WORK', '~/work/street')); OUT = f'{WORK}/层'
import cam


def exr(path):
    import OpenEXR
    with OpenEXR.File(path, separate_channels=True) as f: return {n: c.pixels.copy() for q in f.parts for n, c in q.channels.items()}
def pick(D, tag, ax): return np.stack([next(v for n, v in D.items() if n.endswith(f'{tag}.{a}')) for a in ax], -1) if len(ax) > 1 else next(v for n, v in D.items() if n.endswith(f'{tag}.{ax}'))


def shape(mirror=False):
    import bpy, render
    s = render.scene(True); Z = np.load(f'{WORK}/街.npz'); names = [q[:-2] for q in Z.files if q.endswith('|V')]; m = bpy.data.materials.new('数'); m.use_nodes = True; T = m.node_tree; T.nodes.clear(); out = T.nodes.new('ShaderNodeOutputMaterial'); e = T.nodes.new('ShaderNodeEmission'); T.links.new(e.outputs[0], out.inputs[0]); L = s.view_layers[0]
    for a, kind in (('块', 'VALUE'), ('样', 'VALUE'), ('深浅', 'VALUE'), ('顺', 'COLOR'), ('量', 'COLOR')): v = L.aovs.add(); v.name = a; v.type = kind; n = T.nodes.new('ShaderNodeAttribute'); n.attribute_name = a; o = T.nodes.new('ShaderNodeOutputAOV'); o.aov_name = a; T.links.new(n.outputs['Fac' if kind == 'VALUE' else 'Color'], o.inputs['Value' if kind == 'VALUE' else 'Color'])
    for o in list(s.collection.objects):
        if o.type != 'MESH': continue
        n = o.name; me = o.data; k = len(me.vertices)
        if n in ('玻璃_灯',) or (mirror and n.split('_')[0] in ('水', '路', '土')): bpy.data.objects.remove(o); continue
        me.materials.clear(); me.materials.append(m)
        for a, v in (('块', Z[n + '|I']), ('样', np.full(k, names.index(n))), ('深浅', Z[n + '|C'][:, 0])): me.attributes.new(a, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, np.float32))
        for a, v in (('顺', np.c_[Z[n + '|T'], np.ones(k)]), ('量', np.c_[Z[n + '|U'], np.zeros(k), np.ones(k)])): me.attributes.new(a, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.asarray(v, np.float32).ravel())
    if mirror: o = s.camera; o.location[2] = -.028 - o.location[2]; o.data.shift_y *= -1
    L.use_pass_normal = L.use_pass_position = L.use_pass_z = True; r = s.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 3840, 2160; y = s.cycles; y.samples = 1; y.use_adaptive_sampling = False; y.use_denoising = False; y.max_bounces = 0; r.filter_size = .01; y.pixel_filter_type = 'BOX'; y.filter_width = .01; r.film_transparent = True; q = r.image_settings
    if hasattr(q, 'media_type'): q.media_type = 'MULTI_LAYER_IMAGE'
    q.file_format = 'OPEN_EXR_MULTILAYER'; q.color_depth = '32'; path = f'{OUT}/形{"_倒" if mirror else ""}.exr'; r.filepath = path; bpy.ops.render.render(write_still=True); D = exr(path); f = (lambda a: a[::-1]) if mirror else (lambda a: a); N, P, T_ = pick(D, 'Normal', 'XYZ'), pick(D, 'Position', 'XYZ'), pick(D, '顺', 'RGB' if any(n.endswith('顺.R') for n in D) else 'XYZ'); U = pick(D, '量', 'RG' if any(n.endswith('量.R') for n in D) else 'XY'); one = lambda a: next(v for n, v in D.items() if n.split('.')[-2] == a); hit = pick(D, 'Depth', next(n for n in D if '.Depth.' in n)[-1]) < 1e6
    np.savez(path[:-4] + '.npz', 有=f(hit), 块=f(one('块').round().astype(np.int32)), 样=f(one('样').round().astype(np.uint8)), 深浅=f(one('深浅')).astype(np.float16), 朝=f(N).astype(np.float16), 在=f(P).astype(np.float32), 顺=f(T_).astype(np.float16), 量=f(U).astype(np.float32), 名=np.array(names)); os.remove(path); print('存了', path[:-4])


def light(which, spp):
    import bpy, render
    s = render.scene(True); render.lights(s, [which]); m = bpy.data.materials['水']; T = m.node_tree; g = T.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0; g.inputs['Color'].default_value = (1, 1, 1, 1); T.links.new(g.outputs[0], T.nodes['Material Output'].inputs['Surface']); path = f'{OUT}/光_{which}.exr'; render.go(s, 1920, spp, path); D = exr(path); q = pick(D, '', 'RGB') if 'R' not in D else np.stack([D[a] for a in 'RGB'], -1); np.save(path[:-4] + '.npy', q.astype(np.float16)); os.remove(path); print('存了', which, q.mean((0, 1)).round(3))


def tiles(A):
    """瓦顶是连成一片的，这里照位置数出每个像素是第几垄、第几片，换成自己的号；量 换成顺着屋脊几米、从屋脊往下几米。"""
    names = list(A['名']); base = 1 << 20
    for t, (n, r) in enumerate(json.load(open(f'{WORK}/瓦顶.json')).items()):
        if n not in names: continue
        m = A['有'] & (A['样'] == names.index(n)); x0, y0, turn, w, ends, mid, reach, steep, rib, course = r; P = A['在'][m]; c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); x, y = (P[:, 0] - x0) * c + (P[:, 1] - y0) * s, -(P[:, 0] - x0) * s + (P[:, 1] - y0) * c; nr = max(2, round(w / rib)); nc = max(2, round(steep / course)); i = np.clip(np.floor((x + ends) / w * nr), 0, nr - 1); j = np.clip(np.floor(np.abs(y - mid) / reach * nc + .02), 0, nc - 1); A['块'][m] = base + ((t * 2 + (y > mid)) * 100 + j).astype(np.int64) * 200 + i.astype(np.int64); A['量'][m] = np.stack([x + ends, np.abs(y - mid) / reach * steep], -1)
    return A


def load(light=True): A = {n: tiles(dict(np.load(f'{OUT}/{f}.npz'))) for n, f in (('正', '形'), ('倒', '形_倒'))}; A['光'] = {os.path.basename(f)[2:-4]: np.load(f).astype(np.float32) for f in glob.glob(f'{OUT}/光_*.npy')} if light else {}; return A


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); o = dict(a.split('=', 1) for a in sys.argv[2:] if '=' in a); t = time.time()
    if sys.argv[1] == '形': shape(False)
    elif sys.argv[1] == '倒': shape(True)
    else: light(sys.argv[1], int(o.get('采', 48)))
    print(round(time.time() - t, 1), '秒')
