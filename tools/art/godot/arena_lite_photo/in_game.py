"""把一座轻量场地装进游戏的一份拷贝里试跑：游戏自己的主角、自己的操作，场地当一间油画房间（arena_room.gd）。不动 game/。

用法：python in_game.py 装 出图目录 场地名 试跑工程目录
      python in_game.py 跑 试跑工程目录 输出目录 "剧本" [--from -10.2] [--every 2] [--fine]

  出图目录：arena_lite_photo/run.sh 的输出，里头有 场地.json（写着人能走到哪、镜头能挪多少）。
  剧本：见 film.gd，例如站一下、往右跑五秒、停："30 0 0 -,300 1 1 -,40 0 0 -"。
真要放进游戏时，要改的就是 PATCH 里这几处，再把 arena/ 一起放进 game/。
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

import put

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, *['..'] * 4))
X0 = 4700.0                                     # 借残亭那段平地：这一屏左边在像素世界的 x
BODY, M, WALL = .17, 34.285714, 20.             # 人身子半宽（米）、一米几个像素、level.gd 左头那道墙多厚
PATCH = {
    'room.gd': [
        ('		oil = OilRoom.new()\n', '		oil = (load("res://arena/arena_room.gd") if def.has("arena") else OilRoom).new()\n		if def.has("arena"):\n			oil.dir = def["arena"]\n			oil.model = def["model"]\n'),
        ('		add_child(oil.crane_target)     #', '		if oil.crane_target != null:\n			add_child(oil.crane_target)     #'),
    ],
    'rooms.gd': [
        ('		return OilRoom.art_list()\n', '		return (load("res://arena/arena_room.gd") if d.has("arena") else OilRoom).art_list()\n'),
        ('const ROOMS: Dictionary = {\n', 'const ROOMS: Dictionary = {{\n	"arena": {{"name": "{name}", "x0": {x0}, "x1": {x1}, "cam_min": {left}, "cam_max": {left}, "cam_y": [30.0], "layers": [], "strips": false, "exits": [], "want": [],\n		"oil": true, "oil_x0": {left}, "arena": "res://arena/{name}", "model": "{model}"}},\n'),
    ],
}


def install(src, name, game):
    shutil.copytree(f'{REPO}/game', game, dirs_exist_ok=True, ignore=shutil.ignore_patterns('.godot'))
    os.makedirs(f'{game}/arena/stage', exist_ok=True)
    for f in ('arena.gd', 'arena_room.gd'):
        shutil.copyfile(f'{HERE}/{f}', f'{game}/arena/{f}')
    for f in glob.glob(f'{HERE}/stage/*.gdshader*'):
        if not f.endswith('.uid'):
            shutil.copy(f, f'{game}/arena/stage/')
    walk = json.load(open(f'{src}/场地.json', encoding='utf-8'))['walk']
    fill = dict(name=name, model=next(f for f in os.listdir(src) if f.endswith('.glb')), left=X0, x0=round(X0 + 320 + (walk[0] - BODY) * M - WALL, 1), x1=round(X0 + 320 + (walk[1] + BODY) * M, 1))
    for f, pairs in PATCH.items():
        s = open(f'{game}/{f}', encoding='utf-8').read()
        for a, b in pairs:
            assert s.count(a) == 1, f'{f} 里找不到要改的那一行：{a}'
            s = s.replace(a, b.format(**fill) if '{name}' in b else b)
        open(f'{game}/{f}', 'w', encoding='utf-8').write(s)
    scene = open(f'{REPO}/game/rooms/canting.tscn', encoding='utf-8').read()
    open(f'{game}/rooms/arena.tscn', 'w', encoding='utf-8').write(scene.replace('canting', 'arena'))
    put.into(src, game, f'arena/{name}')


def run(game, out, script, start, every, fine):
    godot = sorted(glob.glob(os.path.expanduser('~/.cache/**/Godot_v4*linux.x86_64'), recursive=True))[-1]
    r = subprocess.run(['xvfb-run', '-a', '-s', '-screen 0 1920x1080x24', godot, '--path', game, '--rendering-driver', 'opengl3', '--audio-driver', 'Dummy', '--fixed-fps', '60',
                        '--script', f'{HERE}/film.gd', '--', os.path.abspath(out), 'arena', script, str(start), str(every), str(int(fine))], capture_output=True, text=True, errors='replace')
    said = (r.stdout + r.stderr).split('\n')
    bad = [s for s in said if 'ERROR' in s or 'Parse Error' in s]
    print('\n'.join(bad[:20] or [s for s in said if '毫秒' in s]))
    if not os.path.exists(f'{out}/log.txt'):
        sys.exit('没跑成：\n' + '\n'.join(said[-15:]))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=('装', '跑'))
    p.add_argument('at', nargs=3)
    p.add_argument('--from', dest='start', type=float, default=0.)
    p.add_argument('--every', type=int, default=1)
    p.add_argument('--fine', action='store_true')
    a = p.parse_args()
    install(*a.at) if a.what == '装' else run(*a.at, a.start, a.every, a.fine)
