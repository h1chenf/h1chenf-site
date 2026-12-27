"""照规范（docs/08）那张明暗表，量重调后的两张图里几样东西各有几格亮（一共十格）：天、塔的亮面和暗面、远山、后排的房子、
主角身后的房子、瓦顶、地面、地面靠外的那条边、主角。另外两样：天占画面多少、暖颜色占多少。
哪儿算哪样，是从拆层的数和 mood.py 里塔、山的位置直接取的，不是在图上框的。
用法：zones.py 村 20 [存成哪个 json]          先跑完 print_cold.py、wash_cold.py"""
import json
from PIL import Image
from base import *
import mood
where, shot = sys.argv[1:3]; S = Scene(where, shot); Q = Parts(S); sky = Q.sky; F = mood.far(); G = mood.ground(S, Q); hero = Q.M('黑'); yy = mood.yy_
clear = (F['云'] < .1) & (F['近山'] < .1) & (F['远山'] < .1) & (yy < 240)
Z = dict(天=sky & (F['塔'] < .05) & (F['近山'] < .1) & (F['远山'] < .1) & (F['环前'] < .05) & (F['环后'] < .05),
         塔亮面=sky & (F['塔'] > .9) & (F['背'] < .1) & (F['洞'] < .05) & (F['痕'] < .05) & clear, 塔暗面=sky & (F['塔'] > .9) & (F['背'] > .9) & clear, 远山=sky & ((F['近山'] > .9) | (F['远山'] > .9)),
         后排房子=S.hit & (S.deep > 14) & ~hero, 主角身后的立面=S.hit & (S.deep > 3) & (S.deep < 9) & (np.abs(S.n[..., 2]) < .5) & ~hero, 瓦顶=Q.M('瓦') & (S.deep < 9), 地面=G, 地面外沿=mood.lip(S, G), 主角=hero)
small = lambda m: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((1920, 1080), Image.BOX)) > 200
Z = {k: small(m) for k, m in Z.items()}; out = {}
for n in ('套色_冷', '淡彩_冷'):
    im = Image.open(f'{S.dir}/画/{n}.png').convert('RGB'); v = np.asarray(im) @ (np.array([.2126, .7152, .0722]) / 25.5); hsv = np.asarray(im.convert('HSV')) / 255.
    warm = (hsv[..., 0] < 35 / 255) & (hsv[..., 1] > .35) & (hsv[..., 2] > .45)          # 暖颜色：色相在红到黄之间，够鲜、够亮
    out[n] = {k: round(float(v[m].mean()), 1) for k, m in Z.items()} | dict(天占=round(100 * float(sky.mean()), 1), 暖色=round(100 * float(warm.mean()), 2))
    print(n, '  '.join(f'{k} {q}' for k, q in out[n].items()))
if len(sys.argv) > 3: json.dump(out, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
