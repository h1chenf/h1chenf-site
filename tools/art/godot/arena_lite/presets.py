"""给 stage/ 里的贴图和模型写好导入设置，再让 Godot 导入一遍。
用法：python3 presets.py
贴图：不写的话引擎按界面小图导入，没有 mipmap、不压缩，远处会闪、显存大四倍。图*、水_*：VRAM 压缩、高质量（BC7）、带 mipmap；水_斜 按法线图压（BC5），水_薄雾 太小不压。
模型：点的位置不压。压了的话两张贴图接缝的地方对不齐，露出一颗颗黑点。影子、自动减面、切线都用不上，也不生成。"""
import glob, os
HERE = os.path.dirname(os.path.abspath(__file__))


def preset(name):
    p = {'compress/mode': 2, 'compress/high_quality': 'true', 'mipmaps/generate': 'true', 'detect_3d/compress_to': 0}
    if name == '水_斜': p |= {'compress/normal_map': 1, 'compress/high_quality': 'false'}
    if name == '水_薄雾': p |= {'compress/mode': 0, 'compress/high_quality': 'false', 'mipmaps/generate': 'false'}
    return p


MODEL = {'meshes/ensure_tangents': 'false', 'meshes/generate_lods': 'false', 'meshes/create_shadow_meshes': 'false', 'meshes/light_baking': 0, 'meshes/force_disable_compression': 'true', 'animation/import': 'false'}
for f in sorted(glob.glob(f'{HERE}/stage/*.png') + glob.glob(f'{HERE}/stage/*.glb')):
    n, end = os.path.splitext(os.path.basename(f))
    what, how = ('importer="texture"\ntype="CompressedTexture2D"', preset(n)) if end == '.png' else ('importer="scene"\ntype="PackedScene"', MODEL)
    with open(f + '.import', 'w', encoding='utf-8') as o:
        o.write(f'[remap]\n\n{what}\n\n[deps]\n\nsource_file="res://stage/{n}{end}"\n\n[params]\n\n' + ''.join(f'{k}={v}\n' for k, v in how.items()))
    print(n + end, how)
