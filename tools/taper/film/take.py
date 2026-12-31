#!/usr/bin/env python3
"""从烛城自己的资产库里拿几件，放进 taper/rooms/film/assets/（这个文件夹不进仓库），配好引擎的导入设置。

用法（在仓库根目录）:
    python3 tools/taper/film/take.py zc_rock_ramp zc_reed_a zc_cliff_e      拿这几件
    …… --lib <文件夹>       先去这儿找，能写好几个；里头分 模型/、贴图/、清单/ 的，或者全堆在一起的都行。没有再找云端的资产库、别的串还在改先借用的
拿完让引擎导入一遍：godot --headless --path taper --import

别手抄：手抄的贴图引擎不给做一级一级缩小的小图，远处会一闪一闪，还整张不压缩地占着显存。
"""
import argparse, glob, json, os, shutil, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch

SHARED = '/mnt/project-files/art-tools/'
LIBS = [SHARED + '烛城资产库_12-30'] + sorted(glob.glob(SHARED + '塔外资产_共用/借用_*'))
FINE = 'zc_grain_dark_rock_02.png'                   # 崖壁、洞壁共用的细粒


def mats(glb):
    """模型里用到哪几套贴图：材质名就是套名。"""
    with open(glb, 'rb') as f:
        n = struct.unpack('<I', f.read(20)[12:16])[0]
        doc = json.loads(f.read(n))
    return sorted({m['name'] for m in doc.get('materials', [])})


def find(libs, sub, name):
    for lib in libs:
        for p in (os.path.join(lib, sub, name), os.path.join(lib, name)):
            if os.path.exists(p):
                return p
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('names', nargs='+')
    ap.add_argument('--lib', action='append')
    a = ap.parse_args()
    libs = (a.lib or []) + LIBS
    tex, models = (os.path.join(fetch.OUT, d) for d in ('tex', 'models'))
    for d in (tex, models):
        os.makedirs(d, exist_ok=True)
    lost, sets = [], set()
    for name in a.names:
        src = find(libs, '模型', name + '.glb')
        if src is None:
            lost.append(name + '.glb')
            continue
        shutil.copyfile(src, os.path.join(models, name + '.glb'))
        fall = find(libs, '清单', name + '_怎么掉.json')         # 会掉的（踢下来的梯子）：怎么掉算好了一份，跟模型放一起，kit.whole() 自己认
        if fall is not None:
            shutil.copyfile(fall, os.path.join(models, os.path.basename(fall)))
        sets.update(mats(src))
    for s in sorted(sets):
        nor = ''
        for kind in ('nor', 'alb', 'arm'):           # 先凹凸：糙度那张导入时要照着它修
            src = next((p for p in (find(libs, '贴图', '%s_%s.%s' % (s, kind, e)) for e in ('png', 'webp', 'jpg')) if p), None)
            if src is None:
                lost.append('%s_%s' % (s, kind))
                continue
            for old in glob.glob(os.path.join(tex, '%s_%s.*' % (s, kind))):
                os.remove(old)                       # 换过格式的，旧的那张不留着，不然引擎先认它
            to = os.path.join(tex, os.path.basename(src))
            shutil.copyfile(src, to)
            nor = fetch.res_path(to) if kind == 'nor' else nor
            fetch.write_import(to, kind, nor)
    src = find(libs, '贴图', FINE)
    if src is None:
        lost.append(FINE)
    else:
        to = os.path.join(tex, FINE)
        shutil.copyfile(src, to)
        fetch.write_import(to, 'fine')
        with open(to + '.import', encoding='utf-8') as f:
            had = f.read()
        with open(to + '.import', 'w', encoding='utf-8', newline='\n') as f:
            f.write(had.replace('compress/high_quality=false', 'compress/high_quality=true'))      # 四路都是数，压粗了细粒会一格一格的
    print('拿了 %d 件，%d 套贴图，放在 %s' % (len(a.names) - sum(x.endswith('.glb') for x in lost), len(sets), fetch.OUT))
    if lost:
        raise SystemExit('没找到：' + '、'.join(lost))


if __name__ == '__main__':
    main()
