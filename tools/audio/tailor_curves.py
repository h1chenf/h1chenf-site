"""把裁缝每段动作里要出声的几条线抄出来：裙摆、两片刃尖、两只脚一秒几米，脚哪一格踩下去。存成 zc/tailor.json，算声音、排时间表都从这儿拿。
她的动作改了（taper/foes/tailor/act1.json 重出了），重跑一遍它，再 make4.py 重做那几样。用法 tailor_curves.py [工程在哪]"""
import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from tailor_moves import *
from scipy.ndimage import gaussian_filter1d as gs
def rot(q,v): x,y,z,w=np.moveaxis(q,-1,0); u=np.stack([x,y,z],-1); t=2*np.cross(u,v); return v+w[...,None]*t+np.cross(u,t)
def mul(a,b): ax,ay,az,aw=np.moveaxis(a,-1,0); bx,by,bz,bw=np.moveaxis(b,-1,0); return np.stack([aw*bx+ax*bw+ay*bz-az*by,aw*by-ax*bz+ay*bw+az*bx,aw*bz+ax*by-ay*bx+az*bw,aw*bw-ax*bx-ay*by-az*bz],-1)
def curves(n):
    c,p,root,tip,f=clip(n); q=lambda i:p[:,2+4*i:6+4*i]; hq=mul(q(0),q(1)); o=2+4*J['nb']; cp=p[:,o:o+7*J['nc']].reshape(len(p),J['nc'],7); sk=np.where(np.array(J['car'][-J['nc']:])==1)[0]
    w=rot(np.repeat(hq[:,None],len(sk),1),cp[:,sk,:3]); w[...,0]+=root[:len(w),None]; h=np.linalg.norm(np.diff(w,axis=0),axis=2)*60; far=np.linalg.norm(cp[0,sk,:3],axis=1); hem=np.sort(h[:,far>np.percentile(far,60)],axis=1); hem=hem[:,hem.shape[1]//2:].mean(1)          # 最外头那一圈里，甩得快的那半
    v=np.linalg.norm(np.diff(tip,axis=0),axis=2)*60; G={}; P={}; rest=np.array(J['rest']); par=J['par']
    def solve(i):
        if i in G: return
        if par[i]<0: G[i]=q(i); P[i]=np.zeros((len(p),3)); return
        solve(par[i]); G[i]=mul(G[par[i]],q(i)); P[i]=P[par[i]]+rot(G[par[i]],np.repeat((rest[i]-rest[par[i]])[None],len(p),0))
    def foot(nm): i=J['names'].index(nm); solve(i); a=P[i].copy(); a[:,0]+=root[:len(a)]; return np.linalg.norm(np.diff(a,axis=0),axis=1)*60
    st=[]
    for k,who in ((0,'R'),(2,'L')):
        s=f[:,k]; hh=f[:,k+1]; st+=[(i,who,int(s[i]),round(float(hh[max(0,i-14):i].max()),2)) for i in range(1,len(s)) if s[i]>0 and s[i-1]==0]
    r=lambda x:[round(float(a),1) for a in np.r_[x[:1],x]]; return dict(n=c['n'],hem=r(gs(hem,1.2)),R=r(v[:,0]),L=r(v[:,1]),fR=r(foot('foot_R')),fL=r(foot('foot_L')),steps=sorted(st),hits=[(h['id'],h['win']) for h in c['hits']])
if __name__=='__main__':
    O={k:curves(k) for k in J['clips']}; F=J['beat']['frame']; O['beat']={str(b):F[b+LEAD] for b in range(-LEAD,len(F)-LEAD)}; json.dump(O,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'zc','tailor.json'),'w'),separators=(',',':'))
    for k,v in O.items():
        if k!='beat': print(k,v['n'],'踩下',v['steps'],'打',v['hits'])
