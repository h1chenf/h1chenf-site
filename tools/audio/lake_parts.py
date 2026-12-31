"""水面那一段拆开看：每一层单独存下来、单独听一遍（听声模型），再跟崖边那片大雨叠起来量。lake_parts.py save | look"""
import sys,os,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
import make_beds as M; from make_beds import *; import numpy as np
D='/tmp/sfx/out/beds/lake/'; os.makedirs(D,exist_ok=True)
if sys.argv[1]=='save':
    got={}; M.loop_hp=lambda y,f:y
    import types; src=open('/tmp/sfx/src/make_beds.py').read(); a=src.index('def water('); b=src.index('def tell('); code=src[a:b].replace('y=sum(v for k,v in P.items() if parts is None or k in parts); return loop_hp(tame(y),60)','return P'); exec(compile(code,'water','exec'),M.__dict__)
    P=M.water(np.random.default_rng(sum(map(ord,'water'))*17+3))
    for k,v in P.items(): np.save(D+k+'.npy',loop_hp(v,60) if False else v.astype(np.float32))
    print({k:round(20*np.log10(rms(v)),1) for k,v in P.items()})
else:
    from hear import say; P={k[:-4]:np.load(D+k) for k in sorted(os.listdir(D))}
    for nm,ks in (('near',['near']),('far',['far']),('big',['big']),('wash',['wash']),('lap',['lap']),('lap+body',['lap','body']),('雨',['near','far','big','wash']),('全',list(P))): y=sum(P[k] for k in ks); say(nm,at_lufs(y,-23.).mean(1)[:FS*20],7)
