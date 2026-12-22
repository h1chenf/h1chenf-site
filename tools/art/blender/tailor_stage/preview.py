"""给用户看大形用的图：灰模，近处暗、远处亮，带一点雾看纵深。颜色和灯光都是临时的，不进交付。
用法：preview.py 视角[,视角...] 输出.png 宽 高 采样 [前景灯倍数]      一次出几张时文件名后面加视角名
视角：正 = 和概念图同一个镜头；斜 = 台前高处；里 = 站在台上往后厅看；门 = 左边的门"""
import sys, numpy as np
import build as b, gate, hall, kit as k, musicbox as mb, rigging, stage_view as v, standins, wax
from kit import M
COOL = (.93, .98, 1.06)
FOG = tuple(.30 * c for c in (.90, .97, 1.08))
FOG_RANGE = dict(正=(22, 46), 斜=(22, 46), 里=(9, 60), 门=(22, 46))          # 从几米开始雾、多少米淡到 63%
TONE = dict(墙骨=.20, 旧银=.33, 灯罩纸=.26, 窗棂=.07, 暗处=.012, 蜡=.55, 台木=.10, 台线脚=.17, 黑幕=.050, 灰幕=.10, 白幕=.50, 厅骨=.15, 厅纸=.34, 厅线脚=.36,
    盒=.035, 盒银=.26, 线=.25, 近景=.018, 主角=.004, 裁缝=.50, 乐池=.04,
    布_白布=.46, 布_灰布=.095, 布_黑布=.028, 硬_白布=.46, 硬_灰布=.095, 硬_黑布=.028, 硬_人台=.36, 硬_滚边=.06, 硬_暗处=.012, 硬_蜡=.62, 硬_木=.16, 硬_芯=.012)
HALL = {'墙骨': '厅骨', '灯罩纸': '厅纸', '旧银': '厅线脚'}                        # 后厅的骨压深、灯罩纸提亮，一道道骨才看得出来
BOX = {'黑漆': '盒', '黑索': '盒', '旧银': '盒银', '旧银深': '盒银', '旧铜': '盒银', '线': '线', '蜡': '蜡'}
CAMERA = dict(正=lambda: v.main_cam(), 斜=lambda: v.cam((2.7, -15.4, 8.2), (-.5, 10, 5.9), 20), 里=lambda: v.cam((-.6, 1.6, 1.7), (.35, 40, 13.4), 17), 门=lambda: v.cam((-2.3, -3.4, 2.1), (-8.55, 1.0, 3.8), 24))


def materials():
    tone = lambda t: tuple(t * c for c in COOL); ma = {n: v.mat(n, tone(t), .8) for n, t in TONE.items()}
    for n in ('蜡', '硬_蜡'): ma[n] = v.mat(n, tuple(TONE[n] * c for c in (1.0, .96, .85)), .42)                       # 蜡是暖白的，一冷就像冰
    ma['地砖深'] = v.mat('地砖深', tone(.17), .30); ma['地砖浅'] = v.mat('地砖浅', tone(.30), .28)
    for n, t, glow in (('窗纸', .62, 1.9), ('光', .62, .7), ('门后', .20, .62)): ma[n] = v.mat(n, tone(t), .85, 0, n == '门后', glow)
    return ma


def scene(view):
    v.reset(); v.FOG = (FOG, *FOG_RANGE[view]); ma = materials()
    b.put({n: (m, HALL.get(x, x) if n[:2] in ('后厅', '尽头') else x, *t) for n, (m, x, *t) in b.arch_parts().items()}, ma); b.put(b.cloth_parts(), ma)
    b.put({n: (m, '硬_芯' if x == '芯' else x, t) for n, (m, x, t) in wax.parts().items()}, ma, 180)
    for n, (m, x) in {**mb.parts(), **mb.wax_parts()}.items(): v.obj(n, m, ma[BOX[x]])
    for n, (m, x) in mb.wheel_parts().items(): v.obj(n, M().put(m, lambda P: mb.W(np.asarray(P) + [0, 0, mb.WHEEL_Z])), ma[BOX[x]])
    hide = ('A', 'E') if view == '里' else ()                                                 # 挡在镜头前面的先收起来
    for n, (m, x, who) in rigging.dresses().items():
        if who not in hide: v.obj(n, M().put(m, rigging.xf(who)), ma[x], 180 if x[0] == '布' else 40)
    main, fine, floor, iron = rigging.threads()
    for n, m in {**{'吊线_' + q: m for q, m in main.items()}, **{'细线_' + q: m for q, m in fine.items()}, '地上的线': floor}.items(): v.obj(n, m, ma['线'])
    v.obj('滑轮', iron, ma['盒银'])
    for n, (m, x) in standins.parts().items():
        if view == '里' and n in ('主角', '裁缝'): continue
        if view == '门' and n == '主角': m = M().put(m, k.move((-5.15, -1.15, 0)))                  # 站到门边比大小
        v.obj(n, m, ma[x])


def lights(key=1.0):
    """台前压暗；后厅一间比一间亮；门里头的光靠材质自己发。"""
    blue = (.85, .93, 1); v.sky(.10, (.80, .90, 1)); v.area((-3, -9, 10), (0, 5, 4), 7, 620 * key); v.area((0, -14, 1.5), (0, 0, 3), 6, 200 * key); v.area((0, 4, 17), (0, 6, 0), 5, 700)
    for q in (-1, 1): v.area((q * 4.0, -5.0, 7.0), (q * 8.8, .4, 4.0), 1.6, 230 * key)
    for i in range(hall.NB):
        y = hall.Y0 + hall.BAY * (i + .5); v.area((0, y, 24), (0, y, 0), 7, 300 + 170 * i, blue)
        for q in (-1, 1): v.area((q * 10.6, y, 11), (0, y - 1, 2), 2.4, 200 + 60 * i, blue)


if __name__ == '__main__':
    views, out = sys.argv[1].split(','), sys.argv[2]; w, h, spp = map(int, sys.argv[3:6]); scene(views[0]); lights(float(sys.argv[6]) if len(sys.argv) > 6 else 1.0)
    for view in views: v.shot(out if len(views) == 1 else out.replace('.png', f'_{view}.png'), CAMERA[view](), w, h, spp)
