"""把补的几件并进要打包的那一份：lite 目录里的 hi、条色（两套）、sheets。只并一次；原来的存成 *_并前.pkl。用法：patch2.py lite目录 暗目录"""
import sys,os,pickle,shutil,numpy as np, igl
sys.path.insert(0,'/home/user/work/twin/scratch'); from patchreg import REG, world_tris
L,D=sys.argv[1:3]; B='/home/user/work/twin/补'
ld=lambda f: pickle.load(open(f,'rb'))
def keep(f):
    b=f.replace('.pkl','_并前.pkl')
    if not os.path.exists(b): shutil.copy(f,b)
    return ld(b)
def put(f,x): os.path.islink(f) and os.remove(f); pickle.dump(x,open(f,'wb'))
P=ld('/home/user/work/twin/scene.pkl'); hi=keep(f'{L}/hi.pkl'); new=ld(f'{B}/亮/hi.pkl'); gone={}
near=lambda g,V,F: igl.point_mesh_squared_distance(g.astype(float),V.astype(float),F.astype(np.int64))
for part,mat,_,where,tol,_,_ in REG:
    if tol is None: continue
    V2,F2=world_tris(P[part])
    for n,d in hi.items():
        if n.startswith(f'{part}_{mat}'): g=d['V'][d['T']].mean(1); k=np.zeros(len(g),bool); i=np.flatnonzero(where(g)); k[i]=np.sqrt(near(g[i],V2,F2)[0])>tol; gone[n]=gone.get(n,False)|k
print('高面里删',{n:int(k.sum()) for n,k in gone.items()}); out=[]; cut={}
for blocks,tex in keep(f'{L}/sheets.pkl'):
    b2=[]
    for n,V,T,uv in blocks:
        if n in gone and len(T): c=V[T].mean(1); bad=np.any([gone[n][near(c+.7*w*(V[T[:,j]]-c),hi[n]['V'],hi[n]['T'])[1]] for j,w in ((0,0),(0,1),(1,1),(2,1))],0); cut[n]=cut.get(n,0)+int(bad.sum()); T=T[~bad]
        b2.append((n,V,T,uv))
    out.append((b2,tex))
print('低面里删',cut); put(f'{L}/sheets.pkl',out); put(f'{L}/hi.pkl',{**hi,**new})
for d,m in ((L,'亮'),(D,'暗')): c=keep(f'{d}/条色.pkl'); q=ld(f'{B}/{m}/条色.pkl'); put(f'{d}/条色.pkl',{**c,**q}); print(m,[(n[4:],len(x[1]),round(float(x[2].mean()),3)) for n,x in q.items()])
