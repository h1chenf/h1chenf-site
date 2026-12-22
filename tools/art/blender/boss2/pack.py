"""出成品：几百万点的细模压成轻模，细节（法线、底色、粗糙、金属、遮挡）烘到贴图上，存成 .blend 和 .glb，身高 3.5 米。
分两步，前一步可以三组同时跑：
  pack.py 烘 身体|骨|蜡布|长枪|飞羽|檐钩|蜡刺 [贴图边长]      每组一张贴图：身体=躯干腿臂，骨=骨冠和骨翼，蜡布=面纱、披风、飘带；后四个是单件道具
  pack.py 色 组名 …                       形没动、只改了颜色时用，几十秒
  pack.py 装 输出目录                     拼进 Blender，存 .blend（人和道具都在）和两个 .glb（人、道具各一个）"""
import sys, os, time, numpy as np
from sdfkit import *
from body import *
W='/home/user/work/b2/pack/'; os.makedirs(W,exist_ok=True)
TOP=GZ-66.0                                     # 冠尖
SC=3.5/TOP                                      # 参考图像素 → 米
G={'身体':dict(size=4096,parts={'body':('身体',112000),'arm_L':('手臂_左',15000),'arm_R':('手臂_右',15000)}),
   '骨':dict(size=4096,parts={'crown':('骨冠',34000),'wing_L':('肩甲骨翼_左',30000),'wing_R':('肩甲骨翼_右',30000)}),
   '蜡布':dict(size=4096,along=.28,parts={'veil':('蜡面纱',26000),'cape_L':('披风_左',8000),'cape_R':('披风_右',8000),'tail_a':('飘带_一',1200),'tail_b':('飘带_二',1200)})}
# 道具：props.py 里的名字、物件名、面数、每像素多少米、原点在图上的高度（长枪在握把，檐钩在绳口，蜡刺在地面）、在 .blend 里摆在哪
PROPS={'长枪':('lance','垂坠针锤长枪',14000,.9*SC,(160,2.45)),'飞羽':('wing','飞羽',8000,1.0/952,(490,3.15)),'檐钩':('hook','檐钩',16000,1.6/1000,(4,3.95)),'蜡刺':('trap','地上蜡刺',26000,1.7/805,(840,5.4))}
def tris(Q): return np.vstack([Q[:,[0,1,2]],Q[:,[0,2,3]]])
def clean(V,F):
    """去掉退化三角形和没用到的点。"""
    a=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1); F=F[a>1e-7]; k,i=np.unique(F,return_inverse=True); return V[k],i.reshape(-1,3).astype(np.int32)
def area(v,f): return .5*np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)
def mesh_of(v,f,name='m'):
    import bpy
    me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); me.loops.add(len(f)*3); me.loops.foreach_set('vertex_index',np.asarray(f,np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,len(f)*3,3,dtype=np.int32)); me.update(calc_edges=True); return me
def collapse(v,f,n):
    """Blender 的减面，能准准压到 n 面。"""
    import bpy
    me=mesh_of(v,f); ob=bpy.data.objects.new('d',me); bpy.context.scene.collection.objects.link(ob); m=ob.modifiers.new('d','DECIMATE'); m.ratio=n/len(f); m.use_collapse_triangulate=True; ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); e=ev.to_mesh(); a=np.empty(len(e.vertices)*3,np.float32); e.vertices.foreach_get('co',a); b=np.empty(len(e.loops),np.int32); e.loops.foreach_get('vertex_index',b); ev.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); return clean(a.reshape(-1,3),b.reshape(-1,3))
def shrink(V,F,n):
    """减面到 n 左右。先拆成一块块连着的壳，按表面积分名额，各减各的：不然长薄的骨刃会先被压没。"""
    import fast_simplification as fs
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    V,F=clean(V.astype(np.float32),F); e=np.vstack([F[:,:2],F[:,1:]]); k,lb=connected_components(coo_matrix((np.ones(len(e),np.int8),(e[:,0],e[:,1])),shape=(len(V),)*2),directed=False); lf=lb[F[:,0]]; ar=np.bincount(lf,area(V,F),k); cnt=np.bincount(lf,minlength=k); w=ar**.8; goal=np.minimum(np.maximum(n*w/w.sum(),28),cnt).astype(int); od=np.argsort(lf,kind='stable'); cut=np.r_[0,np.cumsum(cnt)]; vs,fs_,o=[],[],0
    for c in range(k):
        v,f=clean(V,F[od[cut[c]:cut[c+1]]])
        if len(f)>40000 and len(f)>12*goal[c]:      # 特别密的先粗压一遍，省时间
            v1,f1=clean(*fs.simplify(v,f,target_count=int(10*goal[c]),agg=4)); v,f=(v1,f1) if area(v1,f1).sum()>.96*ar[c] else (v,f)
        if len(f)>goal[c]*1.05: v,f=collapse(v,f,int(goal[c]))
        vs.append(v); fs_.append(f+o); o+=len(v)
    return np.vstack(vs),np.vstack(fs_)
def tnormals(V,F): return normals(V,np.c_[F,F[:,2]].astype(np.int32))
def bake(name,size=None):
    import xatlas, look, paint, props
    from scipy.spatial import cKDTree
    from scipy import ndimage as ndi
    from PIL import Image
    if name in PROPS: k,cn,nf,_,_=PROPS[name]; g=dict(size=2048,parts={k:(cn,nf)})
    else: g=G[name]
    size=size or g['size']; t0=time.time(); say=lambda *a: print(name,round(time.time()-t0,1),*a,flush=True)
    S=props.scene(k) if name in PROPS else look.scene(1700,40); V,Q,N,M,P,A=S; C,R,K,Wx=paint.paint(S); say('上色好')
    lv,lf,lp=[],[],[]; o=0; hi=[]
    for p,a,b in P:
        if p not in g['parts']: continue
        q=Q[(Q[:,0]>=a)&(Q[:,0]<b)]-a; v,f=shrink(V[a:b].astype(np.float32),tris(q).astype(np.int32),g['parts'][p][1]); lv.append(v); lf.append(f+o); lp+=[p]*len(f); o+=len(v); hi.append(np.arange(a,b))
    v,f,lp,hi=np.vstack(lv),np.vstack(lf).astype(np.uint32),np.array(lp),np.concatenate(hi); say('轻模',len(f),'面')
    n0=tnormals(v,f.astype(np.int32)); at=xatlas.Atlas(); at.add_mesh(v,f,n0.astype(np.float32)); co=xatlas.ChartOptions(); co.max_iterations=1; co.max_cost=3.0; co.normal_deviation_weight=1.2; po=xatlas.PackOptions(); po.resolution=size; po.padding=4; po.bilinear=True; po.create_image=False; at.generate(co,po); vm,F,uv=at[0]; say('展开',at.chart_count,'块','利用率',round(float(at.utilization),2) if np.ndim(at.utilization)==0 else at.utilization)
    # xatlas 不改面的顺序
    v2=v[vm]; F=F.astype(np.int32); n2=n0[vm]; nc=tnormals(v2,F); n2=np.where(((n2*nc).sum(1)<.80)[:,None],nc,n2)      # 薄刃的两面各用各的法线，不然刃口会渲出黑边
    np.savez(W+name+'.npz',V=v2,F=F,UV=uv,N=n2,part=lp)
    T=tangents_of(v2,F,uv,n2); say('切线')
    s=Shot(np.stack([uv[:,0]*size,0*uv[:,0],uv[:,1]*size],1),np.c_[F,F[:,2]].astype(np.int32),W=size,H=size,cx=size/2,cz=size/2,scale=1.0,ss=1); pos=s.attr(v2).astype(np.float32); nl=unit(s.attr(n2)); tl=s.attr(T[:,:3]); tl=unit(tl-(tl*nl).sum(1,keepdims=True)*nl); sg=np.sign(s.attr(T[:,3])); say('贴图像素',len(pos))
    zs=np.array([1,1,g.get('along',1.)],np.float32); tr=cKDTree(V[hi]*zs); d,i=tr.query(pos*zs,k=6 if zs[2]==1 else 14,workers=4);      # along：竖着的蜡条和布褶顺着条子抹匀，沟底才不会一点一点地黑
    I=hi[i]; say('找最近点',round(float(np.percentile(d[:,0],95)),2))
    ag=np.einsum('ijk,ik->ij',N[I],nl); w=np.exp(-(d/ .42)**2*.5)*np.clip(ag-.05,0,1)+1e-9*np.exp(-d); w/=w.sum(1,keepdims=True); w=w.astype(np.float32); mix=lambda X: np.einsum('ij,ijk->ik',w,X[I]) if X.ndim==2 else (w*X[I]).sum(1)
    np.savez(W+f'{name}_投影.npz',I=I.astype(np.int32),w=w,hit=s.hit)
    nh=unit(mix(N)); bt=np.cross(nl,tl)*sg[:,None]; nt=np.stack([(nh*tl).sum(1),(nh*bt).sum(1),np.clip((nh*nl).sum(1),.05,1)],1); nt=unit(nt)
    say('存法线',len(nt)); out=saver(name,size,s.hit); out('法线',nt*.5+.5,(.5,.5,1),90); colour(out,mix,(C,R,A,M)); say('贴图存好')
def saver(name,size,hit):
    """把每个贴图像素的值填回一张图，块边往外溢 12 像素，存 JPG。"""
    from scipy import ndimage as ndi
    from PIL import Image
    dist,ix=ndi.distance_transform_edt(~hit,return_indices=True); pad=dist<12; a,b=ix[0][pad],ix[1][pad]
    def out(n,X,fill,q,k=1):
        im=np.empty((size,size,X.shape[1]),np.float32); im[:]=np.array(fill,np.float32); im[hit]=X; im[pad]=im[a,b]; Image.fromarray((np.clip(im,0,1)*255+.5).astype(np.uint8)).reduce(k).save(W+f'{name}_{n}.jpg',quality=q,subsampling=0)
    return out
def colour(out,mix,PT):
    C,R,A,M=PT; srgb=lambda x: np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-6,1)**(1/2.4)-.055)
    out('底色',srgb(np.clip(mix(C),0,1)),(.15,.15,.15),90); out('遮挡粗糙金属',np.stack([mix(A),mix(R),np.clip(mix(M[:,1]),0,1)*.55],1),(1,.6,0),88,2)
def recolour(name):
    """只重算颜色、粗糙、金属（形和展开都没动时用，几十秒）。"""
    import look, paint, props
    S=props.scene(PROPS[name][0]) if name in PROPS else look.scene(1700,40); C,R,K,Wx=paint.paint(S); z=np.load(W+f'{name}_投影.npz'); I,w,hit=z['I'],z['w'],z['hit']; mix=lambda X: np.einsum('ij,ijk->ik',w,X[I]) if X.ndim==2 else (w*X[I]).sum(1); colour(saver(name,len(hit),hit),mix,(C,R,S[5],S[3])); print(name,'重上色好',flush=True)
def tangents_of(V,F,uv,N):
    """每个点的切线，和 Blender/glTF 用的 MikkTSpace 一致：直接让 Blender 算。返回 (x,y,z,正负)。"""
    import bpy
    me=mesh_of(V,F,'t'); u=me.uv_layers.new(name='UV'); u.data.foreach_set('uv',uv[F.ravel()].astype(np.float32).ravel()); me.normals_split_custom_set_from_vertices(N.astype(np.float32)); me.calc_tangents(uvmap='UV'); t=np.empty(len(F)*9,np.float32); b=np.empty(len(F)*3,np.float32); me.loops.foreach_get('tangent',t); me.loops.foreach_get('bitangent_sign',b); t=t.reshape(-1,3); k=F.ravel(); T=np.zeros((len(V),4)); S=np.zeros(len(V))
    for c in range(3): T[:,c]=np.bincount(k,t[:,c],len(V))
    S=np.bincount(k,b,len(V)); T[:,:3]=unit(T[:,:3]+1e-9); T[:,3]=np.where(S>=0,1,-1); bpy.data.meshes.remove(me); return T
def assemble(out):
    import bpy
    os.makedirs(out,exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.unit_settings.system='METRIC'; col=bpy.data.collections.new('垂蜡檐羽'); sc.collection.children.link(col); root=bpy.data.objects.new('垂蜡檐羽',None); col.objects.link(root); root.empty_display_size=.3; nt=0
    def material(name):
        m=bpy.data.materials.new('材质_'+name); m.use_nodes=True; T=m.node_tree; bs=next(n for n in T.nodes if n.type=='BSDF_PRINCIPLED'); im={}
        for k in ('底色','法线','遮挡粗糙金属'):
            i=bpy.data.images.load(W+f'{name}_{k}.jpg'); i.name=f'{name}_{k}'; i.colorspace_settings.name='sRGB' if k=='底色' else 'Non-Color'; i.pack(); n=T.nodes.new('ShaderNodeTexImage'); n.image=i; n.location=(-700,{'底色':300,'遮挡粗糙金属':0,'法线':-300}[k]); im[k]=n
        L=T.links.new; L(im['底色'].outputs[0],bs.inputs['Base Color']); sp=T.nodes.new('ShaderNodeSeparateColor'); sp.location=(-400,0); L(im['遮挡粗糙金属'].outputs[0],sp.inputs[0]); L(sp.outputs[1],bs.inputs['Roughness']); L(sp.outputs[2],bs.inputs['Metallic']); nm=T.nodes.new('ShaderNodeNormalMap'); nm.location=(-400,-300); L(im['法线'].outputs[0],nm.inputs['Color']); L(nm.outputs[0],bs.inputs['Normal'])
        gn=bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')      # glTF 导出器认这个组里的 Occlusion
        if not gn.interface.items_tree: gn.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
        q=T.nodes.new('ShaderNodeGroup'); q.node_tree=gn; q.location=(0,-400); L(sp.outputs[0],q.inputs['Occlusion']); bs.inputs['Specular IOR Level'].default_value=.35; return m
    def put(cn,V,F,uv,N,k0,m,to,par=None):
        k,r=np.unique(F,return_inverse=True); r=r.reshape(-1,3); me=mesh_of(V[k]*k0,r,cn); me.polygons.foreach_set('use_smooth',np.ones(len(r),bool)); u=me.uv_layers.new(name='UV'); u.data.foreach_set('uv',uv[k][r.ravel()].astype(np.float32).ravel()); me.normals_split_custom_set_from_vertices(N[k].astype(np.float32)); me.materials.append(m); me.validate(); ob=bpy.data.objects.new(cn,me); to.objects.link(ob); ob.parent=par; return ob
    for name,g in G.items():
        z=np.load(W+name+'.npz'); m=material(name)
        for p,(cn,_) in g['parts'].items(): ob=put(cn,z['V'],z['F'][z['part']==p],z['UV'],z['N'],SC,m,col,root); nt+=len(ob.data.polygons)
    kit=bpy.data.collections.new('道具'); sc.collection.children.link(kit); np_=0
    for name,(k,cn,_,k0,(py,x)) in PROPS.items():
        if not os.path.exists(W+name+'.npz'): continue
        z=np.load(W+name+'.npz'); ob=put(cn,z['V']-[0,0,GZ-py],z['F'],z['UV'],z['N'],k0,material(name),kit); lo=min(v[2] for v in ob.bound_box); ob.location=(x,0,-lo if k!='trap' else 0); np_+=len(ob.data.polygons)
    w=bpy.data.worlds.new('天'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.52,.53,.56,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
    from mathutils import Vector
    def look(ob,to): ob.rotation_euler=(Vector(to)-ob.location).to_track_quat('-Z','Y').to_euler()
    rig=bpy.data.collections.new('灯和镜头'); sc.collection.children.link(rig)
    for n,p,e,sz,c in (('主光',(-2.6,-3.6,4.8),420,2.2,(1,.98,.95)),('辅光',(4,-3,2.4),90,3,(.88,.93,1)),('后光',(2.2,3.8,4.2),260,1.6,(.95,.97,1))):
        l=bpy.data.lights.new(n,'AREA'); l.energy=e; l.size=sz; l.color=c; o=bpy.data.objects.new(n,l); o.location=p; look(o,(0,0,1.8)); rig.objects.link(o)
    ca=bpy.data.cameras.new('镜头'); ca.lens=85; co=bpy.data.objects.new('镜头',ca); co.location=(4.6,-9.0,2.1); look(co,(0,.1,1.75)); rig.objects.link(co); sc.camera=co; sc.render.resolution_x,sc.render.resolution_y=1080,1500; sc.view_settings.view_transform='Standard'
    def glb(fn,obs):
        bpy.ops.object.select_all(action='DESELECT')
        for o in obs: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=out+fn,export_format='GLB',use_selection=True,export_image_format='AUTO',export_tangents=False,export_yup=True)
    glb('垂蜡檐羽_手工版.glb',[root,*root.children])
    if len(kit.objects): glb('垂蜡檐羽_道具.glb',list(kit.objects))
    bpy.ops.wm.save_as_mainfile(filepath=out+'垂蜡檐羽_手工版.blend',compress=True); print('面数 人',nt,'道具',np_,{f:round(os.path.getsize(out+f)/1e6,1) for f in sorted(os.listdir(out)) if f.endswith(('.glb','.blend'))},'MB')
if __name__=='__main__':
    if sys.argv[1]=='色': [recolour(n) for n in sys.argv[2:]]
    elif sys.argv[1]=='烘': bake(sys.argv[2],*(int(a) for a in sys.argv[3:4]))
    else: assemble(sys.argv[2].rstrip('/')+'/')
