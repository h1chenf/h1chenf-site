"""戏台搭好就不关，等着跑一个个小脚本：改灯、改材质不用每次重搭（搭一次二十多秒）。
用法：live.py 队列目录 [线程数]      往目录里丢 .py，跑完改名成 .done，出错会印出来；丢一个 quit.py 就收工。模型改了要重开
小脚本里能用：relight('墙骨', ...)   重读 look.py，灯和雾全换，点到名的材质重做
            go('出图.png', 宽, 采样) 主镜头出一张；crop('出图.png', x0, y0, x1, y1, 宽, 采样) 只渲一块，坐标按 1344×768 算
            people(True)           把比大小的两个人摆上，False 收起来"""
import glob, importlib, os, sys, time, traceback, bpy
import build, figures, look, preview, stage_view as v


def relight(*names):
    importlib.reload(look); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'LIGHT']; [bpy.data.collections.remove(c) for c in list(bpy.data.collections) if c.name.startswith('只照这些_')]; [bpy.data.node_groups.remove(g) for g in list(bpy.data.node_groups)]
    old = {n: bpy.data.materials[n] for n in names}
    for n, m in old.items(): m.name = n + '_旧'
    new = look.materials(names) if names else {}
    for me in bpy.data.meshes:
        for i, m in enumerate(me.materials):
            for n, q in old.items():
                if m == q: me.materials[i] = new[n]
    [bpy.data.materials.remove(m) for m in old.values()]; look.lights(); look.fog(glow=True)


def go(path, w=1344, spp=10): v.shot(path, CAM, w, round(w * 768 / 1344), spp)
def crop(path, x0, y0, x1, y1, w=2688, spp=10):
    r = bpy.context.scene.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / 1344, x1 / 1344, 1 - y1 / 768, 1 - y0 / 768; go(path, w, spp); r.use_border = r.use_crop_to_border = False
def people(on):
    if not MEN and on: had = set(bpy.data.objects); figures.place(); MEN.extend(set(bpy.data.objects) - had)
    for o in MEN: o.hide_render = not on


if __name__ == '__main__':
    Q = sys.argv[1]; os.makedirs(Q, exist_ok=True); T = time.time(); MEN = []; preview.scene('正', False); look.lights(); look.fog(glow=True); CAM = v.main_cam(); r = bpy.context.scene.render
    if len(sys.argv) > 2: r.threads_mode = 'FIXED'; r.threads = int(sys.argv[2])
    print('搭好', round(time.time() - T, 1), 's', flush=True)
    while True:
        J = sorted(glob.glob(f'{Q}/*.py'))
        if not J: time.sleep(.3); continue
        if J[0].endswith('quit.py'): os.remove(J[0]); break
        t = time.time(); env = dict(globals())
        try: exec(compile(open(J[0]).read(), J[0], 'exec'), env)
        except Exception: traceback.print_exc()
        os.replace(J[0], J[0][:-3] + '.done'); print(os.path.basename(J[0]), round(time.time() - t, 1), 's', flush=True)
