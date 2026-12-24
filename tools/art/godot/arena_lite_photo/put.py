"""把 pack.py 出的东西放进试看工程：拷进 stage/，照要求导入，再叫引擎导一遍。

贴图：VRAM 压缩、高质量、带 mipmap。模型：不压顶点、不让引擎自动减面。同一根柱子的面分在几张贴图上，引擎会当成几块各自压、各自减，
对不严的地方漏出一串串针眼大的亮点；线一减也就没了。

用法：python put.py 出图目录 [工程目录] [放到工程里哪个文件夹，默认 stage]
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# 第四个通道存的是别的东西，不是透明，所以不让引擎动它（fix_alpha_border）
IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://{}"

[params]

compress/mode=2
compress/high_quality=true
compress/lossy_quality=0.7
compress/hdr_compression=1
compress/normal_map=2
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
roughness/mode=1
roughness/src_normal=""
process/fix_alpha_border=false
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit=0
detect_3d/compress_to=0
"""


MODEL = """[remap]

importer="scene"
importer_version=1
type="PackedScene"

[deps]

source_file="res://{}"

[params]

meshes/generate_lods=false
meshes/create_shadow_meshes=false
meshes/force_disable_compression=true
animation/import=false
"""


def into(src, game, where):
    os.makedirs(f'{game}/{where}', exist_ok=True)
    for f in sorted(os.listdir(src)):
        if f.endswith('.glb') or f == '场地.json' or f in ('地.png', '倒影.png') or f.startswith('图') and f.endswith('.png'):
            shutil.copyfile(f'{src}/{f}', f'{game}/{where}/{f}')
            how = MODEL if f.endswith('.glb') else IMPORT if f.endswith('.png') else None
            if how:
                with open(f'{game}/{where}/{f}.import', 'w', encoding='utf-8') as q:
                    q.write(how.format(f'{where}/{f}'))
    subprocess.check_call([f'{HERE}/../../bin/godot', '--headless', '--path', game, '--import'], stdout=subprocess.DEVNULL)


if __name__ == '__main__':
    into(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else HERE, sys.argv[3] if len(sys.argv) > 3 else 'stage')
