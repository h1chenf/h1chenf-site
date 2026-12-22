"""把 new/ 同步到 clip/（只在渲短片时用）：main.gd 里按真实时间走的计时换成按格走，一格一张图才对得上。clip/ 不许往用户电脑装。"""
import os, shutil, filecmp
A, B = '/home/user/feel/new', '/home/user/feel/clip'
seen, n = set(), 0
for d, ds, fs in os.walk(A):
    if '.godot' in ds: ds.remove('.godot')
    for f in fs:
        a = os.path.join(d, f); r = os.path.relpath(a, A); b = os.path.join(B, r); seen.add(r)
        if r == 'main.gd' or (os.path.exists(b) and filecmp.cmp(a, b, shallow=False)): continue
        os.makedirs(os.path.dirname(b), exist_ok=True)
        if os.path.exists(b): os.chmod(b, 0o644)
        shutil.copyfile(a, b); n += 1
s = open(A + '/main.gd', newline='', encoding='utf8').read()
open(B + '/main.gd', 'w', newline='', encoding='utf8').write(s.replace('Time.get_ticks_msec()', 'int(Engine.get_process_frames() * 1000.0 / 60.0)'))
for d, ds, fs in os.walk(B):
    if '.godot' in ds: ds.remove('.godot')
    for f in fs:
        r = os.path.relpath(os.path.join(d, f), B)
        if r not in seen: os.remove(os.path.join(d, f)); print('去掉', r)
print('同步了', n, '个文件')
