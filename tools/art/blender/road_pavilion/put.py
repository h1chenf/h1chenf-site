# put.py 名字 工程/taper '{…房间 json…}'：把 sil/名字.glb 和它的草放进试拍的房间 rooms/one/
import sys, os, json, shutil
n = sys.argv[1]; d = os.path.join(sys.argv[2], "rooms/one"); q = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sil")
base = {"keep": [], "hang": True, "lamp": [0.0, 2.32, -3.1], "halo_back": [0.0, -0.25, -3.4], "clear": [-5.6, 7.0, -7.05, -0.55], "drips": [[-4.2, 2.0, 3.24, -0.33, 0.0]]}
base.update(q); w = os.path.join(here, n + ".weeds.json")
if os.path.exists(w): base["weeds"] = json.load(open(w))
os.makedirs(d, exist_ok=True); shutil.copy(os.path.join(here, n + ".glb"), d); json.dump(base, open(os.path.join(d, n + ".json"), "w"))
