"""把导出的 .glb 重新读进来，用 Cycles 平行镜头出图，查贴图、法线、尺寸对不对（和参考图同比例，能直接并排）。
用法：view_glb.py 文件.glb 输出目录/前缀 名=视角,中心x米,中心z米,每米像素,宽,高[,俯仰] …      一次读入，出几张都行；视角 0 正面，90 看他的左侧，180 背面"""
import bpy, sys, math, time
from mathutils import Vector
def setup(glb,samples=20,key=300,bg=.42):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); sc=bpy.context.scene; lo=Vector((9,9,9)); hi=-lo; n=0
    for o in sc.objects:
        if o.type!='MESH': continue
        n+=len(o.data.polygons)
        for v in o.bound_box: p=o.matrix_world@Vector(v); lo=Vector(map(min,lo,p)); hi=Vector(map(max,hi,p))
    print('读回',n,'面，尺寸',[round(x,3) for x in hi-lo],'最低点',round(lo.z,3),flush=True)
    rig=bpy.data.objects.new('灯架',None); sc.collection.objects.link(rig)
    for p,e,s,c in (((-2.8,-4.2,5.0),key,2.4,(1,.985,.96)),((4,-3,2.4),key*.24,3,(.88,.93,1)),((2.2,3.8,4.2),key*.7,1.6,(.95,.97,1)),((-3.6,3.0,2.6),key*.35,2,(1,.97,.93))):
        l=bpy.data.lights.new('l','AREA'); l.energy=e; l.size=s; l.color=c; o=bpy.data.objects.new('l',l); o.location=p; o.rotation_euler=(Vector((0,0,1.7))-Vector(p)).to_track_quat('-Z','Y').to_euler(); o.parent=rig; sc.collection.objects.link(o)
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.76,.76,.755,1); b.inputs[1].default_value=bg
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.clip_end=60; cam=bpy.data.objects.new('c',c); sc.collection.objects.link(cam); sc.camera=cam
    r=sc.render; r.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=samples; sc.cycles.use_denoising=True; sc.cycles.max_bounces=3; r.film_transparent=True; r.image_settings.color_mode='RGBA'; sc.view_settings.view_transform='Standard'; r.use_persistent_data=True
    return sc,cam,rig
def view(sc,cam,rig,out,yaw,cx,cz,ppm,w,h,pitch=0,x0=0,lit=True):
    """x0：转台中心在哪（看单件道具用）。灯跟着镜头转。"""
    a,p=math.radians(yaw),math.radians(pitch); d=Vector((math.sin(a)*math.cos(p),-math.cos(a)*math.cos(p),math.sin(p))); r=Vector((math.cos(a),math.sin(a),0)); q=Vector((x0,0,cz))+r*cx; cam.location=q+d*12; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.ortho_scale=max(w,h)/ppm; rig.rotation_euler=(0,0,a if lit else 0); rig.location=(x0,0,0); sc.render.resolution_x,sc.render.resolution_y=w,h; sc.render.filepath=out; bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    t=time.time(); S=setup(sys.argv[1])
    for a in sys.argv[3:]:
        n,v=a.split('='); v=[float(x) for x in v.split(',')]; view(*S,sys.argv[2]+n+'.png',*v[:4],int(v[4]),int(v[5]),*v[6:8]); print(n,round(time.time()-t,1),'s',flush=True)
