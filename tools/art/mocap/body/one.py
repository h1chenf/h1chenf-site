"""出一格：背着刀空手的、拿着刀的（身子一样）。 one.py 出名 [数]"""
from stance import *
from finish_stand import dress
H=Hero(); nm=sys.argv[1]; kv={}; bl={}
for a in sys.argv[2:]:
    k,v=a.split("="); v=[float(x) for x in v.split(",")]; v=v[0] if len(v)==1 else tuple(v); (bl if k in("th","arm","out") else kv)[k]=v
T,o=build(H,kv,n=8); sts,I=solve(T,H,o); save(H,sts,nm+"_背刀",{},root=np.zeros(8)); print(tell(H,T,sts)); T2,o2=blade_hand(H,T,o,**bl); st2,I=solve(T2,H,o2); save(H,st2,nm+"_拿刀",{},root=np.zeros(8))
i=H.r.i; tip=st2[0]["G"]+st2[0]["d"]*H.r.blade_tip; print("刀尖离地",round(float(tip[2]),3),"刀尖x",round(float(tip[0]),3),"身子差",max(np.abs(sts[0]["head"][i[b]]-st2[0]["head"][i[b]]).max() for b in "hips spine chest neck head thigh_R shin_R foot_R thigh_L shin_L foot_L uarm_L farm_L hand_L".split()))
dress(nm+"_背刀",[[0,0]],n=1); dress(nm+"_拿刀",[[0,1]],n=1)
