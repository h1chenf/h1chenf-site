"""洞口和地底的石头这条串的清单，用 cave_make.py 做。写法见 sets/nature.py，多出来的 near、crowd、reach 见 cave_make.py 开头。
after 是烘完照总图那束光压亮点的（湿的地方过 7.5 格就抬糙），见 tame.py。
near(正中, 朝向) 答每个三角分几成像素：凑近看的那一截 1，人头顶往上的一半不到，后背和洞里只要一点。"""
import numpy as np


def front(low, back=-9.0, high=0.42, hide=0.16, soft=0.62, deep=-0.12):
    """朝镜头的：low 米以下 1，往上 high；朝上朝侧的台面 soft；朝后、朝下、比 back 还靠后的、deep 以下埋着泡着的 hide"""
    def look(c, n):
        face = n[:, 2] + 0.25 * n[:, 1]
        k = np.where(c[:, 1] < low, 1.0, high)
        k = np.where((face < 0.30) & (c[:, 1] < low), soft, k)
        return np.where((n[:, 2] < -0.25) | ((n[:, 1] < -0.8) & (c[:, 1] < 0.6)) | (c[:, 2] < back) | (c[:, 1] < deep), hide, k)
    return look


def dam(c, n):
    """边石坝：盆的脸给足，盆里和沿上六成，后背和埋在水底下的只要一点"""
    k = np.where(n[:, 2] > 0.25, 1.0, 0.62)
    k = np.where((n[:, 1] > 0.75) & (c[:, 2] < -0.3), 0.40, k)
    return np.where((n[:, 2] < -0.35) | (c[:, 1] < -0.70) | (n[:, 1] < -0.85), 0.16, k)


def hole(c, n):
    """天窗：朝镜头的和敞着的台面给足，后背、顶上、两头只要一点"""
    k = np.where(n[:, 2] < 0.15, 0.7, 1.0)
    return np.where((n[:, 2] < -0.25) | (c[:, 1] > 2.48) | (np.abs(c[:, 0]) > 2.12), 0.16, k)


def shelf(c, n):
    """水边的石檐：檐口的脸和台面给足，槽里只要一半，后背、泡着的只要一点"""
    k = np.where(n[:, 2] > 0.25, 1.0, 0.80)
    k = np.where((c[:, 1] < -0.24) & (c[:, 2] < 1.1), 0.45, k)
    return np.where((n[:, 2] < -0.35) | (c[:, 1] < -0.68) | (n[:, 1] < -0.80), 0.16, k)


def beach(c, n):
    """泥滩：从镜头里斜着看下去的一整片，近处给足，人身后和泡在水里的只要一点"""
    k = np.where(c[:, 2] < -0.35, 0.45, 1.0)
    return np.where((n[:, 1] < -0.3) | (c[:, 1] < -0.68), 0.16, k)


def path(low, slope=0.0):
    """洞里的干地：人走的那条和前沿给足，后头堆着的六成，断在前头底下黑掉的、后背、底下只要一点。low 前脸往下多少米就看不清了；slope 四米里头升多少（往下是负的）"""
    def look(c, n):
        y = c[:, 1] - slope * np.clip((c[:, 0] + 1.5) / 3.0, 0, 1)
        k = np.where(np.abs(c[:, 2]) < 0.75, 1.0, np.where(c[:, 2] < -0.75, 0.62, 0.85))
        k = np.where((n[:, 2] > 0.3) & (y < -0.12), 0.70, k)
        return np.where((n[:, 2] < -0.35) | (y < low) | (n[:, 1] < -0.75), 0.16, k)
    return look


def basin(c, n):
    """破了口的大石盆：盆底泡在湖水里，只要一点"""
    return np.where(c[:, 1] < -0.63, 0.16, dam(c, n))


def roof(c, n):
    """洞顶：朝镜头的面和底面给足，往上就进了黑里，后背、顶上、两头只要一点"""
    k = np.where((n[:, 2] > 0.25) | (n[:, 1] < -0.3), 1.0, 0.6)
    k = np.where(c[:, 1] > 6.0, 0.45, k)
    return np.where((n[:, 1] > 0.55) | (n[:, 2] < -0.45) | (c[:, 2] < -2.9), 0.16, k)


def pots(c, n):
    """水冲过的洞顶：前沿一直探到六米多，朝镜头的都给足，六米六往上才进黑里"""
    k = np.where((n[:, 2] > 0.10) | (n[:, 1] < -0.3), 1.0, 0.6)
    k = np.where(c[:, 1] > 6.6, 0.4, k)
    return np.where((n[:, 1] > 0.55) | (n[:, 2] < -0.45) | (c[:, 2] < -2.9), 0.16, k)


ROUND = front(9.0, -9.0, 1.0, 0.45, 0.85)          # 立着的小件：正面、侧面都给足，后背一半不到
SEE = (1, 1.3, 0.45)          # 只从正面看：减面时先保左右和高低的轮廓
def butt(c, n):
    """井壁跟上下那截、跟两边的件挨着的切口"""
    return (n[:, 2] < -0.40) | (np.abs(c[:, 0]) > 3.97) | (c[:, 2] < -3.10) | ((np.abs(n[:, 1]) > 0.75) & ((c[:, 1] < 0.13) | (c[:, 1] > 5.54)))


def shaft(c, n):
    """井壁：井里那面凿过的给足，前头的断面六成，朝上朝下的台面三成，切口只要一点点"""
    k = np.where((c[:, 2] > 0.55) | (np.abs(c[:, 0]) > 2.35), 0.62, 1.0)
    k = np.where(np.abs(n[:, 1]) > 0.75, 0.34, k)
    return np.where(butt(c, n), 0.05, k)


def butt_solid(c, n):
    """实心断面看不见的几面：后头、左右、上下"""
    return (n[:, 2] < -0.40) | (c[:, 2] < -0.45) | (c[:, 0] < -2.80) | (c[:, 0] > 1.85) | ((np.abs(n[:, 1]) > 0.75) & ((c[:, 1] < 0.13) | (c[:, 1] > 5.54)))


def outward(c, n):
    """实心断面：挨着井的两米给足，往外越来越少，反正是黑的"""
    return np.where(butt_solid(c, n), 0.05, np.clip(1.0 - (c[:, 0] + 0.6) / 1.6, 0.22, 1.0))


def door_butt(c, n):
    """旁边开了口子的那截：右头不挨着实心断面，看得见，只有左边、后头、上下是切口"""
    return (n[:, 2] < -0.40) | (c[:, 0] < -3.97) | (c[:, 2] < -3.10) | ((n[:, 1] < -0.75) & (c[:, 1] < 0.13)) | ((np.abs(n[:, 1]) > 0.75) & ((c[:, 1] > 5.54) | ((c[:, 1] < 0.13) & (c[:, 0] < 1.8))))


def door(c, n):
    """道里头的墙和脚下给足，人就在里头走"""
    k = np.where((c[:, 2] > 0.55) | (np.abs(c[:, 0]) > 2.35), 0.60, 1.0)
    lane = (c[:, 0] > 1.8) & (c[:, 1] < 2.9) & (c[:, 2] < 1.05)
    k = np.where(np.abs(n[:, 1]) > 0.75, 0.34, k)
    k = np.where(lane, 1.0, k)
    return np.where(door_butt(c, n), 0.05, k)


def foot(ys, left, right, seam, west=-5.90, east=10.40):
    """井底那几件：(朝镜头给多少像素, 哪些是谁也看不见的切口)。ys、left、right 是肚子的左右两条边，断面离边越远越黑，给得越少；seam 是两件在哪儿接"""
    def hid(c, n):
        return (n[:, 2] < -0.40) | (c[:, 2] < -5.35) | (c[:, 1] < -2.45) | ((np.abs(n[:, 1]) > 0.75) & (c[:, 1] > 6.94)) | ((np.abs(n[:, 0]) > 0.88) & (np.abs(c[:, 0] - seam) < 0.55) & (c[:, 1] < 6.0)) | (c[:, 0] < west) | (c[:, 0] > east)
    def look(c, n):
        out = np.maximum(np.maximum(c[:, 0] - np.interp(c[:, 1], ys, right), np.interp(c[:, 1], ys, left) - c[:, 0]), 0)
        face = 0.80 * np.clip(1.0 - np.maximum(out / 1.7, -c[:, 1] / 1.5), 0.10, 1.0)          # 朝镜头的断面
        wall = np.where(c[:, 1] < 2.6, 0.75, 0.50)                                              # 肚子里头的壁，人身后的多给点
        floor = np.where((n[:, 1] > 0.55) & (np.abs(c[:, 0]) < 4.4) & (c[:, 2] > -3.2), 1.0, 0.55)      # 光落的那块地，人就站在上头
        k = np.where(np.abs(n[:, 1]) > 0.70, np.where(n[:, 1] > 0, floor, 0.40), np.where(c[:, 2] > 0.55, face, wall))
        return np.where(hid(c, n), 0.05, k)
    return dict(near=look, dull=hid)


FOOT_A = foot([-3, 0.0, 1.0, 2.2, 2.6, 3.7, 3.9, 4.4, 4.7, 5.3, 5.9, 6.2, 7.1], [-3.4, -3.4, -3.7, -3.7, -3.7, -3.6, -3.55, -3.45, -2.8, -2.5, -2.3, -2.1, -2.0], [8.2, 8.2, 8.2, 8.0, 7.2, 6.8, 4.7, 3.8, 4.0, 4.0, 2.9, 2.1, 2.0], 3.20)
FOOT_B = foot([-3, 0.0, 0.9, 1.8, 2.0, 3.2, 3.5, 3.6, 5.1, 5.2, 6.0, 6.4, 7.1], [-8.2, -8.2, -8.3, -7.4, -7.0, -5.4, -5.2, -4.7, -4.4, -3.0, -2.3, -2.1, -2.0], [3.2, 3.2, 3.5, 3.45, 3.4, 3.3, 2.6, 2.55, 2.5, 2.4, 2.3, 2.1, 2.0], -2.90, -10.55, 5.50)
SETS = {
    'zc_mouth_split': dict(size=2048, rays=16, pieces=[dict(src='mouth_split', faces=20000, dense=1.0, step=0.028, far=1.6, careful=True, see=SEE, near=front(3.3, -1.25), crowd=(3.0, 4.2, 1.5, -1.3, 0.35), rain=(160000, 0.020, 500, 0.998))]),
    'zc_mouth_brow': dict(size=2048, rays=16, pieces=[dict(src='mouth_brow', faces=20000, dense=1.0, step=0.026, far=1.6, careful=True, see=SEE, near=front(3.3, -1.25), crowd=(3.2, 2.8, 1.5, -1.3, 0.35), rain=(160000, 0.020, 500, 0.998))]),
    'zc_mouth_spring': dict(size=2048, rays=16, pieces=[dict(src='mouth_spring', faces=17000, dense=1.0, step=0.025, far=1.6, careful=True, see=SEE, near=front(2.6, -1.25, deep=-0.68), crowd=(2.4, 2.6, 1.5, -1.3, 0.35), rain=(160000, 0.020, 500, 0.998))]),
    'zc_mouth_side': dict(size=2048, rays=16, pieces=[dict(src='mouth_side', faces=19000, dense=1.0, step=0.028, far=1.6, careful=True, see=SEE, near=front(3.6, -1.75), crowd=(3.4, 3.2, 1.5, -1.6, 0.35), rain=(160000, 0.020, 500, 0.998))]),
    'zc_cavewall_scoop': dict(size=2048, rays=16, pieces=[dict(src='cavewall_scoop', faces=14000, dense=1.0, step=0.018, far=1.1, careful=True, see=SEE, near=front(3.3, -9.0, 0.6), crowd=(3.2, 4.0, 1.3, -0.9, 0.4), rain=(120000, 0.014, 500, 0.998))]),
    'zc_drip_seam': dict(size=2048, rays=16, pieces=[dict(src='drip_seam', faces=11000, dense=1.0, step=0.011, far=0.5, close=True, rain=(40000, 0.012, 300, 0.998))]),
    'zc_skylight': dict(size=2048, after=[dict(rough=0.5, tone=0.96)], rays=16, pieces=[dict(src='skylight', faces=15000, dense=1.0, step=0.0100, far=0.6, careful='round', least=0.001, near=hole, rain=(40000, 0.012, 300, 0.998))]),
    'zc_rim_dam': dict(size=2048, after=[dict(rough=0.5, tone=0.92)], rays=16, pieces=[dict(src='rim_dam', faces=13000, dense=1.0, step=0.011, far=0.4, careful=True, see=(1, 1.4, 0.7), near=dam, rain=(40000, 0.012, 300, 0.998))]),
    'zc_rim_dam_bowl': dict(size=2048, after=[dict(rough=0.5, tone=0.92)], rays=16, pieces=[dict(src='rim_dam_bowl', faces=13000, dense=1.0, step=0.011, far=0.4, careful=True, see=(1, 1.4, 0.7), near=basin, rain=(40000, 0.012, 300, 0.998))]),
    'zc_rim_dam_fan': dict(size=2048, after=[dict(rough=0.5, tone=0.92)], rays=16, pieces=[dict(src='rim_dam_fan', faces=14000, dense=1.0, step=0.011, far=0.4, careful=True, see=(1, 1.4, 0.7), near=dam, rain=(40000, 0.012, 300, 0.998))]),
    'zc_rim_shelf': dict(size=2048, after=[dict(rough=0.6, tone=0.87)], rays=16, pieces=[dict(src='rim_shelf', faces=11000, dense=1.0, step=0.0105, far=0.5, careful=True, see=(1, 1.4, 0.7), near=shelf, rain=(40000, 0.012, 300, 0.998))]),
    'zc_rim_shelf_bay': dict(size=2048, after=[dict(rough=0.6, tone=0.87)], rays=16, pieces=[dict(src='rim_shelf_bay', faces=11500, dense=1.0, step=0.0105, far=0.5, careful=True, see=(1, 1.4, 0.7), near=shelf, rain=(40000, 0.012, 300, 0.998))]),
    'zc_rim_shelf_nose': dict(size=2048, after=[dict(rough=0.6, tone=0.87)], rays=16, pieces=[dict(src='rim_shelf_nose', faces=13000, dense=1.0, step=0.0105, far=0.5, careful=True, see=(1, 1.4, 0.7), near=shelf, rain=(40000, 0.012, 300, 0.998))]),
    'zc_rim_mud': dict(size=2048, after=[dict(rough=0.6)], rays=16, pieces=[dict(src='rim_mud', faces=11000, dense=1.0, step=0.0105, far=0.4, careful=True, see=(1, 1.4, 0.7), near=beach, rain=(40000, 0.012, 300, 0.998))]),
    'zc_rim_mud_cut': dict(size=2048, after=[dict(rough=0.6)], rays=16, pieces=[dict(src='rim_mud_cut', faces=12000, dense=1.0, step=0.0105, far=0.4, careful=True, see=(1, 1.4, 0.7), near=beach, rain=(40000, 0.012, 300, 0.998))]),
    'zc_rim_mud_spit': dict(size=2048, after=[dict(rough=0.6)], rays=16, pieces=[dict(src='rim_mud_spit', faces=12000, dense=1.0, step=0.0105, far=0.4, careful=True, see=(1, 1.4, 0.7), near=beach, rain=(40000, 0.012, 300, 0.998))]),
    'zc_roof_slope': dict(size=2048, rays=16, pieces=[dict(src='roof_slope', faces=15000, dense=1.0, step=0.017, far=0.9, careful=True, see=(1, 1.4, 0.6), near=roof, rain=(40000, 0.014, 300, 0.998))]),
    'zc_roof_step': dict(size=2048, rays=16, pieces=[dict(src='roof_step', faces=15000, dense=1.0, step=0.0155, far=0.9, careful=True, least=0.001, see=(1, 1.4, 0.6), near=roof, rain=(40000, 0.014, 300, 0.998))]),
    'zc_roof_pots': dict(size=2048, rays=16, pieces=[dict(src='roof_pots', faces=15000, dense=1.0, step=0.0155, far=0.9, careful=True, least=0.001, see=(1, 1.4, 0.6), near=pots, rain=(40000, 0.014, 300, 0.998))]),
    'zc_cavewall_fall': dict(size=2048, rays=16, pieces=[dict(src='cavewall_fall', faces=15000, dense=1.0, step=0.018, far=1.1, careful=True, see=SEE, near=front(3.3, -9.0, 0.6), crowd=(3.2, 4.0, 1.3, -0.9, 0.4), rain=(120000, 0.014, 500, 0.998))]),
    'zc_cavewall_flow': dict(size=2048, rays=16, pieces=[dict(src='cavewall_flow', faces=17000, dense=1.0, step=0.018, far=1.1, careful=True, see=SEE, near=front(3.6, -9.0, 0.7), crowd=(3.6, 4.4, 1.2, -0.9, 0.4), rain=(120000, 0.014, 500, 0.998))]),
    'zc_cavewall_flute': dict(size=2048, after=[dict(rough=0.7, tone=0.94)], rays=16, pieces=[dict(src='cavewall_flute', faces=16000, dense=1.0, step=0.018, far=1.1, careful=True, see=SEE, near=front(3.5, -9.0, 0.6), crowd=(3.2, 4.0, 1.3, -0.9, 0.4), rain=(120000, 0.014, 500, 0.998))]),
    'zc_cavewall_flake': dict(size=2048, after=[dict(rough=0.7, tone=0.94)], rays=16, pieces=[dict(src='cavewall_flake', faces=15000, dense=1.0, step=0.018, far=1.1, careful=True, see=SEE, near=front(3.4, -9.0, 0.6), crowd=(3.2, 4.0, 1.3, -0.9, 0.4), rain=(120000, 0.014, 500, 0.998))]),
    'zc_cavewall_post': dict(size=2048, after=[dict(rough=0.7, tone=0.94)], rays=16, pieces=[dict(src='cavewall_post', faces=17000, dense=1.0, step=0.018, far=1.1, careful=True, see=SEE, near=front(3.5, -9.0, 0.6), crowd=(3.2, 4.0, 1.3, -0.9, 0.4), rain=(120000, 0.014, 500, 0.998))]),
    'zc_cavewall_socket': dict(size=2048, after=[dict(rough=0.7, tone=0.94)], rays=16, pieces=[dict(src='cavewall_socket', faces=15000, dense=1.0, step=0.018, far=1.1, careful=True, see=SEE, near=front(3.6, -9.0, 0.6), crowd=(3.2, 4.0, 1.3, -0.9, 0.4), rain=(120000, 0.014, 500, 0.998))]),
    'zc_cavefloor_crust': dict(size=2048, after=[dict(rough=0.7, tone=0.87)], rays=16, pieces=[dict(src='cavefloor_crust', faces=13000, dense=1.0, step=0.011, far=0.5, careful=True, see=(1, 1.4, 0.7), near=path(-0.62), rain=(40000, 0.012, 300, 0.998))]),
    'zc_cavefloor_spall': dict(size=2048, after=[dict(rough=0.7, tone=0.87)], rays=16, pieces=[dict(src='cavefloor_spall', faces=13000, dense=1.0, step=0.011, far=0.5, careful=True, see=(1, 1.4, 0.7), near=path(-0.62), rain=(40000, 0.012, 300, 0.998))]),
    'zc_cavefloor_rise': dict(size=2048, after=[dict(rough=0.7, tone=0.91)], rays=16, pieces=[dict(src='cavefloor_rise', faces=14000, dense=1.0, step=0.012, far=0.5, careful=True, see=(1, 1.4, 0.7), near=path(-0.62, 1.2), rain=(40000, 0.012, 300, 0.998))]),
    'zc_cavefloor_drop': dict(size=2048, after=[dict(rough=0.7, tone=0.91)], rays=16, pieces=[dict(src='cavefloor_drop', faces=14000, dense=1.0, step=0.012, far=0.5, careful=True, see=(1, 1.4, 0.7), near=path(-0.62, -1.2), rain=(40000, 0.012, 300, 0.998))]),
    'zc_drip_spear': dict(size=1024, rays=16, pieces=[dict(src='drip_spear', faces=6500, dense=1.0, step=0.0090, far=0.5, careful='round', least=0.001, near=lambda c, n: np.where(n[:, 2] < -0.25, 0.45, np.where(n[:, 2] < 0.3, 0.85, 1.0)), rain=(40000, 0.012, 300, 0.998))]),
    'zc_drip_sheet': dict(size=2048, rays=16, pieces=[dict(src='drip_sheet', faces=9000, dense=1.0, step=0.0095, far=0.5, careful='round', least=0.001, near=lambda c, n: np.where(n[:, 2] < -0.25, 0.40, np.where(n[:, 2] < 0.3, 0.80, 1.0)), rain=(40000, 0.012, 300, 0.998))]),
    'zc_mite_lean': dict(size=1024, rays=16, pieces=[dict(src='mite_lean', faces=5200, dense=1.0, step=0.0085, far=0.5, careful='round', near=ROUND, rain=(40000, 0.012, 300, 0.998))]),
    'zc_mite_snap': dict(size=1024, rays=16, pieces=[dict(src='mite_snap', faces=5200, dense=1.0, step=0.0080, far=0.4, careful='round', least=0.001, near=ROUND, rain=(40000, 0.012, 300, 0.998))]),
    'zc_mite_kin': dict(size=1024, rays=16, pieces=[dict(src='mite_kin', faces=5200, dense=1.0, step=0.0080, far=0.4, careful='round', least=0.001, near=ROUND, rain=(40000, 0.012, 300, 0.998))]),
    'zc_column_slip': dict(size=2048, rays=16, pieces=[dict(src='column_slip', faces=11000, dense=1.0, step=0.0140, far=0.8, careful='round', least=0.001, near=front(3.4, -9.0, 0.7, 0.34, 0.85), rain=(60000, 0.016, 400, 0.998))]),
    'zc_well_pick': dict(size=2048, rays=16, pieces=[dict(src='well_pick', faces=17000, dense=1.0, step=0.019, far=1.1, careful=True, least=0.001, see=SEE, near=shaft, dull=butt, rain=(120000, 0.018, 500, 0.998))]),
    'zc_well_shift': dict(size=2048, rays=16, pieces=[dict(src='well_shift', faces=17000, dense=1.0, step=0.019, far=1.1, careful=True, least=0.001, see=SEE, near=shaft, dull=butt, rain=(120000, 0.018, 500, 0.998))]),
    'zc_well_seep': dict(size=2048, after=[dict(rough=0.45, tone=0.96)], rays=16, pieces=[dict(src='well_seep', faces=19000, dense=1.0, step=0.019, far=1.1, careful=True, least=0.001, see=SEE, near=shaft, dull=butt, rain=(120000, 0.018, 500, 0.998))]),
    'zc_well_solid': dict(size=1024, rays=16, pieces=[dict(src='well_solid', faces=7000, dense=1.0, step=0.022, far=1.1, careful=True, least=0.001, see=SEE, near=outward, dull=butt_solid, rain=(50000, 0.018, 500, 0.998))]),
    'zc_well_solid_rift': dict(size=1024, rays=16, pieces=[dict(src='well_solid_rift', faces=7000, dense=1.0, step=0.022, far=1.1, careful=True, least=0.001, see=SEE, near=outward, dull=butt_solid, rain=(50000, 0.018, 500, 0.998))]),
    'zc_well_foot': dict(size=2048, rays=16, pieces=[dict(src='well_foot', faces=19000, dense=1.0, step=0.023, far=1.6, careful=True, least=0.001, see=SEE, rain=(160000, 0.018, 500, 0.998), **FOOT_A)]),
    'zc_well_foot_belly': dict(size=2048, rays=16, pieces=[dict(src='well_foot_belly', faces=16000, dense=1.0, step=0.023, far=1.6, careful=True, least=0.001, see=SEE, rain=(130000, 0.018, 500, 0.998), **FOOT_A)]),
    'zc_well_slump': dict(size=2048, rays=16, pieces=[dict(src='well_slump', faces=19000, dense=1.0, step=0.023, far=1.6, careful=True, least=0.001, see=SEE, rain=(150000, 0.018, 500, 0.998), **FOOT_B)]),
    'zc_well_slump_belly': dict(size=2048, rays=16, pieces=[dict(src='well_slump_belly', faces=16000, dense=1.0, step=0.023, far=1.6, careful=True, least=0.001, see=SEE, rain=(130000, 0.018, 500, 0.998), **FOOT_B)]),
    'zc_well_heap_slab': dict(size=2048, after=[dict(rough=0.5, tone=0.88)], rays=16, pieces=[dict(src='well_heap_slab', faces=11000, dense=1.0, step=0.0125, far=0.6, careful=True, least=0.001, see=(1, 1.4, 0.7), near=front(9.0, -1.15, 1.0, 0.22, 0.85, -0.05), rain=(60000, 0.012, 300, 0.998))]),
    'zc_well_heap': dict(size=2048, after=[dict(rough=0.4, tone=0.95)], rays=16, pieces=[dict(src='well_heap', faces=10000, dense=1.0, step=0.0125, far=0.6, careful=True, least=0.001, see=(1, 1.4, 0.7), near=front(9.0, -1.15, 1.0, 0.22, 0.85, -0.05), rain=(60000, 0.012, 300, 0.998))]),
    'zc_well_door': dict(size=2048, rays=16, pieces=[dict(src='well_door', faces=19000, dense=1.0, step=0.019, far=1.1, careful=True, least=0.001, see=SEE, near=door, dull=door_butt, rain=(120000, 0.018, 500, 0.998))]),
    'zc_well_burst': dict(size=2048, rays=16, pieces=[dict(src='well_burst', faces=19000, dense=1.0, step=0.019, far=1.1, careful=True, least=0.001, see=SEE, near=shaft, dull=butt, rain=(120000, 0.018, 500, 0.998))]),
}
