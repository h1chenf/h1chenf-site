"""把三视图的一块放大、打上坐标格，描线时看：grid.py 输出.png x0 y0 x1 y1 倍率 [格距]   坐标就是原图像素。"""
import sys
from PIL import Image, ImageDraw, ImageFont
REF='/home/user/work/hb/ref/'
def grid(src,box,k,step=10):
    x0,y0,x1,y1=box; im=Image.open(src).convert('RGB').crop(box).resize(((x1-x0)*k,(y1-y0)*k),Image.BICUBIC); d=ImageDraw.Draw(im,'RGBA'); f=ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',max(11,int(k*1.7)))
    for x in range((x0//step+1)*step,x1,step):
        big=x%50==0; d.line([((x-x0)*k,0),((x-x0)*k,im.height)],fill=(220,30,30,150 if big else 60),width=1)
        if x%(step*2)==0: d.text(((x-x0)*k+2,1),str(x),fill=(200,0,0,255),font=f)
    for y in range((y0//step+1)*step,y1,step):
        big=y%50==0; d.line([(0,(y-y0)*k),(im.width,(y-y0)*k)],fill=(20,60,220,150 if big else 60),width=1)
        if y%(step*2)==0: d.text((1,(y-y0)*k+1),str(y),fill=(0,30,200,255),font=f)
    return im
if __name__=='__main__':
    a=sys.argv; grid(REF+'sheet.png',tuple(int(v) for v in a[2:6]),int(a[6]),int(a[7]) if len(a)>7 else 10).save(a[1])
