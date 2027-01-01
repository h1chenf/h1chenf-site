"""挑件用的总图：资产库里每件一格，同一束光、同一把尺，格子里都站着主角，底下写名字和宽高，每页底下附一排涂黑的。

  catalog.py <出图文件夹> [--only 01_石头,04_枯树] [--lib 资产库] [--jobs 2] [--again] [--no-shoot]
  catalog.py <出图文件夹> --one zc_rock_ramp_a,zc_fence_rail_a --lift zc_rock=0.8,zc_fence=0.75    只拍这几件，试试整体压暗几成是什么样；库里的不动

哪些件、叫什么、怎么摆写在 catalog_list.py。拍过的一格存在 /tmp/taper-props/catalog/，件没动就不重拍，所以改一件只多花几秒。
贴图从网盘上直接读很慢，先把资产库拷到本机再用 --lib 指过去。拍完顺手量一遍每件多亮，写在 量出来的.json。"""
import argparse, json, os, struct, subprocess, sys, hashlib, math
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from catalog_list import PAGES, LIST, SHORT
import alike

here = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.dirname(here))
import cpu
stage = os.environ.get('STAGE', here)              # 看样台在哪儿：想拿别的分支上那份来拍就指过去
a = argparse.ArgumentParser()
a.add_argument('out'); a.add_argument('--only', default=''); a.add_argument('--lib', default='/mnt/project-files/art-tools/烛城资产库_12-30'); a.add_argument('--jobs', type=int, default=2)
a.add_argument('--again', action='store_true'); a.add_argument('--no-shoot', action='store_true'); a.add_argument('--one', default=''); a.add_argument('--plan', action='store_true'); a.add_argument('--lift', default='')
o = a.parse_args()
LIFT = {k: float(v) for k, v in (t.split('=') for t in o.lift.split(',') if t)}
stash = os.path.join(os.environ.get('TAPER_PROPS', '/tmp/taper-props'), 'catalog'); os.makedirs(stash, exist_ok=True); os.makedirs(o.out, exist_ok=True)
PX = 1080 / 10.5                                    # 平时镜头里一米多少像素
EYE = np.array([0.0, 2.1 + 29.775 * math.sin(0.055), 29.775 * math.cos(0.055)])     # 平时镜头站在哪儿
W, EDGE, GAP, HEAD, LAB = 2400, 24, 14, 70, 96      # 一页多宽、四周、格子当中、页头、名字那几行多高
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
big, mid, small, tiny = (ImageFont.truetype(FONT, n) for n in (36, 26, 22, 20))
BACK, INK, DIM = (24, 24, 24), (222, 222, 222), (150, 150, 150)

# 怎么穿：照技术美术的 taper/rooms/film/dress.gd 抄的，房间里、看样台里、这儿是同一身
WET = {'zc_brow': 0.6, 'zc_cliff': 0.6, 'zc_cliff_h': 0.5, 'zc_fall_a': 0.6, 'zc_fall_b': 0.6, 'zc_rise': 0.6, 'zc_drop': 0.6, 'zc_lean': 0.6, 'zc_shore': 0.6, 'zc_toe': 0.6, 'zc_mouth': 0.5, 'zc_far': 0.6, 'zc_back': 0.4, 'zc_under': 0.6, 'zc_mud': 0.6,
       'zc_cavewall': 0.6, 'zc_cavewall_flake': 0.35, 'zc_cavewall_flute': 0.35, 'zc_cavewall_post': 0.35, 'zc_cavewall_socket': 0.35, 'zc_cavefloor': 0.25, 'zc_column': 0.6, 'zc_drip': 0.6, 'zc_mite': 0.6, 'zc_rim': 0.6, 'zc_roof': 0.6, 'zc_skylight': 0.6, 'zc_well': 0.6,
       'zc_road': 0.5, 'zc_dirt': 0.5, 'zc_step': 0.5, 'zc_stair': 0.5, 'zc_slab': 0.5, 'zc_hop': 0.5, 'zc_log': 0.5, 'zc_beam': 0.5, 'zc_verge': 0.5, 'zc_pave': 0.5, 'zc_brink': 0.5, 'zc_pier': 0.5, 'zc_inner': 0.5, 'zc_foot': 0.5, 'zc_book': 0.0, 'zc_blade': 0.0}
ROPE = ('zc_sling', 'zc_ladder', 'zc_gallery', 'zc_fence', 'zc_shaft')
GREEN = {k: 1.0 for k in ('zc_calamus', 'zc_dock_a', 'zc_float', 'zc_litter', 'zc_reed', 'zc_rush', 'zc_sward', 'zc_teasel', 'zc_thistle', 'zc_umbel')} | {'zc_typha': 0.8, 'zc_fern': 0.6, 'zc_lotus': 0.35}


def dress(s):
    d = suit(s); k = [q for q in LIFT if s.startswith(q)]
    if k: d['lift'] = d.get('lift', 1.0) * LIFT[max(k, key=len)]
    return d


def suit(s):
    for k, v in GREEN.items():
        if s.startswith(k): return dict(plant=1, wet=0.35, sway=v, damp=1)
    if s.startswith('zc_moss'): return dict(moss=1, wet=0.35, damp=1)
    if s.startswith('zc_grass') or s.endswith('_tuft'): return dict(leaf=True, wet=0.5, shadow=False)
    w = max([(len(k), v) for k, v in WET.items() if s.startswith(k)] or [(0, 0.45)])[1]
    d = dict(damp=1, wet=w)
    if s.startswith(ROPE): d['grime'] = 1
    if s.startswith('zc_lamp_post'): d['lift'] = 0.6
    if s in ('zc_dry', 'zc_rest_cloth'): d[{'zc_dry': 'dry'}.get(s, 'rest')] = True      # 布和灯照它们自己的 dry.gd、rest.gd、lamp.gd 装
    if s in ('zc_lamp_cage', 'zc_lamp_bask'): d['lamp'] = s[8:]
    return d


_glb = {}
def glb(s):
    if s not in _glb:
        b = open('%s/模型/%s.glb' % (o.lib, s), 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); raw = b[28 + n:]; out = {}
        for m in g['meshes']:
            p = []
            for x in m['primitives']:
                c = g['accessors'][x['attributes']['POSITION']]; v = g['bufferViews'][c['bufferView']]; at = v.get('byteOffset', 0) + c.get('byteOffset', 0); step = v.get('byteStride', 12)
                p.append(np.ndarray((c['count'], 3), '<f4', raw, at, (step, 4)).copy())
            out[m['name']] = np.concatenate(p)
        _glb[s] = out
    return _glb[s]


def split(w):
    """zc_rock_bits_a 是一套里的一块，zc_boat_ferry 是一整套"""
    if os.path.exists('%s/模型/%s.glb' % (o.lib, w)): return w, ''
    s, p = w.rsplit('_', 1)
    return s, '_' + p


class Cell:
    def __init__(self, n, name, title, how=None):
        self.n, self.name, self.title, self.how = n, name, title, how or {}; h = self.how
        self.px = PX * (0.25 if h.get('quarter') else 0.5 if h.get('half') else 1); up = h.get('up', 0.0); self.parts = []; pts = []
        for w, at in [(name, [0, 0, 0])] + list(h.get('also', [])):
            s, p = split(w); self.parts.append((s, p, at))
            for mn, v in glb(s).items():
                if mn.endswith(('_shell', '_drop')) or (p and not mn.endswith(p)): continue
                pts.append(v + np.array(at))
            if len(self.parts) == 1: alone = len(pts)
        v = np.concatenate(pts) + np.array([0, up, 0]); v = v[v[:, 1] > -0.015]; self.up = up
        u = v if not h.get('base') else np.concatenate(pts[:alone]) + np.array([0, up, 0]); u = u[u[:, 1] > -0.015]; lo, hi = u.min(0), u.max(0)      # also 里的只是垫在底下的：多大、凑近那条照哪儿，都只看这一件自己
        self.lo, self.hi = v.min(0), v.max(0); self.w = self.hi[0] - self.lo[0]; self.h = self.hi[1] - max(self.lo[1], 0) if self.lo[1] > 0.05 else self.hi[1]
        z = v[:, 2] - 0.5 * (self.lo[2] + self.hi[2]); far = EYE[2] * (2.0 if h.get('quarter') else 1.0); y = EYE[1] + (v[:, 1] - EYE[1]) * far / (far - z); self.top, self.dip = float(y.max()), max(0.0, float(-y.min()))      # 近的那头显得大一圈，照镜头投一遍再量
        self.near = max(self.w, self.h) < 1.05; self.under = bool(h.get('under')); self.spot = h.get('spot'); self.inset = 0
        note = [h['note']] if h.get('note') else []; s0 = self.parts[0][0]; lib = '%s/模型/%s' % (o.lib, s0)
        if os.path.exists(lib + '_far.glb'): note.append('远处用 _far')
        if os.path.exists(lib + '_tuft.glb'): note.append('草另有 _tuft')
        self.note = '，'.join(note); size = lambda q: ('%.2f' if q < 1 else '%.1f') % q
        self.lines = [('%d　%s' % (n, title), mid, INK), (name, small, (188, 188, 188)), ('宽 %s 高 %s 米' % (size(hi[0] - lo[0]), size(hi[1] - lo[1] if h.get('base') else self.h)) + ('　' + self.note if self.note else ''), tiny, DIM)]
        self.need = self.w + (0.5 if self.under else 1.32)                       # 照米算，这一格最少多宽
        self.text = max(f.getlength(t) for t, f, _ in self.lines) + 8
        self.tip = math.radians(h.get('tip', 0))                                  # 平躺在地上的件：底下另加一条，凑近、俯着几度看
        if self.tip:
            self.far = max(2.2 * (hi[0] - lo[0]), 3.2 * (hi[2] - lo[2])); self.mid = 0.5 * (lo + hi); self.axes = np.array([[1, 0, 0], [0, math.cos(self.tip), -math.sin(self.tip)], [0, math.sin(self.tip), math.cos(self.tip)]])
            q = (u - self.mid) @ self.axes.T; q = q[:, :2] * (self.far / (self.far - q[:, 2]))[:, None]; m = 0.35 if h.get('base') else 0.0; self.a, self.b = q.min(0) - m, q.max(0) + m          # 投到镜头里，左右上下各到哪儿（米）

    def least(self, tall):
        w = self.need * self.px
        if self.near: self.zoom = min(10.0, 0.74 * tall / (max(self.h, 0.02) * PX), 300 / (self.w * PX)); self.inset = int(max(150, self.w * PX * self.zoom + 44)); w += self.inset
        elif self.spot: self.zoom, self.inset = 3.3, 300; w += self.inset
        return max(w, self.text, 750 if self.tip else 0)                          # 带那一条的，一行最多三件，不然细处看不见

    def lower(self, w):
        """底下那一条：一米多少像素、多高"""
        px = min(2.2 * PX, (w - 28) / (self.b[0] - self.a[0])); return px, math.ceil((self.b[1] - self.a[1]) * px) + 26


def rows(cells):
    """从左往右排，一行里尺是一样的；先求行数最少，再求每行剩的空差不多宽，免得最后一行孤零零一件"""
    height = lambda r: sum(tall(r))
    out, left = [], list(cells)
    while left:
        kind = lambda c: (c.px > 60, bool(c.tip)); n = next((i for i, c in enumerate(left) if kind(c) != kind(left[0])), len(left)); t, left = left[:n], left[n:]; best = [(0, 0.0, 0)] + [None] * n
        for j in range(1, n + 1):
            for i in range(j - 1, -1, -1):
                r = t[i:j]; over = sum(c.least(height(r)) for c in r) + GAP * (len(r) - 1) - (W - 2 * EDGE)
                if over > 0 and len(r) > 1: break
                q = (best[i][0] + 1, best[i][1] + (over / W) ** 2, i)
                if best[j] is None or q < best[j]: best[j] = q
        cut, j = [], n
        while j: cut.append((best[j][2], j)); j = best[j][2]
        out += [t[i:j] for i, j in reversed(cut)]
    return [(r, round(height(r))) for r in out]


def tall(r):
    """一行地面往上、往下各留多少像素"""
    return max(max(1.95 * c.px, c.top * c.px + (0.16 * c.px if c.px > 40 else 16)) for c in r), max(max(0.30 if c.px > 60 else 0.42, c.dip + 0.06) * c.px for c in r)


def shots(c, w, h, down, under=0):
    """一格拍哪几张。人和件并排，件的前后正中放在 z = 0，那儿的一米正好是尺上的一米"""
    px = c.px; high = h / px; low = down / px; wide = (w - c.inset) / px; back = 2.0 if c.how.get('quarter') else 1.0
    zc = 0.5 * (c.lo[2] + c.hi[2]); room = max(0.0, wide - c.need)
    if c.under: man, x = -0.5 * wide + 0.75 + 0.2 * room, -0.5 * (c.lo[0] + c.hi[0])
    else: man = -0.5 * wide + 0.25 + 0.31 + 0.35 * room; x = man + 0.31 + 0.22 + 0.15 * room - c.lo[0]
    eye = EYE * back; yc = 0.5 * high - low; d = math.hypot(eye[1] - yc, eye[2]); flat = eye[2] / d
    items = [dict(dress(s), glb='%s/模型/%s.glb' % (o.lib, s), piece=p, tex=o.lib + '/贴图', at=[round(x + q[0], 4), round(c.up + q[1], 4), round(q[2] - zc, 4)]) for s, p, q in c.parts]
    base = dict(eye=[0.0, *map(float, eye[1:])], look=[0.0, yc, 0.0], open=high * flat / d, size=[int(round(wide * px)), h])
    out = [dict(base, name=c.name, hero=[round(man, 3), 0.0, 0.0]), dict(base, name=c.name + '.black', black=True, floor=True)]
    if c.inset:
        z = c.zoom * PX; mid_ = np.array([x + c.spot[0], c.up + c.spot[1], 0.0]) if c.spot else np.array([x + 0.5 * (c.lo[0] + c.hi[0]), 0.5 * (max(c.lo[1], 0) + c.hi[1]), 0.0]); tilt = math.atan2(EYE[1] - 0.3, EYE[2]); e = mid_ + 9.07 * np.array([0, math.sin(tilt), math.cos(tilt)]); t = h / z; mid_[1] += 0 if c.spot else 0.025 * t      # 上头让出写“放大几倍”的地方
        near = dict(eye=[float(q) for q in e], look=[float(q) for q in mid_], open=t / 9.07, size=[c.inset - 4, h])
        out += [dict(near, name=c.name + '.near')] + ([] if c.spot else [dict(near, name=c.name + '.nearblack', black=True, floor=True)])
    if c.tip:
        k, _ = c.lower(w); o2 = 0.5 * (c.a + c.b); m = c.mid + [x, 0, -zc] + o2 @ c.axes[:2]; e = m + c.far * c.axes[2]                            # 上头 items 的 at 已经带了 up，c.mid 里也带了
        out.append(dict(name=c.name + '.low', eye=[float(q) for q in e], look=[float(q) for q in m], open=under / k / c.far, size=[int(round(wide * px)) + c.inset, under]))
    c.base = h - low * px                                                      # 涂黑那张里地面在第几行
    return dict(name=c.name, items=items, shots=out)


def shoot(todo):
    godot = os.environ.get('GODOT') or sorted(subprocess.run('ls ~/.cache/taper-tools/godot-*/Godot_v*_linux.x86_64', shell=True, capture_output=True, text=True).stdout.split())[-1]
    env = dict(os.environ, ALSA_CONFIG_PATH='/dev/null')
    if os.path.exists('/opt/lavapipe/lvp_icd.json'): env['VK_ICD_FILENAMES'] = '/opt/lavapipe/lvp_icd.json'
    env['MESA_SHADER_CACHE_DIR'] = cpu.MESA                                    # 编好的着色器一种处理器一份：云端重启常换机器，拿上一台的来用当场崩
    hero = os.path.normpath(here + '/../../../../taper/hero/data/hero.glb')
    if not os.path.exists(hero): sys.exit('找不到主角：' + hero + '，从仓库里的 stage/ 跑')

    def run(k):
        spec = '%s/spec%d.json' % (stash, k); mine = todo[k::o.jobs]
        if not mine: return
        json.dump(dict(cells=[q for q, _ in mine]), open(spec, 'w'), ensure_ascii=False)
        p = subprocess.Popen(['xvfb-run', '-a', '-s', '-screen 0 2560x1440x24', godot, '--path', stage, 'res://catalog.tscn', '--audio-driver', 'Dummy', '--rendering-method', 'forward_plus', '--rendering-driver', 'vulkan', '--resolution', '640x480',
                              '--fixed-fps', '60', '--', '--spec=' + spec, '--out=' + stash, '--hero=' + hero], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        keys = {q['name']: key for q, key in mine}
        for l in p.stdout:
            if l.startswith('拍好了'): open('%s/%s.key' % (stash, l.split()[1]), 'w').write(keys[l.split()[1]]); print(l.strip(), flush=True)
            elif ('error' in l.lower() or 'WARNING' in l) and 'cpu-note' not in l: print('  ' + l.strip()[:200], flush=True)
        p.wait()
    with ThreadPoolExecutor(o.jobs) as ex: list(ex.map(run, range(o.jobs)))


def key(q):
    h = hashlib.md5(json.dumps(q, sort_keys=True).encode())
    for it in q['items']:
        s = os.path.basename(it['glb'])[:-4]
        for f in [it['glb']] + ['%s/贴图/%s_%s' % (o.lib, s, t) for t in ('alb.jpg', 'nor.png', 'arm.jpg')]:
            if os.path.exists(f): h.update(b'%d' % os.path.getsize(f))
    return h.hexdigest()


def black(c):
    """涂黑那张里的影子（0 到 1）、地面在第几行、一米多少像素"""
    near = c.near; m = np.asarray(Image.open('%s/%s%s.png' % (stash, c.name, '.nearblack' if near else '.black')).convert('L')).astype(np.float32)
    m = np.clip((150 - m) / 130, 0, 1); ys, xs = np.where(m > 0.5)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1], (ys.max() + 1 if near else c.base) - ys.min(), (c.zoom * PX if near else c.px)


def strip(cells):
    """一排涂黑的：同一把尺，排得下就一排，排不下两排、三排"""
    masks = [black(c) for c in cells]; man = Image.open(here + '/hero.png').convert('L'); wide = sum(m.shape[1] / p for m, _, p in masks); cap = 30
    small_ = all(c.near for c in cells)
    for lines in (1, 2, 3):
        s = min(PX * (3 if small_ else 0.75), (lines * (W - 2 * EDGE) * 0.93 - 30 * (len(cells) + lines)) / (wide + (0 if small_ else 0.6)))
        if s * wide / len(cells) > 95 or lines == 3: break
    todo, line, x = [], [], 0
    if not small_:
        q = np.asarray(man).astype(np.float32); q = (q < 128).astype(np.float32); ys, xs = np.where(q > 0.5); q = q[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; line.append((None, q, q.shape[0], q.shape[0] / 1.75)); x = q.shape[1] / q.shape[0] * 1.75 * s + 30
    for c, (m, b, p) in zip(cells, masks):
        w = m.shape[1] / p * s
        if line and x + max(w, 34) > W - 2 * EDGE - 20: todo.append(line); line, x = [], 0
        line.append((c.n, m, b, p)); x += max(w, 34) + 30
    todo.append(line); im = []
    for l in todo:
        up = max(b / p for _, _, b, p in l) * s; down = max(max(m.shape[0] - b, 0) / p for _, m, b, p in l) * s; h = int(up + down + 22 + cap); S = Image.new('L', (W - 2 * EDGE, h), 158); d = ImageDraw.Draw(S); used = sum(max(m.shape[1] / p * s, 34) for _, m, _, p in l)
        g = min(60, (W - 2 * EDGE - 20 - used) / max(len(l), 1)); x = 10 + g / 2
        for n, m, b, p in l:
            k = s / p; q = Image.fromarray((255 * (1 - m)).astype(np.uint8)).resize((max(1, round(m.shape[1] * k)), max(1, round(m.shape[0] * k))), Image.LANCZOS); cw = max(q.width, 34); y = round(12 + up - b * k)
            S.paste(6, (round(x + (cw - q.width) / 2), y), Image.eval(q, lambda t: 255 - t)); t = str(n) if n else ''; d.text((x + cw / 2 - tiny.getlength(t) / 2, h - cap + 1), t, font=tiny, fill=30); x += cw + g
        im.append(S)
    out = Image.new('RGB', (W - 2 * EDGE, sum(q.height + 6 for q in im) - 6), BACK); y = 0
    for q in im: out.paste(q.convert('RGB'), (0, y)); y += q.height + 6
    return out, s


def whole(book):
    """索引：所有件的影子放到差不多大，一件一格，写着在哪一页第几号。找形状用；大小看各页"""
    n, bw, bh = 15, (W - 2 * EDGE) / 15, 142; every = [(file, title, c, k) for k, (file, title, cells, _) in enumerate(book) for c in cells]; lines = math.ceil(len(every) / n)
    P = Image.new('RGB', (W, HEAD + lines * bh + EDGE), BACK); d = ImageDraw.Draw(P); f = ImageFont.truetype(FONT, 17); g = ImageFont.truetype(FONT, 15)
    d.text((EDGE, 17), '全部影子：想要什么形状，先在这儿找', font=big, fill=INK); t = '放到一样大了，真大小看各页。左上角是第几页、第几号；名字前头都省了 zc_'; d.text((W - EDGE - small.getlength(t), 32), t, font=small, fill=DIM)
    for i, (file, title, c, k) in enumerate(every):
        x, y = EDGE + i % n * bw, HEAD + i // n * bh; tone = (166, 166, 166) if k % 2 else (142, 142, 142); d.rectangle([x, y, x + bw - 1, y + bh - 3], fill=tone)
        if c.tip: q = Image.open('%s/%s.low.png' % (stash, c.name)).convert('RGB'); s = min((bw - 8) / q.width, (bh - 52) / q.height); q = q.resize((round(q.width * s), round(q.height * s)), Image.LANCZOS); P.paste(q, (round(x + (bw - q.width) / 2), round(y + bh - 26 - q.height)))          # 平躺的件涂黑了都是一条，放凑近看的那张
        else: m, _, _ = black(c); s = min((bw - 18) / m.shape[1], (bh - 50) / m.shape[0]); q = Image.fromarray((255 * m).astype(np.uint8)).resize((max(1, round(m.shape[1] * s)), max(1, round(m.shape[0] * s))), Image.LANCZOS); P.paste((6, 6, 6), (round(x + (bw - q.width) / 2), round(y + bh - 26 - q.height)), q)
        d.text((x + 6, y + 3), '%s·%d' % (file[:2], c.n), font=f, fill=(40, 40, 40)); t = c.name[3:]; e = g if g.getlength(t) < bw - 8 else ImageFont.truetype(FONT, 12); d.text((x + (bw - e.getlength(t)) / 2, y + bh - 23), t, font=e, fill=(20, 20, 20))
        if c.n == 1: t = SHORT.get(file[:2], file.split('_', 1)[1]); d.text((x + bw - 6 - f.getlength(t), y + 3), t, font=f, fill=(20, 20, 20))
    P.save(o.out + '/00_全部影子.jpg', quality=92); print('00_全部影子', P.size)
    alike.save(o.out + '/影子.npz', [(c.name, c.title, '%s·%d' % (file[:2], c.n), c.w, c.h, black(c)[0] > 0.5) for file, _, c, _ in every])       # 给 alike.py 比撞没撞用


def bright(c):
    """这一件多亮：0 到 10，跟看样台里量的是一个数。只量人看得见的那片，边上让开两个像素"""
    p = np.asarray(Image.open('%s/%s.png' % (stash, c.name)).convert('L')).astype(np.float32) / 25.5; m = np.asarray(Image.open('%s/%s.black.png' % (stash, c.name)).convert('L')) < 60
    e = m.copy()
    for ax in (0, 1):
        for q in (1, 2, -1, -2): e &= np.roll(m, q, ax)
    e = e if e.sum() > 150 else m; v = p[e]; q = lambda t: round(float(np.percentile(v, t)), 2)
    return dict(暗=q(10), 当中=q(50), 亮=q(90), 最亮=q(98), 平均=round(float(v.mean()), 2), 过八=round(float((v > 8).mean()), 4), 宽=round(float(c.w), 2), 高=round(float(c.h), 2), 像素=int(e.sum()))


def left():
    """库里有、总图里还没排的件"""
    used = [w for _, _, it in PAGES for t in it for w in [t[0]] + [q[0] for q in (t[2] if len(t) > 2 else {}).get('also', [])]]
    have = [f[:-4] for f in sorted(os.listdir(o.lib + '/模型')) if f.endswith('.glb') and not f[:-4].endswith(('_tuft', '_far', '_water', '_horn'))]
    return [s for s in have if not any(u == s or u.startswith(s + '_') for u in used)]


def main():
    want = o.only.split(',') if o.only else None; book = []; todo = []
    for file, title, items in PAGES:
        if want and file not in want: continue
        cells = [Cell(i + 1, *t) for i, t in enumerate(items)]; page = []
        for r, h in rows(cells):
            need = [c.least(h) for c in r]; spare = W - 2 * EDGE - GAP * (len(r) - 1) - sum(need); each = max(0, min(spare / len(r), 430 if r[0].tip else 230)); line = []; under = max([c.lower(int(w + each))[1] for c, w in zip(r, need) if c.tip], default=0)
            for c, w in zip(r, need):
                w = int(w + each); q = shots(c, w, h, tall(r)[1], under); k = key(q); f = '%s/%s.key' % (stash, c.name)
                if o.one and c.name not in o.one.split(','): pass
                elif o.again or not os.path.exists(f) or open(f).read() != k: todo.append((q, k))
                line.append((c, w))
            page.append((line, h, under + 6 if under else 0))
        book.append((file, title, cells, page))
    if o.plan:
        for file, title, cells, page in book: print(file, '%d 格　图高 %d' % (len(cells), HEAD + sum(h + u + LAB for _, h, u in page)), ' / '.join('%d%s高：' % (h, '+%d' % u if u else '') + ' '.join('%s%d' % (c.name[3:], w) for c, w in line) for line, h, u in page))
        return
    if todo and not o.no_shoot: print('要拍 %d 格' % len(todo), flush=True); shoot(todo)
    log = {}
    for file, title, cells, page in book:
        if o.one: continue
        up = [c for c in cells if not c.tip]; S_, s = strip(up) if up else (None, 0); H_ = HEAD + sum(h + u + LAB for _, h, u in page) + (46 + S_.height if up else 0) + EDGE; P = Image.new('RGB', (W, H_), BACK); d = ImageDraw.Draw(P); y = HEAD
        d.text((EDGE, 17), title, font=big, fill=INK); half = any(c.px < 60 for c in cells); full = any(c.px > 60 for c in cells)
        for t, yy in [('格子里的人 1.75 米。' + ('一米 103 个像素，就是平时镜头里那么大' if full else '') + ('；' if half and full else '') + ('写着“缩了一半”的一米 51 个像素' if half else ''), 14), ('每件多少面、放哪儿、怎么摆，看 清单/%s.md' % LIST[file[:2]], 41)]: d.text((W - EDGE - tiny.getlength(t), yy), t, font=tiny, fill=DIM)
        for line, h, u in page:
            x = EDGE
            for c, w in line:
                f = '%s/%s' % (stash, c.name); im = Image.open(f + '.png').convert('RGB'); P.paste(im, (x, y))
                if c.inset: q = Image.open(f + '.near.png').convert('RGB'); P.paste(q, (x + w - q.width, y)); d.text((x + w - q.width + 8, y + 6), '放大 %s 倍' % ('%.1f' % c.zoom).rstrip('0').rstrip('.'), font=tiny, fill=(235, 235, 235), stroke_width=3, stroke_fill=(20, 20, 20))
                if c.px < 60: d.text((x + 8, y + 6), '缩了一半' if c.px > 40 else '缩到四分之一', font=tiny, fill=(235, 235, 235), stroke_width=3, stroke_fill=(20, 20, 20))
                if c.tip: P.paste(Image.open(f + '.low.png').convert('RGB'), (x, y + h + 6)); d.text((x + 8, y + h + 12), '凑近，俯着 %d 度看' % round(math.degrees(c.tip)), font=tiny, fill=(235, 235, 235), stroke_width=3, stroke_fill=(20, 20, 20))
                yy = y + h + u + 5
                for t, ft, col in c.lines: d.text((x + 2, yy), t, font=ft, fill=col); yy += ft.size + 5
                x += w + GAP; log[c.name] = dict(页=file, 号=c.n, 叫=c.title, **bright(c))
            y += h + u + LAB
        if up: d.text((EDGE, y + 10), '涂黑排在一起：同一把尺，一米 %d 个像素，号码跟上头对着' % round(s), font=small, fill=INK); P.paste(S_, (EDGE, y + 46))
        P.save('%s/%s.jpg' % (o.out, file), quality=92); print(file, P.size)
    if log and not want: whole(book)
    if left(): print('库里有、总图里还没排：' + ' '.join(left()) + '，在 catalog_list.py 那一页的末尾添一行（别插在中间，号码会全变）')
    if log:
        f = o.out + '/量出来的.json'; old = json.load(open(f)) if os.path.exists(f) else {}; old.update(log); json.dump(old, open(f, 'w'), ensure_ascii=False, indent=0)


main()
