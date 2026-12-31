# 一张涂黑：blacksheet.py 出图 列数 "件=字" …。小于二十个像素的白点是画的时候漏的，不是洞，补上
import sys,os,json,struct,subprocess
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as N
out,cols=sys.argv[1],int(sys.argv[2]); L=[x.split('=') for x in sys.argv[3:]]; W,h=640,480; H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K='/tmp/taper-props/kit'; J=[]
for n,t in L:
    b=open(f'{K}/models/zc_{n}.glb','rb').read(); g=json.loads(b[20:20+struct.unpack('<I',b[12:16])[0]]); A=[g['accessors'][p['attributes']['POSITION']] for m in g['meshes'] for p in m['primitives']]
    lo=[min(c['min'][i] for c in A) for i in range(3)]; hi=[max(c['max'][i] for c in A) for i in range(3)]; c=[(p+q)/2 for p,q in zip(lo,hi)]; view=max((hi[1]-lo[1])*1.25,((hi[0]-lo[0])*1.16)*h/W); o=f'/tmp/_bs_{n}.png'
    J.append((t,o,subprocess.Popen([H+'/../.venv/bin/python',H+'/glance.py','zc_'+n,f'{c[0]:.3f},{c[1]:.3f},{hi[2]:.3f}',f'{view:.3f}',o,'--size',f'{W}x{h}','--yaw=0','--mode','3','--kit',K],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=H)))
    if len(J)%3==0: [j[2].wait() for j in J]
F=ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',22); R=-(-len(J)//cols); S=Image.new('L',(W*cols,(h+30)*R),150); d=ImageDraw.Draw(S)
for i,(t,o,p) in enumerate(J):
    p.wait(); im=np.asarray(Image.open(o).convert('RGB')).astype(int); k=(abs(im-im[2,2]).sum(2)<=3); q,n=N.label(k); z=np.bincount(q.ravel()); k&=z[q]>=20
    x,y=(i%cols)*W,(i//cols)*(h+30); S.paste(Image.fromarray(np.where(k,150,12).astype('u1')),(x,y+30)); d.text((x+12,y+6),t,font=F,fill=0)
S.save(out,quality=92); print(S.size)
