"""把换一段壳的那三回接成一段（go2.sh 工程 dark 目录 1280x720 30 --deaths=0|8|16 录的，录出来总是 1280 宽）。cut_dark.py 目录0 目录8 目录16：每回留 前 秒到 后 秒，中间黑一下接过去，血条右边写一行是第几回。整个往上挪一截，底下空出来给播放条，不然正好盖住血条"""
import json,subprocess,sys,os
P='/tmp/sfx/page/clips/'; D=sys.argv[1:4]; SAY=['头一回碎：缝一块粗布','换裹躯：两块皮子','换披衣：三块大衣']; FONT='/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'; LEAD=1.1; TAIL=1.75; FD=.22
cut=[]; at=[]; T=0.
for d in D:
    ev=json.load(open(d+'/dark.json')); f=lambda n:[e[0] for e in ev if e[1]==n][0]/60; a=f('# 开始')-LEAD; b=f('# 醒')+TAIL; cut.append((a,b)); at.append([(round(e[0]/60-a+T,2),e[1].split('/')[-1]) for e in ev if a<=e[0]/60<=b]); T+=b-a
inp=[]; fl=[]
for i,(d,(a,b)) in enumerate(zip(D,cut)):
    n=b-a; inp+=['-ss',f'{a:.5f}','-t',f'{n:.5f}','-i',d+'/dark.avi']
    fl.append(f"[{i}:v]fps=30,format=yuv420p,drawtext=fontfile={FONT}:text='{SAY[i]}':x=330:y=654:fontsize=25:fontcolor=0xcfcabd,crop=1280:590:0:130,pad=1280:720:0:0:black,scale=960:540,fade=t=in:d={FD},fade=t=out:st={n-FD:.3f}:d={FD}[v{i}];[{i}:a]afade=t=in:d={FD},afade=t=out:st={n-FD:.3f}:d={FD}[a{i}]")
fl.append(''.join(f'[v{i}][a{i}]' for i in range(len(D)))+f'concat=n={len(D)}:v=1:a=1[v][a]')
subprocess.run(['ffmpeg','-y','-loglevel','error',*inp,'-filter_complex',';'.join(fl),'-map','[v]','-map','[a]','-map_metadata','-1','-c:v','libx264','-preset','slow','-crf','22','-profile:v','high','-pix_fmt','yuv420p','-g','60','-c:a','aac','-b:a','256k','-movflags','+faststart',P+'long_shell.mp4'],check=True)
subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',f'{LEAD+.72:.3f}','-i',P+'long_shell.mp4','-frames:v','1','-q:v','3',P+'long_shell.jpg'],check=True)
print(round(T,2),'秒',os.path.getsize(P+'long_shell.mp4')//1024,'KB'); [print(x) for x in at]
