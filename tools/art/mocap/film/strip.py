"""strip.py 出.png 从 到 隔 名字…：几条片子一格一格排开，上下对照（裁中间）"""
import sys; from PIL import Image, ImageDraw
out,a,b,st=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); N=sys.argv[5:]; import os; cw=int(os.environ.get("CW","420")); sc=float(os.environ.get("SC","0.5")); x0=int(os.environ.get("X0","0"))
rows=[]
for nm in N:
    F=[Image.open("/tmp/mocap/shots/%s/%d.png"%(nm,1000+i)).convert("RGB") for i in range(a,b,st)]; W,H=F[0].size; q=[f.crop((W//2-cw//2+x0,0,W//2+cw//2+x0,H)).resize((int(cw*sc),int(H*sc))) for f in F]; [ImageDraw.Draw(im).text((4,4),str(a+k*st),fill=(255,220,120)) for k,im in enumerate(q)]; rows.append(q)
per=int(os.environ.get("PER","12")); w,h=rows[0][0].size; n=len(rows[0]); L=(n+per-1)//per; im=Image.new("RGB",(w*per,h*len(rows)*L+6*L))
for l in range(L):
    for r,q in enumerate(rows):
        for k,f in enumerate(q[l*per:(l+1)*per]): im.paste(f,(w*k,l*(h*len(rows)+6)+r*h))
im.save(out); print(im.size)
