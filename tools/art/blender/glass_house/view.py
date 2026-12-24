"""出图。用法：view.py 视角[,视角...] 输出.png 宽 高 采样 [白|暗] [只=模块,模块] [人 或 人=x,y] [裁=左,上,右,下] [镜=站在 x,y,z,看着 x,y,z,焦距]      裁：只渲画面里的一块，按 1344×768 数像素；镜：给“近”这个视角用
视角：正 = 和概念图同一个镜头；仰 = 站在厅里抬头看穹顶；斜 = 前面高处斜着看整间；梯 = 左边的阶梯；右 = 右边的花坛和枯树；台 = 站在台地上往厅里看；顶 = 抬头看穹顶碎掉的那一片；外 = 从外头高处看整座；喷 = 走近左前那座喷泉"""
import faulthandler, sys, math; faulthandler.enable()
import bpy
import plan as p, kit as k, paint, stage_view as v, tone


def main_cam():
    c = bpy.data.cameras.new('正'); o = bpy.data.objects.new('正', c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 36; c.lens = p.F / 1344 * 36; c.shift_y = (p.HY - 384) / 1344; c.clip_end = 400; o.location = (0, -p.D, p.HC); o.rotation_euler = (math.pi / 2, 0, 0); return o


CAMERA = dict(正=main_cam, 仰=lambda: v.cam((-.6, 5.6, 1.6), (-.85, 27.5, 14.0), 15), 斜=lambda: v.cam((8.5, -19.5, 9.0), (-2.2, 20, 7.2), 24), 梯=lambda: v.cam((-3.4, -1.6, 1.9), (-12.6, 12.5, 5.6), 24), 右=lambda: v.cam((2.2, -2.6, 1.8), (9.6, 8.6, 5.2), 24),
    台=lambda: v.cam((-13.6, 13.2, 5.3), (5.0, 24.0, 6.2), 20), 顶=lambda: v.cam((4.0, 21.5, 1.7), (-10.1, 14.2, 21.8), 18), 外=lambda: v.cam((46, -40, 40), (-.85, 22, 8), 34), 喷=lambda: v.cam((-6.75, -1.75, 1.5), (-9.55, 3.3, 1.52), 40))

BACK = dict(斜=15, 外=62)                       # 站得远的镜头，雾往后退几米


if __name__ == '__main__':
    views, out = sys.argv[1].split(','), sys.argv[2]; w, h, spp = map(int, sys.argv[3:6]); X = sys.argv[6:]; kind = '暗' if '暗' in X else '白'; only = next((x[2:].split(',') for x in X if x.startswith('只=')), None)
    s = v.reset(); s.cycles.max_bounces = 5; s.cycles.diffuse_bounces = 3; s.cycles.glossy_bounces = 2; s.cycles.transparent_max_bounces = 24; s.cycles.use_adaptive_sampling = True; ma = paint.materials(); P = tone.load(only); paint.place(P, ma, ease=paint.LIGHT[kind]['ease']); paint.candles(P)
    who = [tuple(map(float, x[2:].split(','))) for x in X if x.startswith('人=')] or ([(-2.2, 0)] if '人' in X else [])
    if who:
        import figures; me = k.to_mesh('主角_比大小', figures.hero(0), 60); me.materials.append(ma['主角'])
        for x, y in who: o = bpy.data.objects.new('主角_比大小', me); bpy.context.scene.collection.objects.link(o); o.location = (x, y, 0)
    paint.lights(kind); paint.fog(kind, back=max(BACK.get(n, 0) for n in views))
    cut = next((list(map(float, x[2:].split(','))) for x in X if x.startswith('裁=')), None)
    near = next((list(map(float, x[2:].split(','))) for x in X if x.startswith('镜=')), None); CAMERA['近'] = lambda: v.cam(near[:3], near[3:6], near[6])
    if cut: r = s.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = cut[0] / 1344, cut[2] / 1344, 1 - cut[3] / 768, 1 - cut[1] / 768
    for n in views: v.shot(out if len(views) == 1 else out.replace('.png', f'_{n}.png'), CAMERA[n](), w, h, spp, paint.LIGHT[kind]['ev'])
