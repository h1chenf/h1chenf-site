"""给 stage/ 里的贴图写好导入设置，再让 Godot 导入一遍。不写的话引擎按界面小图导入：没有 mipmap、不压缩，远处会闪、显存大四倍。
用法：python3 presets.py          图*、水_*：VRAM 压缩、高质量（BC7）、带 mipmap；水_斜 按法线图压（BC5），水_薄雾 太小不压"""
import glob, os
HERE = os.path.dirname(os.path.abspath(__file__))


def preset(name):
    p = {'compress/mode': 2, 'compress/high_quality': 'true', 'mipmaps/generate': 'true', 'detect_3d/compress_to': 0}
    if name == '水_斜': p |= {'compress/normal_map': 1, 'compress/high_quality': 'false'}
    if name == '水_薄雾': p |= {'compress/mode': 0, 'compress/high_quality': 'false', 'mipmaps/generate': 'false'}
    return p


for f in sorted(glob.glob(f'{HERE}/stage/*.png')):
    n = os.path.splitext(os.path.basename(f))[0]
    with open(f + '.import', 'w', encoding='utf-8') as o:
        o.write(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://stage/{n}.png"\n\n[params]\n\n' + ''.join(f'{k}={v}\n' for k, v in preset(n).items()))
    print(n, preset(n))
