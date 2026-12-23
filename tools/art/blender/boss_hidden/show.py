"""出给人看的图：和三视图并排、拆开图、每块壳一格的总表、三块碎壳对照。都是把导出的 .glb 读回来渲的。
  python show.py 三面|拆开|总表|碎壳 输出目录 [采样]"""
import sys, os, math, json, time, numpy as np, cv2
import bpy
from mathutils import Vector, Matrix
from shot import open_glb, ao_nodes, lights, camera, setup
from export import M
import ref
OUT = sys.argv[2].rstrip('/') if len(sys.argv) > 2 else '.'; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 40; TMP = '/tmp/show/'; os.makedirs(TMP, exist_ok=True)
FONT = os.environ.get('HB_FONT', '')
def font(sz):
    from PIL import ImageFont
    import subprocess
    f = FONT or subprocess.run(['fc-match', '-f', '%{file}', 'sans:lang=zh-cn'], capture_output=True, text=True).stdout; return ImageFont.truetype(f, sz)
def text(im, items):
    """[(x, y, 字, 大小, 颜色, 居中)]，im 是 BGR。"""
    from PIL import Image, ImageDraw
    I = Image.fromarray(im[..., ::-1]); d = ImageDraw.Draw(I)
    for x, y, s, sz, c, mid in items: d.text((x, y), s, font=font(sz), fill=c, anchor='mm' if mid else 'lm')
    return np.asarray(I)[..., ::-1].copy()
def shoot(sc, fn, yaw, pit, C, w, h, k, R=.95, ortho=True, LC=None, **kw):
    L = lights(bpy, sc, yaw, LC or C, R, **kw); cam = camera(bpy, sc, yaw, pit, C, w, h, k, ortho); sc.render.filepath = fn; bpy.ops.render.render(write_still=True)
    for o in (*L, cam): bpy.data.objects.remove(o)
    return cv2.imread(fn)
def sheet(u0, u1, v0, v1, k): return cv2.warpAffine(cv2.imread(ref.REF+'sheet.png'), np.array([[k, 0, -u0*k], [0, k, -v0*k]]), (int(round((u1-u0)*k)), int(round((v1-v0)*k))), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
def three(glb):
    """上一排是图，下一排是模型，取景一模一样。"""
    _, sc, obs = open_glb(glb); ao_nodes(bpy, .8); setup(sc, SPP); k = 2.2; A, B = [], []
    for v, c, a, b in (('front', ref.FX, -172, 180), ('side', ref.SX, -82, 112), ('back', ref.BX, -182, 176)):
        A.append(sheet(c+a, c+b, 738-734, 738+14, k)); y = dict(front=0, side=90, back=180)[v]; r = math.radians(y); m = (a+b)/2*M; C = Vector((math.cos(r)*m, math.sin(r)*m, 360*M)); B.append(shoot(sc, f'{TMP}{v}.png', y, 0, C, (b-a)*M, 748*M, k/M, LC=Vector((0, 0, 360*M)))); print(v, flush=True)
    f = lambda L: np.hstack([cv2.resize(x, (x.shape[1], L[0].shape[0])) for x in L]); im = np.vstack([f(A), np.full((10, sum(x.shape[1] for x in A), 3), 255, np.uint8), f(B)[:, :sum(x.shape[1] for x in A)]]); H = A[0].shape[0]; im = text(im, [(28, 40, '你的三视图', 34, (70, 68, 66), False), (28, H+50, '模型（同样的取景）', 34, (70, 68, 66), False)]); cv2.imwrite(OUT+'/对照_三面.jpg', im, [1, 93]); print(im.shape)
def explode(glb):
    """一块块拆开：前后两个角度。"""
    _, sc, obs = open_glb(glb); ao_nodes(bpy, .6); setup(sc, SPP); T = [o for o in obs if o.name.startswith('缝线_')]
    for o in T: o.hide_render = True          # 跨着两片的线，壳一飞开就断了
    layout(obs); ims = []; k = 2.0; w, h = 860, 900
    for y, p, nm in ((-24, 6, '前'), (156, 6, '后')): ims.append(shoot(sc, f'{TMP}ex{nm}.png', y, p, Vector((0, 0, 368*M)), w*M, h*M, k/M, R=1.25)); print(nm, flush=True)
    im = np.hstack(ims); im = text(im, [(30, 44, '拆开看（前）', 36, (70, 68, 66), False), (ims[0].shape[1]+30, 44, '拆开看（后）', 36, (70, 68, 66), False)]); cv2.imwrite(OUT+'/拆开_整身.jpg', im, [1, 93]); print(im.shape)
# 拆开时每块往哪挪（三视图像素）：左右手、胸背、下摆各往外，头往上
FLY = {'面罩': (0, -70, 14), '兜帽左': (62, 0, 46), '兜帽右': (-62, 0, 46), '围领': (0, -86, 4), '斜襟': (-40, -104, -6), '兜帽后垂': (0, 70, 36), '披风左': (104, 150, 0), '披风右': (-104, 150, 0), '右胸甲': (-48, -84, -4), '左胸甲': (48, -84, -4), '腹甲': (0, -120, -16), '右腰甲': (-66, -66, -18), '左腰甲': (66, -66, -18), '右内襟': (-52, -128, -26), '左内襟': (52, -128, -26), '右里衬': (-22, -190, -26), '左里衬': (22, -190, -26), '右前摆': (-104, -70, -26), '左前摆': (104, -70, -26), '左侧摆': (112, 40, -26), '右侧摆': (-112, 40, -26), '背甲左': (44, 84, 0), '背甲右': (-44, 84, 0), '后摆左': (34, 92, -26), '后摆右': (-34, 92, -26),
       '右护肩': (-78, 0, 44), '右护肩下片': (-116, 0, 10), '右上臂缠壳': (-66, 0, 0), '右肘缠壳': (-84, 0, -14), '右前臂缠壳': (-96, 0, -30), '右手套壳': (-104, 0, -58), '左护肩前': (74, -46, 34), '左护肩后': (74, 46, 34), '左上臂甲': (112, -8, 14), '左上臂叠片': (128, -8, -8), '左上臂缠壳': (62, 0, 0), '左肘甲': (132, 14, -20), '左前臂甲上片': (106, 0, -34), '左前臂甲下片': (112, 0, -52), '左手套壳': (110, 0, -76),
       '右小腿缠壳': (-34, -20, 0), '左小腿缠壳': (34, -20, 0), '右靴头壳': (-40, -74, -10), '左靴头壳': (40, -74, -10), '右脚背缠壳': (-46, -40, 16), '左脚背缠壳': (46, -40, 16), '右靴跟壳': (-34, 40, 0), '左靴跟壳': (34, 40, 0), '右靴底': (-40, -30, -34), '左靴底': (40, -30, -34), '剑': (-150, -10, -40), '线环': (0, 130, 40)}
def layout(obs, k=1.):
    for o in obs:
        if o.name in FLY: o.location = o.location+Vector(FLY[o.name])*M*k
def table(glb):
    """每块壳一格，从它自己的正外面看，写上名字和大小。渲的是单块的 .glb，用它自己那套贴图。"""
    d = os.path.dirname(glb); J = json.load(open(d+'/拼装位置.json'))['部件']; N = [n for n in J if not n.startswith('缝线_') and n not in ('黑影身子', '战裤')]; bpy, sc, obs = open_glb([f'{d}/单片/{J[n]["部位"]}/{n}.glb' for n in N]); O = dict(zip(N, obs)); ao_nodes(bpy, .5); setup(sc, max(16, SPP//2))
    for n, o in O.items(): o.location = J[n]['位置_米']
    bpy.context.view_layer.update(); cell = 260; cols = 10; rows = math.ceil(len(N)/cols); im = np.full((rows*(cell+46)+70, cols*cell, 3), 222, np.uint8); tx = [(24, 38, f"{sum('内火' not in n for n in N)} 块壳，每块都是单独的模型"+('（另有左臂、右肘里两截透光的芯子）' if any('内火' in n for n in N) else ''), 32, (70, 68, 66), False)]
    for o in obs: o.hide_render = True
    for i, n in enumerate(N):
        o = O[n]; o.hide_render = False; me = o.data; c = np.empty(len(me.polygons)*3); a = np.empty(len(me.polygons)); nn = np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal', nn); me.polygons.foreach_get('area', a); me.polygons.foreach_get('center', c); d = (nn.reshape(-1, 3)*a[:, None]).sum(0); p = o.location; d2 = np.array([p.x, p.y+6*M]); yaw = math.degrees(math.atan2(p.x, -(p.y+8*M))) if '缠壳' not in n or '脚背' in n else (25 if p.x > 0 else -25)
        if '靴' in n or '手套' in n: yaw = (40 if p.x > 0 else -40)*(1 if '靴跟' not in n else 3.5)
        r = math.radians(yaw); B = np.array([o.matrix_world @ Vector(b) for b in o.bound_box]); mid = (B.min(0)+B.max(0))/2; u = B@np.array([math.cos(r), math.sin(r), 0]); w = max(np.ptp(u), np.ptp(B[:, 2]))*1.14; q = shoot(sc, f'{TMP}t{i}.png', yaw, 8, Vector(mid), w, w, cell/w, R=w*1.1); o.hide_render = True; y, x = 70+(i//cols)*(cell+46), (i % cols)*cell; im[y:y+cell, x:x+cell] = cv2.resize(q, (cell, cell)); s = J[n]['大小_米']; tx += [(x+cell//2, y+cell+12, n, 21, (50, 48, 46), True), (x+cell//2, y+cell+33, f'高 {s[2]*100:.0f} 厘米 · {J[n]["三角面"]} 面', 14, (120, 117, 114), True)]
    cv2.imwrite(OUT+'/总表_每块壳.jpg', text(im, tx), [1, 92]); print(im.shape)
def shards(d):
    """三块碎壳：图、正面、斜侧、背面。"""
    from shard import S, P, K
    from export import reset
    rows = []
    for n, c in S.items():
        _, sc, obs = open_glb(f'{d}/{n}.glb'); ao_nodes(bpy, .7); setup(sc, SPP); p = P(c['out']); (x0, y0), (x1, y1) = p.min(0), p.max(0); m = 24.; k = 1.15; w, h = (x1-x0+2*m), (y1-y0+2*m); s = cv2.imread(ref.REF+c['img']); a = cv2.warpAffine(s, np.array([[k, 0, -(x0-m)*k], [0, k, -(y0-m)*k]]), (int(w*k), int(h*k)), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); u = M/K; B = np.array([o.matrix_world @ Vector(b) for o in obs for b in o.bound_box]); mid = Vector((B.min(0)+B.max(0))/2); row = [a]
        for y, pt in ((0, 0), (58, 6), (-58, 6), (180, 0)): row.append(shoot(sc, f'{TMP}s.png', y, pt, mid, w*u, h*u, k/u, R=h*u*.9))
        rows.append(row); print(n, flush=True)
    W = max(r[0].shape[1] for r in rows)+30; T = 64; lines = []; tx = []; y0 = 0; BG = (219, 220, 221); names = ('你的图', '正面', '转到右边', '转到左边', '背面')
    for n, r in zip(S, rows):
        h = r[0].shape[0]; ln = np.full((h+T, W*len(r), 3), BG, np.uint8)
        for i, q in enumerate(r): q = cv2.resize(q, (r[0].shape[1], h)); x = i*W+(W-q.shape[1])//2; ln[T:, x:x+q.shape[1]] = q
        lines.append(ln); tx += [(24, y0+34, n, 30, (60, 58, 56), False)]+[(i*W+W//2, y0+34, t, 22, (120, 117, 114), True) for i, t in enumerate(names)]; y0 += h+T
    im = np.vstack(lines); cv2.imwrite(OUT+'/碎壳_三块.jpg', text(im, tx), [1, 93]); print(im.shape)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); t = time.time(); w = sys.argv[1]; g = os.environ.get('HB_GLB', '/home/user/work/hb/out/隐藏BOSS_整身.glb'); dict(三面=lambda: three(g), 拆开=lambda: explode(g), 总表=lambda: table(g), 碎壳=lambda: shards(os.environ.get('HB_SHARDS', '/home/user/work/hb/out/单片/碎壳')))[w](); print(f'{time.time()-t:.0f}s')
