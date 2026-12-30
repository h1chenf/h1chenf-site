"""让谷歌的听声模型（YAMNet）说说像什么。它不懂好坏，只能看认不认得出是雨、是脚步。用法 hear.py [-w 窗秒] 文件..."""
import sys; sys.path.insert(0,'/tmp/sfx/src')
import numpy as np, csv, os
from meter import load
from ai_edge_litert.interpreter import Interpreter
M='/tmp/audio/tag/'
names=[r['display_name'] for r in csv.DictReader(open(M+'yamnet_class_map.csv'))]
it=Interpreter(M+'yamnet.tflite'); it.allocate_tensors(); I=it.get_input_details()[0]; O=it.get_output_details()
def score(x):
    """x：48k 单声道；返回 521 类的分（各个 0.975 秒窗取最大和平均）"""
    from scipy.signal import resample_poly
    y=resample_poly(x,1,3).astype(np.float32); y=y/max(1e-6,np.abs(y).max())*.7; n=int(I['shape'][0]) if len(I['shape'])==1 else int(I['shape'][-1])
    if n<100: it.resize_tensor_input(I['index'],[len(y)]); it.allocate_tensors(); it.set_tensor(I['index'],y); it.invoke(); s=it.get_tensor(O[0]['index']); return s.reshape(-1,521)
    out=[]
    if len(y)<n: y=np.r_[y,np.zeros(n-len(y),np.float32)]
    for i in range(0,len(y)-n+1,n//2): it.set_tensor(I['index'],y[i:i+n].reshape(I['shape'])); it.invoke(); out.append(it.get_tensor(O[0]['index']).reshape(-1)[:521].copy())
    return np.array(out)
def say(nm,x,k=6):
    s=score(x).mean(0); o=np.argsort(-s)[:k]; print(f'{nm[:26]:26s}',' '.join(f'{names[i]} {s[i]*100:.0f}' for i in o),flush=True)
if __name__=='__main__':
    for p in sys.argv[1:]: say(os.path.basename(p),load(p,mono=True)[:48000*12])
