"""把导出的 .glb 读回来用 Cycles 渲（和引擎里看到的是同一份数据）。
  python shot.py 模型.glb 输出.png 同图 [采样=64] [k=1]                     和参考图一样的取景，左边原图右边渲染
  python shot.py 模型.glb 输出.png 转 0,45,90,135,180,225,270,315 [k=.5]    转一圈，排成一张
  python shot.py 模型.glb 输出.png 近 x0,y0,x1,y1 [转角] [k=3]              局部特写，框写参考图上的像素
  python shot.py 骨架.npz 输出.png 姿势 站架,架盾,突刺,举盾 [转角=-90] [k=.5] [列=2]    摆好姿势、布垂好再渲（转角 -90 是他右手那一侧，游戏里就从这边看）
可以加 藏=玻璃,盾  把名字里带这些字的件藏掉。"""
import sys, os, time, math, numpy as np
M = 4.4/1127; DARK = ((.055, .062, .075), (.115, .128, .150))      # 背景压暗，白甲才跳得出来
def open_glb(fn):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=fn); return bpy, bpy.context.scene, [o for o in bpy.context.scene.objects if o.type == 'MESH']
def dress(bpy, obs, glow=1.):
    """遮挡贴图轻轻乘一点；布透一点光；玻璃让光带着颜色穿过去，好在地上投出花纹。"""
    for m in list(bpy.data.materials):
        if not m.use_nodes: continue
        T = m.node_tree; L = T.links.new; bs = next((n for n in T.nodes if n.type == 'BSDF_PRINCIPLED'), None); g = next((n for n in T.nodes if n.type == 'GROUP' and 'Occlusion' in n.inputs), None)
        if not bs or not bs.inputs['Base Color'].links: continue
        c = bs.inputs['Base Color'].links[0].from_socket
        if g and g.inputs['Occlusion'].links: mx = T.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = .55; L(c, mx.inputs[6]); L(g.inputs['Occlusion'].links[0].from_socket, mx.inputs[7]); L(mx.outputs[2], bs.inputs['Base Color'])
        out = next(n for n in T.nodes if n.type == 'OUTPUT_MATERIAL')
        if '玻璃' in m.name:
            bs.inputs['Emission Strength'].default_value = glow; tr = T.nodes.new('ShaderNodeBsdfTransparent'); hs = T.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.9; hs.inputs['Value'].default_value = 1.; L(c, hs.inputs['Color']); L(hs.outputs[0], tr.inputs[0]); lp = T.nodes.new('ShaderNodeLightPath'); mx = T.nodes.new('ShaderNodeMixShader'); L(lp.outputs['Is Shadow Ray'], mx.inputs[0]); L(bs.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
        elif '布' not in m.name:
            q = m.copy(); q.name = m.name+'_布'; q.use_backface_culling = False; T2 = q.node_tree; b2 = next(n for n in T2.nodes if n.type == 'BSDF_PRINCIPLED'); o2 = next(n for n in T2.nodes if n.type == 'OUTPUT_MATERIAL'); t2 = T2.nodes.new('ShaderNodeBsdfTranslucent'); T2.links.new(b2.inputs['Base Color'].links[0].from_socket, t2.inputs[0]); x2 = T2.nodes.new('ShaderNodeMixShader'); x2.inputs[0].default_value = .48; T2.links.new(b2.outputs[0], x2.inputs[1]); T2.links.new(t2.outputs[0], x2.inputs[2]); T2.links.new(x2.outputs[0], o2.inputs[0])
            for o in obs:
                if o.name.split('_')[0] in ('披风', '前襟', '胯布', '头巾', '褶布') and o.data.materials[0] == m: o.data.materials[0] = q
def sun(bpy, sc, d, e, ang, col=(1, 1, 1)):
    from mathutils import Vector
    l = bpy.data.lights.new('光', 'SUN'); l.energy = e; l.angle = math.radians(ang); l.color = col; o = bpy.data.objects.new('光', l); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(o); return o
def sky(bpy, sc, fill, bg):
    """看得见的背景和补光分开：bg 是 (下, 上) 两个颜色竖着过渡。"""
    w = bpy.data.worlds.new('天'); sc.world = w; w.use_nodes = True; T = w.node_tree; L = T.links.new; b = T.nodes['Background']; b.inputs[0].default_value = (.93, .96, 1.04, 1); b.inputs[1].default_value = fill; b2 = T.nodes.new('ShaderNodeBackground'); tc = T.nodes.new('ShaderNodeTexCoord'); sp = T.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Window'], sp.inputs[0]); r = T.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*bg[0], 1); r.color_ramp.elements[1].color = (*bg[1], 1); L(sp.outputs[1], r.inputs[0]); L(r.outputs[0], b2.inputs[0]); lp = T.nodes.new('ShaderNodeLightPath'); mx = T.nodes.new('ShaderNodeMixShader'); L(lp.outputs['Is Camera Ray'], mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(b2.outputs[0], mx.inputs[2]); L(mx.outputs[0], T.nodes['World Output'].inputs[0])
def windows(bpy, sc, dark=.16, hot=1.6, n=5, col=(.98, .99, 1.02)):
    """四周的反光换成一间高窗大殿：一道亮窗一道暗柱。金属要有东西可反，光滑的甲才有明有暗。"""
    T = sc.world.node_tree; L = T.links.new; b = T.nodes['Background']; tc = T.nodes.new('ShaderNodeTexCoord'); sp = T.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sp.inputs[0])
    def ma(op, *v):
        q = T.nodes.new('ShaderNodeMath'); q.operation = op
        for i, x in enumerate(v):
            if isinstance(x, (int, float)): q.inputs[i].default_value = x
            else: L(x, q.inputs[i])
        return q.outputs[0]
    def step(x, a, c): q = T.nodes.new('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; L(x, q.inputs[0]); q.inputs[1].default_value = a; q.inputs[2].default_value = c; return q.outputs[0]
    az = ma('ARCTAN2', sp.outputs[1], sp.outputs[0]); s = step(ma('SINE', ma('ADD', ma('MULTIPLY', az, float(n)), .9)), -.05, .35); z = sp.outputs[2]; w = ma('MULTIPLY', ma('MULTIPLY', s, step(z, .02, .16)), ma('SUBTRACT', 1., step(z, .70, .86))); k = ma('ADD', ma('MULTIPLY', w, hot), dark); q = T.nodes.new('ShaderNodeCombineColor'); [L(ma('MULTIPLY', k, c), q.inputs[i]) for i, c in enumerate(col)]; L(q.outputs[0], b.inputs[0])
def setup(sc, spp):
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transparent_max_bounces = 12; c.use_denoising = True; c.sample_clamp_indirect = 4; sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'Standard'; sc.render.use_persistent_data = True
def cam(bpy, sc, c, w, h, k, yaw=0., pit=0., ortho=True, D=15., eye=None):
    """c 看的中心（米），w h 画面在那里宽高多少米，k 每米多少像素。eye 给了就用透视、平视、移轴。"""
    from mathutils import Vector, Matrix
    a = bpy.data.cameras.new('机'); o = bpy.data.objects.new('机', a); sc.collection.objects.link(o); a.clip_end = 200; d = Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(-pit), 4, 'X') @ Vector((0, -1, 0)); c = Vector(c)
    if ortho: a.type = 'ORTHO'; a.ortho_scale = max(w, h); o.location = c+d*D
    else: a.sensor_width = 36; a.lens = 36*D/max(w, h); a.shift_y = (c.z-eye)/max(w, h); o.location = Vector((c.x, c.y, eye))+d*D
    o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = int(round(w*k)), int(round(h*k)); return o
def floor(bpy, sc, col=(.62, .64, .68), rough=.14, spec=.30):
    me = bpy.data.meshes.new('地'); s = 30; me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('地', me); sc.collection.objects.link(o); m = bpy.data.materials.new('地'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec
    if not spec: d = m.node_tree.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (*col, 1); m.node_tree.links.new(d.outputs[0], next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])      # 贴着地看过去，再糙的面都会反光，干脆不反
    me.materials.append(m); return o
def cast(bpy, sc, fn, e, k=1.0, dx=-.16):
    """花窗投在地上的光斑：把整扇窗那张图斜着铺到地上，自己发光。游戏里也这么做，不用真的算光。"""
    P = [((627.5+x-405)*M, (1135-y)*M) for x, y in ((-80, 1008), (80, 1008), (80, 124), (-80, 124))]; me = bpy.data.meshes.new('光斑'); me.from_pydata([(x+z*dx, -118*M-z*k, .004) for x, z in P], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name='UV'); u.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); o = bpy.data.objects.new('光斑', me); sc.collection.objects.link(o); m = bpy.data.materials.new('光斑'); m.use_nodes = True; T = m.node_tree; L = T.links.new; i = T.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(fn)), '彩窗_光斑.png')); em = T.nodes.new('ShaderNodeEmission'); em.inputs[1].default_value = e; L(i.outputs[0], em.inputs[0]); tr = T.nodes.new('ShaderNodeBsdfTransparent'); ad = T.nodes.new('ShaderNodeAddShader'); L(em.outputs[0], ad.inputs[0]); L(tr.outputs[0], ad.inputs[1]); L(ad.outputs[0], next(n for n in T.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); me.materials.append(m); return o
def shoot(bpy, sc, fn): sc.render.filepath = fn; bpy.ops.render.render(write_still=True)
def posed(bpy, r, h, R, col, ms=None, at=(0, 0, 0), flip=False):
    """把摆好的一具放进场景：r 骨架，h R 每根骨头的位置和朝向；at 站在哪（模型坐标，米）；flip 面朝另一边（左右翻过来）。返回所有物体。"""
    import export
    V, N = r.skin(h, R), r.turn(r.N, R); m = lambda a: np.stack([a[:, 1], -a[:, 0], a[:, 2]], 1); V, N = m(V), m(N); ms = ms or export.materials(); o = []
    if flip: V, N = V*[1, -1, 1], N*[1, -1, 1]
    for j, n in enumerate(r.parts): a, b = r.off[j], r.off[j+1]; f = r.F[(r.F[:, 0] >= a) & (r.F[:, 0] < b)]-a; o.append(export.put(n, (V[a:b]+at)/M, N[a:b], r.UV[a:b], f[:, ::-1] if flip else f, ms[r.mat[j]], col, np.zeros(3)))
    return o
def poses(fn, out, a, o):
    """每个姿势各开一个进程算布和渲图，最后拼一张。"""
    import subprocess
    from PIL import Image
    n = a[0].split(','); q = [f'{out[:-4]}_{x}.png' for x in n]
    if len(n) > 1:
        for i in range(0, len(n), 2): [p.wait() for p in [subprocess.Popen([sys.executable, __file__, fn, q[j], '姿势', n[j], *[f'{k}={v}' for k, v in o.items()]]) for j in range(i, min(i+2, len(n)))]]
        I = [Image.open(x).convert('RGB') for x in q]; c = int(o.get('列', 2)); w, h = I[0].size; S = Image.new('RGB', (w*c, h*((len(I)+c-1)//c))); [S.paste(x, (j % c*w, j//c*h)) for j, x in enumerate(I)]; S.save(out); return
    import bpy, pose
    r = pose.Rig(fn); A = pose.poses(r)[n[0]]; h, R, _ = pose.drape(r, {**pose.rest(r), **A}) if n[0] != '静止' else pose.solve(r, pose.rest(r)); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; setup(sc, int(o.get('采样', 40))); obs = posed(bpy, r, h, R, sc.collection); y = float(o.get('转角', -90)); t = math.radians(y); c, s = math.cos(t), math.sin(t); f = lambda v: (v[0]*c-v[1]*s, v[0]*s+v[1]*c, v[2]); dress(bpy, obs, .5); sky(bpy, sc, .60, DARK); windows(bpy, sc); floor(bpy, sc, (.034, .038, .046), spec=0); sun(bpy, sc, f((.50, -.66, .75)), float(o.get('主', 4.3)), 8, (1., .99, .975)); sun(bpy, sc, f((-.55, .60, .60)), 3.4, 6, (.95, .975, 1.))
    x0, x1, z1 = [float(v) for v in o.get('框', '-2.5,4.6,5.4').split(',')]; X = (x0+x1)/2; cam(bpy, sc, (X*c, X*s, z1/2-.12), x1-x0, z1, float(o.get('k', .5))/M, y, 3); shoot(bpy, sc, out); print(n[0], 'ok', flush=True)
def main():
    from PIL import Image
    fn, out, how = sys.argv[1:4]; a = [x for x in sys.argv[4:] if '=' not in x]; o = dict(x.split('=', 1) for x in sys.argv[4:] if '=' in x); t = time.time()
    if how == '姿势': return poses(fn, out, a, o)
    bpy, sc, obs = open_glb(fn); setup(sc, int(o.get('采样', 64)))
    for x in obs:
        if any(h and h in x.name for h in o.get('藏', '').split(',')): x.hide_render = True
    if how == '同图':
        k = float(o.get('k', 1))/M; dress(bpy, obs, .5); sky(bpy, sc, float(o.get('补', .62)), ((.20, .22, .25), (.56, .61, .68))); windows(bpy, sc); floor(bpy, sc, (.15, .16, .18), .12); sun(bpy, sc, (.62, -.50, .80), float(o.get('主', 3.2)), 7, (1., .99, .975)); sun(bpy, sc, (-.25, .70, .66), float(o.get('背', 7.)), 3, (.97, .985, 1.)); sun(bpy, sc, (-.62, -.62, .55), float(o.get('辅', 1.1)), 25, (.95, .975, 1.)); cast(bpy, sc, fn, float(o.get('地', .5)))
        for x in obs: x.visible_shadow = x.name.split('_')[0] not in ('盾框', '花窗格', '盾背', '窗芯', '花心', '玻璃')      # 盾别把右腿和披风整个挡黑，图上也没挡
        cam(bpy, sc, ((416-405)*M, 0, (1135-624)*M), 832*M, 1248*M, k, ortho=False, eye=float(o.get('眼', .8)), D=14.); shoot(bpy, sc, out); b = Image.open(out).convert('RGB')
        r = Image.open(os.path.join(os.environ.get('WK', '/home/user/work/wk'), 'ref/orig.png')).convert('RGB').resize(b.size, Image.LANCZOS); q = Image.new('RGB', (b.width*2+12, b.height), 'white'); q.paste(r, (0, 0)); q.paste(b, (b.width+12, 0)); q.save(out[:-4]+'_并排.png')
    elif how == '转':
        ys = [float(v) for v in a[0].split(',')]; k = float(o.get('k', .5))/M; dress(bpy, obs, .5); sky(bpy, sc, .62, DARK); ims = []
        for y in ys:
            r = math.radians(y); c, s = math.cos(r), math.sin(r); f = lambda v: (v[0]*c-v[1]*s, v[0]*s+v[1]*c, v[2]); L = [sun(bpy, sc, f((.55, -.62, .72)), 2.3, 14), sun(bpy, sc, f((-.7, .6, .5)), 1.3, 20, (.9, .95, 1.))]; m = cam(bpy, sc, (0, 0, 2.2), 4.1, 4.62, k, y, float(o.get('俯', 4))); p = f'{out[:-4]}_{y:.0f}.png'; shoot(bpy, sc, p); ims.append(Image.open(p).convert('RGB')); [bpy.data.objects.remove(z) for z in (*L, m)]; print(y, f'{time.time()-t:.0f}s', flush=True)
        n = int(o.get('列', 4)); w, h = ims[0].size; q = Image.new('RGB', (w*min(n, len(ims)), h*((len(ims)+n-1)//n))); [q.paste(i, (j % n*w, j//n*h)) for j, i in enumerate(ims)]; q.save(out)
    else:
        x0, y0, x1, y1 = [float(v) for v in a[0].split(',')]; y = float(a[1]) if len(a) > 1 else 0.; k = float(o.get('k', 3))/M; dress(bpy, obs, .6); sky(bpy, sc, .55, DARK); r = math.radians(y); c, s = math.cos(r), math.sin(r); f = lambda v: (v[0]*c-v[1]*s, v[0]*s+v[1]*c, v[2]); sun(bpy, sc, f((.50, -.66, .74)), 2.4, 12, (1., .985, .965)); sun(bpy, sc, f((-.7, .6, .5)), 1.2, 20, (.9, .95, 1.)); X = ((x0+x1)/2-405)*M; cam(bpy, sc, (X*c, X*s, (1135-(y0+y1)/2)*M), (x1-x0)*M, (y1-y0)*M, k, y, float(o.get('俯', 0))); shoot(bpy, sc, out)
    print(f'{time.time()-t:.0f}s')
if __name__ == '__main__': main()
