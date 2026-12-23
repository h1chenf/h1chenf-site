"""彩窗玻璃的贴图：颜色从参考图里每一小片玻璃自己的位置取，铅条的位置不取；一张 2048x1536，三栏。
  python glasstex.py      出 pack/彩窗_底色.png 自发光.jpg 法线.jpg 遮挡粗糙金属.jpg，和整扇窗拼好的 彩窗_光斑.png（打光投影用）"""
import os, time, numpy as np, cv2
from PIL import Image
from parts import WK
K, W, H = 4.4, 2048, 1536
COLS = (('顶', '中1', '左1', '右1', '边左1', '边右1', '边左2', '边右2'), ('中2', '左2', '右2', '边左3', '边右3', '中3', '左3', '右3'), ('边左4', '边右4', '中4', '左4', '右4', '边左5', '边右5', '中5', '左5', '右5', '底')); TOP = (127., 367., 657.)
def org(cell): i = next(i for i, c in enumerate(COLS) if cell in c); return i*682+341., 4-TOP[i]*K
def guv(cell, x, y): ox, oy = org(cell); return np.stack([(ox+np.asarray(x)*K)/W, (oy+np.asarray(y)*K)/H], 1)
def kuwahara(I, r):
    """每个点取四角里最平的那一角的平均：糊开的色块重新变成一笔一笔的硬边。"""
    b = lambda a: cv2.boxFilter(a, -1, (r+1, r+1), borderType=cv2.BORDER_REFLECT); g = I.mean(2); m, v = b(I), b(g*g)-b(g)**2; h = r//2; best = np.full(g.shape, 1e9, np.float32); o = I.copy()
    for dy in (-h, h):
        for dx in (-h, h): T = np.float32([[1, 0, dx], [0, 1, dy]]); s = lambda a: cv2.warpAffine(a, T, (g.shape[1], g.shape[0]), borderMode=cv2.BORDER_REFLECT); vv = s(v); k = vv < best; best = np.where(k, vv, best); o = np.where(k[..., None], s(m), o)
    return o
def paint(ps, w, h, k, at):
    """ps 小片玻璃；at(归哪格) → 画布上的偏移。返回 颜色 0..1、铅条 0..1、离边多远（单位）、第几片。"""
    import shield
    from noise import fbm
    ID = np.full((h, w), -1, np.int32); r = np.random.default_rng(5); I = np.asarray(Image.open(f'{WK}/ref/orig.png').convert('RGB'), np.float32)/255; O = np.zeros((h, w, 3), np.float32); wt = np.zeros((h, w), np.float32); ox = np.zeros((h, w), np.float32); oy = ox.copy()
    for i, (g, c) in enumerate(ps): a = np.array(at(c)); q = np.round((g*k+a)*16).astype(np.int32); x0, y0 = np.maximum((q.min(0)//16)-3, 0); x1, y1 = (q.max(0)//16)+4; z = np.zeros((min(y1, h)-y0, min(x1, w)-x0), np.uint8); cv2.fillPoly(z, [(q-[x0*16, y0*16]).reshape(-1, 1, 2)], 1, cv2.LINE_8, 4); z = cv2.dilate(z, np.ones((3, 3), np.uint8)); s = ID[y0:y0+z.shape[0], x0:x0+z.shape[1]]; t = (z > 0) & (s < 0); s[t] = i; ox[y0:y0+z.shape[0], x0:x0+z.shape[1]][t] = a[0]; oy[y0:y0+z.shape[0], x0:x0+z.shape[1]][t] = a[1]
    e = np.zeros((h, w), bool); a, b = ID[:, 1:] != ID[:, :-1], ID[1:] != ID[:-1]; e[:, 1:] |= a; e[:, :-1] |= a; e[1:] |= b; e[:-1] |= b; d = cv2.distanceTransform((~e).astype(np.uint8), cv2.DIST_L2, 5)/k; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X, Y = (xx+.5-ox)/k, (yy+.5-oy)/k; src = cv2.remap(I, X+shield.X0-.5, Y-.5, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0, 1); L = src.mean(2)
    # 只信玻璃当中的像素：离铅条远、又不比这一片里亮的地方暗太多
    n = len(ps); idx = np.maximum(ID, 0); hit = ID >= 0; cnt = np.bincount(ID[hit], minlength=n); hi = np.zeros(n); order = np.argsort(ID[hit], kind='stable'); v = L[hit][order]; st = np.r_[0, np.cumsum(cnt)]
    for i in range(n): hi[i] = np.percentile(v[st[i]:st[i+1]], 75) if cnt[i] else .8
    w0 = (hit*np.clip((d-.8)/1.2, 0, 1)*np.clip((L-hi[idx]+.24)/.12, .0, 1)+hit*1e-4).astype(np.float32); O = np.zeros_like(src); Wt = np.zeros_like(L)
    for s, g in ((.8, 1.), (2.2, .10), (6., .01)): a = cv2.GaussianBlur(w0, (0, 0), s*k)*g; O += cv2.GaussianBlur(src*w0[..., None], (0, 0), s*k)*g; Wt += a
    C = O/np.maximum(Wt, 1e-9)[..., None]; C = kuwahara(C, 9); C = kuwahara(C, 5); C = cv2.GaussianBlur(C, (0, 0), .7)
    # 图上被框的影子压暗的小片提亮、偏冷，不然角上一片片是灰褐色的
    lum = np.bincount(ID[hit], C.mean(2)[hit], n)/np.maximum(cnt, 1); up = np.clip((.80-lum)/.22, 0, 1); C = C*((np.maximum(lum, .80)/np.maximum(lum, .2))**.92)[idx][..., None]; m = C.mean(2, keepdims=True); C = C+(m*np.array([.925, .985, 1.085], np.float32)-C)*(up*.75)[idx][..., None]
    # 每一片自己再偏一点色、深一点浅一点；水纹、气泡
    j = r.normal(0, 1, (n, 4)); m = C.mean(2, keepdims=True); C = m+(C-m)*1.25; C *= (1+.045*j[idx, 0])[..., None]; C += j[idx, 1][..., None]*np.array([-.012, 0, .014], np.float32); wav = fbm(X*.55+Y*.10+j[idx, 2]*9, Y*.16, 3.4, 7, 3); C *= (1+.030*wav+.035*fbm(X, Y, 13., 9, 3))[..., None]; bub = r.random((h//2, w//2)) > .9994; bub = cv2.GaussianBlur(cv2.resize(bub.astype(np.float32), (w, h), interpolation=cv2.INTER_NEAREST), (0, 0), 1.1); C += (.35*bub)[..., None]
    pet = np.array([len(p[0]) > 0 and i < PET for i, p in enumerate(ps)]); lw = np.where(pet[idx], .22, .62+.12*fbm(X, Y, 5., 3, 2)); lead = np.clip((lw-d)*k*.8+.5, 0, 1)*hit; near = np.exp(-np.maximum(d-lw, 0)/np.where(pet[idx], 1.3, .9)); C *= (1-.30*near)[..., None]; return np.where(hit[..., None], np.clip(C, 0, 1), .5), np.where(hit, lead, 1), d, ID, wav, hit, lw
PET = 0
def main():
    global PET
    import shield
    from noise import fbm
    t = time.time(); ps = shield.panes(); PET = sum(len(f[4]) for f in shield.flowers()); os.makedirs(f'{WK}/pack', exist_ok=True); C, lead, d, ID, wav, hit, lw = paint(ps, W, H, K, org); lc = np.array([.44, .455, .50], np.float32); alb = C*(1-lead)[..., None]+lc*lead[..., None]; al = np.clip(.80+.14*np.exp(-np.maximum(d-lw, 0)/1.6)+.20*lead, 0, 1); em = (np.maximum(C, 0)**1.35*.62*(1-lead)[..., None]); hh = wav*.10+np.sqrt(np.clip(1-((d-0)/(lw+.35))**2, 0, 1))*.55*(d < lw+.35); gy, gx = np.gradient(cv2.GaussianBlur(hh.astype(np.float32), (0, 0), .8)); n = np.stack([-gx*K, gy*K, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True); ro = .13+.05*np.abs(wav)+.38*lead; sv = lambda k, a: cv2.imwrite(f'{WK}/pack/彩窗_{k}', (np.clip(a, 0, 1)*255+.5).astype(np.uint8)[..., [2, 1, 0]+([3] if a.shape[2] == 4 else [])], [cv2.IMWRITE_JPEG_QUALITY, 95] if k.endswith('jpg') else [cv2.IMWRITE_PNG_COMPRESSION, 6])
    al = np.where(hit, al, 1); sv('底色.png', np.dstack([alb, al])); sv('自发光.jpg', em); sv('法线.jpg', n*.5+.5); sv('遮挡粗糙金属.jpg', np.stack([np.ones_like(ro), ro, .5*lead], -1))
    k = 2.; w, h = int(160*k), int(884*k); C, lead, d, ID, _, hit, _ = paint(ps, w, h, k, lambda c: (80*k, -124*k)); sv('光斑.png', np.dstack([C*(1-lead)[..., None]*hit[..., None], np.ones(hit.shape)])); print(len(ps), '片，花瓣', PET, f'{time.time()-t:.1f}s')
if __name__ == '__main__': main()
