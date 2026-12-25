"""给 data/ 里的贴图写好导入设置：显存压缩、高质量、带 mipmap。跑完再让 Godot --import 一遍。云端自己看加 --cloud，打包前不加。"""
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(f"{HERE}/data/*.png")):
    n = os.path.basename(f)
    raw = n.startswith("纸") or "--cloud" in sys.argv                  # 纸纹要一个像素对一个像素，不压；云端没显卡，解压缩图特别慢，也不压
    p = {"compress/mode": 0 if raw else 2, "compress/high_quality": "false" if raw else "true", "mipmaps/generate": "true", "detect_3d/compress_to": 0}
    open(f + ".import", "w", encoding="utf-8").write(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://data/{n}"\n\n[params]\n\n' + "".join(f"{k}={v}\n" for k, v in p.items()))
