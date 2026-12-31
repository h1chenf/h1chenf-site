"""石木草树这条串的清单。一条串一个文件，各写各的，make.py 把 sets/ 里的都读进来。

一套（一张贴图）写一行：套名：size 贴图多大，rays 量缝里多暗打几根线（少了快，默认 20），pieces 里一件一行：
  src    哪个 .cpp
  faces  多少个三角
  dense  贴图多细（1 是平均；三个数就是左右、上下、前后各多细）
  step   网格格子多密（米），比最细的地方小一半
  far    缝里看多远（米），算暗用
  close  底也封上（会翻过来看得见底的小件才要）
  split  一起做的几块从哪几个 x 切开，切完各自挪到自己脚下的正中
  shift  整件挪一下；window 只留哪一段；front 背面不要；wet、thick 见 lib.py
  twig   细枝的贴图细度乘几（不写 1）：枝子多的树写 0.55，省下来的地方给主干
  least  不跟主体连着的碎块，面数不到最大那块几成就扔掉（不写 0.02）；滚了一地单块石头的写小些
  careful、see、focus  减面怎么减（见 lib.py 的 mesh）。薄片、长茬多的木头写 careful='round'，轮廓准两成；只从正面看的大崖写 careful=True 加 see
  eye    镜头站在哪几处（这件自己的坐标，米）：照真镜头去掉看不见的面，比 see 准。写了它就能写 seal（比它两倍窄的缝先封上再减面）、crumb（看不见的碎片小于几平方米就扔，不写 0.10）
  heart  True 就在里头塞一个黑芯子，挡住从后头漏过来的天和逆光（多几千面，网格叫 …_shell）
  core   也是挡光的芯子，几百个三角，藏在离外皮十来厘米深的地方，跟外皮是同一块网格（路和桥写的 core.py，薄的、四米一截的路用它省事；坑坑洼洼的大件用 heart）
  hide   镜头看不见的面贴图只给几成细（0.3），省下来的全给看得见的；大件、叠得多的才用得着
  straw  True 就照 .cpp 里那张 stubs 的表长出一根根稻茬、枯草茬（straw.py）
  calm   写在 size 旁边：贴图里画了水的（水洼、泥滩）写 True，水边那一圈小白边就收干净了（hem.py）
  quiet  写在 size 旁边：朝天的亮面在平时镜头里最亮让到几格（5.2），过了线的才压，没过的不动（quiet.py）
  after  写在 size 旁边，管整套：烘完只改明暗的几下（压湿面上的白、提死黑、转个方向），怎么写见 tame.py
  strips 又宽又扁的一整片（泥滩）先裁成几截再摊，图才用得满；reach 贴图里的凹凸最多往里找多深（米，不写 0.03）
"""
# 箱子山摆在哪儿是定死的：他从哪儿走过、镜头就在哪儿，照这个去掉看不见的面（heap_lay.py 的路，量到平时和看景两种远近）
ROAD = [(1, 7.5), (4, 7.5), (6, 7.15), (8, 6.75), (10, 7.3), (12, 7.3), (14, 7.0), (16, 6.25), (18, 5.0), (20, 4.2), (22, 3.75), (24, 2.85), (27, 1.5)]
def ASH(src, faces=14000):                                     # 灰地的路，四米一截：左右各留 1.2 厘米压着邻居
    return dict(src=src, faces=faces, dense=[1.0, 1.0, 0.45], step=0.010, far=0.40, window={0: (-0.012, 4.012), 1: (-0.72, 0.14), 2: (-1.10, 3.48)}, shift=[-2.0, 0, 0], front=True, least=0.0006, heart=dict(faces=700, step=0.03, seal=0.045, inset=0.05, lit=(0.96, -0.08)))          # 朝后的面去掉了，垫个芯子，不然逆光从坎子后头漏进来，路沿底下一块一块花斑


def EYES(x0, y0):
    return [(x - x0, y + 3.74 - y0, 29.8) for x, y in ROAD if abs(x - x0) < 11] + [(x - x0, y + 4.98 - y0, 39.7) for x, y in ROAD[::2] if abs(x - x0) < 14]


SETS = {
    'zc_stone': dict(size=2048, pieces=[
        dict(src='stone_a', faces=4200, dense=1.0, step=0.007, far=0.45),
        dict(src='stone_b', faces=3400, dense=0.9, step=0.008, far=0.45),
        dict(src='stone_c', faces=1900, dense=1.25, step=0.005, far=0.20, close=True, split=[-0.09, 0.40]),
    ]),
    'zc_road': dict(size=2048, rays=5, pieces=[
        dict(src=x, faces=5200, dense=[1.0, 1.0, 0.45], step=0.010, far=0.40, window={0: (-0.012, 4.012), 1: (-0.66, 0.09), 2: (-1.10, 1.56)}, shift=[-2.0, 0, 0], front=True, wet=True) for x in ('ground_a', 'ground_b')
    ]),
    'zc_wood': dict(size=2048, after=[dict(tone=1.25, cave=0.45)], pieces=[
        dict(src='wood_a', faces=2200, dense=1.0, step=0.0055, far=0.25),
        dict(src='wood_b', faces=3600, dense=1.0, step=0.0050, far=0.25),
    ]),
    # ---- 第二批（12-30）：一件一个设计，一件一套贴图 ----
    'zc_rock_split': dict(size=2048, rays=7, pieces=[dict(src='rock_split', faces=9000, dense=1.0, step=0.008, far=0.50)]),
    'zc_rock_ramp': dict(size=2048, after=[dict(rough=0.65)], rays=7, pieces=[dict(src='rock_ramp', faces=9000, dense=1.0, step=0.009, far=0.50)]),
    'zc_rock_comb': dict(size=2048, after=[dict(rough=0.7)], rays=7, pieces=[dict(src='rock_comb', faces=9000, dense=1.0, step=0.008, far=0.45)]),
    'zc_rock_spill': dict(size=2048, after=[dict(rough=0.75, tone=0.92)], rays=7, pieces=[dict(src='rock_spill', faces=9000, dense=1.0, step=0.006, far=0.30, least=0.001)]),
    'zc_timber_kink': dict(size=2048, rays=7, pieces=[dict(src='timber_kink', faces=6000, dense=1.0, step=0.0050, far=0.25, careful='round')]),
    'zc_timber_fork': dict(size=2048, rays=7, pieces=[dict(src='timber_fork', faces=6000, dense=1.0, step=0.0050, far=0.25, careful='round')]),
    # ---- 第二批第二组 ----
    'zc_rock_waist': dict(size=1024, rays=7, pieces=[dict(src='rock_waist', faces=9000, dense=1.0, step=0.008, far=0.50)]),
    'zc_rock_book': dict(size=2048, after=[dict(turn=22), dict(tone=0.8)], rays=7, pieces=[dict(src='rock_book', faces=8500, dense=1.0, step=0.007, far=0.35)]),
    'zc_rock_stack': dict(size=2048, after=[dict(rough=0.7, tone=0.95)], rays=7, pieces=[dict(src='rock_stack', faces=9000, dense=1.0, step=0.006, far=0.35)]),
    'zc_rock_drop': dict(size=2048, rays=7, pieces=[dict(src='rock_drop', faces=8500, dense=1.0, step=0.007, far=0.40)]),
    'zc_rock_vein': dict(size=1024, rays=7, pieces=[dict(src='rock_vein', faces=8000, dense=1.0, step=0.0065, far=0.40)]),
    'zc_rock_bits': dict(size=1024, after=[dict(piece='_b', rough=0.8, tone=0.72)], rays=7, pieces=[dict(src='rock_bits', faces=5800, dense=1.0, step=0.0030, far=0.15, least=0.0004, close=True, split=[-1.245, -0.715, -0.285, 0.285])]),
    'zc_rock_fold': dict(size=2048, rays=7, pieces=[dict(src='rock_fold', faces=9500, dense=1.0, step=0.0070, far=0.45)]),
    'zc_rock_scour': dict(size=2048, rays=7, pieces=[dict(src='rock_scour', faces=9800, dense=1.0, step=0.0070, far=0.45, least=0.0010)]),
    'zc_rock_moat': dict(size=2048, after=[dict(rough=0.6)], rays=7, pieces=[dict(src='rock_moat', faces=9800, dense=1.0, step=0.0070, far=0.45, least=0.0010)]),
    'zc_rock_ash': dict(size=2048, rays=7, pieces=[dict(src='rock_ash', faces=9000, dense=1.0, step=0.0070, far=0.45, least=0.0010)]),
    'zc_rock_skirt_stone': dict(size=1024, rays=7, pieces=[dict(src='rock_skirt_stone', faces=7000, dense=1.0, step=0.0045, far=0.20, least=0.0008)]),
    'zc_rock_skirt_wall': dict(size=1024, rays=7, pieces=[dict(src='rock_skirt_wall', faces=9000, dense=1.0, step=0.0042, far=0.20, least=0.0004)]),
    'zc_timber_core': dict(size=2048, rays=7, pieces=[dict(src='timber_core', faces=7000, dense=1.0, step=0.0050, far=0.25, careful='round')]),
    'zc_timber_heap': dict(size=1024, rays=7, pieces=[dict(src='timber_heap', faces=8000, dense=1.0, step=0.0045, far=0.25, careful='round', least=0.004)]),
    'zc_timber_bits': dict(size=1024, after=[dict(piece='_b', rough=0.5)], rays=7, pieces=[dict(src='timber_bits', faces=7200, dense=1.0, step=0.0026, far=0.12, careful='round', least=0.0025, close=True, split=[-1.130, -0.830, -0.450, 0.110, 0.470, 0.710, 0.900])]),
    'zc_timber_crush': dict(size=2048, rays=7, pieces=[dict(src='timber_crush', faces=10000, dense=1.0, step=0.0055, far=0.35, careful='round', least=0.004)]),
    'zc_timber_jam': dict(size=2048, rays=7, pieces=[dict(src='timber_jam', faces=14000, dense=1.0, step=0.0050, far=0.35, careful='round', least=0.003)]),
    'zc_timber_sag': dict(size=2048, rays=7, pieces=[dict(src='timber_sag', faces=11000, dense=1.0, step=0.0050, far=0.30, careful='round', least=0.003)]),
    'zc_timber_panel': dict(size=1024, rays=7, pieces=[dict(src='timber_panel', faces=7000, dense=1.0, step=0.0050, far=0.25, careful='round')]),
    # 箱子山：heap_lay.py 排箱子，heap.hpp 拼箱子。镜头贴着盖子看过去，朝天那一向贴图不用那么密
    'zc_heap_dn_a': dict(size=2048, rays=6, pieces=[dict(src='heap_dn_a', faces=20000, dense=(1, 1, 0.30), step=0.0115, far=0.40, careful=True, eye=EYES(14.0, 2.7), seal=0.02, crumb=0.003, thick=True, twig=0.6, heart=True, see=(1, 1, 0.7), least=0.0006, rain=(60000, 0.020, 220, 0.998))]),
    'zc_ash_start': dict(size=2048, rays=6, quiet=5.0, pieces=[ASH('ash_start')]),
    'zc_ash_plate': dict(size=2048, rays=6, quiet=5.0, pieces=[ASH('ash_plate')]),
    'zc_ash_rill': dict(size=2048, rays=6, quiet=5.0, pieces=[ASH('ash_rill')]),
    'zc_ash_bare': dict(size=2048, rays=6, quiet=5.0, pieces=[ASH('ash_bare')]),
    'zc_ash_hang': dict(size=2048, rays=6, quiet=5.0, pieces=[ASH('ash_hang')]),
    'zc_ash_slope': dict(size=2048, rays=6, quiet=5.0, pieces=[ASH('ash_slope')]),
    'zc_ash_bank': dict(size=2048, rays=6, quiet=5.0, pieces=[dict(src='ash_bank', faces=18000, dense=[1.0, 1.0, 0.6], step=0.0085, far=0.35, front=True, least=0.0008, shift=[2.0, 0, 0])]),
    'zc_ash_field': dict(size=2048, rays=5, quiet=5.0, pieces=[dict(src='ash_field', faces=20000, dense=[1.0, 1.0, 0.45], step=0.017, far=0.30, least=0.0004, see=(1, 1.6, 0.6), shift=[-4.0, 0, 0])]),
    'zc_ash_flat': dict(size=2048, rays=5, quiet=5.0, pieces=[dict(src='ash_flat', faces=20000, dense=[1.0, 1.0, 0.45], step=0.017, far=0.30, least=0.0004, see=(1, 1.6, 0.6), shift=[-4.0, 0, 0])]),
    'zc_ash_slick': dict(size=2048, rays=5, quiet=5.0, pieces=[dict(src='ash_slick', faces=20000, dense=[1.0, 1.0, 0.45], step=0.017, far=0.30, least=0.0004, see=(1, 1.6, 0.6), shift=[-4.0, 0, 0])]),
    'zc_tree': dict(size=2048, rays=6, pieces=[
        dict(src='tree_a', faces=5900, dense=1.0, step=0.009, far=0.45, thick=True, rain=(40000, 0.012, 260, 0.998)),
    ]),
}
