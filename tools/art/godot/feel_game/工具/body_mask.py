"""从敌人图集量“画出来的身子占了哪儿”，写成 feel/身影.json（12-22）。刀刃碰没碰到，按这个判，不按挨打的方框判：
方框四角是空的，刀还在伞尖外面就会算砍中。
用法：python3 body_mask.py 工程目录       换了图集、加了新敌人就重跑一遍
格式：{"格": 一格多少米, 敌人: {动作: [每帧 [左边第几格, 每一行（从脚底往上）"起止"两个字符，空行 "--"]]}}，字符见 ABC：第几个就是第几格"""
import sys, os, json, glob
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
G = 0.06                                   # 6 厘米一格（640×360 画面里 2 像素）
ABC = ''.join(chr(i) for i in range(35, 127) if chr(i) not in '\\-')      # # 到 ~，去掉反斜杠和减号，90 个
game = sys.argv[1]
out = {'_说明': '工具/body_mask.py 从图集量出来的，别手改', '格': G, '字': ABC}
frames = 0
for f in sorted(glob.glob(f'{game}/oil/art/foes/*/*_anim.json')):
    d = json.load(open(f, encoding='utf8')); name = os.path.basename(f)[:-10]; ppm = d['px_per_m']; one = {}
    for clip, c in d['clips'].items():
        p = f'{os.path.dirname(f)}/{clip}.png'
        if clip == 'death' or not os.path.exists(p): continue
        a = np.asarray(Image.open(p))[..., 1] > 100          # 编码见 crane_figure.gdshader：100 以上是实心
        rows = []
        for fr in c['frames']:
            x, y, w, h = fr['r']; ox, oy = fr['o']
            ys, xs = np.nonzero(a[y:y + h, x:x + w])
            if len(xs) == 0: rows.append([0, '']); continue
            cx = np.floor((xs + .5 - ox) / ppm / G).astype(int); cz = np.floor((oy - ys - .5) / ppm / G).astype(int)
            keep = cz >= 0; cx, cz = cx[keep], cz[keep]
            n = np.zeros((cz.max() + 1, cx.max() - cx.min() + 1), int); np.add.at(n, (cz, cx - cx.min()), 1)
            full = n >= 0.35 * (ppm * G) ** 2                 # 一格里墨占三成半以上才算
            s = ''
            for r in full:
                k = np.nonzero(r)[0]
                s += '--' if len(k) == 0 else ABC[k[0]] + ABC[k[-1]]
            rows.append([int(cx.min()), s]); frames += 1
        one[clip] = rows
    out[name] = one
p = f'{game}/feel/身影.json'
open(p, 'w', encoding='utf8', newline='\n').write(json.dumps(out, ensure_ascii=False, separators=(',', ':')).replace('},"', '},\n"'))
print(p, os.path.getsize(p) // 1024, 'KB', frames, '帧')
