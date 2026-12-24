"""大钟房那张图：把画在里头的它、枪、绳、主角抹掉，当檐羽分镜的背景。每米 106.9 像素（原图），两个滑轮在 x = ±4.4。"""
import numpy as np, where
from PIL import Image, ImageFilter, ImageDraw
RAW = Image.open(where.DATA + 'bell_raw.png').convert('RGB'); K = RAW.width / 1500; PPM = 63.4 * K; X0, GY = 633 * K, 712 * K
PUL = {'L': (-4.70, 7.35), 'R': (4.78, 6.42)}      # 绳子从滑轮边上垂下来的地方（米）
def clean():
    im = RAW.copy()
    def patch(box, dx=0, dy=0, f=9):
        x0, y0, x1, y1 = [round(v * K) for v in box]; m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rectangle([x0 + f, y0 + f, x1 - f, y1 - f], fill=255); m = m.filter(ImageFilter.GaussianBlur(f * .8))
        s = im.copy(); src = im.crop((x0 + round(dx * K), y0 + round(dy * K), x1 + round(dx * K), y1 + round(dy * K)))
        a, b = np.asarray(im.crop((x0, y0, x1, y1)), float), np.asarray(src, float)      # 明暗对齐：四条边上的平均亮度
        e = lambda q: np.concatenate([q[:6].reshape(-1, 3), q[-6:].reshape(-1, 3), q[:, :6].reshape(-1, 3), q[:, -6:].reshape(-1, 3)]).mean(0)
        s.paste(Image.fromarray(np.clip(b + e(a) - e(b), 0, 255).astype(np.uint8)), (x0, y0)); im.paste(s, (0, 0), m)
    patch((256, 326, 382, 600), 122); patch((325, 256, 344, 345), 26, 0, 3)
    patch((632, 588, 722, 718), -92); patch((914, 318, 962, 604), -62); patch((928, 318, 948, 345), -30, 0, 3)
    for x0, x1, y0, y1 in ((382, 470, 214, 232), (470, 560, 218, 236), (560, 652, 224, 244), (838, 900, 246, 282)): patch((x0, y0, x1, y1), 0, 20, 4)
    im.save(where.DATA + 'bell.png'); return im
def crop(cx, wm, W, H, gy, dim=1.):
    im = Image.open(where.DATA + 'bell.png'); k = wm / W * PPM; x = X0 + (cx - wm / 2) * PPM; y = GY - gy * k
    im = im.transform((W, H), Image.AFFINE, (k, 0, x, 0, k, y), Image.BICUBIC, fillcolor=(8, 9, 10))
    return im.point(lambda v: int(v * dim)).convert('RGBA')
if __name__ == '__main__': i = clean(); i.resize((1500, 796)).save(where.OUT + 'pose/bell2.jpg', quality=88); crop(1.5, 9, 1120, 700, 602).convert('RGB').save(where.OUT + 'pose/bell3.jpg')
