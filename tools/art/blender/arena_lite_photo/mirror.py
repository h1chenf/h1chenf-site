"""镜子一样的地单独做（配置里有 floor 才跑）。

别的面把反光直接烘死，镜头挪几米看不出来；地不行：冰面、积水上的倒影会钉在地上，跟着地走。所以从主镜头的位置只露出地来渲，
宽出一截，把镜头能挪到的地方都盖住：地本来的样子、地上每一处有多糙、把地换成一整块干净镜面的样子。最后这样在镜头能挪到的两头也各渲一张。
再拆成两张图：
- 地.png     减掉倒影以后剩下的地。第四个通道：这一点上倒影还看得见几成（结了霜的地方看不见），是拿前两张对出来的。
- 倒影.png   只有倒影，从左到右几个位置看到的，从上往下叠着；本来就糊，宽高各小一半。第四个通道：倒影里的东西有多远（存 1/远近，乘了 mirror.near）。
引擎里 地 + 几成 × 倒影：地跟着地走；倒影跟着镜头走，镜头在两个位置中间就拿左右两张按远近挪一挪、掺起来（godot/stage/mirror.gdshader）。

用法：blender-py mirror.py 场地名 输出目录 [采样]          四核上约十五分钟
      blender-py mirror.py 场地名 输出目录 合              都已经渲好，只重新拆一遍
"""
import sys
import time

import bpy
import mathutils
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, median_filter, uniform_filter1d, zoom
from scipy.spatial import cKDTree

import lite

WIDE, TALL = 4096, 640                          # 图多大
FIRE = 1.                                       # 自己发光的件里，比这小（米）的算一朵火
LUM = np.float32([.2126, .7152, .0722])


def frame(a, z0):
    """图盖住的范围（主镜头前一米处的横竖坐标）：左右各多宽、最低、最高。"""
    c = a.load('eye.pkl')
    at, turn = np.array(c['at']), np.array(c['turn'])
    w, h = np.array(c['half']) * lite.SPARE
    ray = lambda y: turn[:, 1] * y - turn[:, 2]                             # 正中那一列第 y 行往哪看
    near = (z0 - at[2]) / ray(-h)[2]                                        # 画面最底下那一行，地离镜头多远
    V = np.concatenate([V for n, (V, _) in a.load('glow.pkl').items() if n.startswith(a.floor)]) - at
    deep = V @ -turn[:, 2]
    top = ((V @ turn[:, 1]) / deep)[deep > near].max()                      # 看得见的地最远到哪
    return float(w + np.abs(a.reach()[:, 0] - at[0]).max() / near), float(-h), float(top + .004)


def places(a):
    """倒影从哪几个位置各渲一张：配置里 floor 的 stops（离主镜头几米，从左到右，隔得一样远，要有 0）。没写就只在主镜头渲一张。"""
    return [a.eye()[0] + (x, 0, 0) for x in a.conf['floor'].get('stops', [0])]


def rays(a, box, wide, tall):
    """图上每个像素正中往哪看（深度方向上走一米）。"""
    turn, (x, lo, hi) = np.array(a.load('eye.pkl')['turn']), box
    u, v = np.meshgrid((np.arange(wide) + .5) / wide * 2 * x - x, hi - (np.arange(tall) + .5) / tall * (hi - lo))
    return np.stack([u, v, -np.ones_like(u)], -1).reshape(-1, 3) @ turn.T


def onto(a, at, box, z0, wide, tall):
    """站在 at，图上每个像素对着地上哪一点。"""
    D = rays(a, box, wide, tall)
    return at + D * ((z0 - at[2]) / D[:, 2])[:, None]


def far(a, at, box, z0, bad):
    """站在 at，倒影里的东西 1/远近。远近沿镜头朝向量，像真有一个倒过来的殿在地底下。bad：埋在别的东西肚子里的地，用旁边的。"""
    front = -np.array(a.load('eye.pkl')['turn'])[:, 2]
    P = onto(a, at, box, z0, bad.shape[1], bad.shape[0])
    up = (P - at) * [1, 1, -1]
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    scene = lite.rays([m for n, m in a.load('low.pkl').items() if not n.startswith(a.floor)])
    t = np.minimum(scene.run((P + up * .002).astype(np.float32), up.astype(np.float32), query='DISTANCE'), 200.)
    O = P + up * t[:, None]
    O[:, 2] = 2 * z0 - O[:, 2]
    near = (1 / np.maximum((O - at) @ front, 1.)).reshape(bad.shape)
    j = distance_transform_edt(bad, return_distances=False, return_indices=True)
    return gaussian_filter(median_filter(near[j[0], j[1]], 5), (3, 10)).astype(np.float32)      # 倒影本来就糊，远近别一格一跳，跳了会撕开


def upright(a, at, box, z0, near, glass):
    """烛火在冰上拖出来的亮道子，整条都算那朵火那么远。不然上半截照着蜡、下半截照着柱子，远近不一样，镜头一挪道子就歪了。"""
    tall, wide = near.shape
    (x, lo, hi), turn, fires = box, np.array(a.load('eye.pkl')['turn']), []
    for n, (V, T) in a.load('glow.pkl').items():
        k, piece = lite.pieces(V, T)
        low, high = np.full((k, 3), np.inf), np.full((k, 3), -np.inf)
        np.minimum.at(low, piece, V)
        np.maximum.at(high, piece, V)
        small = ((high - low).max(1) < FIRE) & np.isfinite(low).all(1)
        fires.append((low + high)[small] / 2)
    C = (np.concatenate(fires) * [1, 1, -1] + [0, 0, 2 * z0] - at) @ turn
    far = -C[:, 2]
    spot = np.stack([(C[:, 0] / far + x) / (2 * x) * wide * 6, (hi - C[:, 1] / far) / (hi - lo) * tall], 1)       # 道子是竖的，左右差一点就不算同一条
    light = glass @ LUM
    streak = binary_dilation(light - median_filter(light, (1, 41)) > .06, np.ones((3, 21), bool))
    r, c = np.nonzero(streak)
    d, i = cKDTree(spot).query(np.stack([c * 6, r], 1))
    ok = d < 6 * 12 + tall / 4
    near = near.copy()
    near[r[ok], c[ok]] = 1 / far[i[ok]]
    return gaussian_filter(near, (2, 3))


def bare(a, box, z0):
    """图上哪些像素真看得到地、没被别的东西盖住：(从主镜头, 从镜头能挪到的随便哪儿)。"""
    P = onto(a, a.eye()[0], box, z0, WIDE, TALL)
    scene = lite.rays([m for n, m in a.load('low.pkl').items() if not n.startswith(a.floor)])
    eyes = np.unique(a.reach() * [1, 1, 0] + a.eye()[0] * [0, 0, 1], axis=0)
    home = lite.seen_from(scene, a.eye()[0], P, .004, .0002)[0]
    some = home.copy()
    for eye in eyes:
        i = np.flatnonzero(~some)
        some[i[lite.seen_from(scene, eye, P[i], .004, .0002)[0]]] = True
    return home.reshape(TALL, WIDE), some.reshape(TALL, WIDE)


def buried(a, at, box, z0, wide, tall):
    """站在 at，图上哪些像素的地埋在别的东西肚子里（蜡底下、柱脚底下），那儿是黑的：往上打射线，先碰到的是东西的里面，或者一巴掌以内就碰到东西。
    蜡摊的边薄，减过面的会缩进去一点，所以拿原来的面也打一遍。"""
    P = (onto(a, at, box, z0, wide, tall) + (0, 0, .001)).astype(np.float32)
    U = np.repeat(np.float32([[0, 0, 1]]), len(P), 0)
    low = [m for n, m in a.load('low.pkl').items() if not n.startswith(a.floor)]
    up = np.concatenate([lite.face_normals(V, T)[:, 2] for V, T in low] + [[-1.]])
    inside = up[lite.rays(low).run(P, U)] > 0
    thick = lite.rays([(d['V'], d['T']) for n, d in a.load('hi.pkl').items() if not a.is_air(d) and not n.startswith(a.floor) and d['V'][:, 2].min() < z0 + .5])
    return binary_dilation((inside | (thick.run(P, U, query='DISTANCE') < .08)).reshape(tall, wide), iterations=2)


def share(whole, glass, rough, ok):
    """倒影在地上看得见几成：两张图里横着变的花纹对一对，按糙的程度一档一档量，越糙越看不见。"""
    across = lambda x: x @ LUM - uniform_filter1d(x @ LUM, 61, axis=1)
    x, y = across(glass), across(whole)
    use = ok & (np.abs(x) > .02)
    x, y, r, at, k = x[use], y[use], rough[use], [], []
    for lo, hi in np.lib.stride_tricks.sliding_window_view(np.quantile(r, [0, .3, .6, .8, .88, .94, .97, .99, 1]), 2):
        m = (r >= lo) & (r <= hi)
        at.append(r[m].mean())
        k.append((x[m] * y[m]).sum() / (x[m] ** 2).sum())
    k = np.minimum.accumulate(np.clip(k, 0, 1))
    print('糙', np.round(at, 3), '看得见几成', k.round(2))
    return np.interp(rough, at, k).astype(np.float32)


def split(whole, glass, much, ok):
    """地减掉倒影。烛火那几道特别亮，差一点就剩下一截发蓝的印子，那几处换成左右两边的地。"""
    ground = whole - much[..., None] * glass
    light = glass @ LUM
    streak = binary_dilation((light - median_filter(light, (1, 81)) > .06) & (much > .05), iterations=4) & ok
    j = distance_transform_edt(streak, sampling=(4, 1), return_distances=False, return_indices=True)       # 多半往左右找
    side = uniform_filter1d(ground[j[0], j[1]], 9, axis=1)
    print('换掉的', f'{streak.mean():.1%}', '减过头的', f'{(ground.min(-1) < 0)[ok & ~streak].mean():.1%}')
    return np.where(streak[..., None], side, ground).clip(0, None)


def picture(a, name, bad):
    """渲好的一张，和它上头用不得的像素：没有地的、bad 里的。"""
    import OpenEXR
    x = OpenEXR.File(a.path(name + '.exr')).parts[0].channels['RGBA'].pixels
    return np.nan_to_num(x[..., :3]), bad | (x[..., 3] <= .5)


def fill(x, bad):
    """用不得的像素填上旁边的颜色，抹匀。"""
    j = distance_transform_edt(bad, return_distances=False, return_indices=True)
    x = x[j[0], j[1]]
    return np.where(bad[..., None], gaussian_filter(x, (3, 6, 0)), x)


def borrow(a, box, spots, shots, near):
    """埋在蜡底下的地照不出东西，可镜头一挪，本该照在那儿的就从蜡边上露出来了。换个位置拍的那张多半有：按远近挪过去取，都没有的才拿旁边的颜色填。"""
    (x, lo, hi), turn, out = box, np.array(a.load('eye.pkl')['turn']), []
    tall, wide = near[0].shape
    D = rays(a, box, wide, tall)
    for i, (glass, bad) in enumerate(shots):
        glass, left = glass.copy().reshape(-1, 3), bad.copy().ravel()
        for j in sorted(range(len(spots)), key=lambda j: abs(j - i))[1:]:
            q = np.flatnonzero(left)
            P = (spots[i] - spots[j] + D[q] / near[i].ravel()[q][:, None]) @ turn
            c = np.floor((P[:, 0] / -P[:, 2] + x) / (2 * x) * wide).astype(int)
            r = np.floor((hi + P[:, 1] / P[:, 2]) / (hi - lo) * tall).astype(int)
            ok = (c >= 0) & (c < wide) & (r >= 0) & (r < tall)
            ok[ok] = ~shots[j][1][r[ok], c[ok]]
            glass[q[ok]], left[q[ok]] = shots[j][0][r[ok], c[ok]], False
        print('第', i, '张倒影，埋着的', f'{bad.mean():.1%}', '别的几张里也没有的', f'{left.mean():.1%}')
        out.append(fill(glass.reshape(tall, wide, 3), left.reshape(tall, wide)))
    return out


def shoot(a, name, samples, clean, size=100):
    """渲一张。size：大小打几折（%）。"""
    s = bpy.context.scene
    s.render.resolution_percentage = size
    s.cycles.samples, s.cycles.use_denoising = samples, clean
    s.render.filepath = a.path(name + '.exr')
    bpy.ops.render.render(write_still=True)


def render(a, box, samples):
    rough, start = a.conf['floor']['rough'], time.time()
    bpy.ops.wm.open_mainfile(filepath=a.path('hires.blend'))
    s = bpy.context.scene
    ground = bpy.data.objects[next(o for n, o in a.load('where.pkl').items() if n.startswith(a.floor))]
    for o in s.objects:
        if o.type == 'MESH':
            o.visible_camera = o is ground
    x, lo, hi = box
    s.camera = cam = bpy.data.objects[a.conf['camera']].copy()
    cam.data = c = cam.data.copy()
    c.sensor_fit, c.sensor_width, c.lens, c.shift_x, c.shift_y = 'HORIZONTAL', 36, 18 / x, 0, (lo + hi) / 4 / x
    r = s.render
    r.engine, r.use_compositing, r.film_transparent = 'CYCLES', False, True
    r.resolution_x, r.resolution_y = WIDE, TALL
    flat = (hi - lo) / TALL / (2 * x / WIDE)                                 # 一格的高比宽：地是斜着看的，竖着的细节密，多渲几行
    r.pixel_aspect_x, r.pixel_aspect_y = max(1 / flat, 1), max(flat, 1)
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = 'OPEN_EXR', 'RGBA', '32'
    s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold, s.cycles.adaptive_min_samples = True, .02, samples

    shoot(a, '地_全', samples, True)
    print('地', round(time.time() - start), 's', flush=True)
    ma = next(m for m in ground.data.materials if m)
    N, K = ma.node_tree.nodes, ma.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    from_, end = b.inputs['Roughness'].links[0].from_socket, next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    for k, v in (('Base Color', (0, 0, 0, 1)), ('Roughness', rough)):
        for q in list(b.inputs[k].links):
            K.remove(q)
        b.inputs[k].default_value = v
    home = cam.location.copy()
    for i, at in enumerate(places(a)):
        cam.location = home + mathutils.Vector(at - a.eye()[0])
        shoot(a, f'地_倒影_{i}', samples * 2, True, 50)
        print('倒影', i, round(time.time() - start), 's', flush=True)
    cam.location = home
    e = N.new('ShaderNodeEmission')
    K.new(from_, e.inputs['Color'])
    K.new(e.outputs[0], end.inputs['Surface'])
    shoot(a, '地_糙', 16, False)


def main():
    a, out, how = lite.arena(), sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else '12'
    z0 = float(np.median(np.concatenate([V[:, 2] for n, (V, _) in a.load('glow.pkl').items() if n.startswith(a.floor)])))
    x, lo, hi = box = frame(a, z0)
    if how != '合':
        render(a, box, int(how))
    home, spots = a.eye()[0], places(a)
    ok, some = bare(a, box, z0)                                              # 盖在蜡底下的地是黑的，不填掉的话，蜡和地交界的地方会漏出一道黑边
    hidden = ~some | buried(a, home, box, z0, WIDE, TALL)
    whole, rough = fill(*picture(a, '地_全', hidden)), fill(*picture(a, '地_糙', hidden))[..., 0]

    bad = [buried(a, at, box, z0, WIDE // 2, TALL // 2) for at in spots]
    shots = [picture(a, f'地_倒影_{i}', b) for i, b in enumerate(bad)]
    near = [upright(a, at, box, z0, far(a, at, box, z0, b), glass) for at, (glass, b) in zip(spots, shots)]
    glass = borrow(a, box, spots, shots, near)

    middle = glass[min(range(len(spots)), key=lambda i: abs(spots[i][0] - home[0]))]
    big = np.stack([zoom(middle[..., c], 2, order=1) for c in range(3)], -1)
    much = share(whole, big, rough, ok)
    top = float(np.max(near))
    for name, rgb, alpha in (('地', split(whole, big, much, ok), much), ('倒影', np.concatenate(glass), np.concatenate(near) / top)):
        grain = np.random.default_rng(0).random(alpha.shape + (1,), np.float32)
        q = np.concatenate([lite.srgb(rgb) * 255 + grain, alpha[..., None] * 255 + .5], -1)
        Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)).save(f'{out}/{name}.png')
    step = float(spots[1][0] - spots[0][0]) if len(spots) > 1 else 1.
    a.save('mirror.pkl', dict(half=x, low=lo, high=hi, near=top, stops=[len(spots), float(spots[0][0] - home[0]), step]))
    print('盖住', [round(q, 3) for q in box], '最近的倒影', round(1 / top, 1), '米')


if __name__ == '__main__':
    main()
