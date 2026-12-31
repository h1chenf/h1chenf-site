"""黑屏里缝一块，那三套试做。用法跟 t_sl 一样，只是底下垫的是黑屏里闷下去的雨。t_sew.py [-n 遍数] 名字开头..."""
import sys,warnings; sys.path.insert(0,'/tmp/sfx/src'); warnings.filterwarnings('ignore')
import t_ar; from t_ar import *; from zc.sew import *
t_ar.ALL=SEW; t_ar.RN=lp(np.asarray(RN[:FS*40],float),400,2)*db(-11)          # sound.gd 的 HUSH
if __name__=='__main__':
    A=sys.argv[1:]; N=6
    if '-n' in A: i=A.index('-n'); N=int(A[i+1]); A=A[:i]+A[i+2:]
    K=[k for k in SEW if not A or any(k.startswith(a) for a in A)]
    print('坏：屁 猪 哼 兽 焰 爆 枪 嗝 喘       ',' '.join(f'{int(c):4d}' for c in C))
    with ProcessPoolExecutor(3) as ex:
        for k,g,a,b,v,t,l in ex.map(one,[(k,N) for k in K]):
            o=np.argsort(-a)[:9]; q=np.argsort(-b)[:9]; print(f'{k:11s}音量{g:6.1f} 长{np.mean(l):5.0f} 最响{np.round(t).astype(int).tolist()} 该{SEW[k][4]*1000:.0f}\n    ',' '.join(f'{v_:4.0f}' for v_ in v),'\n    坏 ',' '.join(f'{a[i]*100:.0f}/{b[i]*100:.0f}' for i in IB),'｜',' '.join(f'{names[i][:18]}{a[i]*100:.0f}' for i in o),'｜闷着的雨里',' '.join(f'{names[i][:14]}{b[i]*100:.0f}' for i in q),flush=True)
