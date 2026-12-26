"""新工程的镜头（taper/camera/follow_cam.gd 里那几个数）搬到这儿，拿光线去碰模型用：长焦、正侧面、往下看一点点，脚站在屏幕从下往上三成的地方。
坐标：X 往右，Y 往画面里，Z 朝上，米。画面 3840×2160。名字和 fight/tailor/cam.py 一样，fight/cast.py 直接能用。
先 aim(人站在哪儿…) 摆好，再用 view、rays。"""
import json, math, numpy as np
W, H = 3840, 2160
FOV, FOOT_AT, TILT, LEAD = 20.0, 0.30, 0.055, 0.55          # 和 follow_cam.gd 一样
VIEWS = dict(平时=10.5, 特写=7.875, 看景=14.0)                # 一屏竖着装下多少米
F = H / 2 / math.tan(math.radians(FOV) / 2)                    # 焦距，按 4K 的像素算
RIGHT = np.array([1., 0, 0]); UP = np.array([0., math.sin(TILT), math.cos(TILT)]); FWD = np.array([0., math.cos(TILT), -math.sin(TILT)])
EYE = np.zeros(3); AT = np.zeros(3); VIEW = 10.5; CX, CY = W / 2, H / 2; SHOT = {}


def aim(x, floor=0.0, line=0.0, shot='平时', lead=LEAD, room=None):
    """人站在 x、脚下高 floor、走在 Y=line 这条线上，脸朝右。room=(左, 右)：镜头两头不照到房间外面，和游戏里一样。"""
    global EYE, AT, VIEW, SHOT, F, CX, CY, UP, FWD
    SHOT = dict(x=x, floor=floor, line=line, shot=shot, lead=lead, room=room); VIEW = VIEWS[shot]; cx = x + lead; F = H / 2 / math.tan(math.radians(FOV) / 2); CX, CY = W / 2, H / 2
    UP = np.array([0., math.sin(TILT), math.cos(TILT)]); FWD = np.array([0., math.cos(TILT), -math.sin(TILT)])
    if room: half = VIEW * .5 * W / H; lo, hi = room[0] + half, room[1] - half; cx = min(max(cx, lo), hi) if lo < hi else (room[0] + room[1]) / 2
    AT = np.array([cx, line, floor + VIEW * (.5 - FOOT_AT)]); EYE = AT - FWD * (VIEW * .5 / math.tan(math.radians(FOV) / 2)); return EYE
def fixed(eye, f, level, line=0.0, **_):
    """钉死的镜头，平着看：眼睛在 eye，焦距 f（4K 的像素），平着看出去落在第 level 行。裁缝戏台用的是用户那张概念图的镜头（fight/tailor/cam.py 的数）。"""
    global EYE, AT, VIEW, SHOT, F, CX, CY, UP, FWD
    SHOT = dict(eye=list(eye), f=f, level=level, line=line); EYE = np.array(eye, float); F = float(f); CX, CY = W / 2, float(level); UP = np.array([0., 0, 1]); FWD = np.array([0., 1, 0]); AT = np.array([EYE[0], line, EYE[2]]); VIEW = H / (F / (line - EYE[1])); return EYE
def keep(path): json.dump(SHOT, open(path, 'w'), ensure_ascii=False)          # 这一张是怎么摆的，记下来
def again(path): q = json.load(open(path)); (fixed if 'eye' in q else aim)(**q)          # 照记下来的重新摆好


def view(P):
    """世界里的点 → 画面上的 (横, 竖, 离镜头多深)。"""
    q = np.asarray(P, float) - EYE; d = q @ FWD; return np.stack([CX + F * (q @ RIGHT) / d, CY - F * (q @ UP) / d, d], -1)
def rays(x, y):
    """画面上的点（可以是小数）→ 从镜头射出去的方向，长度 1。"""
    a, b = (np.asarray(x, np.float32) - CX) / F, (CY - np.asarray(y, np.float32)) / F; D = (a[..., None] * RIGHT + b[..., None] * UP + FWD).astype(np.float32); return D / np.linalg.norm(D, axis=-1, keepdims=True)
