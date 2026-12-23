"""出图。用法：view.py 视角[,视角...] 输出.png 宽 高 采样 [只=模块,模块] [人 或 人=x,y] [裁=左,上,右,下] [镜=站在 x,y,z,看着 x,y,z,焦距]      裁：只渲画面里的一块，按 1344×768 数像素；镜：给“近”这个视角用
视角：正 = 和概念图同一个镜头；仰 = 站在殿里抬头看雕像；斜 = 前面高处斜着看整间；左、右 = 两边的布山；像 = 凑近看雕像；顶 = 站在她脚前往拱顶看；俯 = 从右墙高处往下看"""
import faulthandler, sys, math; faulthandler.enable()
import bpy
import plan as p, kit as k, paint, stage_view as v, tone


def main_cam():
    c = bpy.data.cameras.new('正'); o = bpy.data.objects.new('正', c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 36; c.lens = p.F / 1344 * 36; c.shift_y = (p.HY - 384) / 1344; c.clip_end = 400; o.location = (0, -p.D, p.HC); o.rotation_euler = (math.pi / 2, 0, 0); return o


CAMERA = dict(正=main_cam, 仰=lambda: v.cam((1.8, 3.2, 1.6), (-4.6, 22.5, 12.6), 17), 斜=lambda: v.cam((9.5, -17.5, 9.5), (-3.2, 17, 6.6), 24), 左=lambda: v.cam((-1.2, -3.4, 1.7), (-8.4, 6.4, 4.6), 24), 右=lambda: v.cam((1.8, -3.2, 1.8), (8.4, 10.5, 4.4), 24),
    像=lambda: v.cam((-1.0, 6.5, 3.2), (-5.1, 23, 9.2), 40), 顶=lambda: v.cam((-3.2, 14.6, 1.8), (-5.0, 23.0, 20.5), 16), 俯=lambda: v.cam((7.0, 10.2, 13.5), (-7.5, 22.0, 5.0), 21))

BACK = dict(斜=4)                              # 站得远的镜头，雾往后退几米


if __name__ == '__main__':
    views, out = sys.argv[1].split(','), sys.argv[2]; w, h, spp = map(int, sys.argv[3:6]); X = sys.argv[6:]; only = next((x[2:].split(',') for x in X if x.startswith('只=')), None)
    s = v.reset(); s.cycles.use_adaptive_sampling = True; ma = paint.materials(); P = tone.load(only); paint.place(P, ma, hide=('光柱',) if '无光柱' in X else ())
    who = [tuple(map(float, x[2:].split(','))) for x in X if x.startswith('人=')] or ([(-2.2, 0)] if '人' in X else [])
    if who:
        import figures; me = k.to_mesh('主角_比大小', figures.hero(0), 60); me.materials.append(ma['主角'])
        for x, y in who: o = bpy.data.objects.new('主角_比大小', me); bpy.context.scene.collection.objects.link(o); o.location = (x, y, 0)
    paint.lights(); paint.fog(back=max(BACK.get(n, 0) for n in views))
    cut = next((list(map(float, x[2:].split(','))) for x in X if x.startswith('裁=')), None)
    near = next((list(map(float, x[2:].split(','))) for x in X if x.startswith('镜=')), None); CAMERA['近'] = lambda: v.cam(near[:3], near[3:6], near[6])
    if cut: r = s.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = cut[0] / 1344, cut[2] / 1344, 1 - cut[3] / 768, 1 - cut[1] / 768
    for n in views: v.shot(out if len(views) == 1 else out.replace('.png', f'_{n}.png'), CAMERA[n](), w, h, spp)
