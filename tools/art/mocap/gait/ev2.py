"""叠好以后，脚相对“匀速往前的那个点”怎么走：什么时候踩住、什么时候离地。"""
from fold import *
def world(F):
    """脚掌根、脚踝、脚尖、胯中点，相对匀速往前的点（米，缩到主角腿长）。再叠一遍。"""
    nm=["ballR","ankR","endR","kneeR","hipR","ballL","ankL","endL","kneeL","hipL","mid","neck","head"]; src=lambda a:{"ball":"ToeBase","ank":"Foot","end":"ToeBase_End","knee":"Leg","hip":"UpLeg"}[a[:-1]]
    A=[];Yy=[];W=[]
    for i,T in enumerate(F.takes):
        t0,Tc=F.P[i]; ph=(T.t-t0)/Tc; ro=np.stack([F.lin[i,0,k]+F.lin[i,1,k]*T.t for k in range(3)],1); ro[:,2]-=F.lin[i,0,2]
        Q=[]
        for a in nm: Q.append((T.p(("Right" if a[-1]=="R" else "Left")+src(a)) if a[-1] in "RL" and a not in("neck",) else (T.p("LeftUpLeg")+T.p("RightUpLeg"))/2 if a=="mid" else T.p("Neck" if a=="neck" else "Head"))-ro)
        Q=np.stack(Q,1); A.append(basis(ph,F.K)); Yy.append(Q); W.append(F.w[i]); Q2=Q[:,[5,6,7,8,9,0,1,2,3,4,10,11,12]]*np.array([1,-1,1]); A.append(basis(ph+.5,F.K)); Yy.append(Q2); W.append(F.w[i])
        # 每条的地面高低不一样，先减掉：踩着时脚掌的高
    A=np.concatenate(A); W=np.concatenate(W)[:,None]; Yy=np.concatenate(Yy); C=np.linalg.lstsq(A*W,Yy.reshape(len(Yy),-1)*W,rcond=None)[0]; return nm,lambda ph:(basis(np.atleast_1d(ph),F.K)@C).reshape(-1,len(nm),3)
if __name__=="__main__":
    K=int(sys.argv[1]); T=[Take(n) for n in sys.argv[2:]]; P0=[]
    for t in T:
        a,b=strikes(t,"R"),strikes(t,"L"); d=np.concatenate([np.diff(a),np.diff(b)]); Tc=float(np.median(d)) if len(d) else 2*abs(a[0]-b[0]); P0.append([a[0] if len(a) else b[0]-Tc/2,Tc])
    F=Fold(T,K,P0); nm,w=world(F); v=np.mean([F.lin[i,1,0] for i in range(len(T))]); Tc=np.mean([p[1] for p in F.P]); print("速 %.3f 一圈 %.3fs 走 %.3f 米"%(v,Tc,v*Tc))
    ph=np.arange(-0.06,1.0,0.02); q=w(ph); dq=(w(ph+1e-3)-w(ph-1e-3))/2e-3/Tc+np.array([v,0,0])
    print("圈    掌x    掌z   尖z   踝x    踝z   膝x | 掌速   踝速  尖速 | 脚斜 | 胯z  颈x 头x")
    for i,p in enumerate(ph): d=q[i,0]-q[i,1]; print("%5.2f %6.3f %.3f %.3f %6.3f %.3f %6.3f| %5.2f %5.2f %5.2f | %6.1f | %.3f %.3f %.3f"%(p,q[i,0,0],q[i,0,2],q[i,2,2],q[i,1,0],q[i,1,2],q[i,3,0],dq[i,0,0],dq[i,1,0],dq[i,2,0],math.degrees(math.atan2(d[2],d[0])),q[i,10,2],q[i,11,0],q[i,12,0]))
