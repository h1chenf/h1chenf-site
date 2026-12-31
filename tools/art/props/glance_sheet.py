#!/usr/bin/env python3
"""几件烘好的摆一张：glance_sheet.py 出图.png 件,件,件 [--yaw 0] [--cell 宽x高] [--mode 0] [--zoom 1]：每件自己量好大小，正好装满一格"""
import sys,json,struct,subprocess,argparse,os
from PIL import Image,ImageDraw
q=argparse.ArgumentParser(); q.add_argument('out'); q.add_argument('names'); q.add_argument('--yaw',default='0'); q.add_argument('--cell',default='960x540'); q.add_argument('--mode',default='0'); q.add_argument('--cols',type=int,default=2); q.add_argument('--kit',default=os.environ.get('TAPER_PROPS','/tmp/taper-props')+'/kit'); a=q.parse_args([' '+x if x[:1]=='-' and x[1:2].isdigit() else x for x in sys.argv[1:]])
W,H=map(int,a.cell.split('x')); here=os.path.dirname(os.path.abspath(__file__)); jobs=[]
for n in a.names.split(','):
    b=open(f'{a.kit}/models/zc_{n}.glb','rb').read(); g=json.loads(b[20:20+struct.unpack('<I',b[12:16])[0]]); lo=[9e9]*3; hi=[-9e9]*3
    for m in g['meshes']:
        if m['name'].endswith('_shell'): continue
        for x in m['primitives']:
            z=g['accessors'][x['attributes']['POSITION']]; lo=[min(*t) for t in zip(lo,z['min'])]; hi=[max(*t) for t in zip(hi,z['max'])]
    c=[(p+q_)/2 for p,q_ in zip(lo,hi)]; view=max((hi[1]-lo[1])*1.12,(hi[0]-lo[0])*1.06*H/W)
    for y in a.yaw.replace(' ','').split(','):
        o=f'/tmp/_sh_{n}_{y}.png'; jobs.append((f'{n} {y}  x {lo[0]:.1f}..{hi[0]:.1f}  y {lo[1]:.1f}..{hi[1]:.1f}',o,subprocess.Popen([sys.executable,here+'/glance.py','zc_'+n,','.join('%.3f'%v for v in (c[0],c[1],hi[2])),'%.3f'%view,o,'--size',a.cell,'--yaw',y,'--mode',a.mode,'--kit',a.kit],stdout=subprocess.DEVNULL)))
        if len(jobs)%3==0: [j[2].wait() for j in jobs]
rows=(len(jobs)+a.cols-1)//a.cols; im=Image.new('L',(W*a.cols,H*rows),160)
for i,(t,o,p) in enumerate(jobs):
    p.wait(); c=Image.open(o).convert('L'); ImageDraw.Draw(c).text((8,6),t,fill=0); im.paste(c,(W*(i%a.cols),H*(i//a.cols)))
im.save(a.out); print(a.out,im.size)
