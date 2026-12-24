"""烘完以后换几件：在备好的高面里删掉旧的、放上新的，存到另一个目录，新件单独烘点色。REG 写哪一件、哪一块、删不删旧的、补不补新的。
用法（在 twin_hall 里）：blender-py patch1.py 源目录 新目录"""
import os,sys,time,pickle,numpy as np
sys.path.insert(0,'/home/user/h1chenf-site/tools/art/blender/twin_hall'); sys.path.insert(0,'/home/user/work/twin/scratch')
import bpy, bmesh, igl
import plan as p, scene, tone, shrine
from kit import M, ss
from forms import Part
from mathutils import Matrix
from patchreg import REG, world_tris
src,dst=sys.argv[1:3]; os.makedirs(dst,exist_ok=True); t=time.time()
P=pickle.load(open(tone.OUT,'rb')); old_hi=pickle.load(open('/home/user/work/twin/lite/hi_并前.pkl','rb')); bpy.ops.wm.open_mainfile(filepath=f'{src}/hires.blend'); s=bpy.context.scene; names=[]
gap=lambda g,V,F: np.sqrt(igl.point_mesh_squared_distance(g.astype(float),V.astype(float),F.astype(np.int64))[0])
for no,(part,mat,obj,where,cut,add,rings) in enumerate(REG):
    V2,F2=world_tris(P[part])
    if cut is not None:
        me=bpy.data.objects[obj].data; n=len(me.polygons); c=np.empty(n*3,np.float32); me.polygons.foreach_get('center',c); c=c.reshape(-1,3); k=np.empty(n,np.int32); me.polygons.foreach_get('material_index',k); ix=np.flatnonzero(where(c)&np.isin(k,[i for i,m in enumerate(me.materials) if m and m.name==mat])); bad=ix[gap(c[ix],V2,F2)>cut]; bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.faces[i] for i in bad],context='FACES_ONLY'); bm.to_mesh(me); bm.free(); print(part,'那一块',len(ix),'面，删',len(bad))
    if add is not None:
        O=[d for n,d in old_hi.items() if n.startswith(part+'_'+mat)]; ov=np.vstack([d['V'] for d in O]); of=np.vstack([d['T']+o for d,o in zip(O,np.r_[0,np.cumsum([len(d['V']) for d in O])[:-1]])]); of=of[~(where(ov[of].mean(1))&(gap(ov[of].mean(1),V2,F2)>cut))] if cut is not None else of; m,x=P[part].meshes[0]; at=P[part].at or [np.eye(4)]
        for j,T in enumerate(at):
            V,F=tone.tris(m); K=np.concatenate(m.C); V=tone.world(V,T if P[part].at else None).copy(); g=V[F].mean(1); i=np.flatnonzero(where(g)); i=i[gap(g[i],ov,of)>add]; pick=np.zeros(len(F),bool); pick[i]=True
            for r in range(rings): u=np.zeros(len(V),bool); u[F[pick]]=True; pick|=u[F].any(1)&((g[:,2]>25)|(part!='蜡帘')|(where.__name__=='lone'))                      # 往外多接几圈，盖住接口
            F=F[pick]
            if part=='蜡帘' and where.__name__=='veil': e=np.array([0,-8.,1.5])-V; V=V+(.05*ss(24,26,V[:,2]))[:,None]*e/np.linalg.norm(e,axis=1)[:,None]
            else: e=np.array([0,-8.,1.5])-V; V=V+.012*e/np.linalg.norm(e,axis=1)[:,None]
            if np.linalg.det(np.array(T)[:3,:3])<0: F=F[:,::-1]
            u=np.zeros(len(V),bool); u[F]=True; q=np.cumsum(u)-1; name=f'蜡_檐角{part}{no}{j+1}'; P[name]=Part('补',[(M().add(V[u],q[F],K[u]),x)]); print(name,'补',len(i),'面',V[u].min(0).round(1),V[u].max(0).round(1))
mats={x:bpy.data.materials[x] for x in ('蜡','柱','帘')}
scene.place(P,mats,['蜡_檐角']); only={q for o in s.objects if o.type=='LIGHT' for q in (o.light_linking.receiver_collection,o.light_linking.blocker_collection) if q}; out,where_={},{}
for o in [o for o in s.objects if o.name.startswith('蜡_檐角')]:
    T0=o.matrix_world.copy(); o.data=o.data.copy(); o.data.transform(T0); o.matrix_world=Matrix.Identity(4)
    if T0.determinant()<0: o.data.flip_normals()
    home=next((obj for part,_,obj,*_ in REG if part in o.name[4:]),'高_1'); m=o.data; v=np.empty(len(m.vertices)*3,np.float32); m.vertices.foreach_get('co',v); m.attributes.new('物坐标','FLOAT_VECTOR','POINT').data.foreach_set('vector',v); m.calc_loop_triangles(); T=np.empty(len(m.loop_triangles)*3,np.int32); m.loop_triangles.foreach_get('vertices',T); q=np.empty(len(m.vertices)*4,np.float32); m.color_attributes['tone'].data.foreach_get('color',q)
    for x in only:
        if home in x.objects: x.objects.link(o)
    V=v.reshape(-1,3); T=T.reshape(-1,3); out[o.name]=dict(V=V,T=T,mat=np.zeros(len(T),np.int32),mats=[m.materials[0].name],M=np.eye(4),parent='',tone=q.reshape(-1,4)); where_[o.name]=home; print(o.name,home,V.shape,T.shape,'深浅',q.reshape(-1,4)[:,:3].mean(0).round(3))
for f,x in (('hi.pkl',out),('where.pkl',where_),('条.pkl',{})): pickle.dump(x,open(f'{dst}/{f}','wb'))
if not os.path.exists(f'{dst}/eye.pkl'): os.symlink('/home/user/work/twin/lite/eye.pkl',f'{dst}/eye.pkl')
bpy.ops.wm.save_as_mainfile(filepath=f'{dst}/hires.blend',compress=False); print(round(time.time()-t,1),'s')
