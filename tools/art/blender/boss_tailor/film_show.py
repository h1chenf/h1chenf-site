"""把录下来的一整场演出拼成片子：画面两格一张（30 帧）、左下角一行小字说这会儿在演什么、配上两首现成的主题曲和游戏里已有的打击声。

    film_show.py 录像目录 出片.mp4 从第几格 到第几格 [要存的剧照格号,…]

录像目录是 `try.sh lu 目录 从 到 show 1 种子 mu14-25-20-20 xin kai hd` 录的（隔一格录一张；分几段一起录也行）。她自己的声音不放（用户说先不用出）。
环境变量：TAILOR_DATA（字体 LXGWWenKai-Regular.ttf）、PLAY（游戏副本，拿 feel/sfx 里的打击声）、
          SONG1、SONG2（两首主题曲，都放慢到一分钟 90 拍；project-files art-tools/boss-tailor/试打短片_12-22/合成工具/ 里有）。

曲子怎么铺：她的拍子（日志里那一列）走一格，曲子走一格，所以顿刀、慢动作的时候曲子跟着慢，刃落在拍子上。
    开场 第二首的前奏 → 第一幕 第一首从头 → 剪腰线那一下停 → 第二幕 第一首进低音那段 → 剪左腕那一下停，灭灯和影子只留一点底
    → 第三幕 第二首进低音那段 → 剪最后一根，八音盒停，全静 → 群舞和第四幕 第二首最满的那段 → 落幕 第二首的尾巴
"""
import glob
import json
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SR, STEP = 48000, 2
BAR = 160.0                                  # 一小节四拍，一拍 40 格
SAY = {
    "kai1": "开场　十五件裙子里，有一件是她", "li1": "行礼，像头一回见你",
    "xian1": "剪腰上那根线", "wu1": "搂着一件裙子跳，前后都是刃", "wu3": "把舞伴叫回来，接住",
    "mu1": "剪左腕", "pao1": "拽着白幕跑过台", "ying1": "影子剪　她在灯边合一下，幕上的影子就合在你身上",
    "li3": "又忘了你　影子朝你行一礼，再把灯芯剪灭",
    "jinjin3": "剪最后一根　八音盒停了", "qun1": "群舞　裙子一排一排扫过来，再从头顶砸下来",
    "qun2": "踩着裙子上去，扎下来", "die1": "绊倒了，顺势扫一圈", "duan1": "断了线，又弹起来",
    "luo1": "落幕　把线系回手腕，头一回没有笑",
}
ACT = {1: "第一幕　双刃，规规矩矩的圆舞", 2: "第二幕　少了一根线，多了一个舞伴", 3: "第三幕　两片刃合成一把大剪", 4: "第四幕　没有线了"}


def long(s: str) -> int:
    """一行字留多少格：字多的多留一会儿，来得及看完。"""
    return 80 + 7 * len(s)


def read(d: str) -> tuple[dict, list]:
    """每段录像的日志都是从头记起的，挑最长的那份。"""
    logs = sorted(glob.glob(d + "/lu_*.txt"), key=lambda p: sum(1 for _ in open(p, encoding="utf-8", errors="ignore")))
    rows, hits = {}, []
    for line in open(logs[-1], encoding="utf-8", errors="ignore"):
        q = line.split()
        if q and q[0] == "格" and len(q) >= 8:
            rows[int(q[1])] = (float(q[2]), q[3], float(q[4]), q[5], int(q[6]), int(q[7]))
        elif q and q[0] == "声" and len(q) >= 5:
            hits.append((int(q[1]), q[2], float(q[3]), float(q[4])))
    return rows, hits


def load(p: str) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", p, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, "<f4").reshape(-1, 2).copy()


def at_rate(y: np.ndarray, k: np.ndarray) -> np.ndarray:
    n = np.arange(len(y))
    return np.stack([np.interp(k, n, y[:, c]) for c in (0, 1)], 1).astype(np.float32)


def sound(rows: dict, hits: list, a: int, z: int) -> np.ndarray:
    n = int((z - a + 1) / 60 * SR)
    mix = np.zeros((n, 2), np.float32)
    clock = np.arange(n) / SR * 60 + a                          # 每个采样在第几格
    last = max(rows)
    ticks = np.arange(0, last + 1, dtype=float)
    beats = np.array([rows[t][0] for t in range(0, last + 1)])
    beat_at = np.interp(clock, ticks, beats)
    songs = [load(os.environ["SONG1"]), load(os.environ["SONG2"])]

    def lay(k: int, first: float, t0: int, t1: int, gain: float, fin: float, fout: float, snap: bool = True) -> None:
        """第 k 首从 first 秒（一小节的头）起，铺在第 t0 到 t1 格；snap：小节线对着她的拍子。"""
        if t1 <= t0:
            return
        b0 = rows[max(t0, 0)][0]
        if snap:
            b0 = np.round(b0 / 40.0) * 40.0                     # 小节头落在最近的一拍上
        m = (clock >= t0) & (clock < t1)
        if not m.any():
            return
        pos = (first + (beat_at[m] + 3.0 - b0) / 60) * SR       # 刃碰到人平均比拍子早三格，曲子也早三格
        x = at_rate(songs[k], np.clip(pos, 0, len(songs[k]) - 2))
        x[(pos < 0) | (pos > len(songs[k]) - 2)] = 0
        i, o = int(fin * SR), int(fout * SR)
        if i:
            x[:i] *= np.linspace(0, 1, min(i, len(x)))[:, None] ** 0.5
        if o:
            x[-o:] *= np.linspace(1, 0, min(o, len(x)))[:, None] ** 0.8
        mix[np.flatnonzero(m)[: len(x)]] += x * gain

    def when(name: str, c: float = 0.0, after: int = 0) -> int:
        return next((t for t in range(after, last) if rows[t][1] == name and rows[t][2] >= c), last)

    def act(k: int) -> int:                                     # 第 k 幕真打起来
        return next((t for t in range(0, last) if rows[t][4] == k and rows[t][3] in ("step", "act")), last)

    snips = [when("xian1", 70), when("mu1", 70), when("jinjin3", 112)]
    dance = when("qun1")
    fall = when("luo1")
    lay(1, 0.0, a, act(1), 0.42, 0.6, 0.5)
    lay(0, 0.2612, act(1), snips[0], 0.60, 0.02, 0.012)
    lay(0, 24.26, act(2), snips[1], 0.60, 0.02, 0.012)
    lay(1, 13.587, when("ying1", 0, snips[1]), act(3), 0.30, 0.8, 0.3)
    lay(1, 21.587, act(3), snips[2], 0.60, 0.02, 0.012)
    lay(1, 56.254, dance, fall + 30, 0.62, 0.05, 1.0)
    lay(1, 80.254, fall + 60, z, 0.50, 1.2, 2.0, False)
    print("开打", act(1), "剪断", snips, "群舞", dance, "落幕", fall, "共 %.1f 秒" % ((z - a + 1) / 60))

    bank = {}
    for t, name, db, pitch in hits:
        if a <= t <= z:
            if name not in bank:
                bank[name] = load(f"{os.environ['PLAY']}/feel/sfx/{name}.wav")
            y = at_rate(bank[name], np.arange(0, len(bank[name]) - 1, pitch)) * 10 ** ((db + 1.5) / 20)
            k = int((t - a) / 60 * SR)
            y = y[: max(0, n - k)]
            mix[k:k + len(y)] += y
    end = int(1.2 * SR)
    mix[-end:] *= np.linspace(1, 0, end)[:, None]
    mix *= 1.6
    return np.where(np.abs(mix) < 0.7, mix, np.sign(mix) * (0.7 + 0.28 * np.tanh((np.abs(mix) - 0.7) / 0.28)))


def main() -> None:
    d, out, a, z = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    still = {int(x) for x in sys.argv[5].split(",")} if len(sys.argv) > 5 else set()
    rows, hits = read(d)
    frames = list(range(a, z + 1, STEP))
    lost = [t for t in frames if not os.path.exists(f"{d}/{t:05d}.jpg")]
    if lost:
        sys.exit("缺 %d 张，头几张：%s" % (len(lost), lost[:8]))
    wav = out + ".wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((sound(rows, hits, a, z) * 32000).astype("<i2").tobytes())
    if os.environ.get("ONLY_SOUND"):
        return
    w0, h0 = Image.open(f"{d}/{frames[0]:05d}.jpg").size
    k = h0 / 720
    font = ImageFont.truetype(os.environ["TAILOR_DATA"] + "/LXGWWenKai-Regular.ttf", int(24 * k))
    made = {}

    def caption(s: str) -> Image.Image:
        if s not in made:
            im = Image.new("RGBA", (int(900 * k), int(46 * k)), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((int(4 * k), int(6 * k)), s, font=font, fill=(214, 214, 210, 255), stroke_width=max(int(2 * k), 1), stroke_fill=(14, 14, 16, 255))
            made[s] = im
        return made[s]

    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w0}x{h0}", "-r", "30", "-i", "-", "-i", wav,
        "-c:v", "libx264", "-crf", os.environ.get("CRF", "20"), "-maxrate", "3200k", "-bufsize", "8000k", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
    now, until, seen, last_clip = "", 0, set(), ""
    for t in frames:
        im = Image.open(f"{d}/{t:05d}.jpg").convert("RGB")
        clip, state, act = rows[t][1], rows[t][3], rows[t][4]
        if clip == "ying1" and last_clip == "li3":              # 灯芯剪灭了，她只是停在这个姿势，不是又剪了一次影子；上一行字也该收了
            until = min(until, t + 24)
        elif clip != last_clip and clip in SAY:
            now, until = SAY[clip], t + long(SAY[clip])
        if state in ("step", "act") and act not in seen:        # 这一幕头一回动起来
            seen.add(act)
            now, until = ACT[act], t + long(ACT[act])
        last_clip = clip
        if t < until and now:
            q = caption(now)
            if t > until - 20:
                q = q.copy()
                q.putalpha(q.getchannel("A").point(lambda v, f=(until - t) / 20: int(v * f)))
            im.paste(q, (int(26 * k), h0 - int(60 * k)), q)
        dark = min((z - t) / 50, (t - a + 6) / 24, 1.0)
        if dark < 1.0:
            im = Image.blend(Image.new("RGB", im.size), im, max(dark, 0.0))
        if t in still:
            im.save(f"{out}_{t}.jpg", quality=92)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    print(out, "%.1f 秒" % (len(frames) / 30), os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    main()
