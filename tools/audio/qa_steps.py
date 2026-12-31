"""后添的脚步跟原来的比：从雨里露出多少、脚跟在第几毫秒、多长、像不像不该像的东西（敲门、放屁、枪、泡泡）、左右偏多少"""
import sys,os,glob,json,warnings; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); warnings.filterwarnings('ignore')
from levels3 import *; from t_ar import tell; from make5 import COM,FART,SHUN5,names; from concurrent.futures import ProcessPoolExecutor
import csv
LD=('甲_踏水','乙_踩实','丁_踏木')
def one(a):
    p,g,k=a; s=sf.read(p)[0]; e=np.sqrt(np.convolve((s**2).mean(1),np.ones(96)/96,'same')); on=int(np.argmax(e>e.max()*.25))/48; A=[tell(s,g,k*3+j*101) for j in range(3)]; q=np.mean([x[0] for x in A],0); w=np.mean([x[1] for x in A],0)
    odd=sorted(((max(q[j]-l,w[j]-l),names[j]) for j,l in SHUN5),reverse=True)[0]; b=np.array(bands(s*10**(g/20))); c=b.sum(1) if b.ndim>1 else b
    return p,mean([s],g),on,len(s)/FS,float(q[FART]),float(max(q[names.index('Knock')],q[names.index('Door')])),odd,20*np.log10(rms(s[:,0])/rms(s[:,1])),float((c*np.arange(len(c))).sum()/c.sum())
if __name__=='__main__':
    L=json.load(open(F+'levels.json')); J=[]
    for ld in LD:
        for d in sorted(glob.glob(f'{F}2_脚步/{ld}/*/')):
            b=d.split('/')[-2]
            if ld!='丁_踏木' and b=='3披衣': continue
            J+=[(p,L[f'{ld}/{b}'],i) for i,p in enumerate(sorted(glob.glob(d+'*.wav')))]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,J,chunksize=4))
    G={}
    for r in R: h=os.path.basename(r[0])[:-4].rsplit('_',1); G.setdefault((r[0].split('/')[-3],r[0].split('/')[-2],h[0]),([],[]))[int(h[1])>(4 if h[0].startswith('walk') else 3)].append(r)
    f=lambda S,i:np.array([r[i] for r in S]); worst=0
    for k,(o,n) in G.items():
        d=10*np.log10(f(n,1).mean()/f(o,1).mean()); worst=max(worst,abs(d)); print(f"{k[0]}{k[1]:5s}{k[2]:7s} 雨里 原{f(o,1).mean():5.1f}（{f(o,1).min():.1f}到{f(o,1).max():.1f}） 新{f(n,1).mean():5.1f}（{f(n,1).min():.1f}到{f(n,1).max():.1f}） 脚跟 {f(o,2).mean():.0f}/{f(n,2).mean():.0f}毫秒（新的 {f(n,2).min():.0f}到{f(n,2).max():.0f}） 屁 {f(o,4).max():.2f}/{f(n,4).max():.2f} 敲门 {f(o,5).max():.2f}/{f(n,5).max():.2f} 最不对 {max(o,key=lambda r:r[6][0])[6][0]:+.2f}{max(o,key=lambda r:r[6][0])[6][1]}/{max(n,key=lambda r:r[6][0])[6][0]:+.2f}{max(n,key=lambda r:r[6][0])[6][1]} 偏 {f(o,7).mean():+.1f}/{f(n,7).mean():+.1f} 高低 {f(o,8).mean():.1f}/{f(n,8).mean():.1f}",flush=True)
    print('轻重平均差得最多',round(worst,2),'分贝')
