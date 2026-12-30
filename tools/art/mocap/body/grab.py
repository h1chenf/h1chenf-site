"""刀在背上哪儿，右手才够得着、握得顺：肘绕一圈、手绕着刀柄拧一圈、刀柄在掌心里斜几度，全试一遍，挑最顺的。胸口坐标，主角站直的样子。
  python grab.py            刀顺着自己往上蹿 0 到 26 厘米，手各得折成什么样
真人的极限拿这几条比：肘弯 145 度、手腕 60 度（握着东西 35 度才舒服）、前臂往里往外各拧 80 度左右。"""
from mc3 import *
UR,FR,PALM=0.278,0.255,0.088; S=np.array([0.004,-0.190,1.475])        # 上臂、小臂、掌心多长；右肩耸起来以后在哪
def best(M,d,S=S,top=1):
    """M 护手底下那一点，d 刀尖方向 → 前几名：（代价，肘弯，腕弯，前臂拧，肘在哪，腕在哪，手朝哪，掌心斜几度，上臂指哪）"""
    d=unit(d); G=np.asarray(M,float)-d*0.088; a=unit(np.cross(d,[0.3,1,0.2])); out=[]
    for phi in range(0,360,6):
        e=B.rot(d,phi)@a
        for tl in range(-20,39,6):
            t=math.radians(tl); f=unit(e*math.cos(t)+d*math.sin(t)); z=unit(d-f*(d@f)); Rh=np.stack([np.cross(f,z),f,z],1); W=G-Rh@np.array([-0.02,PALM,0]); v=W-S; L=np.linalg.norm(v)
            if L>UR+FR-0.005 or L<abs(UR-FR)+0.02: continue
            n=v/L; x=(UR*UR-FR*FR+L*L)/(2*L); rho=math.sqrt(max(UR*UR-x*x,0)); u1=unit(Z-n*n[2]) if abs(n[2])<0.98 else unit(X-n*n[0]); u2=np.cross(n,u1); flex=180-math.degrees(math.acos(np.clip((UR*UR+FR*FR-L*L)/(2*UR*FR),-1,1)))
            for q in np.radians(np.arange(0,360,8)):
                E=S+n*x+rho*(math.cos(q)*u1+math.sin(q)*u2); u=(E-S)/UR; fo=(W-E)/FR; wr=math.degrees(math.acos(np.clip(fo@f,-1,1))); h=unit(np.cross(u,fo)); th=unit(z-fo*(z@fo)); tw=math.degrees(math.atan2(th@h,th@np.cross(h,fo)))
                c=(wr/35)**2+(max(0,flex-142)/8)**2+(max(0,abs(tw)-65)/15)**2+(max(0,-0.05-u[0])/0.15)**2+(max(0,0.35-u[2])/0.25)**2+(max(0,E[1]+0.13)/0.03 if E[2]>1.5 else 0)**2+(max(0,u[1])/0.2)**2; out.append((c,flex,wr,tw,E,W,f,tl,u))
    return sorted(out,key=lambda q:q[0])[:top]
if __name__=="__main__":
    _,M,d,_e=SHEATH["back"]
    for sl in (0.0,0.10,0.14,0.18,0.20,0.22,0.26): q=best(M-unit(d)*sl,d)[0]; print("蹿 %2.0f 厘米  代价%5.1f  肘弯%.0f 腕弯%.0f 前臂拧%.0f  肘(%.2f %.2f %.2f) 腕(%.2f %.2f %.2f) 掌心斜%d"%(sl*100,q[0],q[1],q[2],q[3],*q[4],*q[5],q[7]))
