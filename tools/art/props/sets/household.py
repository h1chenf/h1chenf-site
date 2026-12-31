"""灯和家什这条串的清单。怎么写见 nature.py 开头。每件自己一套贴图，不共用。"""
def one(src, faces, step, top, far=0.22, size=1024, low=-0.018, **k):
    """top = 多高（米）。底下只埋到 low，坐在地里的那面不建，贴图省给看得见的"""
    k.setdefault('careful', 'round')                                 # 一条边一条边挑着并，同样的面数轮廓准两成（thin.cpp）
    return dict(size=size, rays=8, pieces=[dict(src=src, faces=faces, step=step, far=far, dense=1.0, window={1: (low, top)}, **k)])


SETS = {
    'zc_trunk_rope': one('trunk_rope', 7600, 0.0042, 0.60),
    'zc_seat_bench': one('seat_bench', 5200, 0.0045, 0.56),
    'zc_jar_brim': one('jar_brim', 4200, 0.0055, 0.90, 0.30),
    'zc_pail_rope': one('pail_rope', 6400, 0.0034, 0.49, 0.20),
    'zc_cord_coil': one('cord_coil', 7600, 0.0044, 0.285, 0.12),
    'zc_trunk_seat': one('trunk_seat', 6500, 0.0042, 0.64, 0.22),
    'zc_trunk_small': one('trunk_small', 6500, 0.0036, 0.44, 0.20),
    'zc_trunk_burst': one('trunk_burst', 9000, 0.0048, 0.64, 0.25),
    'zc_pile_tarp': one('pile_tarp', 15000, 0.0085, 1.30, 0.30, size=2048),
    'zc_trunk_new': one('trunk_new', 8600, 0.0034, 0.46, 0.22, focus=[(0.43, 0.62, 1.9)]),          # 右头那圈背带空着看得见，多分些面
    'zc_trunk_pair': one('trunk_pair', 9500, 0.0048, 0.70, 0.25),
    'zc_trunk_sunk': one('trunk_sunk', 8600, 0.0044, 1.10, 0.30, thick=True),
    'zc_sticks': one('sticks_stand', 8000, 0.0032, 1.03, 0.20, focus=[(0.14, 0.30, 2.4), (-0.24, -0.10, 1.7)]),          # 弯头、丫杈顶着天看得见，多分些面
    'zc_jar_broken': one('jar_half', 6000, 0.0050, 0.74, 0.30),
    'zc_seat_stool': one('seat_stool', 5500, 0.0036, 0.50, 0.20),
    'zc_cart_stuck': one('cart_stuck', 13000, 0.0070, 1.32, 0.30, size=2048),
    'zc_book_craft': one('book_craft', 6200, 0.0011, 0.112, 0.07, thick=True, least=0.004),
    'zc_book_roll': one('book_roll', 5200, 0.0018, 0.10, 0.08),
    'zc_blade_toy': one('blade_toy', 3200, 0.0015, 0.05, 0.05),
    'zc_net_rack': one('net_rack', 6500, 0.0045, 1.42, 0.30, size=2048, thick=True),
    'zc_tool_grind': one('grind_bench', 9000, 0.0040, 0.58, 0.25, thick=True),
    'zc_jar_small': one('jar_sling', 9500, 0.0034, 0.46, 0.18),
    'zc_bowls': one('bowl_stack', 8000, 0.0026, 0.32, 0.12),
    'zc_cord_days': one('cord_days', 1400, 0.0030, 1.45, 0.12, low=0.05, thick=True),
    # 寄居巷三家门口没拆封的行李：一家一堆，一整件
    'zc_pile_tall': dict(size=2048, rays=8, pieces=[
        dict(src='pile_tall', faces=8200, step=0.0052, far=0.28, dense=1.0, careful='round', window={1: (-0.018, 1.62)}, thick=True, least=0.004),
        dict(src='pile_tall_chairs', faces=4200, step=0.0030, far=0.20, dense=1.0, careful='round', window={0: (-0.60, 0.46), 1: (0.32, 1.62), 2: (-0.36, 0.42)}, least=0.05)]),
    'zc_pile_wait': one('pile_wait', 13000, 0.0058, 0.72, 0.28, size=2048, thick=True, least=0.004),
    'zc_pile_lost': one('pile_lost', 13000, 0.0060, 1.18, 0.30, size=2048, thick=True, least=0.004),
    # 晒坪上晾布的三根桩：歪的、带杈的、断了头朝下挂着的。原点都在自己脚下，摆的地方写在 stage/dry.gd 的 POSTS
    'zc_dry_post_lean': one('dry_post_lean', 7600, 0.0066, 3.80, 0.30, size=2048, thick=True, least=0.004),
    'zc_dry_post_fork': one('dry_post_fork', 6400, 0.0060, 4.10, 0.30, size=2048, thick=True, least=0.004),
    'zc_dry_post_snap': one('dry_post_snap', 8200, 0.0066, 2.70, 0.30, size=2048, thick=True, least=0.004),
    # 灯：框（铁）一套，罩子（牛角片）另外一套，火苗是着色器。原点：吊灯在绳头，路灯的灯头在针眼挂着的那一点，灯杆在脚下
    'zc_lamp_cage': dict(size=1024, rays=8, pieces=[
        dict(src='lamp_cage', faces=6200, step=0.0024, far=0.12, dense=1.0, careful='round', shift=[0, -2.48, 0]),
        dict(src='lamp_cord', faces=1100, step=0.0030, far=0.08, dense=0.8, careful='round', shift=[0, -2.48, 0])]),
    'zc_lamp_bask': dict(size=1024, rays=8, pieces=[dict(src='lamp_bask', faces=6200, step=0.0024, far=0.12, dense=1.0, careful='round', shift=[0, -1.424, 0])]),
    'zc_lamp_cage_horn': dict(size=512, rays=8, pieces=[dict(src='lamp_horn_a', faces=2600, step=0.0020, far=0.10, dense=1.0, careful='round', shift=[0, -2.48, 0])]),
    'zc_lamp_bask_horn': dict(size=512, rays=8, pieces=[dict(src='lamp_horn_b', faces=2600, step=0.0020, far=0.10, dense=1.0, careful='round', shift=[0, -1.424, 0])]),
    'zc_lamp_lash': dict(size=512, rays=8, pieces=[dict(src='lamp_lash', faces=1900, step=0.0032, far=0.10, dense=0.8, careful='round', shift=[0, -1.0, 0])]),
    'zc_lamp_post': one('lamp_post', 9000, 0.0062, 3.20, 0.30, size=2048),
    'zc_bundle_roll': one('bundle_roll', 6800, 0.0036, 0.42, 0.20),
    'zc_creel': one('creel_torn', 6800, 0.0036, 0.56, 0.20),
    'zc_bundle_sack': one('bundle_sack', 7200, 0.0036, 0.50, 0.20),
    # 第三批：第一章每一幅画一样说话的东西
    'zc_drag_line': one('drag_line', 15000, 0.0050, 0.74, 0.30, size=2048, least=0.004),
    # 歇着的背架：木头、倒扣的锅、下巴底下那截绳。蒙在外头的毯子会动，另是一件 zc_rest_cloth（resting_look.py），两件一起由 stage/rest.gd 装
    'zc_pack_rest': one('pack_frame', 11000, 0.0042, 1.24, 0.28, size=2048, least=0.004),
    # 接漏的一溜（记名册的人屋里）：一样一户，各是各的。水滴、水圈是活的，由 stage/leak.gd 装；谁摆在哪儿也写在那儿
    'zc_leak_pot': one('leak_pot', 6500, 0.0040, 0.40, 0.20),
    'zc_leak_mortar': one('leak_mortar', 3400, 0.0038, 0.31, 0.16),
    'zc_leak_drawer': one('leak_drawer', 5200, 0.0040, 0.29, 0.20),
    'zc_leak_basin': one('leak_basin', 6800, 0.0040, 0.41, 0.20),
    'zc_leak_base': one('leak_base', 4200, 0.0040, 0.33, 0.18),
    'zc_leak_bowl': one('leak_bowl', 4200, 0.0024, 0.155, 0.09, size=512),
    'zc_leak_cord': dict(size=512, rays=8, pieces=[dict(src='leak_cord', faces=5200, step=0.0036, far=0.10, dense=0.8, careful='round', least=0.004)]),
    # 石轮：架子不动，另外四件各转各的，原点在自己的轴上（wheel_grind.hpp 里的数，stage/wheel.gd 照着转）
    'zc_wheel_grind': one('wheel_frame', 11000, 0.0060, 1.90, 0.28, size=2048, least=0.004),
    'zc_wheel_grind_stone': dict(size=1024, rays=8, pieces=[dict(src='wheel_stone', faces=4600, step=0.0050, far=0.22, dense=1.0, careful='round', shift=[0, -0.770, 0])]),
    'zc_wheel_grind_tread': dict(size=512, rays=8, pieces=[dict(src='wheel_tread', faces=900, step=0.0046, far=0.18, dense=1.0, careful='round', shift=[0.640, -0.085, -0.585])]),
    'zc_wheel_grind_rod': dict(size=512, rays=8, pieces=[dict(src='wheel_rod', faces=1100, step=0.0034, far=0.12, dense=1.0, careful='round', shift=[-0.0653, -0.8522, -0.585])]),
    'zc_wheel_grind_pot': dict(size=768, rays=8, pieces=[dict(src='wheel_pot', faces=2600, step=0.0026, far=0.12, dense=1.0, careful='round', least=0.05, shift=[0.066, -1.640, 0.052])]),
    'zc_tool_anvil': one('tool_anvil', 6000, 0.0044, 0.98, 0.22),
    'zc_trunk_hung': dict(size=2048, rays=8, pieces=[dict(src='trunk_hung', faces=12000, step=0.0050, far=0.28, dense=1.0, careful='round', least=0.004)]),
    # 第四批的灯：枯灰岗的破缸。缸、灰、泥盏一件，火苗和里头那层暖归 stage/lamp_open.gd
    'zc_lamp_jar': one('lamp_jar', 12000, 0.0065, 0.92, 0.30, size=2048, least=0.004),
    # 第四批另外三样：吊桥桥头的铜盆灯（灯归 stage/lamp_open.gd）、渡口叫船的铁、修栈道的吊板（原点在绳子最上头，底下是负的）
    'zc_lamp_basin': one('lamp_basin', 9000, 0.0055, 2.02, 0.28, size=2048, least=0.004),
    'zc_call_iron': one('call_iron', 9000, 0.0055, 1.95, 0.28, size=2048, least=0.004),
    'zc_bosun_board': dict(size=2048, rays=8, pieces=[dict(src='bosun_board', faces=12000, step=0.0050, far=0.25, dense=1.0, careful='round', least=0.004)]),
    'zc_bosun_pin': dict(size=1024, rays=8, pieces=[dict(src='bosun_pin', faces=3000, step=0.0042, far=0.12, dense=1.0, careful='round', least=0.003)]),
    'zc_bosun_rope': dict(size=1024, rays=8, pieces=[dict(src='bosun_rope', faces=1400, step=0.0042, far=0.06, dense=1.0, careful='round', least=0.003)]),
    'zc_trunk_snag': one('hung_snag', 4600, 0.0046, 0.80, 0.24, low=-0.24, least=0.004),                  # 崖外箱子的绳子卡住的那一截，原点跟箱子对着
}
