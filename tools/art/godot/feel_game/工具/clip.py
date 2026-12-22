"""把 shoot.gd 存下来的逐格图拼成一条带声音的短片（每格一张，60 格/秒）。
用法：clip.py 出片.mp4 声音目录 x0,y0,x1,y1 出宽 目录:起-止:字[:慢几倍[:x0,y0,x1,y1]] ...
前面那个框是默认取景；某一段要取别的地方就写在最后（长宽比要和默认的一样）。"""
import sys, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
out, sfx, box, W = sys.argv[1], sys.argv[2], tuple(int(v) for v in sys.argv[3].split(',')), int(sys.argv[4])
SH = '/home/user/feel/shots/'
SR = 44100
H = round(W * (box[3] - box[1]) / (box[2] - box[0]) / 2) * 2
font = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 26)
segs = []
for a in sys.argv[5:]:
    p = a.split(':'); lo, hi = (int(v) for v in p[1].split('-')); segs.append((p[0], lo, hi, p[2], int(p[3]) if len(p) > 3 else 1, tuple(int(v) for v in p[4].split(',')) if len(p) > 4 else box))
total = sum((hi - lo + 1) * s for _, lo, hi, _, s, _ in segs)
audio = np.zeros(int(total / 60 * SR) + SR)
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '60', '-i', '-',
    '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '/tmp/clip_v.mp4'], stdin=subprocess.PIPE)
at = 0
for d, lo, hi, text, slow, view in segs:
    cap = Image.new('RGBA', (W, 60), (0, 0, 0, 0)); ImageDraw.Draw(cap).text((28, 18), text, font=font, fill=(200, 200, 196, 255), stroke_width=2, stroke_fill=(40, 40, 42, 255))
    for t in range(lo, hi + 1):
        im = Image.open(f'{SH}{d}/{t:04d}.jpg').convert('RGB').crop(view)
        if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
        im.paste(cap, (0, 0), cap); b = im.tobytes()
        for _ in range(slow): ff.stdin.write(b)
    for line in open(f'{SH}{d}/sound.txt', encoding='utf8').read().split('\n'):
        if not line: continue
        t, name, db, pitch = line.split(); t = int(t)
        if t < lo or t > hi: continue
        w = wave.open(f'{sfx}/{name}.wav'); y = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float) / 32768
        rate = float(pitch) / slow
        y = np.interp(np.arange(0, len(y) - 1, rate), np.arange(len(y)), y) * 10 ** (float(db) / 20)
        k = int((at + (t - lo) * slow) / 60 * SR); y = y[:max(0, len(audio) - k)]; audio[k:k + len(y)] += y
    at += (hi - lo + 1) * slow
ff.stdin.close(); ff.wait()
audio = np.tanh(audio[:int(total / 60 * SR)])
w = wave.open('/tmp/clip_a.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((audio * 32767 * 0.95).astype('<i2').tobytes()); w.close()
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', '/tmp/clip_v.mp4', '-i', '/tmp/clip_a.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', out], check=True)
print(out, f'{total/60:.1f} 秒', f'{W}x{H}', os.path.getsize(out) // 1024, 'KB')
