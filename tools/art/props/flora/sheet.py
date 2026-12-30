"""把看样台拍好的一张张拼起来，写上字：sheet.py 拍好的图在哪 出图文件夹
要先把 spec.py 写的清单都拍过，图放在一个文件夹里（flora_water、flora_land、flora_row_a/b/c、flora_near_*）。出七张，跟资产库 图/草和水边植物/ 里的一样"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

WET = dict(reed_a='压弯的芦苇', reed_b='倒伏的芦苇', reed_c='稀的几根', reed_d='芦苇茬', typha_a='水烛', typha_b='倒了的水烛', float_c='挂着水草的沉枝', float_a='萍蓬草', calamus_a='菖蒲')
DRY = dict(umbel_dock='枯伞花、羊蹄草', thistle_teasel='枯蓟、起绒草（最右一小丛是扫描的）', fern_b='地上的大蕨（右边是扫描的）', sward_a='茅草（右边是扫描的）', sward_bd='崖边垂草、石缝里的一撮', sward_c='路边一溜',
           fern_a='石缝蕨和青苔（右边是扫描的）', moss='卧石上的青苔（右边是扫描的）', rush_a='灯心草')
# 第一批合照底下凑近看的四件：哪张图、裁哪一块、叫什么
BEST = [('float_c', (215, 60, 1195, 1040), '挂着水草的沉枝'), ('thistle_teasel', (560, 345, 1200, 985), '起绒草'), ('fern_b', (330, 430, 970, 1070), '大蕨'), ('sward_a', (190, 420, 830, 1060), '茅草')]
FONT = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
GAP, DARK = 8, (12, 12, 12)


def say(d, x, y, text, size=22):
    d.text((x + 14, y + 12), text, font=ImageFont.truetype(FONT, size), fill=(228, 228, 228), stroke_width=2, stroke_fill=(30, 30, 30))


def near(what, w=960, h=720, cols=3):
    rows = -(-len(what) // cols)
    o = Image.new('RGB', (cols * w + (cols - 1) * GAP, rows * h + (rows - 1) * GAP), DARK)
    d = ImageDraw.Draw(o)
    for i, (n, t) in enumerate(what.items()):
        x, y = i % cols * (w + GAP), i // cols * (h + GAP)
        o.paste(pic(n).resize((w, h), Image.LANCZOS), (x, y))
        say(d, x, y, t)
    return o


def first():
    """给飞宇看的那张：上面水里的，中间荒地上的，底下凑近看四件"""
    a, b = pic('water').crop((0, 455, 1920, 1010)), pic('land').crop((0, 505, 1920, 1005))
    w = (1920 - 3 * GAP) // 4
    o = Image.new('RGB', (1920, a.height + b.height + w + 2 * GAP), DARK)
    o.paste(a, (0, 0)); o.paste(b, (0, a.height + GAP))
    y, d = a.height + b.height + 2 * GAP, ImageDraw.Draw(o)
    for i, (n, box, t) in enumerate(BEST):
        o.paste(pic(n).crop(box).resize((w, w), Image.LANCZOS), (i * (w + GAP), y))
        say(d, i * (w + GAP), y, t)
    return o


def rows():
    r = [pic('row_' + k) for k in 'abc']
    o = Image.new('RGB', (1920, sum(i.height for i in r) + 2 * (GAP // 2)), (74, 74, 74))
    y = 0
    for i in r:
        o.paste(i, (0, y)); y += i.height + GAP // 2
    return o


def small():
    o = Image.new('RGB', (960 + GAP, 270), (0, 0, 0))
    for i, n in enumerate(('water', 'land')):
        o.paste(pic(n).resize((480, 270), Image.LANCZOS), (i * (480 + GAP), 0))
    return o


if __name__ == '__main__':
    src, out = sys.argv[1:3]
    pic = lambda n: Image.open(os.path.join(src, n + '.png')).convert('RGB')
    os.makedirs(out, exist_ok=True)
    for name, im, q in [('第一批_合照', first(), 93), ('合照_水里的_一屏10.5米', pic('water'), 92), ('合照_荒地上的_一屏10.5米', pic('land'), 92), ('合照_缩到四分之一', small(), 92), ('全部_涂黑', rows(), 92),
                        ('全部_近景_水里的', near(WET), 88), ('全部_近景_地上的', near(DRY), 88)]:
        p = os.path.join(out, name + '.jpg')
        im.save(p, quality=q, subsampling=0)
        print(name, im.size, os.path.getsize(p) // 1024, 'KB')
