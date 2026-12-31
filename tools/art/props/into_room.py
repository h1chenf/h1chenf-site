#!/usr/bin/env python3
"""把要用脚本装的家什（灯、晾着的布、歇着的背架、接漏的一溜、石轮、挂着的箱子、吊板）整套放进新工程的 taper/rooms/film/：模型、贴图、脚本、着色器一次放好。普通的件用房间那条串的 tools/taper/film/take.py 就行，不用这个。

用法：
    python3 tools/art/props/into_room.py dry lamp --to <仓库的那份拷贝>        dry = 晒坪的布连三根木桩，lamp = 吊着的、立着的两盏灯，
                                                                            rest = 蒙着毯子的背架，leak = 接漏的一溜，wheel = 石轮，hung = 挂在崖外的箱子，
                                                                            jar = 枯灰岗的破缸灯，basin = 吊桥桥头的铜盆灯，bosun = 修栈道的吊板
    …… --lib <文件夹>                                                      从哪儿拿，里头要有 模型/ 和 贴图/；不写就是云端的资产库
放完让引擎导入一遍：godot --headless --path taper --import
然后照 stage/ 里那一份脚本开头写的那几行摆。
"""
import argparse, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = '/mnt/project-files/art-tools/烛城资产库_12-30'
KITS = {
    'dry': dict(models=['zc_dry', 'zc_dry_post_lean', 'zc_dry_post_fork', 'zc_dry_post_snap'], moves=['zc_dry_move.res', 'zc_dry_turn.res'], fine=['zc_dry_weave.png'], script=['dry.gd'],
                shade=['dry_cloth.gdshader', 'dry_bits.gdshader', 'dry_drop.gdshader', 'dry_move.gdshaderinc']),
    'lamp': dict(models=['zc_lamp_cage', 'zc_lamp_cage_horn', 'zc_lamp_post', 'zc_lamp_bask', 'zc_lamp_bask_horn', 'zc_lamp_lash'], moves=[], fine=[], script=['lamp.gd'],
                 shade=['lamp_flame.gdshader', 'lamp_frame.gdshader', 'lamp_horn.gdshader', 'lamp_iron.gdshader']),
    'rest': dict(models=['zc_rest_cloth', 'zc_pack_rest'], moves=['zc_rest_move.res', 'zc_rest_turn.res'], fine=['zc_dry_weave.png'], script=['rest.gd', 'drop.gd'],
                 shade=['dry_cloth.gdshader', 'dry_drop.gdshader', 'dry_move.gdshaderinc', 'drop.gdshader']),
    'leak': dict(models=['zc_leak_pot', 'zc_leak_mortar', 'zc_leak_drawer', 'zc_leak_basin', 'zc_leak_base', 'zc_leak_bowl', 'zc_leak_cord'], moves=[], fine=[], script=['leak.gd', 'drop.gd'], shade=['drop.gdshader', 'pool.gdshader', 'run.gdshader']),
    'wheel': dict(models=['zc_wheel_grind', 'zc_wheel_grind_stone', 'zc_wheel_grind_tread', 'zc_wheel_grind_rod', 'zc_wheel_grind_pot'], moves=[], fine=[], script=['wheel.gd', 'drop.gd'], shade=['drop.gdshader']),
    'hung': dict(models=['zc_trunk_hung', 'zc_trunk_snag'], moves=[], fine=[], script=['hung.gd', 'drop.gd'], shade=['drop.gdshader']),
    'jar': dict(models=['zc_lamp_jar'], moves=[], fine=['zc_lamp_jar_glow.png'], script=['lamp_open.gd'], shade=['lamp_glow.gdshader', 'lamp_air.gdshader', 'lamp_flame.gdshader']),
    'basin': dict(models=['zc_lamp_basin'], moves=[], fine=['zc_lamp_basin_glow.png'], script=['lamp_open.gd'], shade=['lamp_glow.gdshader', 'lamp_air.gdshader', 'lamp_flame.gdshader']),
    'bosun': dict(models=['zc_bosun_board', 'zc_bosun_pin', 'zc_bosun_rope'], moves=[], fine=[], script=['bosun.gd'], shade=[]),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('kits', nargs='+', choices=sorted(KITS)); ap.add_argument('--to', required=True); ap.add_argument('--lib')
    a = ap.parse_args()
    film = os.path.join(a.to, 'taper', 'rooms', 'film'); tools = os.path.join(a.to, 'tools', 'taper', 'film')
    if not os.path.isdir(film):
        raise SystemExit('%s 里没有 taper/rooms/film/' % a.to)
    take = os.path.join(tools, 'take.py')
    if not os.path.exists(take):
        raise SystemExit('那份仓库里没有 tools/taper/film/take.py，分支太旧，先跟上')
    sys.path.insert(0, tools)
    import fetch
    def pick(sub, f):                                            # --lib 里没有的（细纹那张三套布共用），再去资产库找
        return next(p for p in (os.path.join(d, sub, f) for d in (a.lib, LIB) if d) if os.path.exists(p))
    for k in a.kits:
        q = KITS[k]
        subprocess.run([sys.executable, take, *q['models'], *(['--lib', a.lib] if a.lib else [])], check=True)
        for f in q['moves']:                                     # 引擎自己的格式，不用导入
            shutil.copyfile(pick('模型', f), os.path.join(fetch.OUT, 'models', f))
        for f in q['fine']:                                      # 四路都是数，压粗了细纹会一格一格的
            to = os.path.join(fetch.OUT, 'tex', f); shutil.copyfile(pick('贴图', f), to); fetch.write_import(to, 'fine')
            had = open(to + '.import', encoding='utf-8').read(); open(to + '.import', 'w', encoding='utf-8', newline='\n').write(had.replace('compress/high_quality=false', 'compress/high_quality=true'))
        for f in q['script']:
            shutil.copyfile(os.path.join(HERE, 'stage', f), os.path.join(film, f))
        os.makedirs(os.path.join(film, 'shade'), exist_ok=True)
        for f in q['shade']:
            shutil.copyfile(os.path.join(HERE, 'stage', 'shade', f), os.path.join(film, 'shade', f))
        print('%s 放好了，用法看 rooms/film/%s 开头' % (k, q['script'][0]))


if __name__ == '__main__':
    main()
