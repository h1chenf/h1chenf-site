"""崖壁和水岸这条串的清单。怎么写见 nature.py 开头。大件的格子、淋雨都放粗：一个像素五六毫米，格子三厘米够了。
reach = 烘的时候从低面往外、往里各找多远（米）：减面时前后放得松，面会离真表面几厘米，找不着就烘成一块一块的死黑。"""
SEE = (1, 1.3, 0.45)                        # 只从正面看：减面时先保左右和高低的轮廓
NEAR = [1, 1, 0.6]                          # 贴图也一样：侧壁和顶面前后那一向少分点像素
FALL = (260000, 0.030, 900, 0.998)          # 淋多少滴、格子多密、走多少步、一步剩几成
SETS = {
    'zc_cliff_a': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_a', reach=0.09, faces=20000, dense=NEAR, step=0.026, far=2.6, careful=True, see=SEE, rain=FALL, window={1: (-8.5, -0.44)}),
    ]),
    'zc_cliff_b': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_b', reach=0.1, faces=20000, dense=NEAR, step=0.030, far=3.0, careful=True, see=SEE, rain=FALL),
    ]),
    'zc_cliff_c': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_c', reach=0.09, faces=20000, dense=NEAR, step=0.028, far=2.8, careful=True, see=SEE, rain=FALL),
    ]),
    'zc_shore_a': dict(size=2048, rays=8, dull=dict(glint=0.05, alb=(0.40, 0.45)), pieces=[
        dict(src='shore_a', reach=0.05, faces=15000, dense=[1, 1, 0.55], step=0.018, far=1.2, careful=True, see=SEE, rain=(200000, 0.016, 900, 0.998), window={1: (-1.04, 0.16), 2: (1.46, 4.05)}),
    ]),
    'zc_shore_b': dict(size=2048, rays=8, dull=dict(glint=0.05, alb=(0.42, 0.50)), pieces=[
        dict(src='shore_b', reach=0.05, faces=15000, dense=[1, 1, 0.55], step=0.017, far=1.0, careful=True, see=SEE, rain=(200000, 0.016, 900, 0.998), window={1: (-1.04, 0.06), 2: (1.46, 4.50)}),
    ]),
    'zc_shore_c': dict(size=2048, rays=8, dull=dict(glint=0.05, alb=(0.36, 0.45)), pieces=[
        dict(src='shore_c', reach=0.05, faces=15000, dense=[1, 1, 0.55], step=0.018, far=1.2, careful=True, see=SEE, rain=(200000, 0.016, 900, 0.998), window={1: (-1.04, 0.16), 2: (1.46, 4.55)}),
    ]),
    'zc_shore_d': dict(size=2048, rays=8, dull=dict(floor=0.42, glint=0.05), pieces=[      # 崖脚后一间的水边，左右两件放在同一个点上
        dict(src='shore_d', reach=0.05, faces=16000, dense=[1, 1, 0.55], step=0.026, far=1.2, careful=True, see=SEE, rain=(200000, 0.020, 900, 0.998), window={1: (-0.52, 0.16), 2: (1.02, 4.42)}),
    ]),
    'zc_shore_e': dict(size=2048, rays=8, dull=dict(floor=0.42, glint=0.05), pieces=[
        dict(src='shore_e', reach=0.05, faces=16000, dense=[1, 1, 0.55], step=0.026, far=1.2, careful=True, see=SEE, rain=(200000, 0.020, 900, 0.998), window={1: (-0.52, 0.16), 2: (1.02, 4.42)}),
    ]),
    'zc_shore_f': dict(size=2048, rays=8, dull=dict(floor=0.42, glint=0.05), pieces=[      # 崖脚前一间的水边
        dict(src='shore_f', reach=0.05, faces=15000, dense=[1, 1, 0.55], step=0.026, far=1.2, careful=True, see=SEE, rain=(200000, 0.020, 900, 0.998), window={1: (-0.56, 0.14), 2: (0.32, 3.62)}),
    ]),
    'zc_shore_g': dict(size=2048, rays=8, dull=dict(floor=0.42, glint=0.05), pieces=[      # 塌石那间的水边
        dict(src='shore_g', reach=0.05, faces=16000, dense=[1, 1, 0.55], step=0.026, far=1.2, careful=True, see=SEE, rain=(200000, 0.020, 900, 0.998), window={1: (-0.49, 0.14), 2: (0.32, 3.92)}),
    ]),
    'zc_mud_a': dict(size=2048, rays=8, dull=dict(floor=0.50, glint=0.05), pieces=[
        dict(src='mud_a', reach=0.04, faces=12000, strips=3, dense=[1, 1, 0.45], step=0.018, far=0.8, careful=True, see=SEE, rain=(160000, 0.018, 700, 0.998), window={1: (-1.12, -0.70)}),
    ]),
    'zc_cliff_e': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_e', reach=0.06, faces=14000, dense=NEAR, step=0.022, far=1.6, careful=True, see=SEE, rain=(200000, 0.022, 900, 0.998)),
    ]),
    'zc_cliff_f': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_f', reach=0.06, faces=14000, dense=NEAR, step=0.022, far=1.6, careful=True, see=SEE, rain=(200000, 0.022, 900, 0.998)),
    ]),
    # 平着走的石层再补三段：竖着裂的、整整一块的、厚板压着薄片的。栈道一百多米，两段来回用看得出来
    'zc_cliff_u': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_u', reach=0.06, faces=14000, dense=NEAR, step=0.022, far=1.6, careful=True, see=SEE, rain=(200000, 0.022, 900, 0.998)),
    ]),
    'zc_cliff_v': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_v', reach=0.06, faces=14000, dense=NEAR, step=0.022, far=1.6, careful=True, see=SEE, rain=(200000, 0.022, 900, 0.998)),
    ]),
    'zc_cliff_w': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_w', reach=0.06, faces=14000, dense=NEAR, step=0.022, far=1.6, careful=True, see=SEE, rain=(200000, 0.022, 900, 0.998)),
    ]),
    'zc_cliff_k': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_k', reach=0.07, faces=17000, dense=NEAR, step=0.024, far=1.8, careful=True, see=SEE, rain=(200000, 0.024, 900, 0.998)),
    ]),
    # 往下走的石层：一层一层往左栽，断头朝右接光
    'zc_cliff_s': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_s', reach=0.07, faces=18000, dense=NEAR, step=0.024, far=1.8, careful=True, see=SEE, rain=(200000, 0.024, 900, 0.998)),
    ]),
    # 顶着路的石墩：栈道翻石棱那一段（zc_gallery_rib）底下
    'zc_cliff_t': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_t', reach=0.09, faces=16000, dense=NEAR, step=0.028, far=2.6, careful=True, see=SEE, rain=(200000, 0.028, 900, 0.998)),
    ]),
    # 压在头顶上的石层：从上头吊着的那段栈道（zc_gallery_hang）拴在这上头
    'zc_cliff_r': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_r', reach=0.10, faces=17000, dense=NEAR, step=0.034, far=2.8, careful=True, see=SEE, rain=(200000, 0.034, 900, 0.998)),
    ]),
    # 靠梯子的四面崖：铁梯、绑档梯、独木梯、绳梯
    'zc_cliff_l': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_l', reach=0.08, faces=16000, dense=NEAR, step=0.026, far=2.6, careful=True, see=SEE, rain=FALL),
    ]),
    'zc_cliff_m': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_m', reach=0.08, faces=16000, dense=NEAR, step=0.026, far=2.6, careful=True, see=SEE, rain=FALL),
    ]),
    'zc_cliff_n': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_n', reach=0.08, faces=15000, dense=NEAR, step=0.026, far=2.6, careful=True, see=SEE, rain=FALL),
    ]),
    'zc_cliff_o': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_o', reach=0.09, faces=18000, dense=NEAR, step=0.026, far=2.6, careful=True, see=SEE, rain=FALL),
    ]),
    # 吊桥第二对桥头：左岸石板斜着往沟里栽，右岸石层弯下去
    'zc_cliff_p': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[
        dict(src='cliff_p', reach=0.09, faces=18000, dense=NEAR, step=0.026, far=2.6, careful=True, see=SEE, rain=FALL, window={1: (-8.5, -0.44)}),
    ]),
    'zc_cliff_q': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_q', reach=0.09, faces=18000, dense=NEAR, step=0.026, far=2.6, careful=True, see=SEE, rain=FALL, window={1: (-8.5, -0.44)}),
    ]),
    'zc_cliff_d': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_d', reach=0.09, faces=18000, dense=NEAR, step=0.026, far=2.6, careful=True, see=SEE, rain=FALL, window={1: (-8.5, -0.44)}),
    ]),
    'zc_cliff_g': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_g', reach=0.09, faces=18000, dense=NEAR, step=0.026, far=2.6, careful=True, see=SEE, rain=FALL, window={1: (-8.5, -0.44)}),
    ]),
    'zc_cliff_h': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_h', reach=0.12, faces=14000, dense=NEAR, step=0.040, far=3.0, careful=True, see=SEE, rain=(200000, 0.036, 900, 0.998)),
    ]),
    'zc_cliff_i': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_i', reach=0.12, faces=14000, dense=NEAR, step=0.040, far=3.0, careful=True, see=SEE, rain=(200000, 0.036, 900, 0.998)),
    ]),
    'zc_cliff_j': dict(size=2048, rays=6, pieces=[
        dict(src='cliff_j', reach=0.12, faces=16000, dense=NEAR, step=0.040, far=3.0, careful=True, see=SEE, rain=(200000, 0.036, 900, 0.998)),
    ]),
    # 石阶底下的崖身：路和桥那几截陡石阶（两截一块，八米升四米、降四米）底下
    'zc_rise_a': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[      # 跟着路往上翘的石层
        dict(src='rise_a', reach=0.09, faces=18000, dense=NEAR, step=0.030, far=2.6, careful=True, see=SEE, rain=(260000, 0.030, 900, 0.998)),
    ]),
    'zc_rise_b': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[      # 三大块
        dict(src='rise_b', reach=0.09, faces=18000, dense=NEAR, step=0.030, far=2.6, careful=True, see=SEE, rain=(260000, 0.030, 900, 0.998)),
    ]),
    'zc_rise_c': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[      # 滚石塞住的陡沟
        dict(src='rise_c', reach=0.09, faces=18000, dense=NEAR, step=0.030, far=2.6, careful=True, see=SEE, rain=(260000, 0.030, 900, 0.998)),
    ]),
    'zc_drop_a': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[      # 往左栽的石层
        dict(src='drop_a', reach=0.09, faces=18000, dense=NEAR, step=0.030, far=2.6, careful=True, see=SEE, rain=(260000, 0.030, 900, 0.998)),
    ]),
    'zc_drop_b': dict(size=2048, rays=6, dull=dict(glint=0.05, alb=(0.40, 0.50)), pieces=[      # 滑下去的半边山
        dict(src='drop_b', reach=0.09, faces=18000, dense=NEAR, step=0.030, far=2.6, careful=True, see=SEE, rain=(260000, 0.030, 900, 0.998)),
    ]),
    'zc_under_a': dict(size=2048, rays=6, pieces=[
        dict(src='under_a', reach=0.10, faces=9000, dense=NEAR, step=0.036, far=2.0, careful=True, see=SEE, rain=(200000, 0.034, 800, 0.998)),
    ]),
    'zc_under_b': dict(size=2048, rays=6, pieces=[
        dict(src='under_b', reach=0.10, faces=8000, dense=NEAR, step=0.036, far=2.0, careful=True, see=SEE, rain=(200000, 0.034, 800, 0.998)),
    ]),
    'zc_under_c': dict(size=2048, rays=6, pieces=[
        dict(src='under_c', reach=0.10, faces=10000, dense=NEAR, step=0.036, far=2.0, careful=True, see=SEE, rain=(220000, 0.034, 800, 0.998)),
    ]),
    'zc_back_a': dict(size=2048, rays=6, pieces=[
        dict(src='back_a', reach=0.25, faces=9000, dense=NEAR, step=0.075, far=4.0, careful=True, see=SEE, rain=(200000, 0.060, 700, 0.998)),
    ]),
    'zc_back_b': dict(size=2048, rays=6, pieces=[
        dict(src='back_b', reach=0.25, faces=10000, dense=NEAR, step=0.075, far=4.0, careful=True, see=SEE, rain=(200000, 0.060, 700, 0.998)),
    ]),
    'zc_back_c': dict(size=2048, rays=6, pieces=[
        dict(src='back_c', reach=0.25, faces=10000, dense=NEAR, step=0.075, far=4.0, careful=True, see=SEE, rain=(200000, 0.060, 700, 0.998)),
    ]),
    'zc_back_d': dict(size=2048, rays=6, pieces=[
        dict(src='back_d', reach=0.25, faces=9000, dense=NEAR, step=0.075, far=4.0, careful=True, see=SEE, rain=(200000, 0.060, 700, 0.998)),
    ]),
    # 第一章真要用的几块大的（崖边路到塌石），位置都写在各自 .cpp 的开头
    'zc_brow_a': dict(size=2048, rays=6, pieces=[
        dict(src='brow_a', reach=0.09, faces=9000, dense=NEAR, step=0.026, far=2.6, careful=True, see=SEE, rain=(160000, 0.028, 900, 0.998)),
    ]),
    'zc_brow_b': dict(size=2048, rays=6, pieces=[
        dict(src='brow_b', reach=0.10, faces=20000, dense=NEAR, step=0.032, far=2.6, careful=True, see=SEE, rain=FALL),
    ]),
    'zc_toe_a': dict(size=2048, rays=6, pieces=[
        dict(src='toe_a', reach=0.08, faces=14000, dense=NEAR, step=0.024, far=2.0, careful=True, see=SEE, rain=(200000, 0.026, 900, 0.998)),
    ]),
    'zc_lean_a': dict(size=2048, rays=6, pieces=[
        dict(src='lean_a', reach=0.09, faces=20000, dense=NEAR, step=0.030, far=2.6, careful=True, see=SEE, rain=FALL),
    ]),
    'zc_fall_a': dict(size=2048, rays=6, pieces=[
        dict(src='fall_a', reach=0.09, faces=20000, dense=NEAR, step=0.030, far=2.6, careful=True, see=SEE, rain=FALL),
    ]),
    'zc_fall_b': dict(size=2048, rays=6, pieces=[      # 塌石后头没掉完的那面崖，跟 zc_fall_a 放在同一个点上
        dict(src='fall_b', reach=0.10, faces=18000, dense=NEAR, step=0.036, far=3.0, careful=True, see=SEE, rain=(240000, 0.040, 800, 0.998)),
    ]),
    'zc_far_a': dict(size=2048, rays=6, pieces=[
        dict(src='far_a', reach=0.22, faces=6000, dense=NEAR, step=0.070, far=5.0, careful=True, see=SEE, rain=(120000, 0.10, 500, 0.998)),
    ]),
    'zc_toe_b': dict(size=2048, rays=8, dull=dict(floor=0.50, glint=0.05), pieces=[
        dict(src='toe_b', reach=0.06, faces=9000, dense=[1, 1, 0.6], step=0.022, far=1.4, careful=True, see=SEE, rain=(160000, 0.026, 800, 0.998)),
    ]),
    'zc_toe_c': dict(size=2048, rays=8, dull=dict(floor=0.50, glint=0.05), pieces=[
        dict(src='toe_c', reach=0.06, faces=9000, dense=[1, 1, 0.6], step=0.022, far=1.4, careful=True, see=SEE, rain=(160000, 0.026, 800, 0.998)),
    ]),
    'zc_toe_d': dict(size=2048, rays=8, dull=dict(floor=0.50, glint=0.05), pieces=[
        dict(src='toe_d', reach=0.06, faces=9000, dense=[1, 1, 0.6], step=0.022, far=1.4, careful=True, see=SEE, rain=(160000, 0.026, 800, 0.998)),
    ]),
    # 人身后的坡
    'zc_slope_a': dict(size=2048, rays=6, pieces=[
        dict(src='slope_a', reach=0.11, faces=20000, dense=NEAR, step=0.040, far=3.4, careful=True, see=SEE, rain=(200000, 0.050, 700, 0.998)),
    ]),
    'zc_slope_b': dict(size=2048, rays=6, pieces=[
        dict(src='slope_b', reach=0.09, faces=20000, dense=NEAR, step=0.040, far=3.4, careful=True, see=SEE, rain=(200000, 0.050, 700, 0.998)),
    ]),
    'zc_slope_c': dict(size=2048, rays=6, pieces=[
        dict(src='slope_c', reach=0.09, faces=20000, dense=NEAR, step=0.040, far=3.4, careful=True, see=SEE, rain=(200000, 0.050, 700, 0.998)),
    ]),
    # 雾里的远山
    'zc_far_b': dict(size=2048, rays=6, zoom=0.50, pieces=[
        dict(src='far_b', reach=0.60, faces=10000, dense=[1, 1, 0.5], step=0.24, far=9.0, careful=True, see=SEE, rain=(120000, 0.40, 300, 0.998)),
    ]),
    'zc_far_c': dict(size=2048, rays=6, zoom=0.42, pieces=[
        dict(src='far_c', reach=0.60, faces=10000, dense=[1, 1, 0.5], step=0.26, far=9.0, careful=True, see=SEE, rain=(120000, 0.40, 300, 0.998)),
    ]),
    # 第一章三间房后头各一座，三种不一样的山：单面山、断崖带碎石坡、一层一层剥皮的圆石山。塌石那间不放山，天空着
    'zc_far_d': dict(size=2048, rays=6, pieces=[
        dict(src='far_d', reach=0.60, faces=10000, dense=[1, 1, 0.5], step=0.24, far=9.0, careful=True, see=SEE, rain=(120000, 0.40, 300, 0.998)),
    ]),
    'zc_far_e': dict(size=2048, rays=6, pieces=[
        dict(src='far_e', reach=0.60, faces=10000, dense=[1, 1, 0.5], step=0.24, far=9.0, careful=True, see=SEE, rain=(120000, 0.40, 300, 0.998)),
    ]),
    'zc_far_f': dict(size=2048, rays=6, pieces=[
        dict(src='far_f', reach=0.60, faces=10000, dense=[1, 1, 0.5], step=0.24, far=9.0, careful=True, see=SEE, rain=(120000, 0.40, 300, 0.998)),
    ]),
    # 出城门洞那座山：a 左半、b 右半，同一个形状切开的；c 是右边退进雾里的三层
    'zc_gate_a': dict(size=2048, rays=6, pieces=[
        dict(src='gate_a', reach=0.12, faces=18000, dense=NEAR, step=0.040, far=3.4, careful=True, see=SEE, rain=(200000, 0.050, 700, 0.998)),
    ]),
    'zc_gate_b': dict(size=2048, rays=6, pieces=[
        dict(src='gate_b', reach=0.12, faces=20000, dense=NEAR, step=0.040, far=3.4, careful=True, see=SEE, rain=(200000, 0.050, 700, 0.998)),
    ]),
    'zc_gate_c': dict(size=2048, rays=6, pieces=[
        dict(src='gate_c', reach=0.22, faces=8000, dense=NEAR, step=0.070, far=5.0, careful=True, see=SEE, rain=(120000, 0.10, 500, 0.998)),
    ]),
}
