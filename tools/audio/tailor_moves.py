"""裁缝那一个来回里什么时候该有动静：两片刃尖一格走几米、胯转多快、脚哪一格踩下去、哪一段贴着地滑。只读动作数据，照着排声音的时间表。"""
import json,gzip,numpy as np,sys
D='/tmp/sfx/g/taper/foes/tailor/data/'; J=json.load(open(D+'act1.json')); P=np.frombuffer(gzip.open(D+'act1_pose.bin.gz').read(),np.float32).reshape(-1,J['stride'])
LEAD=J['beat']['lead']
def yaw(q): x,y,z,w=q.T; return np.unwrap(np.arctan2(2*(w*y+x*z),1-2*(y*y+z*z)))
def clip(n):
    c=J['clips'][n]; a=c['at']; root=np.array(c['root']); tip=np.array(c['tip']); tip=tip.copy(); tip[...,0]+=root[:len(tip),None]; f=np.array(c['foot']); return c,P[a:a+c['n']],root,tip,f
if __name__=='__main__':
    n=sys.argv[1] if len(sys.argv)>1 else 'lai'; c,p,root,tip,f=clip(n); off=LEAD if n=='lai' else 0
    v=np.linalg.norm(np.diff(tip,axis=0),axis=2)*60; print('刃尖一秒几米（右、左），每 4 格取最快的一格；行首是拍子格')
    print(p.shape, 'hits',[(h['id'],h['src'],h['kind'],[w-off for w in h['win']]) for h in c['hits']])
    for a in range(0,len(v),40): print(f'{a-off:5d} 右 '+' '.join(f'{v[i:i+4,0].max():4.0f}' for i in range(a,min(a+40,len(v)),4))+'\n      左 '+' '.join(f'{v[i:i+4,1].max():4.0f}' for i in range(a,min(a+40,len(v)),4)))
    for k,w in ((0,'右脚'),(2,'左脚')):
        s=f[:,k]; h=f[:,k+1]; on=[i-off for i in range(1,len(s)) if s[i]>0 and s[i-1]==0]; up=[i-off for i in range(1,len(s)) if s[i]==0 and s[i-1]>0]; print(w,'踩下',[(o,int(s[o+off]),round(float(h[max(0,o+off-12):o+off].max()),2)) for o in on],'抬起',up,'用到的数',sorted(set(s)))
    # 裙摆：挂在胯上的布骨头，转到人外头去，一秒几米；胯自己一秒转多少度
    def rot(q,v): x,y,z,w=np.moveaxis(q,-1,0); u=np.stack([x,y,z],-1); t=2*np.cross(u,v); return v+w[...,None]*t+np.cross(u,t)
    def mul(a,b): ax,ay,az,aw=np.moveaxis(a,-1,0); bx,by,bz,bw=np.moveaxis(b,-1,0); return np.stack([aw*bx+ax*bw+ay*bz-az*by,aw*by-ax*bz+ay*bw+az*bx,aw*bz+ax*by-ay*bx+az*bw,aw*bw-ax*bx-ay*by-az*bz],-1)
    q=lambda i:p[:,2+4*i:6+4*i]; hq=mul(q(0),q(1)); car=np.array(J['car'][J['nb']:]) if len(J['car'])>J['nc'] else np.array(J['car']); o=2+4*J['nb']
    cp=p[:,o:o+7*J['nc']].reshape(len(p),J['nc'],7); sk=np.where(np.array(J['car'][-J['nc']:])==1)[0]
    for lay,(a,b) in dict(pq=(0,3),qp=(4,7)).items():
        w=rot(np.repeat(hq[:,None],len(sk),1),cp[:,sk,a:b]); w[...,0]+=root[:len(w),None]; hv=np.linalg.norm(np.diff(w,axis=0),axis=2)*60; print(lay,'布骨头离胯多远',np.round(np.percentile(np.linalg.norm(cp[0,sk,a:b],axis=1),[10,50,90]),2))
        if lay=='pq': HV=hv
    far=np.linalg.norm(cp[0,sk,0:3],axis=1); hem=far>np.percentile(far,66); yv=np.abs(np.diff(yaw(hq)))*60*180/np.pi
    print('裙摆一秒几米（最外头三分之一，取中间那个）/ 胯一秒转几度，每 8 格')
    for a in range(0,len(HV),80): print(f'{a-off:5d} 摆 '+' '.join(f'{np.median(HV[i:i+8,hem]):4.1f}' for i in range(a,min(a+80,len(HV)),8))+'\n      转 '+' '.join(f'{yv[i:i+8].mean():4.0f}' for i in range(a,min(a+80,len(HV)),8)))
    F=J['beat']['frame']; print('拍子格 → 动作格',{k:round(F[k+LEAD]-LEAD) for k in (-72,0,40,80,160,200,240,250,284,290,320,334,344,412,424,440,500,572,640) if k+LEAD<len(F)}, len(F))
