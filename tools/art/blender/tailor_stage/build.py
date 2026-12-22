"""把各部分拼成一整台。build(parts) → 在当前 Blender 场景里放好物体，返回 {名字: 物体}。"""
import sys, os, numpy as np, bpy
import kit as k, arch as a, hall, gate, stage_view as v
from kit import M
def lin(V): s = V / 10; return ((s + .055) / 1.055) ** 2.4 if s > .04045 else s / 12.92      # 规范里的明度 0–10 → 线性反照率
def tint(V, h=(1, 1, 1)): h = np.array(h, float); h = h / (h @ [.2126, .7152, .0722]); return tuple(np.clip(h * lin(V), 0, 1))
COOL = (.93, .99, 1.10)
MATS = dict(墙骨=(tint(2.5, COOL), .55, 0), 旧银=(tint(4.4, (.98, 1, 1.03)), .38, .55), 灯罩纸=(tint(3.5, COOL), .85, 0), 窗棂=(tint(2.0, COOL), .5, .3), 窗纸=(tint(4.6, (.9, .98, 1.14)), .9, 0), 暗处=(tint(1.6, COOL), .9, 0), 门后=(tint(2.8, COOL), .9, 0), 蜡=(tint(6.4, (1.0, 1, .97)), .45, 0), 光=(tint(5.4, (.9, .98, 1.14)), .9, 0),
    地砖深=(tint(3.5, COOL), .30, 0), 地砖浅=(tint(4.5, COOL), .28, 0), 台木=(tint(1.7, (1, 1, 1.02)), .5, 0), 台线脚=(tint(2.9, (1.03, 1, .96)), .42, .4), 黑幕=(tint(2.1, (.95, .97, 1.10)), .82, 0), 白幕=(tint(6.6, (1.02, 1, .98)), .85, 0), 灰幕=(tint(3.0, (.97, .98, 1.07)), .85, 0))
EMIT = dict(窗纸=1.0, 光=1.3)
def mats(only=None): return {n: v.mat(n, c, r, m, True, 0) for n, (c, r, m) in MATS.items()}
def arch_parts():
    P = {}; f1, f2, bed, lip = a.floor(); P['地砖_深'] = (f1, '地砖深'); P['地砖_浅'] = (f2, '地砖浅'); P['地面_底'] = (bed, '暗处'); P['台口_压边'] = (lip, '台木')
    w, tr, fl = a.stage_front(); P['台沿_木'] = (w, '台木'); P['台沿_线脚'] = (tr, '台线脚'); P['台沿_焰板'] = (fl, '台木')
    P.update(hall.parts())
    R = dict(zip(('台口柱_骨', '台口柱_线脚'), zip(a.prosc(), ('墙骨', '旧银')))); R.update(gate.parts())
    for n, (m, ma) in R.items(): P[n + '_右'] = (m, ma); P[n + '_左'] = (k.mirrored(m), ma)
    return P
CLOTH = dict(黑幕_左='黑幕', 黑幕_右='黑幕', 白幕_左='白幕', 白幕_右='白幕', 后幕_左='灰幕', 后幕_右='黑幕', 楣幕_左1='黑幕', 楣幕_左2='黑幕', 楣幕_右1='黑幕', 楣幕_右2='黑幕')
def cloth_parts():
    P = {}
    for n, ma in CLOTH.items(): z = np.load(f'{k.WORK}/cloth_{n}.npz'); P[n] = (M().add(z['X'], z['T']), ma)
    return P
def put(P, ma, smooth=35):
    """P: {名字: (网格, 材质[, 平移列表])}。有平移列表的只存一份网格，摆好几处。"""
    out = {}
    for n, (m, x, *t) in P.items():
        sm = 180 if x in ('黑幕', '白幕', '灰幕') else smooth; t = t[0] if t and t[0] else [(0, 0, 0)]; me = k.to_mesh(n, m, sm); me.materials.append(ma[x])
        for i, d in enumerate(t): o = bpy.data.objects.new(n if len(t) == 1 else f'{n}_{i + 1}', me); bpy.context.scene.collection.objects.link(o); o.location = d; out[o.name] = o
    return out
