"""认一下这台机器的处理器。云端重启以后常常换一台，上一台照自己的处理器编出来的东西这台跑不了，一跑就是 Illegal instruction，什么也不说。
import 它的时候看一眼：跟上回不是同一种，就把编好的 .so 扔掉，用到的时候自己重编。TAG 给看样台的着色器缓存起文件夹名，一种处理器一份。"""
import glob, hashlib, os, re

OUT = os.environ.get('TAPER_PROPS', '/tmp/taper-props')
try: TAG = hashlib.md5(re.search(r'^flags.*$', open('/proc/cpuinfo').read(), re.M)[0].encode()).hexdigest()[:8]
except Exception: TAG = 'any'
MESA = os.path.join(OUT, 'mesa-' + TAG)

os.makedirs(OUT, exist_ok=True)
_mark = os.path.join(OUT, 'cpu')
if not (os.path.exists(_mark) and open(_mark).read() == TAG):
    for _f in glob.glob(OUT + '/*.so'):
        try: os.remove(_f)
        except OSError: pass          # 几个一起跑，别人先删了
    open(_mark, 'w').write(TAG)

if __name__ == '__main__': print(MESA)
