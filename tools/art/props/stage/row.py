"""把几件东西排成一排，写成看样台的清单：row.py 出.json 套名[_a] … [--models 文件夹] [--tex 文件夹]
一次拍两张：row（黑白片的光）、black（涂黑看影子），主角站在最左头比大小。模型默认取 /tmp/taper-props/kit，写成 @LIB@/模型/zc_stone_a 就取资产库的。"""
import argparse, json, os, struct
a = argparse.ArgumentParser()
a.add_argument('out'); a.add_argument('want', nargs='+'); a.add_argument('--models', default='@MODELS@'); a.add_argument('--tex', default='@TEX@'); a.add_argument('--gap', type=float, default=0.45)
o = a.parse_args()
kit = os.path.join(os.environ.get('TAPER_PROPS', '/tmp/taper-props'), 'kit', 'models'); lib = os.environ.get('LIB', '/mnt/project-files/art-tools/烛城资产库_12-30')


def meshes(path):
    b = open(path, 'rb').read(); g = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
    for m in g['meshes']:
        p = [g['accessors'][x['attributes']['POSITION']] for x in m['primitives']]
        yield m['name'], [min(q['min'][i] for q in p) for i in range(3)], [max(q['max'][i] for q in p) for i in range(3)]


items, x, tall = [], 1.1, 2.0
for w in o.want:
    folder, name = os.path.split(w); folder = folder or o.models
    real = folder.replace('@MODELS@', os.environ.get('MODELS', kit)).replace('@LIB@', lib)
    tail = name.rsplit('_', 1)[-1]
    set_, piece = (name, '') if os.path.exists(os.path.join(real, name + '.glb')) else (name.rsplit('_', 1)[0], '_' + tail)
    for n, lo, hi in meshes(os.path.join(real, set_ + '.glb')):
        if piece and not n.endswith(piece): continue
        items.append(dict(glb='%s/%s.glb' % (folder, set_), piece=n, tex=o.tex if '@LIB@' not in folder else '@LIB@/贴图', at=[round(x - lo[0], 3), 0.0, -0.3], damp=1, wet=0.45))
        x += hi[0] - lo[0] + o.gap; tall = max(tall, hi[1])
px = min(103.0, 1920 / (x + 0.5)); view = tall * 1.10 + 0.55
shot = dict(view=round(view, 3), at=[round((x - 0.5) / 2, 3), 0, 0], foot=round(0.40 / view, 3), hero=[0.0, 0.0], size=[1920, int(view * px)], dof=False)
if 1920 / px > x + 1:                                         # 东西少，画面就窄一点
    shot['size'][0] = int((x + 1.0) * px)
json.dump({'land': {'tex': '@STOCK@/tex'}, 'items': items, 'shots': [dict(shot, name='row'), dict(shot, name='black', black=True, floor=True, fov=3)]}, open(o.out, 'w'), ensure_ascii=False, indent=1)
print('%d 件，一排 %.1f 米' % (len(items), x))
