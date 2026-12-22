"""从主角图集的遮罩（G = 刀）里量每一帧刀的两头：柄头那端、刀尖（相对脚底，朝前为正，往下为正，像素）。
用法：python3 blade_trace.py <工程> <出 json>   —— feel/刀刃.json 就是它写的"""
import json,sys
import numpy as np
from PIL import Image
base,out=sys.argv[1],sys.argv[2]
d=json.load(open(base+'/hero/hero_sprites.json',encoding='utf8'))
M=np.asarray(Image.open(base+'/hero/hero_mask.png').convert('RGBA'))
C=np.asarray(Image.open(base+'/hero/hero_color.png').convert('RGBA'))
res={}
for m in ('duanshui','nilin','zhezhu','jinghong','chuanlin','lueying','huima','tayun','duanyue'):
    a=d['anims'][m]; W,H=a['frame_w'],a['frame_h']; ox,oy=a['origin']; cols=a.get('cols',999)
    rows=[]; prev=None
    for i in range(a['frames']):
        x=(i%cols)*W; y=a['row_y']+(i//cols)*H
        g=M[y:y+H,x:x+W]; c=C[y:y+H,x:x+W]
        ys,xs=np.nonzero((g[...,1]>127)&(c[...,3]>127))
        if len(xs)<6:
            rows.append(None); continue
        P=np.stack([xs-ox+0.5,ys-oy+0.5],1).astype(float)
        mu=P.mean(0); u,s,vt=np.linalg.svd(P-mu,full_matrices=False); ax=vt[0]
        t=(P-mu)@ax; e0=mu+ax*t.min(); e1=mu+ax*t.max()
        # 刀尖 = 离身子（胸口 (0,-34)）远的那头；和上一帧差太多就按上一帧的方向认
        b=np.array([0.0,-34.0])
        tip,hilt=(e1,e0) if np.hypot(*(e1-b))>=np.hypot(*(e0-b)) else (e0,e1)
        if prev is not None and np.hypot(*(tip-prev[1]))>np.hypot(*(hilt-prev[1]))+6 and np.hypot(*(tip-hilt))>14 and np.hypot(*(hilt-prev[0]))>np.hypot(*(tip-prev[0])):
            tip,hilt=hilt,tip
        rows.append([round(float(v),1) for v in (*hilt,*tip)]); prev=(hilt,tip)
    res[m]=rows
json.dump(res,open(out,'w'),ensure_ascii=False)
for m,rows in res.items():
    a=d['anims'][m]; tk=0; line=[]
    last=None
    for i,r in enumerate(rows):
        k=a['kinds'][i] if i<len(a.get('kinds',[])) else ''
        sp=0 if r is None or last is None else np.hypot(r[2]-last[2],r[3]-last[3])
        if i<=max(j for j,kk in enumerate(a['kinds']) if kk in('hit','land'))+1:
            line.append(f"{tk}{'*' if k in('hit','land') else ''}:{'-' if r is None else f'({r[2]:.0f},{r[3]:.0f}) v{sp:.0f}'}")
        last=r if r is not None else last; tk+=a['ticks'][i]
    print(m,' '.join(line)); print()
