"""把 new/ 比 base/（用户电脑上现在的文件）多改的那些打成一个包：feel.tgz、旧md5.txt、新md5.txt、装.sh。
用法：python3 pack.py 出到哪。装法：整个文件夹放进电脑的 交接/新手感_日期/装进去的/，在 device_bash 里跑 装.sh。"""
import os, sys, hashlib, tarfile, filecmp
A, B, O = '/home/user/feel/base', '/home/user/feel/new', sys.argv[1]
def files(r):
    s = set()
    for d, ds, fs in os.walk(r):
        if '.godot' in ds: ds.remove('.godot')
        s |= {os.path.relpath(os.path.join(d, f), r) for f in fs if not f.endswith('.uid')}
    return s
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
fa, fb = files(A), files(B)
gone = sorted(fa - fb)
assert not gone, ('电脑上有、这边没有', gone[:5])
ch = sorted(f for f in fb if f not in fa or not filecmp.cmp(f'{A}/{f}', f'{B}/{f}', shallow=False))
os.makedirs(O, exist_ok=True)
with tarfile.open(f'{O}/feel.tgz', 'w:gz') as t:
    for f in ch: t.add(f'{B}/{f}', arcname=f)
open(f'{O}/旧md5.txt', 'w', encoding='utf8', newline='\n').write(''.join(f'{md5(f"{A}/{f}")}  {f}\n' for f in ch if f in fa))
open(f'{O}/新md5.txt', 'w', encoding='utf8', newline='\n').write(''.join(f'{md5(f"{B}/{f}")}  {f}\n' for f in ch))
open(f'{O}/装.sh', 'w', encoding='utf8', newline='\n').write('''# 在 device_bash 里跑：bash 装.sh 游戏文件夹 交接文件夹
# 先核对电脑上的文件还是合并时的那一份，再备份，再写进去，最后逐个核对。解包放在临时目录，写的时候用 cat 覆盖（不用删文件的权限）。
set -e
G="$1"; J="$2"; P="$J/装进去的"; W=$(mktemp -d)
cd "$G"
md5sum -c --quiet "$P/旧md5.txt" || { echo "电脑上的文件和合并时不一样，先别装"; exit 1; }
while read -r h f; do mkdir -p "$J/改前/$(dirname "$f")"; cat "$f" > "$J/改前/$f"; done < "$P/旧md5.txt"
( cd "$J/改前" && md5sum -c --quiet "$P/旧md5.txt" ) && echo "备份好了"
tar -xzf "$P/feel.tgz" -C "$W"
while read -r h f; do mkdir -p "$(dirname "$f")"; cat "$W/$f" > "$f"; done < "$P/新md5.txt"
md5sum -c --quiet "$P/新md5.txt" && echo "装好了，$(wc -l < "$P/新md5.txt") 个文件都对"
rm -rf "$W"
''')
print('要写', len(ch), '个文件，其中改原有的', sum(f in fa for f in ch), '个；包', os.path.getsize(f'{O}/feel.tgz') // 1024, 'KB')
print('\n'.join(f for f in ch if f in fa))
