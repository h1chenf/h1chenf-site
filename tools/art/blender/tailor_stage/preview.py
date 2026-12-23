"""出图：整台戏摆好，几个固定的视角。
用法：preview.py 视角[,视角...] 输出.png 宽 高 采样 [台前灯倍数] [空]      一次出几张时文件名后面加视角名；末尾加“空”就不放比大小的人
视角：正 = 和概念图同一个镜头；斜 = 台前高处；里 = 站在台上往后厅看；门 = 左边的门；台 = 近景的裁衣台；箱 = 八音盒；裙 = 前排的裙子；地 = 从高处看大理石地面"""
import sys, bpy
import build as b, figures, look, stage_view as v, standins
CAMERA = dict(正=lambda: v.main_cam(), 斜=lambda: v.cam((2.7, -15.4, 8.2), (-.5, 10, 5.9), 20), 里=lambda: v.cam((-.6, 1.6, 1.7), (.35, 40, 13.4), 17), 门=lambda: v.cam((-2.3, -3.4, 2.1), (-8.55, 1.0, 3.8), 24),
    台=lambda: v.cam((-4.6, -7.4, .85), (-5.9, -4.0, -.10), 32), 箱=lambda: v.cam((1.9, -1.2, 6.6), (-.3, 4.6, 8.35), 36), 裙=lambda: v.cam((.6, -4.6, 2.9), (.1, 4.7, 4.1), 30), 地=lambda: v.cam((2.6, -8.2, 4.2), (-.4, 3.0, .2), 26))
EXPOSE = dict(地=-.45)                                                                                             # 从高处看，台心那束光比正面亮，收半档


def scene(view, people=True):
    v.reset(); ma = look.materials(); hide = ('裙子_A', '裙子_E', '吊线_A', '吊线_E') if view == '里' else ()                  # 挡在镜头前面的先收起来
    b.place(b.parts(), ma, hide)
    if people and view != '里':
        if figures.ready(): figures.place(-8.1 if view == '门' else -3.05)
        else: [v.obj(n, m, ma[x]) for n, (m, x) in standins.parts().items()]


if __name__ == '__main__':
    views, out = sys.argv[1].split(','), sys.argv[2]; w, h, spp = map(int, sys.argv[3:6]); scene(views[0], '空' not in sys.argv); look.lights(float(sys.argv[6]) if len(sys.argv) > 6 and sys.argv[6] != '空' else 1.0); look.fog(glow=True)
    for view in views: v.shot(out if len(views) == 1 else out.replace('.png', f'_{view}.png'), CAMERA[view](), w, h, spp, EXPOSE.get(view, 0))
