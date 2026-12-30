"""把 录一段.gd 录下来的整段切成试听页用的片子，封面取里头一格。cut2.py tailor|tower [开头跳过几秒] [封面在第几秒]"""
import json,subprocess,sys,os
F='/tmp/sfx/gd9/'; P='/tmp/sfx/page/clips/'; W=sys.argv[1]; skip=float(sys.argv[2]) if len(sys.argv)>2 else 0.; at=float(sys.argv[3]) if len(sys.argv)>3 else 6.
CROP={'tailor':'crop=1280:576:0:0,scale=960:432','tower':'scale=960:540'}[W]
ev=json.load(open(F+W+'.json')); a=[e[0] for e in ev if e[1]=='# 开始'][0]/60+skip; b=[e[0] for e in ev if e[1]=='# 完'][0]/60; n=b-a
subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',f'{a:.5f}','-t',f'{n:.5f}','-i',F+W+'.avi','-vf',CROP,'-af',f'afade=t=in:d=0.25,afade=t=out:st={n-.6:.3f}:d=0.6','-map_metadata','-1','-c:v','libx264','-preset','slow','-crf','23','-profile:v','high','-pix_fmt','yuv420p','-g','60','-c:a','aac','-b:a','256k','-movflags','+faststart',f'{P}long_{W}.mp4'],check=True)
subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',f'{at:.3f}','-i',f'{P}long_{W}.mp4','-frames:v','1','-q:v','3',f'{P}long_{W}.jpg'],check=True)
print(W,round(n,2),'秒',os.path.getsize(f'{P}long_{W}.mp4')//1024,'KB'); print('页上说得着的几刻：',[(round(e[0]/60-a,1),e[1].split('/')[-1]) for e in ev if e[1].split('/')[-1] in('gold','pull','pull2','shut','hook','seam','twirl','home','parry')])
