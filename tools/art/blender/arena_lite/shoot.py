"""拍照的做法，第一步：把原场景从镜头会停的几个位置各渲一张，去好噪点。第二步 project.py 把照片贴回低面上。

镜头只能左右挪一两屏的场地用它，比 bake.py 那样在贴图上烘好得多：贴图上全是碎块，去噪点时细棱条会糊在一起；照片是整张去的噪点，
棱条、刻花都清楚，要算的点还只有四分之一。镜头能到处走的场地（裁缝的戏台左右各挪七米）还是用 bake.py。
雾、薄片、晕光不拍，引擎里现画。

用法：blender-py shoot.py 场地名 第几张          停在哪、多宽、多少采样写在配置的 shots 里
"""
import sys
import time

import bpy
import numpy as np

import lite


def main():
    import OpenEXR
    a, i, start = lite.arena(), int(sys.argv[2]), time.time()
    shot = a.conf['shots'][i]
    bpy.ops.wm.open_mainfile(filepath=a.blend())
    s = bpy.context.scene
    skip = {o.name for c in s.collection.children if c.name.startswith(tuple(a.conf['skip'])) for o in c.objects}
    for o in s.objects:
        if o.type != 'MESH':
            continue
        mats = {m.name for m in o.data.materials}
        if o.name in skip:
            o.hide_render = True
        elif mats & set(a.air):                                             # 倒影里要有的薄片只在镜头里藏起来
            o.visible_camera, o.hide_render = False, not mats & set(a.conf.get('mirror', ()))
    s.camera = cam = bpy.data.objects[a.conf['camera']]
    cam.animation_data_clear()
    cam.location.x += shot['x']
    cam.data.lens /= lite.SPARE                                             # 四边多拍一点
    k, r = lite.SPARE, s.render
    cam.data.shift_x, cam.data.shift_y = cam.data.shift_x / k, cam.data.shift_y / k
    r.resolution_x, r.resolution_y, r.resolution_percentage = shot['wide'], round(shot['wide'] * r.resolution_y / r.resolution_x), 100
    r.engine, r.use_compositing, r.film_transparent, r.use_border = 'CYCLES', False, True, False
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold, c.adaptive_min_samples = shot['samples'], True, .02, min(12, shot['samples'])
    c.use_denoising, c.denoiser, c.denoising_input_passes, c.denoising_prefilter = True, 'OPENIMAGEDENOISE', 'RGB_ALBEDO_NORMAL', 'ACCURATE'
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = 'OPEN_EXR', 'RGBA', '32'
    r.filepath = a.path(f'照片{i}.exr')
    bpy.ops.render.render(write_still=True)
    np.save(a.path(f'照片{i}.npy'), OpenEXR.File(r.filepath).parts[0].channels['RGBA'].pixels.astype(np.float16))
    print('第', i, '张', r.resolution_x, 'x', r.resolution_y, round(time.time() - start), 's')


if __name__ == '__main__':
    main()
