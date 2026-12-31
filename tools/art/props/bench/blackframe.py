# 把拍好的画面涂黑：比天暗的都涂成黑，看剩下的影子像什么。blackframe.py 出图 列数 "字=>图=>门槛" …
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
out,cols=sys.argv[1],int(sys.argv[2]); it=[a.split('=>') for a in sys.argv[3:]]; w,h,b,g=960,540,34,10
F=ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',22); R=-(-len(it)//cols); S=Image.new('L',(cols*w+(cols+1)*g,R*(h+b)+g),20); d=ImageDraw.Draw(S)
for i,(t,p,k) in enumerate(it):
    a=np.asarray(Image.open(p).convert('L').resize((w,h),Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6))).astype(float)
    x=g+(i%cols)*(w+g); y=g+(i//cols)*(h+b); S.paste(Image.fromarray(np.where(a<float(k),10,175).astype('u1')),(x,y)); d.text((x+4,y+h+3),t,font=F,fill=215)
S.save(out,quality=90); print(S.size)
