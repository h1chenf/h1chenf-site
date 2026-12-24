"""把导出的 .glb 读回来，用 Cycles 渲（和引擎里看到的是同一份数据）。角度、取景和三视图一格一格对得上。
  python shot.py glb 输出.png 视角[,视角…] x0,z0,x1,z1 每像素放大 [采样]
视角：front side back，或者转角度数（0 正面，90 他的左侧，180 背面），可以写 30/12 加俯角。"""
import sys, os, time, math, numpy as np
import bpy
from export import M
from mathutils import Vector, Matrix
YAW = dict(front=0, side=90, back=180, right=-90)
def open_glb(fns):
    """读一个或一串 .glb 进空场景；返回的物体按文件的先后排。"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); obs = []
    for fn in [fns] if isinstance(fns, str) else fns: a = set(bpy.context.scene.objects); bpy.ops.import_scene.gltf(filepath=fn); obs += [o for o in bpy.context.scene.objects if o.type == 'MESH' and o not in a]
    return bpy, bpy.context.scene, obs
def ao_nodes(bpy, k=.55):
    """遮挡贴图只轻轻乘一点在底色上（Cycles 自己会算遮挡，乘满会压两遍）。"""
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        T = m.node_tree; bs = next((n for n in T.nodes if n.type == 'BSDF_PRINCIPLED'), None); g = next((n for n in T.nodes if n.type == 'GROUP' and 'Occlusion' in n.inputs), None)
        if not bs or not g or not g.inputs['Occlusion'].links or not bs.inputs['Base Color'].links: continue
        a, b = bs.inputs['Base Color'].links[0].from_socket, g.inputs['Occlusion'].links[0].from_socket; mx = T.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = k; T.links.new(a, mx.inputs[6]); T.links.new(b, mx.inputs[7]); T.links.new(mx.outputs[2], bs.inputs['Base Color'])
def lights(bpy, sc, yaw, C, R, key=1.55, fill=.72, bg=(.72, .72, .725)):
    """三视图那种灯：右前上方一盏大柔光（图上就是从右边来的），四周灰白天光补，左后一点轮廓光。灯跟着镜头转。"""
    w = bpy.data.worlds.new('天'); sc.world = w; w.use_nodes = True; T = w.node_tree; b = T.nodes['Background']; b.inputs[0].default_value = (1., 1., 1.02, 1); b.inputs[1].default_value = fill; b2 = T.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = (*bg, 1); lp = T.nodes.new('ShaderNodeLightPath'); mx = T.nodes.new('ShaderNodeMixShader'); T.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); T.links.new(b.outputs[0], mx.inputs[1]); T.links.new(b2.outputs[0], mx.inputs[2]); T.links.new(mx.outputs[0], T.nodes['World Output'].inputs[0]); Rz = Matrix.Rotation(math.radians(yaw), 4, 'Z'); obs = []
    for p, s, e in (((1.6, -2.0, 2.4), 1.1, 33*key), ((-2.2, .8, 1.5), .9, 5*key)):
        l = bpy.data.lights.new('灯', 'AREA'); l.size = s*R; l.energy = e*R*R; o = bpy.data.objects.new('灯', l); q = C+(Rz @ Vector(p))*R; o.location = q; o.rotation_euler = (C-q).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); obs.append(o)
    return obs
def camera(bpy, sc, yaw, pit, C, w, h, k, ortho=True):
    c = bpy.data.cameras.new('机'); o = bpy.data.objects.new('机', c); sc.collection.objects.link(o); c.type = 'ORTHO' if ortho else 'PERSP'; c.ortho_scale = max(w, h); c.clip_end = 60; d = Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(-pit), 4, 'X') @ Vector((0, -1, 0)); D = 6. if ortho else 5.2
    if not ortho: c.lens = 85; c.sensor_fit = 'VERTICAL'; c.sensor_height = 24; D = h/2/math.tan(c.angle_y/2)
    o.location = C+d*D; o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = int(round(w*k)), int(round(h*k)); return o
def setup(sc, spp=48):
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.max_bounces = 4; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.use_denoising = True; sc.render.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'Standard'; sc.render.threads_mode = 'AUTO'; sc.render.use_persistent_data = True
def main():
    fn, out, vs, box, k = sys.argv[1:6]; spp = int(sys.argv[6]) if len(sys.argv) > 6 else 48; x0, z0, x1, z1 = map(float, box.split(',')); k = float(k); bpy, sc, obs = open_glb(fn); ao_nodes(bpy); setup(sc, spp); ims = []; t = time.time()
    for v in vs.split(','):
        y, _, p = v.partition('/'); y = YAW.get(y, None) if y in YAW else float(y); p = float(p or 0); L = lights(bpy, sc, y, Vector((0, 0, (z0+z1)/2*M)), .95); r = math.radians(y); C = Vector((math.cos(r)*(x0+x1)/2*M, math.sin(r)*(x0+x1)/2*M, (z0+z1)/2*M)); cam = camera(bpy, sc, y, p, C, (x1-x0)*M, (z1-z0)*M, k/M); f = f'{out[:-4]}_{v.replace("/", "_")}.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); ims.append(f)
        for o in (*L, cam): bpy.data.objects.remove(o)
        print(v, f'{time.time()-t:.0f}s', flush=True)
    import cv2; a = [cv2.imread(f) for f in ims]; cv2.imwrite(out, np.hstack(a))
if __name__ == '__main__': main()
