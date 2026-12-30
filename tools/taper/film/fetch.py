#!/usr/bin/env python3
"""取残石古亭试验房的扫描素材，处理成引擎能直接用的，放进 taper/rooms/film/assets/（这个文件夹不进仓库）。

用法（在仓库根目录）:
    tools/art/.venv/bin/python tools/taper/film/fetch.py            全部
    tools/art/.venv/bin/python tools/taper/film/fetch.py flagstone rocks   只取这几样
    …… --cache <文件夹>   下载的原件放哪儿（默认 ~/.cache/taper-film），下过的不重下

做什么:
  贴图  颜色、凹凸、(缝暗/糙度/金属) 三张照原样拿 2K 的 JPG，高低图缩到 1K；各配一份 .import：
        显卡压缩、带逐级缩小的小图，糙度图照着凹凸图修过（远处的湿石头不闪）。
  模型  用 Blender 减到表里写的面数（一套几块的按原来各自的面数分），每块的原点挪到底面正中，导成只带网格和材质名的 .glb；
        它的贴图照上面一样处理，一个材质一套，名字就是材质名。贴图不塞进 .glb，游戏里统一用 rooms/film/shade/ 那套材质。
  清单  把每样的原名、作者、面数、尺寸写进 taper/rooms/film/素材来源.md。

素材来自 Poly Haven（https://polyhaven.com），CC0。它的接口要求每个程序报一个自己的名字，这里报的是 film-room-test。
只有模型要 Blender（bpy）；只取贴图的话有 Pillow 和 numpy 就行。
"""
import argparse, hashlib, json, math, os, shutil, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(ROOT, 'taper', 'rooms', 'film', 'assets')
DOC = os.path.join(ROOT, 'taper', 'rooms', 'film', '素材来源.md')
API = 'https://api.polyhaven.com'
UA = 'film-room-test/0.1'
MARK = ('<!-- 清单开始：fetch.py 写的，别手改 -->', '<!-- 清单结束 -->')

IMPORT = '''[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=2
compress/high_quality=false
compress/lossy_quality=0.7
compress/uastc_level=0
compress/rdo_quality_loss=0.0
compress/hdr_compression=1
compress/normal_map={normal}
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
roughness/mode={rough}
roughness/src_normal="{src}"
process/channel_remap/red=0
process/channel_remap/green=1
process/channel_remap/blue=2
process/channel_remap/alpha=3
process/fix_alpha_border=true
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit=0
detect_3d/compress_to=0
'''


def get(url, path=None, md5=None):
    """下一个文件。给了 path 就存下来（已经有、校验对得上就不下），没给就返回内容。"""
    if path and os.path.exists(path) and (md5 is None or hashlib.md5(open(path, 'rb').read()).hexdigest() == md5):
        return path
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for attempt in range(4):
        try:
            data = urllib.request.urlopen(req, timeout=120).read()
            break
        except Exception as e:                       # 网络抖一下就再来
            if attempt == 3:
                raise
            print('  再试一次：', e)
    if path is None:
        return data
    if md5 and hashlib.md5(data).hexdigest() != md5:
        raise SystemExit('下下来的和网站上说的对不上：' + url)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(data)
    return path


def api(what, cache):
    path = os.path.join(cache, 'api', what.replace('/', '_') + '.json')
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'wb').write(get('%s/%s' % (API, what)))
    return json.load(open(path, encoding='utf-8'))


def write_import(path, kind, normal_res=''):
    """kind: alb 颜色、nor 凹凸、arm 缝暗糙度金属、hgt 高低。"""
    open(path + '.import', 'w', encoding='utf-8', newline='\n').write(IMPORT.format(
        normal=1 if kind == 'nor' else 2, rough=3 if kind == 'arm' else 1, src=normal_res if kind == 'arm' else ''))


def res_path(path):
    return 'res://' + os.path.relpath(path, os.path.join(ROOT, 'taper')).replace(os.sep, '/')


def save_maps(name, maps):
    """maps: {alb, nor, arm 或 rough(+ao+metal), hgt} → 原件的路径。写到 assets/tex/<name>_*.jpg，各配 .import。"""
    from PIL import Image
    import numpy as np
    tex = os.path.join(OUT, 'tex')
    os.makedirs(tex, exist_ok=True)
    out = {}
    for kind in ('alb', 'nor'):
        if maps.get(kind):
            out[kind] = os.path.join(tex, '%s_%s.jpg' % (name, kind))
            shutil.copyfile(maps[kind], out[kind])
    if maps.get('alpha'):                            # 草和叶子：透明图并进颜色图的第四路。空白的地方先填上旁边叶子的颜色，缩小了边上不发白
        rgb = np.asarray(Image.open(maps['alb']).convert('RGB'), dtype=np.float32)
        al = np.asarray(Image.open(maps['alpha']).convert('L').resize((rgb.shape[1], rgb.shape[0])), dtype=np.float32) / 255
        small, weight = rgb * al[..., None], al
        fill = rgb.copy()
        for step in (8, 32, 128):                    # 越来越大的格子里求叶子的平均色，近处没有就用远处的
            h, w = al.shape[0] // step, al.shape[1] // step
            c = small.reshape(h, step, w, step, 3).sum((1, 3))
            k = weight.reshape(h, step, w, step).sum((1, 3))
            mean = np.where(k[..., None] > 0.5, c / np.maximum(k, 1e-3)[..., None], -1)
            big = mean.repeat(step, 0).repeat(step, 1)
            todo = (al < 0.05) & (big[..., 0] >= 0) & ((fill == rgb).all(-1))
            fill[todo] = big[todo]
        os.remove(out['alb'])
        out['alb'] = os.path.join(tex, name + '_alb.png')
        Image.fromarray(np.dstack([fill, al * 255]).clip(0, 255).astype('uint8'), 'RGBA').save(out['alb'])
    arm = os.path.join(tex, name + '_arm.jpg')
    if maps.get('arm'):
        shutil.copyfile(maps['arm'], arm)
        out['arm'] = arm
    elif maps.get('rough'):                          # 没有合好的那张：自己合。红 = 缝暗（没有就全白），绿 = 糙度，蓝 = 金属（没有就全黑）
        r = Image.open(maps['rough']).convert('L')
        ao = Image.open(maps['ao']).convert('L').resize(r.size) if maps.get('ao') else Image.new('L', r.size, 255)
        me = Image.open(maps['metal']).convert('L').resize(r.size) if maps.get('metal') else Image.new('L', r.size, 0)
        Image.merge('RGB', (ao, r, me)).save(arm, quality=93, subsampling=0)
        out['arm'] = arm
    if maps.get('hgt'):
        h = Image.open(maps['hgt'])
        a = np.asarray(h, dtype=np.float32)
        if a.ndim == 3:
            a = a[..., 0]
        a = (a - a.min()) / max(float(a.max() - a.min()), 1e-6)       # 拉满 0 到 1：只用它比哪儿低
        out['hgt'] = os.path.join(tex, name + '_hgt.jpg')
        Image.fromarray((a * 255).astype('uint8')).resize((1024, 1024), Image.LANCZOS).save(out['hgt'], quality=90)
    for kind, path in out.items():
        write_import(path, kind, res_path(out['nor']) if 'nor' in out else '')
    return out


def pick(files, key, res, kinds=('jpg', 'png')):
    node = files.get(key, {})
    for r in (res, '2k', '1k', '4k'):
        for k in kinds:
            if r in node and k in node[r]:
                return node[r][k]
    return None


def texture(item, cache):
    slug = item.get('slug', item['name'])
    files = api('files/' + slug, cache)
    src = os.path.join(cache, 'tex', slug)
    maps = {}
    for kind, key, res in (('alb', 'Diffuse', item['res']), ('nor', 'nor_gl', item['res']), ('arm', 'arm', item['res']),
                           ('rough', 'Rough', item['res']), ('ao', 'AO', item['res']), ('hgt', 'Displacement', '1k')):
        if kind in ('rough', 'ao') and 'arm' in maps:
            continue
        f = pick(files, key, res)
        if f:
            maps[kind] = get(f['url'], os.path.join(src, os.path.basename(f['url'])), f.get('md5'))
    if 'alb' not in maps:
        raise SystemExit(slug + ' 没有颜色图，名字对吗？')
    save_maps(item['name'], maps)
    return {'tris': '', 'size': item['res'].upper()}


def model(item, cache):
    slug = item.get('slug', item['name'])
    files = api('files/' + slug, cache)
    g = pick(files, 'gltf', item['res'], ('gltf',))
    if g is None:
        raise SystemExit(slug + ' 没有 glTF，名字对吗？')
    src = os.path.join(cache, 'models', slug + '_' + item['res'])
    gltf = get(g['url'], os.path.join(src, os.path.basename(g['url'])), g.get('md5'))
    for rel, f in g.get('include', {}).items():
        get(f['url'], os.path.join(src, rel), f.get('md5'))
    # 每个材质一套贴图，名字就用材质的名字（一个模型只有一个材质的，材质名就是模型名）
    doc = json.load(open(gltf, encoding='utf-8'))
    imgs = [os.path.join(src, i['uri']) for i in doc.get('images', [])]

    def tex_of(ref):
        return imgs[doc['textures'][ref['index']]['source']] if ref else None
    drop = [m['name'] for m in doc['materials'] if any(d in m['name'] for d in item.get('drop', []))]
    for mat in doc['materials']:
        if mat['name'] in drop:
            continue
        pbr = mat.get('pbrMetallicRoughness', {})
        maps = {'alb': tex_of(pbr.get('baseColorTexture')), 'nor': tex_of(mat.get('normalTexture'))}
        mr = tex_of(pbr.get('metallicRoughnessTexture'))
        if mr and '_arm_' in os.path.basename(mr):
            maps['arm'] = mr
        elif mr:                                     # 只有糙度（绿）和金属（蓝），没有缝暗
            from PIL import Image
            rough = os.path.join(src, '_rough_%s.png' % mat['name'])
            Image.open(mr).convert('RGB').split()[1].save(rough)
            maps['rough'] = rough
            if '_rough_' not in os.path.basename(mr):
                metal = os.path.join(src, '_metal_%s.png' % mat['name'])
                Image.open(mr).convert('RGB').split()[2].save(metal)
                maps['metal'] = metal
        if mat.get('alphaMode', 'OPAQUE') != 'OPAQUE' and not mat['name'].endswith('_glass'):
            f = pick(files, 'Alpha', item['res'], ('png', 'jpg'))
            if f:
                maps['alpha'] = get(f['url'], os.path.join(src, os.path.basename(f['url'])), f.get('md5'))
        if maps['alb']:
            save_maps(mat['name'], maps)
    return slim(gltf, item, drop)


def slim(gltf, item, drop):
    """用 Blender 把模型减到 item['tris'] 个三角面上下，导成只带网格和材质名的 .glb。返回每块的面数和尺寸。"""
    import bpy, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=gltf)
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']

    def pick_all(which):
        for o in bpy.context.scene.objects:
            o.select_set(o in which)
        bpy.context.view_layer.objects.active = which[0]

    def tris(o):
        return sum(len(p.vertices) - 2 for p in o.data.polygons)
    pick_all(obs)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if item.get('join') and len(obs) > 1:            # 几个零件拼成的一件东西：合成一块，材质各归各
        bpy.ops.object.join()
        obs = [bpy.context.view_layer.objects.active]
        obs[0].name = item['name']
    total = sum(tris(o) for o in obs)
    report = []
    for o in obs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        gone = [i for i, m in enumerate(o.data.materials) if m is not None and m.name.split('.')[0] in drop]
        if gone:                                     # 不要的材质（火苗）：连面一起删
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in gone], context='FACES')
        # glTF 在贴图接缝、硬棱的地方把点拆成了好几个，先并回去：不并的话减面时接缝会裂开，也减不下去
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(o.data)
        bm.free()
        pick_all([o])
        if o.data.has_custom_normals:                # 原来带的法线对不上新的面，扔掉重算
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
        have = tris(o)
        want = max(int(item['tris'] * have / total), min(have, 24)) if item.get('tris') else have
        if have > want:
            m = o.modifiers.new('slim', 'DECIMATE')
            m.ratio = want / have
            m.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=m.name)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        for f in bm.faces:                           # 面都抹圆，折得厉害的棱（超过 42 度）留硬；草叶全抹圆
            f.smooth = True
        for e in bm.edges:
            e.smooth = not item.get('tris') or not (len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(42))
        xs = [v.co.x for v in bm.verts]              # 原点挪到底面正中，摆的时候好对地
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        off = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))
        for v in bm.verts:
            v.co.x -= off[0]
            v.co.y -= off[1]
            v.co.z -= off[2]
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()
        o.location = (0, 0, 0)
        o.data.name = o.name
        d = o.dimensions
        report.append((o.name, tris(o), d.x, d.z, d.y))              # 宽、高、深（Blender 里 z 朝上）
    out = os.path.join(OUT, 'models', item['name'] + '.glb')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    pick_all(obs)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_materials='PLACEHOLDER', export_tangents=True,
                              export_normals=True, export_texcoords=True, export_apply=True, export_yup=True, export_animations=False)
    short = lambda n: n[len(item['name']):].strip('_') or '整件'
    return {'tris': '、'.join(str(r[1]) for r in report), 'size': '；'.join('%s %.2f×%.2f×%.2f' % ((short(r[0]),) + r[2:]) for r in report)}


def write_doc(rows, cache):
    lines = [MARK[0], '', '| 游戏里叫 | Poly Haven 原名 | 作者 | 用在哪儿 | 三角面 | 尺寸（宽×高×深，米）或贴图大小 |', '| --- | --- | --- | --- | --- | --- |']
    for item, got in rows:
        slug = item.get('slug', item['name'])
        info = api('info/' + slug, cache)
        lines.append('| %s | [%s](https://polyhaven.com/a/%s) | %s | %s | %s | %s |' % (
            item['name'], slug, slug, '、'.join(info.get('authors', {}).keys()), item['for'], got['tris'], got['size']))
    lines += ['', MARK[1]]
    text = open(DOC, encoding='utf-8').read()
    if MARK[0] in text:
        text = text[:text.index(MARK[0])] + '\n'.join(lines) + text[text.index(MARK[1]) + len(MARK[1]):]
    else:
        text = text.rstrip('\n') + '\n\n' + '\n'.join(lines) + '\n'
    open(DOC, 'w', encoding='utf-8', newline='\n').write(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('only', nargs='*', help='只取这几样（游戏里叫的名字）')
    ap.add_argument('--cache', default=os.path.expanduser('~/.cache/taper-film'))
    a = ap.parse_args()
    table = json.load(open(os.path.join(HERE, 'assets.json'), encoding='utf-8'))
    rows = []
    state = os.path.join(OUT, '.done.json')          # 上回每样做出来的面数和尺寸，只取几样的时候别的照旧写进清单
    done = json.load(open(state, encoding='utf-8')) if os.path.exists(state) else {}
    for kind, work in (('textures', texture), ('models', model)):
        for item in table[kind]:
            if not a.only or item['name'] in a.only:
                print('%s　%s' % ('贴图' if kind == 'textures' else '模型', item['name']), flush=True)
                done[item['name']] = work(item, a.cache)
            if item['name'] in done:
                rows.append((item, done[item['name']]))
    os.makedirs(OUT, exist_ok=True)
    json.dump(done, open(state, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    write_doc(rows, a.cache)
    print('好了，在 ' + OUT)


if __name__ == '__main__':
    main()
