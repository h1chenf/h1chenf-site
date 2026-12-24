"""把入火世界的四处装进游戏的一份拷贝里试走：游戏自己的主角、自己的操作，每一处当一间房（fire_room.gd）。不动 game/。

用法：python in_game.py 装 处目录 试跑工程目录
      python in_game.py 跑 试跑工程目录 路|裂|岸|桌 输出目录 "剧本" [--from 26] [--every 2] [--scale 1.0] [--size 1280]

  处目录：build.py 的输出（WORK/处），里头一处一个文件夹，外加 主角_背/（hero_back.py）。
  剧本：见 film.gd，例如站一下、往左跑五秒、停："30 0 0 -,300 -1 1 -,40 0 0 -"。
真要放进游戏时，要改的就是 PATCH 里这几处，再把 fire/ 一起放进 game/。
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, *['..'] * 4))
ROOM = dict(路='fire_road', 裂='fire_burnt', 岸='fire_shore', 桌='fire_table')
X0, M, BODY, WALL = 9000., 34.285714, .17, 20.          # 这一屏左边在像素世界的 x；一米几个像素；人身子半宽（米）；左头那道墙多厚
PATCH = {
    'level.gd': [('Vector2(6300, LOW_G),', 'Vector2(6300, LOW_G), Vector2(16000, LOW_G),')],
    'room.gd': [
        ('		oil = OilRoom.new()\n', '		oil = (load("res://fire/fire_room.gd") if def.has("fire") else OilRoom).new()\n		if def.has("fire"):\n			oil.dir = def["fire"]\n'),
        ('		add_child(oil.crane_target)     #', '		if oil.crane_target != null:\n			add_child(oil.crane_target)     #'),
    ],
    'rooms.gd': [('		return OilRoom.art_list()\n', '		return (load("res://fire/fire_room.gd") if d.has("fire") else OilRoom).art_list()\n')],
}


def install(src, game):
    shutil.copytree(f'{REPO}/game', game, dirs_exist_ok=True, ignore=shutil.ignore_patterns('.godot'))
    shutil.rmtree(f'{game}/fire', ignore_errors=True)
    os.makedirs(f'{game}/fire')
    for f in ('place.gd', 'fire_room.gd'):
        shutil.copyfile(f'{HERE}/{f}', f'{game}/fire/{f}')
    shutil.copytree(f'{HERE}/shade', f'{game}/fire/shade', ignore=shutil.ignore_patterns('*.uid'))
    shutil.copytree(src, f'{game}/fire/处')
    open(f'{game}/fire/处/.gdignore', 'w').close()          # 贴图、模型跑起来再直接读，不走导入
    rooms = ''
    scene = open(f'{REPO}/game/rooms/canting.tscn', encoding='utf-8').read()
    for name, rid in ROOM.items():
        a, b = json.load(open(f'{src}/{name}/场景.json', encoding='utf-8'))['walk']['x']
        px = lambda x: X0 + 320 + x * M
        rooms += f'	"{rid}": {{"name": "{name}", "x0": {px(a - BODY) - WALL:.1f}, "x1": {px(b + BODY):.1f}, "cam_min": {X0}, "cam_max": {X0}, "cam_y": [30.0], "layers": [], "strips": false, "exits": [], "want": [], "oil": true, "oil_x0": {X0}, "fire": "res://fire/处/{name}"}},\n'
        open(f'{game}/rooms/{rid}.tscn', 'w', encoding='utf-8').write(scene.replace('canting', rid))
    for f, pairs in (PATCH | {'rooms.gd': PATCH['rooms.gd'] + [('const ROOMS: Dictionary = {\n', 'const ROOMS: Dictionary = {\n' + rooms)]}).items():
        s = open(f'{game}/{f}', encoding='utf-8').read()
        for x, y in pairs:
            assert s.count(x) == 1, f'{f} 里找不到要改的那一行：{x}'
            s = s.replace(x, y)
        open(f'{game}/{f}', 'w', encoding='utf-8').write(s)
    subprocess.check_call([f'{HERE}/../../bin/godot', '--headless', '--path', game, '--import'], stdout=subprocess.DEVNULL)


def run(game, name, out, script, start, every, scale, size):
    godot = sorted(glob.glob(os.path.expanduser('~/.cache/**/Godot_v4*linux.x86_64'), recursive=True))[-1]
    r = subprocess.run(['xvfb-run', '-a', '-s', '-screen 0 1920x1080x24', godot, '--path', game, '--rendering-driver', 'opengl3', '--audio-driver', 'Dummy', '--fixed-fps', '60',
                        '--script', f'{HERE}/film.gd', '--', os.path.abspath(out), ROOM[name], script, str(start), str(every), str(scale), str(size)], capture_output=True, text=True, errors='replace')
    said = (r.stdout + r.stderr).split('\n')
    bad = [s for s in said if 'ERROR' in s or 'Parse Error' in s]
    print('\n'.join(bad[:20] or [s for s in said if '毫秒' in s]))
    if not os.path.exists(f'{out}/log.txt'):
        sys.exit('没跑成：\n' + '\n'.join(said[-15:]))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=('装', '跑'))
    p.add_argument('at', nargs='+')
    p.add_argument('--from', dest='start', type=float, default=0.)
    p.add_argument('--every', type=int, default=2)
    p.add_argument('--scale', type=float, default=1.)
    p.add_argument('--size', type=int, default=1280)
    a = p.parse_args()
    install(*a.at) if a.what == '装' else run(*a.at, a.start, a.every, a.scale, a.size)
