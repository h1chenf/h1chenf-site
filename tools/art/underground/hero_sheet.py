"""试走用的主角剪影：从 game/loco 里挑跑步 18 格、走路 18 格、站着喘气 12 格，排成一张图。
一格 528×400，一米 205.7 像素，脚在 (288, 384)；一排 6 格，三排跑、三排走、两排站。灰度是离边多远，着色器 hero.gdshader 拿它切边。
用法：hero_sheet.py [出图]      默认存到 tools/art/godot/underground/stage/人.png"""
import json, os, sys, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); LOCO = os.path.join(HERE, '..', '..', '..', 'game', 'loco')
W, H, FOOT, COLS = 528, 400, (288, 384), 6
TAKE = {'run': 18, 'walk': 18, 'idle': 12}


def main(out):
    J = json.load(open(f'{LOCO}/loco.json')); clips = {c[0]: (c[1], c[2]) for c in J['clips']}; pages = {}
    ids = [clips[n][0] + round(i * clips[n][1] / k) for n, k in TAKE.items() for i in range(k)]; sheet = np.zeros((H * -(-len(ids) // COLS), W * COLS), np.uint8)
    for i, t in enumerate(ids):
        g, x, y, w, h, fx, fy = (int(round(v)) for v in J['oil']['rects'][J['img'][t]])
        if g not in pages: pages[g] = np.asarray(Image.open(f'{LOCO}/oil_{g}.png').convert('L'))
        X, Y = i % COLS * W + FOOT[0] - fx, i // COLS * H + FOOT[1] - fy; assert i % COLS * W <= X and X + w <= (i % COLS + 1) * W and i // COLS * H <= Y and Y + h <= (i // COLS + 1) * H, (t, w, h, fx, fy)
        sheet[Y:Y + h, X:X + w] = np.maximum(sheet[Y:Y + h, X:X + w], pages[g][y:y + h, x:x + w])
    Image.fromarray(sheet).save(out); print(out, sheet.shape[::-1], '一米', J['oil']['px_per_m'], '像素')


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'godot', 'underground', 'stage', '人.png'))
