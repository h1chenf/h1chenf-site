"""用户点头换新身子以后，一条命令装进工程。哪条分支都行，后来又加了什么动作也不碍事，只要骨架还是那 31 根。
    python 换上新身子.py 工程(taper) 算好的那一包(照脊背_12-30/新身子/出) [定稿的模型.glb]
只动 taper/hero/data/ 里五个文件：
  hero.glb       换成新的（没给第三个就用包里那副）
  moves.json     背着的刀换位置，拔、收时刀往上蹿多少
  poses.bin.gz   背着就劈、背着就架、慢拔、慢收，这四段换成照新位置算的；别的动作一格不动。空手走跑不用换：刀背在哪，游戏照 carry 现摆，不看数据里的
  hero.glb.import  打开 ensure_tangents，新身子的凹凸图要它
  cues.json      响声照哪一格放，照换过的动作重算一遍（tools/taper/cues.py）
装完：godot --headless --path taper --import，再 bash taper/check.sh。自检里 t_look 会有两条不过，那是查按 B 换着看的，跟 look.gd、data/new/、B 键一起拿掉。
导入的时候从 hero.glb 里抽出来的三张 hero__*.png 也要提交。要换回来就 git checkout taper/hero/data。"""
import gzip,json,shutil,subprocess,sys
from pathlib import Path
import numpy as np
SWAP=("pi_back","guard_back","draw","sheathe")
def load(d):
    t=json.loads((d/"moves.json").read_text("utf-8")); return t,np.frombuffer(gzip.decompress((d/"poses.bin.gz").read_bytes()),np.float32).reshape(-1,t["floats"]).copy()
def main(game,pack,glb=None):
    d,pack=Path(game)/"hero/data",Path(pack); t,P=load(d); s,Q=load(pack); assert (t["bones"],t["parents"])==(s["bones"],s["parents"]),"骨架不一样，得先整套换模型"
    for k in SWAP:
        a,b=t["clips"][k],s["clips"].get(k+"_new") or s["clips"][k]; assert a["n"]==b["n"],"%s 的长短变了（工程 %d 格，包里 %d 格），这一段要照新位置重算"%(k,a["n"],b["n"])
        P[a["start"]:a["start"]+a["n"]]=Q[b["start"]:b["start"]+b["n"]]; a.update({q:b[q] for q in ("slide","slide_at") if q in b})
    t["carry"]=s["carry"]; say=lambda v:json.dumps(v,ensure_ascii=False,separators=(",",":")); head=[f'"{k}":{say(v)}' for k,v in t.items() if k!="clips"]     # 排法跟 tools/taper/pick_moves.py 一样，改了哪儿看得清
    (d/"moves.json").write_text("{\n"+",\n".join(head+['"clips":{\n'+",\n".join(f' "{k}":{say(v)}' for k,v in t["clips"].items())+"\n}"])+"\n}\n","utf-8")
    (d/"poses.bin.gz").write_bytes(gzip.compress(P.tobytes(),9,mtime=0)); shutil.copyfile(glb or pack/"hero.glb",d/"hero.glb")
    f=d/"hero.glb.import"; f.write_text(f.read_text("utf-8").replace("meshes/ensure_tangents=false","meshes/ensure_tangents=true"),"utf-8") if f.exists() else None
    cue=Path(game).resolve().parent/"tools/taper/cues.py"; subprocess.run([sys.executable,str(cue)],check=True,stdout=subprocess.DEVNULL) if cue.exists() else print("没有 tools/taper/cues.py，响表没重算"); print("换好了",d)
if __name__=="__main__": main(*sys.argv[1:])
