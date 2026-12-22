"""python3 crops.py 出图 x0,y0,x1,y1 列数 单格宽 目录:起-止[/隔] ...   （整幅像素坐标）"""
import sys,glob,os
from PIL import Image,ImageDraw
out,box,cols,w=sys.argv[1],tuple(int(v) for v in sys.argv[2].split(',')),int(sys.argv[3]),int(sys.argv[4])
ims=[]
for a in sys.argv[5:]:
    d,r=a.split(':'); r,_,k=r.partition('/'); lo,hi=map(int,r.split('-')); k=int(k or 1)
    for f in sorted(glob.glob(f'/home/user/feel/shots/{d}/*.jpg')):
        n=int(os.path.basename(f)[:4])
        if lo<=n<=hi and (n-lo)%k==0:
            im=Image.open(f).crop(box); h=round(im.height*w/im.width)
            im=im.resize((w,h),Image.LANCZOS if im.width>w else Image.NEAREST)
            ImageDraw.Draw(im).text((3,1),str(n),fill=(255,220,120)); ims.append(im)
r=-(-len(ims)//cols); W,H=ims[0].size
S=Image.new('RGB',(cols*(W+2),r*(H+2)),(70,70,70))
for i,im in enumerate(ims): S.paste(im,((i%cols)*(W+2),(i//cols)*(H+2)))
S.save(out); print(out,S.size,len(ims))
