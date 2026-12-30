import subprocess,sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np
F="/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"; f1=ImageFont.truetype(F,34); f2=ImageFont.truetype(F,26); S="/tmp/mocap/shots/"
def im(n,k): return Image.open(S+"%s/%d.png"%(n,1000+k)).convert("RGB")
def duo(a,b,k,t):
    A,B=im(a,k),im(b,k); C=Image.new("RGB",(1600,900)); C.paste(A,(0,0)); C.paste(B,(0,450)); d=ImageDraw.Draw(C); d.line((0,450,1600,450),fill=(150,158,164),width=3)
    d.text((40,26),"你电脑上现在的",font=f1,fill=(236,239,241)); d.text((40,476),"新的：照真人改过",font=f1,fill=(236,239,241)); d.text((1600-40-d.textlength(t,font=f2),30),t,font=f2,fill=(210,216,221)); return C
def one(k,t):
    C=im("d_ds",k); d=ImageDraw.Draw(C); d.text((40,26),t,font=f1,fill=(236,239,241)); return C
P=[]
P+=[("d_wo","d_wn",k,"走，掉头，走，站住") for k in range(0,287)]
P+=[("d_ro","d_rn",k,"跑，掉头两次，刹住") for k in range(0,281)]
P+=[("d_wo","d_wn",k,"走着掉头，放慢四倍") for k in range(104,146) for _ in range(4)]
P+=[("d_ro","d_rn",k,"跑着掉头，放慢四倍") for k in range(86,122) for _ in range(4)]
P+=[(None,None,k,"慢慢拔刀，再慢慢收回去") for k in range(0,414)]
out=sys.argv[1]; ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1600x900","-r","60","-i","-","-c:v","libx264","-crf","17","-preset","medium","-pix_fmt","yuv420p","-movflags","+faststart",out],stdin=subprocess.PIPE)
last=None
for q in P:
    if q!=last: B=(duo(*q) if q[0] else one(q[2],q[3])).tobytes(); last=q
    ff.stdin.write(B)
ff.stdin.close(); ff.wait(); print(len(P)/60,"秒")
