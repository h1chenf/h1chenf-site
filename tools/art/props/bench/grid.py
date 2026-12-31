# 几张 16 比 9 的图排成格子，底下写字：grid.py 出图 列数 格宽 "字=>图" …
import sys
from PIL import Image, ImageDraw, ImageFont
out,cols,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); it=[a.split('=>') for a in sys.argv[4:]]
h=round(w*9/16); F=ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',22); g=10; b=34
rows=-(-len(it)//cols); S=Image.new('RGB',(cols*w+(cols+1)*g,rows*(h+b)+g),(20,20,20)); d=ImageDraw.Draw(S)
for i,(t,p) in enumerate(it):
    x=g+(i%cols)*(w+g); y=g+(i//cols)*(h+b); S.paste(Image.open(p).convert('RGB').resize((w,h),Image.LANCZOS),(x,y)); d.text((x+4,y+h+3),t,font=F,fill=(215,215,215))
S.save(out,quality=90); print(S.size,out)
