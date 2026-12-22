"""主角 v4 第一步：去掉用户 Tripo 模型头顶后的发髻球和两条发带（12-16 用户要求）。

    blender-py debun.py 输入.glb 输出.glb

做法：把发髻上的点（头顶偏后、在头骨椭球外面）压回头骨椭球面，再在曲面上反复做拉普拉斯
松弛把压扁的那片摊平（边界不动），不删面、不补洞，拓扑不变。头后两条发带是单独的小零件，直接删。
椭球参数是按这个模型（高 1.0、朝 +X）量的。
"""
import bpy,sys,bmesh,math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[1])
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
C=Vector((0.018,0.0,0.905)); R=Vector((0.068,0.056,0.072))
def r_of(p): return math.sqrt(((p.x-C.x)/R.x)**2+((p.y-C.y)/R.y)**2+((p.z-C.z)/R.z)**2)
def proj(p,s=1.0): return C+(p-C)*(s/r_of(p))
bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
# 删头后发带：小零件
seen=set(); kill=[]
for vv in bm.verts:
    if vv.index in seen: continue
    st=[vv]; comp=[]; seen.add(vv.index)
    while st:
        x=st.pop(); comp.append(x)
        for e in x.link_edges:
            w=e.other_vert(x)
            if w.index not in seen: seen.add(w.index); st.append(w)
    cen=sum((v.co for v in comp),Vector())/len(comp)
    if len(comp)<20 and cen.z>0.85 and cen.x<-0.02: kill+=comp
bmesh.ops.delete(bm,geom=kill,context='VERTS')
# 发髻上的点：头顶偏后、在头骨外
REG=lambda p: p.z>0.885 and p.x<0.04
bun=[v for v in bm.verts if REG(v.co) and r_of(v.co)>0.995]
print('bun verts',len(bun))
# 先全部压回头骨面，再在曲面上反复做拉普拉斯松弛（边界=没被压的点，固定）
S=set(bun)
for v in bun: v.co=proj(v.co,1.0)
for it in range(400):
    newp={}
    for v in bun:
        nb=[e.other_vert(v).co for e in v.link_edges]
        newp[v]=sum(nb,Vector())/len(nb)
    for v,p in newp.items(): v.co=proj(p,1.0)
# 再把边界外一圈也轻轻松弛，去掉接缝处的棱
ring=set(w for v in bun for e in v.link_edges for w in e.verts if w not in S and REG(w.co))
for it in range(8):
    newp={}
    for v in ring:
        nb=[e.other_vert(v).co for e in v.link_edges]
        newp[v]=v.co*0.5+sum(nb,Vector())/len(nb)*0.5
    for v,p in newp.items():
        q=proj(p,1.0)
        v.co=q if r_of(p)>1.0 else p
# 发带根部若还剩薄片（头后外凸很多的点），也压回去
extra=[v for v in bm.verts if v.co.z>0.86 and v.co.x<-0.02 and r_of(v.co)>1.08]
print('extra',len(extra))
for v in extra: v.co=proj(v.co,1.0)
bm.normal_update()
bm.to_mesh(o.data); o.data.update()
bpy.ops.export_scene.gltf(filepath=sys.argv[2],export_format='GLB')
