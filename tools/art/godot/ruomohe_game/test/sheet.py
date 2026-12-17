import sys, os, glob
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
box = tuple(int(v) for v in sys.argv[3].split(',')) if len(sys.argv) > 3 else (560, 60, 1760, 1000)
sc = float(sys.argv[4]) if len(sys.argv) > 4 else 0.4
files = sorted(glob.glob(os.path.join(src, '*.png')))
sel = sys.argv[5].split(',') if len(sys.argv) > 5 else None
if sel:
    files = [f for f in files if any(os.path.basename(f).startswith(s) for s in sel)]
w, h = int((box[2]-box[0])*sc), int((box[3]-box[1])*sc)
cols = 5
rows = (len(files)+cols-1)//cols
sheet = Image.new('RGB', (cols*w, rows*(h+22)), (20,20,20))
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 16)
except Exception:
    font = ImageFont.load_default()
d = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    im = Image.open(f).convert('RGB').crop(box).resize((w, h), Image.LANCZOS)
    x, y = (i % cols)*w, (i//cols)*(h+22)
    sheet.paste(im, (x, y+22))
    d.text((x+4, y+2), os.path.basename(f)[:-4], fill=(230,230,230), font=font)
sheet.save(out, quality=85)
print(sheet.size)
