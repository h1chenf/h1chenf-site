"""挑件用的总图里排哪些、叫什么、怎么摆。catalog.py 照这个拍、照这个拼。进了新件，在自己那一路底下添一行。

一页：(文件名, 页头上写的, [一件, …])。一件：(名字, 叫什么) 或者 (名字, 叫什么, {怎么摆})。
名字写到 _a、_b 就是一套里的那一块；只写套名就是一整套摆在一起。
怎么摆（都可以不写）：
  up     往上抬几米。桥、栈道、码头、路这些往下还有东西的，抬到水面、沟底跟地面一样高，露出来的才是用的时候看得见的那截；小石头、木碴要往下沉，写负的
  half   这一件的尺缩一半（一米 51 个像素），高过四米半、宽过六米的件用；quarter 再缩一半
  under  头顶上的件，人站到它底下
  spot   旁边再放大一块给人看细处：(左右, 高)，照这一件自己的坐标
  also   跟它摆在一起才看得懂的：[(名字, [x, y, z]), …]
  base   also 里的只是垫在底下的：写的大小、凑近那条照哪儿，都只看这一件自己
  note   名字底下多注一句
  tip    平躺在地上的件（路、水边、旱地）平时镜头里压成一条线，写上它底下就多一条凑近、俯着几度看的：路 9，水边 14，旱地 16，路里头 20
_far（远处用的那份）和 _tuft（长在上头的草）不占格，有就自己注上。
"""
H = {'half': 1}
# 头两位页码 → 资产库 清单/ 里那一路的清单
LIST = dict([(k, v) for ks, v in [(('01', '02', '03', '20'), '石木草树'), (('04', '05'), '枯树和藤'), (('06',), '草和水边植物'), (('07', '17', '18', '23', '24', '25', '26', '27', '28', '29'), '路和桥'), (('08', '09'), '吊桥和栈道'), (('10',), '船和码头'), (('11', '12'), '灯和家什'), (('13', '21', '22'), '崖壁和水岸'), (('14', '15', '19'), '洞口和地底的石头'), (('16',), '废墟残件')] for k in ks])
# 索引那页一格只写得下六个字，页名长的另写一个短的
SHORT = {'21': '栈道后头的崖', '22': '五幅画的石头', '26': '往下和过沟的'}

PAGES = [
    ('01_石头', '石头和断木（一）：石头', [
        ('zc_rock_split_a', '裂开的大石'), ('zc_rock_waist_a', '细腰石'), ('zc_stone_a', '立石'), ('zc_rock_ramp_a', '搭着的石板'), ('zc_rock_ash_a', '灰埋了半截的石头'),
        ('zc_rock_fold_a', '弯了层的石头'), ('zc_rock_drop_a', '砸进泥里的石头'), ('zc_rock_comb_a', '梳背石'), ('zc_rock_moat_a', '脚下让水掏了一圈的石头'), ('zc_rock_stack_a', '推散了的薄石层'),
        ('zc_rock_book_a', '摊开的两半'), ('zc_rock_vein_a', '带白筋的石头'), ('zc_stone_b', '卧石'), ('zc_rock_scour_a', '水刷出来的石头'),
        ('zc_rock_skirt_wall_a', '靠墙的碎石溜'), ('zc_rock_spill_a', '碎石摊'), ('zc_rock_skirt_stone_a', '大石头挤起来的一圈泥')]),
    ('02_断木头', '石头和断木（二）：断木头', [
        ('zc_wood_a', '断柱'), ('zc_timber_panel_a', '一角破板'), ('zc_timber_fork_a', '撕成两股的厚板'), ('zc_timber_jam_a', '大水冲来卡住的一堆'), ('zc_timber_sag_a', '从当中沤断的大梁'),
        ('zc_timber_kink_a', '压折的粗木'), ('zc_timber_crush_a', '石头砸断的板'), ('zc_timber_heap_a', '一堆断板条'), ('zc_timber_core_a', '只剩硬芯的木头'), ('zc_wood_b', '断梁')]),
    ('03_小石头和木碴', '石头和断木（三）：小石头、木碴', [
        ('zc_stone_c', '散石，大的', {'up': -0.03}), ('zc_stone_d', '散石，中的', {'up': -0.03}), ('zc_stone_e', '散石，小的', {'up': -0.03}), ('zc_rock_bits_a', '摔成两半的圆石头', {'up': -0.03}), ('zc_rock_bits_b', '一头利的石劈', {'up': -0.03}), ('zc_rock_bits_c', '一身浅坑的疙瘩', {'up': -0.03}),
        ('zc_rock_bits_d', '起了层的薄片', {'up': -0.03}), ('zc_rock_bits_e', '担在碎块上的石条', {'up': -0.03}), ('zc_timber_bits_a', '薄签', {'up': -0.008}), ('zc_timber_bits_b', '带年轮的断头', {'up': -0.008}), ('zc_timber_bits_c', '薄板片', {'up': -0.008}), ('zc_timber_bits_d', '带树皮棱的边料', {'up': -0.008}),
        ('zc_timber_bits_e', '劈开没断的两股', {'up': -0.008}), ('zc_timber_bits_f', '朽坨', {'up': -0.008}), ('zc_timber_bits_g', '掉出来的节疤', {'up': -0.008}), ('zc_timber_bits_h', '断过一层的粗劈', {'up': -0.008})]),
    ('04_枯树', '枯树和藤（一）：站着的树、倒下的树', [
        ('zc_snag_gate', '寨门口的老枯树', H), ('zc_snag_reach', '塌石堆里挤出来的树', {'half': 1, 'up': 1.64, 'note': '根插在塌石堆里'}), ('zc_snag_drown', '泡死在水里的树', H), ('zc_snag_split', '雷劈开的树', H), ('zc_snag_lean', '斜搭在路上头的树', H),
        ('zc_snag_rock', '抱着石头长的树', H), ('zc_snag_sapling', '三根没长成的小树', H), ('zc_snag_wind', '让风压歪的树', H), ('zc_fallen_root', '连根倒下的树', H), ('zc_fallen_snap', '齐腰折断的树', H),
        ('zc_tree_a', '半腰看得穿的枯树', H), ('zc_snag_shrub', '一丛死灌木', H), ('zc_fallen_bough', '撕下来的一根大枝', H), ('zc_fallen_log', '烂空了的倒木', H)]),
    ('05_树桩根藤', '枯树和藤（二）：树桩、露出来的根、藤', [
        ('zc_vine_wall', '爬在墙上的枯藤'), ('zc_vine_swag', '两头挂着的藤'), ('zc_vine_hang', '垂下来的老藤'), ('zc_root_wall', '照着墙的样子立着的根'), ('zc_vine_coil', '缠在柱子上的老藤'),
        ('zc_stump_torn', '撕断的高桩'), ('zc_stump_hollow', '烂空了的老桩'), ('zc_root_bank', '岸塌了露出来的根'), ('zc_vine_bramble', '往外走的枯刺藤'), ('zc_stump_saw', '锯过的老桩'), ('zc_root_run', '横过小路的根')]),
    ('06_草和水边植物', '草和水边植物', [
        ('zc_reed_a', '压弯的芦苇'), ('zc_reed_c', '稀稀四根光杆子'), ('zc_umbel_a', '枯伞花'), ('zc_typha_a', '水烛'), ('zc_lotus_a', '残荷'), ('zc_teasel_a', '起绒草'),
        ('zc_fern_stone_a', '石缝蕨，照立石长的', {'spot': (-0.3, 0.95), 'also': [('zc_stone_a', [0, 0, 0])]}), ('zc_reed_b', '压平的芦苇'), ('zc_typha_b', '连根歪倒的水烛'), ('zc_thistle_a', '枯蓟'), ('zc_fern_b', '大蕨'), ('zc_dock_a', '羊蹄草'),
        ('zc_moss_stone_a', '青苔，照立石长的', {'spot': (0.42, 0.42), 'also': [('zc_stone_a', [0, 0, 0])]}), ('zc_moss_stone_b', '青苔，照卧石长的', {'spot': (-0.25, 0.42), 'also': [('zc_stone_b', [0, 0, 0])]}), ('zc_grass_a', '高草一丛'), ('zc_float_c', '挂满水草的沉枝'), ('zc_rush_a', '灯心草'),
        ('zc_sward_a', '一蓬茅草'), ('zc_calamus_a', '菖蒲'), ('zc_sward_b', '从沿上翻下来的长草', {'up': 1.2}), ('zc_fern_a', '石缝蕨', {'up': 0.8}), ('zc_reed_d', '割过的芦苇茬'), ('zc_grass_b', '矮草一丛'), ('zc_sward_c', '贴着路肩的一长条草'),
        ('zc_float_a', '萍蓬草'), ('zc_litter_a', '推到墙根的落叶'), ('zc_float_b', '冲到一处的断草'), ('zc_sward_d', '石板缝里的一小撮'), ('zc_litter_b', '散在石板上的落叶')]),
    ('07_路和桥', '路和桥', [
        ('zc_step_ledge_up_a', '下崖的石阶，上半截', {'up': 3.2}), ('zc_step_ledge_low_a', '下崖的石阶，下半截', {'up': 3.2}), ('zc_step_rock_a', '陡石阶', {'up': 0.34}), ('zc_step_root_a', '老树根当台阶的土坡', {'up': 2.34}),
        ('zc_step_slab_a', '缓石阶', {'up': 0.34}), ('zc_step_mend_a', '拿旧方梁补过的石阶', {'up': 1.34}), ('zc_slab_one_a', '一整块石板过小沟', {'up': 0.9}), ('zc_slab_end_a', '断头路', {'up': 0.9}),
        ('zc_log_fork', '独木桥', {'up': 0.9}), ('zc_beam_snap_a', '断了的木梁桥', {'up': 0.9}), ('zc_hop_ford_a', '踏脚石八步', {'up': 0.24}),
        ('zc_road_a', '石板路，好的一截', {'up': 0.62, 'tip': 9}), ('zc_road_b', '石板路，塌了的一截', {'up': 0.62, 'tip': 9}), ('zc_slab_lip_a', '沟那边路又起头', {'up': 0.62, 'tip': 9}), ('zc_slab_heave_a', '树根拱起来的石板路', {'up': 0.62, 'tip': 9, 'note': '沿口断开'}), ('zc_slab_sunk_a', '底下暗沟塌了的石板路', {'up': 0.62, 'tip': 9}), ('zc_dirt_rut_a', '泥路', {'up': 0.62, 'tip': 9}), ('zc_dirt_stone_a', '石板路换泥路', {'up': 0.62, 'tip': 9}),
        ('zc_stair_worn_low_a', '往后山上去的长石阶', {'half': 1, 'up': 0.34, 'also': [('zc_stair_worn_up', [0, 0, 0])], 'note': '往里进深 18 米；下半 _low，上半 _up'}), ('zc_verge_rut_a', '路前头的地：岔出去的车道', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '接在路沿往镜头这边'}),
        ('zc_verge_drain_a', '路前头的地：石砌的水沟', {'half': 1, 'up': 1.2, 'tip': 16, 'note': '接在路沿往镜头这边'}), ('zc_verge_pool_a', '路前头的地：一片浅水', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '接在路沿往镜头这边'}),
        ('zc_stair_crag_low_a', '崖缝里凿上去的长石阶', {'half': 1, 'up': 0.46, 'also': [('zc_stair_crag_up', [0, 0, 0])], 'note': '往里进深 19 米；下半 _low，上半 _up'})]),
    ('08_吊桥', '吊桥和栈道（一）：吊桥、梯子', [
        ('zc_sling16', '补了又补的长桥，跨 16 米', {'half': 1, 'up': 3.24}), ('zc_slingcut', '断了的吊桥，豁口 12 米', {'half': 1, 'up': 6.25}), ('zc_sling12', '木板吊桥，跨 12 米', {'half': 1, 'up': 1.92}), ('zc_sling8', '藤网桥，跨 8 米', {'half': 1, 'up': 1.31}),
        ('zc_ladder_rope', '绳梯，6 米', {'half': 1, 'up': 6.3}), ('zc_ladder_pole_a', '绑档的木梯，爬 4 米', H), ('zc_ladder_iron_a', '钉在崖上的铁梯，爬 4 米', {'half': 1, 'note': '后头得有崖'}), ('zc_ladder_log_a', '独木梯，爬 3 米', H),
        ('zc_sling_float', '浮桥，跨 8 米', {'half': 1, 'up': 0.6, 'note': '水面比路低 0.6 米，水归房间放'}), ('zc_ladder_drop_b', '踢下来的梯子，收着的样子', {'half': 1, 'up': 0.3, 'also': [('zc_ladder_drop_a', [0, 0, 0]), ('zc_ladder_drop_c', [0, 0, 0])], 'note': '_a 桩、_b 梯子、_c 绷直的绳；放下来爬 4 米'})]),
    ('09_栈道和栏杆', '吊桥和栈道（二）：贴着崖的栈道、栏杆', [
        ('zc_gallery_up2_a', '戳出来的木头当台阶', {'up': 0.48, 'note': '后头得有崖'}), ('zc_gallery_up1_a', '劈开的树干，上坡', {'up': 1.16, 'note': '后头得有崖'}), ('zc_gallery_strut_a', '两根梁带斜撑', {'up': 1.82, 'note': '后头得有崖'}), ('zc_gallery_gap_a', '断过，搭一根长板', {'up': 1.81, 'note': '后头得有崖'}),
        ('zc_gallery_chain_a', '窄的，穿铁链', {'up': 1.17, 'note': '后头得有崖'}), ('zc_gallery_head_a', '栈道起头', {'up': 0.78, 'note': '后头得有崖'}), ('zc_fence_rail_a', '穿杆的木栏杆'), ('zc_fence_rope_a', '绳栏杆'), ('zc_fence_edge', '矮栏杆，左右两段'), ('zc_fence_down_a', '整排倒了的木栏杆'),
        ('zc_gallery_dn1_a', '圆木编的帘子，往右下坡', {'up': 2.7, 'note': '降 1 米，后头得有崖'}), ('zc_gallery_dn2_a', '整根树干砍的踏步，往右下坡', {'up': 3.64, 'note': '降 2 米，后头得有崖'}), ('zc_gallery_rib_a', '翻过石棱的肩膀', {'up': 1.78, 'note': '后头得有崖'}),
        ('zc_gallery_tail_a', '栈道的尾巴，接石板路', {'up': 0.98, 'note': '后头得有崖'}), ('zc_shaft_deck_a', '井里的落脚台', {'up': 1.67, 'note': '两头插进井壁'}),
        ('zc_gallery_rest_a', '歇脚台', {'half': 1, 'up': 2.85, 'note': '枝头上挂灯，后头得有崖'}), ('zc_gallery_hang_a', '从头顶吊着的一段', {'half': 1, 'up': 1.23, 'note': '头顶得有石层'}), ('zc_shaft_ladder_a', '井里断成两截的梯子，爬 5.6 米', {'half': 1, 'up': 0.22, 'also': [('zc_shaft_ladder_b', [0, 0, 0])], 'note': '_a 和 _b 一起放'}), ('zc_shaft_tub_a', '卡在半空的提水大桶', {'half': 1, 'up': 1.6, 'note': '绳子往上 6 米'}),
        ('zc_gallery_crush_a', '石头砸穿的一段', {'half': 1, 'up': 1.8, 'also': [('zc_crush_rock', [0, 0, 0])], 'note': '石头是另一份 zc_crush_rock'}), ('zc_fence_slump_a', '塌进水里的木头路沿', {'up': 0.45, 'note': '水面比路低 0.38 米'}),
        ('zc_ladder_well_a', '井底断成两截的长梯子', {'half': 1, 'up': 0.3, 'also': [('zc_ladder_well_b', [0, 0, 0]), ('zc_ladder_well_c', [-2.2, 0.15, 0]), ('zc_ladder_well_d', [4.7, 0, 0])], 'note': '只配井底；_a 吊着，_b 搭着，_c 沉在水里，_d 单靠着'}),
        ('zc_shaft_pegs_a', '井壁上补打的木橛子', {'half': 1, 'note': '只配 19·1 那截井壁，放同一个原点'}), ('zc_shaft_rope', '井里打疙瘩的长绳', {'half': 1, 'up': 8.0, 'note': '挂在两截井壁接头那儿，会晃'})]),
    ('10_船和码头', '船和码头', [
        ('zc_boat_ferry', '篙钉住的渡船'), ('zc_hulk_stern', '竖起来的船尾'), ('zc_raft_logs', '散了架的木排'), ('zc_hulk_sunk', '半沉的船'), ('zc_boat_over', '翻过来修的船'), ('zc_hulk_lying', '翻倒在泥里的船'), ('zc_hulk_ribs', '只剩肋骨的船'),
        ('zc_dock_root', '码头的根', {'up': 0.6}), ('zc_dock_gap', '塌了一截的码头', {'up': 0.6}), ('zc_dock_end', '断头的码头', {'up': 0.6}), ('zc_dock_gang', '上船的跳板', {'up': 0.6}), ('zc_pile_brace', '散了架的栈桥腿'),
        ('zc_moor_three', '靠成一堆的三根桩'), ('zc_pile_row', '一排烂桩'), ('zc_moor_post', '系船的老桩'), ('zc_oar_rest', '架着的长桨和篙'), ('zc_moor_anchor', '木爪石锚'), ('zc_moor_stone', '系船的石头'), ('zc_boat_dugout', '独木舟'),
        ('zc_boat_slump', '篷塌到一边的船'), ('zc_boat_hoops', '只剩篷架子的船'), ('zc_raft_strap', '漂着的皮条箱', {'note': '踩上去沉到齐水'}), ('zc_raft_rope', '漂着的绳捆箱', {'note': '踩上去沉到齐水'}), ('zc_raft_iron', '漂着的包铁小箱', {'note': '踩上去沉到齐水'}), ('zc_raft_pair', '两口箱子扎的筏', {'note': '踩上去沉到齐水'})]),
    ('11_灯和大件家什', '灯和家什（一）：灯、行李、晒坪上的布', [
        ('zc_dry', '晾着没收的三块旧布', {'also': [('zc_dry_post_lean', [0, 0, 0]), ('zc_dry_post_fork', [4.42, 0, -1.15]), ('zc_dry_post_snap', [9.06, 0, -0.25])], 'note': '连三根桩，会动；这儿是停住的'}),
        ('zc_dry_post_fork_a', '晾布的桩，带杈的'), ('zc_dry_post_lean_a', '晾布的桩，拽歪的'),
        ('zc_lamp_post_a', '立着的灯杆', {'also': [('zc_lamp_bask', [0.735, 2.586, 0.131])], 'note': '挂着灯头 zc_lamp_bask，没点'}),
        ('zc_dry_post_snap_a', '晾布的桩，断头的'), ('zc_lamp_cage', '吊着的灯', {'up': 3.0, 'note': '没点；罩子是 _horn'}),
        ('zc_pile_tall', '三家行李：刚到的'), ('zc_pile_wait_a', '三家行李：等着走的'), ('zc_pile_lost_a', '三家行李：没人来收的'), ('zc_pile_tarp_a', '油布盖着的一堆行李'), ('zc_cart_stuck_a', '陷住的板车'), ('zc_net_rack_a', '搭着的渔网'),
        ('zc_sticks_a', '一捆拐杖'), ('zc_trunk_sunk_a', '陷到盖子的箱'), ('zc_seat_bench_a', '坐偏了的条凳'), ('zc_tool_grind_a', '磨刀凳'), ('zc_trunk_burst_a', '泡散的箱'), ('zc_trunk_pair_a', '捆在一起的两口箱'),
        ('zc_drag_line', '拖架，拉杆落在地上'), ('zc_wheel_grind', '磨针的石轮', {'also': [('zc_wheel_grind_stone', [0, 0.770, 0]), ('zc_wheel_grind_tread', [-0.640, 0.085, 0.585]), ('zc_wheel_grind_pot', [-0.066, 1.640, -0.052]), ('zc_wheel_grind_rod', [0.065, 0.852, 0.585])], 'note': '踩踏板会转'}),
        ('zc_trunk_hung', '崖外挂着的箱子', {'up': 3.1, 'also': [('zc_trunk_snag', [0, 0, 0])], 'note': '会晃；身后要亮雾'}),
        ('zc_leak_basin', '接漏的一溜', {'also': [('zc_leak_pot', [-1.77, 0, 0.06]), ('zc_leak_mortar', [-1.32, 0, 0.24]), ('zc_leak_drawer', [-0.72, 0, 0.02]), ('zc_leak_base', [0.58, 0, 0.22]), ('zc_leak_bowl', [1.12, 0, 0.12]), ('zc_leak_cord', [-1.77, 0, 0.06])], 'note': '锅、石臼、抽屉、木盆、缸底、碗，各是一份'}),
        ('zc_lamp_jar_a', '破缸灯', {'note': '没点；枯灰岗那盏'}), ('zc_lamp_basin_a', '铜盆灯', {'note': '没点；雾涧吊桥右头那盏'}), ('zc_call_iron_a', '叫船的旧犁铧', {'note': '沉坊渡口'}),
        ('zc_bosun_board_a', '修栈道的吊板', {'up': 3.3, 'also': [('zc_bosun_pin', [0, 0, 0])], 'note': '会晃；往上接的绳是 zc_bosun_rope'}), ('zc_pack_rest_a', '歇着的背架，蒙着旧毯子', {'also': [('zc_rest_cloth', [0, 0, 0])], 'note': '毯子会掀起来；这儿是没风的样子'})]),
    ('12_小件家什', '灯和家什（二）：小件', [
        ('zc_lamp_bask', '灯杆上的灯头', {'up': 2.0, 'note': '没点；罩子是 _horn'}), ('zc_lamp_lash_a', '枝子上绕的绳', {'up': 1.5, 'note': '只配崖脚那棵斜树'}), ('zc_cord_days_a', '数日子的绳', {'note': '挂墙上'}),
        ('zc_trunk_rope_a', '捆死的大箱'), ('zc_trunk_new_a', '刚搁下的扁木箱'), ('zc_trunk_seat_a', '当凳子坐的箱'), ('zc_trunk_small_a', '孩子的小箱'), ('zc_seat_stool_a', '三脚凳'),
        ('zc_jar_brim_a', '满缸'), ('zc_jar_broken_a', '半边缸'), ('zc_jar_small_a', '绳网兜着的坛子'), ('zc_pail_rope_a', '绳提的木桶'), ('zc_creel_a', '柳条鱼篓'), ('zc_cord_coil_a', '盘着的粗绳'), ('zc_bowls_a', '一摞碗'),
        ('zc_book_craft_a', '手艺本'), ('zc_book_roll_a', '名册'), ('zc_blade_toy_a', '没送出去的小木刀'), ('zc_tool_anvil', '针眼砧')]),
    ('13_崖壁和水岸', '崖壁和水岸（一）', [
        ('zc_lean_a', '斜压石', H), ('zc_fall_a', '塌石，路断在这儿', H), ('zc_far_a', '雾里那面灰崖', {'quarter': 1, 'note': '只在远处用'}), ('zc_brow_b', '崖边路底下的崖身，右截', {'half': 1, 'up': 3.2}), ('zc_brow_a', '崖身，左截', {'half': 1, 'up': 3.2}), ('zc_toe_a', '伸进水里的黑石头', H),
        ('zc_back_a', '竖褶崖', {'quarter': 1, 'up': 9.0, 'note': '栈道后头，化在雾里'}), ('zc_cliff_b', '剥皮崖', {'half': 1, 'note': '人身后'}),
        ('zc_cliff_a', '探头崖', {'half': 1, 'up': 8.5, 'note': '路底下'}), ('zc_cliff_d', '左崖头', {'half': 1, 'up': 8.5, 'note': '路底下，断口左边'}), ('zc_cliff_g', '右崖头', {'half': 1, 'up': 8.5, 'note': '路底下，断口右边'}),
        ('zc_shore_a', '石台岸', {'half': 1, 'up': 0.87, 'note': '路和水之间'}), ('zc_shore_b', '塌岸', {'half': 1, 'up': 0.87, 'note': '路和水之间'}), ('zc_mud_a', '沟汊滩', {'half': 1, 'up': 0.87, 'note': '露出水面一拃高'}),
        ('zc_cliff_c', '夹石缝', {'half': 1, 'note': '人身后'}),
        ('zc_cliff_p', '左崖头之二', {'half': 1, 'up': 8.5, 'note': '路底下，断口左边'}), ('zc_cliff_q', '右崖头之二', {'half': 1, 'up': 8.5, 'note': '路底下，断口右边'}), ('zc_cliff_k', '爬崖', {'half': 1, 'up': 2.6, 'also': [('zc_under_b', [0, 0, 0])], 'note': '栈道后头；底下那截是 zc_under_b'}),
        ('zc_slope_a', '露骨坡', {'quarter': 1, 'note': '人身后，左头要出画'}), ('zc_slope_b', '灰岗', {'quarter': 1, 'note': '人身后'}), ('zc_slope_c', '滑下来的坡', {'quarter': 1, 'note': '人身后，左头要出画'}),
        ('zc_far_b', '远山：峰丛', {'quarter': 1, 'note': '只在远处用，z -42'}), ('zc_far_c', '远山：枯岭', {'quarter': 1, 'note': '只在远处用，z -40'}),
        ('zc_cliff_l_a', '铁梯崖', {'half': 1, 'note': '配 8·7 铁梯，爬 4 米'}), ('zc_cliff_m_a', '绑档梯崖', {'half': 1, 'note': '配 8·6 绑档的木梯，爬 4 米'}), ('zc_cliff_n_a', '独木梯崖', {'half': 1, 'note': '配 8·8 独木梯，爬 3 米'}),
        ('zc_cliff_o_a', '绳梯崖', {'half': 1, 'note': '配 8·5 绳梯，爬 6 米'}), ('zc_shore_c', '拖船坡', {'half': 1, 'up': 0.87, 'note': '路和水之间，挨着船'})]),
    ('14_洞口洞壁洞顶', '洞口和地底的石头（一）：洞口、洞壁、洞顶', [
        ('zc_mouth_split', '大洞口', H), ('zc_mouth_side', '从侧面走出去的洞口', H), ('zc_mouth_brow', '矮洞口', H), ('zc_mouth_spring', '扁洞口，贴着水', {'half': 1, 'up': 0.6}),
        ('zc_cavewall_fall', '洞壁：塌过的', H), ('zc_cavewall_flow', '洞壁：流石盖住的', H), ('zc_cavewall_scoop', '洞壁：水磨的', H),
        ('zc_roof_slope_a', '洞顶：越压越低的斜顶', {'half': 1, 'under': 1}), ('zc_roof_step_a', '洞顶：一级级断上去的平顶', {'half': 1, 'under': 1}), ('zc_roof_pots_a', '洞顶：水冲出锅的', {'half': 1, 'under': 1}), ('zc_skylight_a', '天窗', {'half': 1, 'up': 2.9, 'under': 1}),
        ('zc_cavewall_flute', '洞壁：竖槽', {'half': 1, 'note': '别左右翻'}), ('zc_cavewall_flake', '洞壁：挂着的石皮', {'half': 1, 'note': '别左右翻'}), ('zc_cavewall_post', '洞壁：半根断柱', H), ('zc_cavewall_socket', '洞壁：掉下一整块', {'half': 1, 'note': '摆的时候翻过来，那个窝才黑'})]),
    ('15_石笋石柱水边', '洞口和地底的石头（二）：挂着的、长着的、水边的、脚底下的', [
        ('zc_drip_seam_a', '顺着斜缝长的钟乳石', {'half': 1, 'up': 3.9, 'under': 1}), ('zc_drip_sheet_a', '折了几折的薄石幕', {'half': 1, 'up': 2.9, 'under': 1}), ('zc_drip_spear_a', '单独一根大钟乳石', {'half': 1, 'up': 2.5, 'under': 1}), ('zc_column_slip_a', '断开错了位的石柱', H),
        ('zc_mite_lean_a', '歪着长的石笋'), ('zc_mite_kin_a', '一高一矮两根石笋'), ('zc_mite_snap_a', '断了的石笋'), ('zc_rim_dam_a', '边石坝', {'up': 0.6, 'note': '水是另一份 zc_rim_dam_water'}), ('zc_rim_shelf_a', '薄石檐', {'up': 0.6}), ('zc_rim_mud_a', '泥滩', {'up': 0.6}),
        ('zc_rim_dam_bowl_a', '边石坝：当中一只大石盆', {'up': 0.6, 'note': '水是另一份 zc_rim_dam_bowl_water'}), ('zc_rim_dam_fan_a', '边石坝：一扇一扇铺开的', {'up': 0.6, 'note': '水是另一份 zc_rim_dam_fan_water'}), ('zc_rim_shelf_bay_a', '薄石檐：往里缺一口', {'up': 0.6}), ('zc_rim_shelf_nose_a', '薄石檐：往外伸一截', {'up': 0.6}), ('zc_rim_mud_cut_a', '泥滩：冲开一道沟的', {'up': 0.6}), ('zc_rim_mud_spit_a', '泥滩：伸出去一条的', {'up': 0.6}),
        ('zc_cavefloor_crust_a', '洞里的地：水退干的', {'up': 0.6}), ('zc_cavefloor_spall_a', '洞里的地：塌石板铺的', {'up': 0.6}), ('zc_cavefloor_rise_a', '洞里的地：往上一段', {'up': 0.6, 'note': '四米升 1.2 米'}), ('zc_cavefloor_drop_a', '洞里的地：往下一段', {'up': 1.8, 'note': '四米降 1.2 米'})]),
    ('16_废墟残件', '废墟残件', [
        ('zc_ruin_gable_a', '塌剩大半边的山墙', H), ('zc_ruin_sweep_a', '汲水的吊杆', H), ('zc_ruin_window_a', '带窗洞的矮断墙', H), ('zc_ruin_prop_a', '撑着的墙'), ('zc_ruin_corner_a', '塌了的墙角'), ('zc_ruin_wheel_a', '陷在泥里的水车轮'), ('zc_ruin_flume_a', '断了的引水槽'),
        ('zc_ruin_heap_a', '塌下来的一摊乱石头'), ('zc_ruin_hatch_base_a', '盖着板的废梯井', {'also': [('zc_ruin_hatch_lid', [0, 0, 0])], 'note': '井台 _base，盖口的板 _lid'}), ('zc_ruin_breach_a', '塌出豁口的矮墙'), ('zc_ruin_slip_a', '让土顶歪了的墙'),
        ('zc_ruin_barred_base_a', '拦着的口子', {'also': [('zc_ruin_barred_bar', [0, 0, 0])], 'note': '墙 _base，叉着的木头 _bar'}), ('zc_ruin_stack_a', '没砌完的石料垛'), ('zc_ruin_quarry_a', '没凿下来的磨盘'), ('zc_ruin_drywell_base_a', '压着石磨的枯井', {'also': [('zc_ruin_drywell_lid', [0, 0, 0])], 'note': '井台 _base，石磨 _lid'}),
        ('zc_ruin_mill_a', '石碾子'), ('zc_ruin_well_a', '井圈'), ('zc_ruin_quern_a', '滑开的小磨'), ('zc_ruin_trough_a', '断了的石槽'), ('zc_ruin_sledge_a', '陷在半路的石头橇'), ('zc_ruin_winch_a', '拖石头的绞盘'), ('zc_ruin_split_a', '劈到一半的大石头'), ('zc_ruin_weir_a', '冲垮了一段的石堰'), ('zc_ruin_dugout_a', '没挖完的独木槽'),
        ('zc_ruin_face_a', '采石场的石壁', H), ('zc_ruin_slide_a', '石头滑道', H), ('zc_ruin_cage_a', '拦土的石笼'), ('zc_ruin_hammer_a', '水推的大木锤', {'note': '接在水车轮前头'}), ('zc_ruin_barred_one_a', '一根粗梁拦着的口子', {'note': '左上那头要顶在石头上'}), ('zc_ruin_grown_a', '磨眼里长出来的枯树'), ('zc_ruin_shaft_a', '光着身子的井筒')]),
    ('17_平路和泥路', '路和桥（二）：平路、泥路', [
        ('zc_pave_long_a', '平路：最安静的一截', {'up': 0.62, 'tip': 9}), ('zc_pave_hang_a', '平路：底下掏空了', {'up': 0.62, 'tip': 9}), ('zc_pave_rock_a', '平路：搁在石层上', {'up': 0.62, 'tip': 9}), ('zc_pave_wall_a', '平路：碎石干垒的路基', {'up': 0.62, 'tip': 9}), ('zc_pave_patch_a', '平路：立石头打的补丁', {'up': 0.62, 'tip': 9, 'note': '沿口断开'}),
        ('zc_pave_slant_a', '平路：斜插的薄石片', {'up': 0.62, 'tip': 9}), ('zc_pave_drum_a', '平路：垫着两截旧石柱', {'up': 0.62, 'tip': 9}), ('zc_pave_log_a', '平路：树干挡土', {'up': 0.62, 'tip': 9}), ('zc_pave_mill_a', '平路：废磨盘补的', {'up': 0.62, 'tip': 9}), ('zc_pave_hole_a', '平路：底下有小涵洞', {'up': 0.62, 'tip': 9}),
        ('zc_pave_boulder_a', '平路：搬不走的大石头', {'up': 0.62, 'tip': 9, 'note': '沿口断开'}), ('zc_pave_silt_a', '平路：泥漫过路面', {'up': 0.62, 'tip': 9, 'note': '沿口断开'}), ('zc_pave_down_a', '平路：往镜头下去三级', {'up': 0.62, 'tip': 9, 'note': '沿口断开'}), ('zc_pave_fall_a', '平路：路肩塌了一截', {'up': 0.62, 'tip': 9}), ('zc_dirt_log_a', '泥路：垫过圆木头', {'up': 0.62, 'tip': 9}),
        ('zc_dirt_flood_a', '泥路：淹了的一截', {'up': 0.62, 'tip': 9}), ('zc_dirt_cobble_a', '泥路：老河床', {'up': 0.62, 'tip': 9}), ('zc_dirt_wattle_a', '泥路：编枝条的拦泥', {'up': 0.62, 'tip': 9}), ('zc_dirt_slump_a', '泥路：塌了个口子', {'up': 0.62, 'tip': 9}), ('zc_dirt_turf_a', '泥路：草皮耷拉下来', {'up': 0.62, 'tip': 9}),
        ('zc_pave_rag_a', '平路：沿石长长短短', {'up': 0.62, 'tip': 9, 'note': '崖顶用'}), ('zc_pave_bite_a', '平路：沿石往外探，缺一块', {'up': 0.62, 'tip': 9, 'note': '沿口断开；崖顶用'})]),
    ('18_石阶和路沿', '路和桥（三）：上坡下坡、水边的路沿、路前头的地', [
        ('zc_step_mono_a', '一整条长石板的陡石阶', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_step_fault_a', '裂开错位的老石阶', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_step_ramp_a', '驮马走的斜坡', {'up': 0.34, 'note': '往右升 1 米'}),
        ('zc_step_silt_a', '从淤泥里爬上来的石阶', {'up': 0.34, 'note': '往右升 2 米，水面归房间放'}), ('zc_step_slime_a', '从水里爬上来的石阶', {'up': 0.34, 'note': '往右升 1 米，水面归房间放'}), ('zc_step_giant_a', '往下的大方石', {'up': 2.34, 'note': '往右降 2 米'}),
        ('zc_step_scree_a', '往下的碎石坡', {'up': 2.34, 'note': '往右降 2 米'}), ('zc_brink_slab_a', '路沿：滑进水里的石板', {'up': 0.34, 'tip': 14, 'note': '叠在石板路上'}), ('zc_brink_gap_a', '路沿：掉了一段石头', {'up': 0.34, 'tip': 14, 'note': '叠在石板路上'}),
        ('zc_brink_spit_a', '路沿：伸进水里的泥滩', {'up': 0.34, 'tip': 14, 'note': '叠在石板路上'}), ('zc_verge_field_a', '路前头的地：荒了的水田', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '接在路沿往镜头这边'}), ('zc_verge_shelf_a', '路前头的地：露出来的石层', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '接在路沿往镜头这边'})]),
    ('19_井壁', '洞口和地底的石头（三）：井壁、井底', [
        ('zc_well_pick_a', '井壁：凿得最齐的', H), ('zc_well_shift_a', '井壁：挖歪了又正过来的', H), ('zc_well_seep_a', '井壁：渗水的', H),
        ('zc_well_burst_a', '井壁：塌了半边的', H), ('zc_well_solid_a', '井两边没凿过的山（一）', H), ('zc_well_solid_rift_a', '井两边没凿过的山（二）', H),
        ('zc_well_foot_a', '井底：头一种', {'half': 1, 'up': 0.3, 'also': [('zc_well_foot_belly_a', [0, 0, 0])], 'note': '右半是 zc_well_foot_belly_a，放同一个原点'}),
        ('zc_well_slump_a', '井底：第二种，左肩塌了', {'half': 1, 'up': 0.3, 'also': [('zc_well_slump_belly_a', [0, 0, 0])], 'note': '左半是 zc_well_slump_belly_a，放同一个原点'}),
        ('zc_well_door_a', '井壁：往旁边开口子的', {'half': 1, 'note': '右边接隔壁的洞'}),
        ('zc_well_heap_a', '从井口掉下来的石头', {'up': 0.04, 'note': '摆在头一种井底里'}), ('zc_well_heap_slab_a', '塌下来的一整块', {'up': 0.04, 'note': '摆在第二种井底里'})]),
    ('20_灰地', '石头和断木（四）：灰地', [
        ('zc_ash_start_a', '灰地的路：起头', {'up': 0.62, 'tip': 9, 'note': '左头接石板路'}), ('zc_ash_plate_a', '灰地的路：碎壳', {'up': 0.62, 'tip': 9}), ('zc_ash_bare_a', '灰地的路：露石', {'up': 0.62, 'tip': 9}), ('zc_ash_hang_a', '灰地的路：悬着的壳', {'up': 0.62, 'tip': 9}),
        ('zc_ash_rill_a', '灰地的路：冲沟', {'up': 0.62, 'tip': 9, 'note': '右头接埋上的'}), ('zc_ash_slope_a', '灰地的路：滑坡', {'up': 0.62, 'tip': 9, 'note': '两头接埋上的'}),
        ('zc_ash_bank_a', '灰坎', {'half': 1, 'up': 0.16, 'note': '路后头，左头让到画外'}),
        ('zc_ash_field_a', '路前头的灰地：有水沟的', {'half': 1, 'up': 1.1, 'tip': 16, 'note': '接在路沿往镜头这边'}), ('zc_ash_flat_a', '路前头的灰地：安静的', {'half': 1, 'up': 1.1, 'tip': 16, 'note': '接在路沿往镜头这边'}), ('zc_ash_slick_a', '路前头的灰地：黑泥多的', {'half': 1, 'up': 1.1, 'tip': 16, 'note': '接在路沿往镜头这边'})]),
    ('21_栈道和陡石阶后头的崖', '崖壁和水岸（二）：栈道后头的、陡石阶底下的', [
        ('zc_cliff_e', '栈道石层：厚板往右下斜', {'half': 1, 'up': 2.68, 'note': '8 米一段'}), ('zc_cliff_f', '栈道石层：插梁的坑多', {'half': 1, 'up': 2.71, 'note': '8 米一段'}), ('zc_cliff_u', '栈道石层：竖着裂的', {'half': 1, 'up': 3.11, 'note': '8 米一段'}),
        ('zc_cliff_v', '栈道石层：整整一块', {'half': 1, 'up': 2.93, 'note': '8 米一段'}), ('zc_cliff_w', '栈道石层：厚板压薄片', {'half': 1, 'up': 3.4, 'note': '8 米一段'}),
        ('zc_cliff_s', '往下走的石层', {'half': 1, 'up': 6.0, 'note': '配 9·11、9·12'}), ('zc_cliff_t', '顶着路的石墩', {'half': 1, 'up': 7.6, 'note': '配 9·13'}), ('zc_cliff_r', '压在头顶上的石层', {'quarter': 1, 'under': 1, 'note': '配 9·17，路面往下还有 6.6 米'}),
        ('zc_cliff_h', '石棱：往左歪', {'quarter': 1, 'up': 4.2, 'note': '人身后，雾里'}), ('zc_cliff_i', '石棱：裂成两根', {'quarter': 1, 'up': 4.2, 'note': '人身后，雾里'}), ('zc_cliff_j', '石棱：右边断两回', {'quarter': 1, 'up': 4.2, 'note': '人身后，雾里'}),
        ('zc_under_a', '石层肚子后头的崖', {'half': 1, 'up': 6.6, 'note': '16 米一段'}), ('zc_under_c', '下坡底下的崖', {'half': 1, 'up': 7.6, 'note': '配 21·6'}),
        ('zc_back_b', '雾里大崖：崩口', {'quarter': 1, 'up': 9.0, 'note': '用以前先改一处，看清单'}), ('zc_back_c', '雾里大崖：斜层', {'quarter': 1, 'up': 9.0, 'note': '用以前先改一处，看清单'}), ('zc_back_d', '雾里大崖：干瀑布', {'quarter': 1, 'up': 9.0, 'note': '用以前先改一处，看清单'}),
        ('zc_rise_a', '石阶底下：跟着路往上翘', {'half': 1, 'up': 10.6, 'note': '往右升 4 米，配 18·1、18·2'}), ('zc_rise_b', '石阶底下：三大块竖着裂', {'half': 1, 'up': 10.6, 'note': '往右升 4 米，配 18·1、18·2'}), ('zc_rise_c', '石阶底下：滚石塞住的沟', {'half': 1, 'up': 10.6, 'note': '往右升 4 米，配 18·1、18·2'}),
        ('zc_drop_a', '石阶底下：断头一级级退', {'half': 1, 'up': 14.6, 'note': '往右降 4 米，配 18·6、18·7'}), ('zc_drop_b', '石阶底下：半边滑下去了', {'half': 1, 'up': 14.6, 'note': '往右降 4 米，配 18·6、18·7'})]),
    ('22_第一章五幅画的石头', '崖壁和水岸（三）：照第一章五幅画做的，照表放，别转别翻', [
        ('zc_far_d', '远山：一折一折往右低', {'quarter': 1, 'up': 7.0, 'note': '只在远处用。崖边路、下崖的台阶'}), ('zc_far_e', '远山：断崖带碎石坡', {'quarter': 1, 'up': 7.0, 'note': '只在远处用。崖脚前一间'}), ('zc_far_f', '远山：剥皮石山', {'quarter': 1, 'up': 7.0, 'note': '只在远处用。崖脚后一间'}),
        ('zc_fall_b', '塌石后头没掉完的半面崖', {'half': 1, 'note': '跟 13·2 同一个原点'}),
        ('zc_shore_d', '岸：水啃出缺口，左截', {'half': 1, 'up': 0.52, 'note': '崖脚后一间'}), ('zc_shore_e', '岸：水啃出缺口，右截', {'half': 1, 'up': 0.52, 'note': '崖脚后一间'}), ('zc_shore_f', '岸：底下掏空的厚石头', {'half': 1, 'up': 0.56, 'note': '崖脚前一间、下崖的台阶'}),
        ('zc_shore_g', '岸：左边泥、右边碎路沿', {'half': 1, 'up': 0.49, 'note': '塌石'}),
        ('zc_toe_b', '近处黑石头：往水里栽', {'half': 1, 'note': '崖脚后一间，左角'}), ('zc_toe_c', '近处黑石头：三大块', {'half': 1, 'note': '崖脚后一间，右角'}), ('zc_toe_d', '近处黑石头：拍断了', {'half': 1, 'note': '塌石，右下角'})]),
    ('23_石板路', '路和桥（四）：石板路。路前头是水的房间，路沿往下只露三十厘米', [
        ('zc_pave_root_a', '石板路：靠外那块让根顶得翘起一角', {'up': 0.62, 'tip': 9, 'note': '沿口断开；后头该有一棵树'}), ('zc_pave_spill_a', '石板路：缺两块，露着碎石头和泥', {'up': 0.62, 'tip': 9, 'note': '沿口断开；崖脚'}), ('zc_pave_cleft_a', '石板路：当中空出半米，塞着泥和草', {'up': 0.62, 'tip': 9, 'note': '沿口断开；崖边'}),
        ('zc_pave_cut_a', '石板路：石板叫人撬走了', {'up': 0.62, 'tip': 9, 'note': '沿口断开'}), ('zc_pave_pull_a', '石板路：一块石板探出去，歪着', {'up': 0.62, 'tip': 9, 'note': '沿口断开'}), ('zc_pave_split_a', '石板路：裂缝裂到面上，右边低一拃', {'up': 0.62, 'tip': 9, 'note': '沿口断开'}),
        ('zc_pave_sag_a', '石板路：当中两块往下耷拉', {'up': 0.62, 'tip': 9, 'note': '沿口断开'}), ('zc_pave_board_a', '石板路：缺一块，搭了木板', {'up': 0.62, 'tip': 9}), ('zc_pave_brace_a', '石板路：拿树干撑着', {'up': 0.62, 'tip': 9}), ('zc_pave_flake_a', '石板路：崖上掉下来的薄石头', {'up': 0.62, 'tip': 9, 'note': '崖脚'}),
        ('zc_pave_jut_a', '石板路：挑出来的三根条石', {'up': 0.62, 'tip': 9}), ('zc_pave_two_a', '石板路：底下压着更早的路', {'up': 0.62, 'tip': 9}), ('zc_pave_pair_a', '石板路：一高一矮两个墩子', {'up': 0.62, 'tip': 9}), ('zc_pave_pier_a', '石板路：往外鼓的墙，顶了石垛', {'up': 0.62, 'tip': 9}),
        ('zc_pave_cob_a', '石板路：大圆石头垒的', {'up': 0.62, 'tip': 9, 'note': '水边'}), ('zc_pave_rope_a', '石板路：绳子勒出来的豁口', {'up': 0.62, 'tip': 9, 'note': '水边'}), ('zc_pave_shard_a', '石板路：薄石片码的', {'up': 0.62, 'tip': 9}), ('zc_pave_vein_a', '石板路：黑石头里一道白石脉', {'up': 0.62, 'tip': 9}),
        ('zc_pave_wedge_a', '石板路：沉下去又垫平', {'up': 0.62, 'tip': 9}), ('zc_pave_mass_a', '石板路：三块大方石头', {'up': 0.62, 'tip': 9, 'note': '安静的'}), ('zc_pave_one_a', '石板路：一整块长石板', {'up': 0.62, 'tip': 9, 'note': '安静的'}), ('zc_pave_crag_a', '石板路：崖顶的山石自己当路', {'up': 0.62, 'tip': 9, 'note': '底下接石层往右插的崖'}),
        ('zc_pave_sward_a', '石板路：草皮从崖边上翻过来', {'up': 0.62, 'tip': 9, 'note': '崖顶、草坡边上'})]),
    ('24_泥路', '路和桥（五）：泥路。两头都接泥路', [
        ('zc_dirt_back_a', '泥路：又接回石板路', {'up': 0.62, 'tip': 9, 'note': '左头接泥路，右头接石板路'}), ('zc_dirt_span_a', '泥路：断口上搭了木头', {'up': 0.62, 'tip': 9, 'note': '安静的'}), ('zc_dirt_root_a', '泥路：老树根横过路面', {'up': 0.62, 'tip': 9}), ('zc_dirt_rock_a', '泥路：老山石露出来', {'up': 0.62, 'tip': 9}),
        ('zc_dirt_crust_a', '泥路：石灰硬壳折下去', {'up': 0.62, 'tip': 9}), ('zc_dirt_split_a', '泥路：半边路要塌没塌', {'up': 0.62, 'tip': 9}), ('zc_dirt_wash_a', '泥路：山水冲过', {'up': 0.62, 'tip': 9}), ('zc_dirt_wall_a', '泥路：斜着插的扁石头', {'up': 0.62, 'tip': 9}), ('zc_dirt_tier_a', '泥路：外头一条旧田埂', {'up': 0.62, 'tip': 9}),
        ('zc_dirt_trunk_a', '泥路：大树埋在路沿里', {'up': 0.62, 'tip': 9}), ('zc_dirt_hump_a', '泥路：翻过一道坎，坎顶磨出石头', {'up': 0.62, 'tip': 9}), ('zc_dirt_gully_a', '泥路：一道沟把车辙咬断', {'up': 0.62, 'tip': 9}), ('zc_dirt_midden_a', '泥路：老灶塌成一片浅泥水', {'up': 0.62, 'tip': 9}),
        ('zc_dirt_rise_a', '泥路：往上的泥坡', {'up': 0.34, 'note': '往右升 1 米'}), ('zc_dirt_fall_a', '泥路：往下的泥坡', {'up': 1.34, 'note': '往右降 1 米'}), ('zc_dirt_bank_a', '泥路：草坎，踩成一级一级的', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_dirt_paddy_a', '泥路：爬三道荒田坎', {'up': 0.34, 'note': '往右升 2 米'})]),
    ('25_往上的石阶', '路和桥（六）：往上的石阶。底下斜着空的那截，拿坡或崖身接', [
        ('zc_step_still_a', '石阶：通长大石头，安静的', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_step_slate_a', '石阶：薄石片平码，最安静', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_step_trio_a', '石阶：三块整石凿的', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_step_kerb_a', '石阶：石沿土心，踩凹了', {'up': 0.34, 'note': '往右升 2 米'}),
        ('zc_step_cheek_a', '石阶：两边压着斜长石板', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_step_rest_a', '石阶：半道上有个平台', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_step_sag_a', '石阶：当中塌下去一掌', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_step_spoil_a', '石阶：拿旧城拆下来的石料垒的', {'up': 0.34, 'note': '往右升 2 米'}),
        ('zc_step_cobble_a', '石阶：河滩圆石头垒的', {'up': 0.34, 'note': '往右升 2 米，水边'}), ('zc_step_boulder_a', '石阶：半道砸下来一块大石头', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_step_heap_a', '石阶：山上滚下来的乱石堆', {'up': 0.34, 'note': '往右升 2 米'}), ('zc_step_rammed_a', '石阶：塌下来的夯土', {'up': 0.34, 'note': '往右升 2 米，踩着是土'}),
        ('zc_step_notch_a', '石阶：倒树上凿的踏步', {'up': 0.34, 'note': '往右升 2 米，踩着是木头'}), ('zc_step_grip_a', '石阶：叫老树的根抱住了', {'up': 0.34, 'note': '往右升 2 米，后头该有一棵树'}), ('zc_step_drift_a', '石阶：让泥埋了一半', {'up': 0.34, 'note': '往右升 2 米，接在泥路上头'}),
        ('zc_step_slide_a', '石阶：塌土压住里头半边', {'up': 0.34, 'note': '往右升 2 米，里头半边是土'}), ('zc_step_chain_a', '石阶：里头立着石桩，穿条铁链', {'up': 0.34, 'note': '往右升 2 米，后坡别高过链子'}), ('zc_step_plank_a', '石阶：断了几级，搭着旧门板', {'up': 0.34, 'note': '往右升 2 米，当中底下别填平'}),
        ('zc_step_hung_a', '石阶：底下掏空，透着天', {'up': 0.62, 'note': '往右升 2 米，底下让它透天'}), ('zc_step_tide_a', '石阶：一道老水线，底下磨圆了', {'up': 0.34, 'note': '往右升 2 米，水面归房间放'}), ('zc_step_float_a', '石阶：泥把石板带开了', {'up': 0.34, 'note': '往右升 1 米'}), ('zc_step_leaf_a', '石阶：天生的薄石层', {'up': 0.34, 'note': '往右升 1 米'}),
        ('zc_step_creek_a', '石阶：溪水自己走出来的', {'up': 0.34, 'note': '8 米长，往右升 2 米'}), ('zc_step_quarry_a', '石阶：采石场留下的大台阶', {'up': 0.34, 'note': '8 米长，往右升 3 米'})]),
    ('26_往下的石阶和过沟的', '路和桥（七）：往下的石阶、过沟的。底下斜着空的那截，拿坡或崖身接', [
        ('zc_step_band_a', '石阶：斜石条压着头，断成三截', {'up': 2.34, 'note': '往右降 2 米'}), ('zc_step_half_a', '石阶：靠外那半边塌了', {'up': 2.34, 'note': '往右降 2 米，塌的那边底下让开'}), ('zc_step_lean_a', '石阶：一整块山石斜搭着当路', {'up': 2.34, 'note': '往右降 2 米，底下和后头让开'}),
        ('zc_step_mule_a', '石阶：骡马踩出来的泥坎', {'up': 2.34, 'note': '往右降 2 米，两头接泥路'}), ('zc_step_shingle_a', '石阶：石板叠着像瓦，滑了', {'up': 2.34, 'note': '往右降 2 米'}), ('zc_step_twice_a', '石阶：老石阶上又铺了一层', {'up': 2.34, 'note': '往右降 2 米'}), ('zc_step_wall_a', '石阶：踩着断墙头下来', {'up': 2.34, 'note': '往右降 2 米，前头的地顺着坡埋'}),
        ('zc_step_basin_a', '石阶：五块厚石板，踩出浅窝', {'up': 1.34, 'note': '往右降 1 米'}), ('zc_step_hinge_a', '石阶：一整片路折下去', {'up': 1.34, 'note': '往右降 1 米，底下和后头让开'}), ('zc_step_saw_a', '石阶：走车马的齿坡', {'up': 1.34, 'note': '往右降 1 米'}), ('zc_step_upright_a', '石阶：石层立起来了', {'up': 1.34, 'note': '往右降 1 米'}),
        ('zc_slab_twin_a', '过沟的：石板桥，一条叫木头撞下去了', {'up': 0.9, 'note': '走得过去，平的'}), ('zc_slab_vee_a', '过沟的：断石板碰着头，浅浅的 V', {'up': 0.9, 'note': '走得过去，当中低半米'}), ('zc_beam_bare_a', '过沟的：木桥只剩两根大梁', {'up': 0.9, 'note': '走得过去，只走里头那根'}), ('zc_log_jam_a', '过沟的：大水冲下来卡住的木头', {'up': 0.9, 'note': '走得过去，走最粗那根'}),
        ('zc_hop_crag_a', '过沟的：石梁子断成四截，跳着过', {'up': 0.9, 'note': '跳着过，空当 0.5 到 0.9 米'}), ('zc_pier_stub_a', '过沟的：断石桥，剩一个石墩', {'up': 0.9, 'note': '跑着跳，空当 1.5 和 1.9 米'})]),
    ('27_水边', '路和桥（八）：路沿底下的水边。叠在路上，只露路沿往外那一截', [
        ('zc_brink_ledge_a', '水边：天生的石层', {'up': 0.34, 'tip': 14}), ('zc_brink_halves_a', '水边：裂成三瓣', {'up': 0.34, 'tip': 14}), ('zc_brink_rocks_a', '水边：滚下来的四块', {'up': 0.34, 'tip': 14}), ('zc_brink_cobble_a', '水边：大圆石头', {'up': 0.34, 'tip': 14}),
        ('zc_brink_fan_a', '水边：路基漏出来的石子', {'up': 0.34, 'tip': 14}), ('zc_brink_spur_a', '水边：挑水的石垛子', {'up': 0.34, 'tip': 14}), ('zc_brink_weir_a', '水边：拦鱼的石头', {'up': 0.34, 'tip': 14}), ('zc_brink_road_a', '水边：水里的老路', {'up': 0.34, 'tip': 14}),
        ('zc_brink_wall_a', '水边：石墙整片滑下去', {'up': 0.34, 'tip': 14}), ('zc_brink_row_a', '水边：一排石板倒了', {'up': 0.34, 'tip': 14, 'note': '别跟 17·5 同一屏'}), ('zc_brink_crib_a', '水边：散了的木笼', {'up': 0.34, 'tip': 14}), ('zc_brink_lintel_a', '水边：旧桥拆下来的', {'up': 0.34, 'tip': 14, 'note': '挨着桥'}),
        ('zc_brink_pier_a', '水边：旧桥台', {'up': 0.34, 'tip': 14, 'note': '一条街一处'}), ('zc_brink_tiles_a', '水边：倒掉的碎瓦', {'up': 0.34, 'tip': 14, 'note': '只挨着房子'}), ('zc_brink_wash_a', '水边：洗衣裳的石板', {'up': 0.34, 'tip': 14, 'note': '挨着有人家的地方'}), ('zc_brink_wrack_a', '水边：大水冲来的烂枝', {'up': 0.34, 'tip': 14}),
        ('zc_brink_clod_a', '水边：往外掰的土坎', {'up': 0.34, 'tip': 14, 'note': '接泥路最顺'}), ('zc_brink_mire_a', '水边：牛踩的烂泥', {'up': 0.34, 'tip': 14, 'note': '接泥路最顺'}), ('zc_brink_delta_a', '水边：沟水带下来的沙', {'up': 0.34, 'tip': 14}), ('zc_brink_tufa_a', '水边：石灰华浅池子', {'up': 0.34, 'tip': 14, 'note': '崖脚'}),
        ('zc_brink_silt_a', '水边：一溜淤泥，最安静', {'up': 0.34, 'tip': 14}), ('zc_brink_grit_a', '水边：石子滩', {'up': 0.34, 'tip': 14, 'note': '安静的'}), ('zc_brink_shard_a', '水边：碎石板一层搭一层', {'up': 0.34, 'tip': 14})]),
    ('28_路前头的旱地', '路和桥（九）：路前头的旱地、旱地的路脚坡。接在路沿往镜头这边', [
        ('zc_verge_calm_a', '旱地：最安静的一块', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '两块热闹的当中放它'}), ('zc_verge_path_a', '旱地：抄近道踩出来的', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '小路从右头的路脚下来'}), ('zc_verge_edge_a', '旱地：塌了的石头田埂', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '别跟 28·4 同一屏'}),
        ('zc_verge_lane_a', '旱地：矮石墙夹的牛道', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '别跟 28·3 同一屏'}), ('zc_verge_dyke_a', '旱地：老土埂', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_terrace_a', '旱地：一层一层的小梯田', {'half': 1, 'up': 1.0, 'tip': 16}),
        ('zc_verge_furrow_a', '旱地：荒了的犁沟', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_karst_a', '旱地：石灰岩地', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_yard_a', '旱地：塌了一半的晒坝', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_footing_a', '旱地：旧屋的墙脚', {'half': 1, 'up': 1.0, 'tip': 16}),
        ('zc_verge_hewn_a', '旱地：开了一半的大石头', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_block_a', '旱地：崩下来的大石头', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '最高的离路面还有半米'}), ('zc_verge_fan_a', '旱地：大水冲下来的石子滩', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '左头的路要塌过、冲过'}),
        ('zc_verge_drift_a', '旱地：涨水留下的沙', {'half': 1, 'up': 1.0, 'tip': 16, 'note': '近水的地方'}), ('zc_verge_slip_a', '旱地：滑了一块坡', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_gully_a', '旱地：雨水冲的深沟', {'half': 1, 'up': 1.25, 'tip': 16}),
        ('zc_verge_skid_a', '旱地：拖木头磨出来的槽', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_planks_a', '旱地：垫在烂泥上的跳板', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_ditch_a', '旱地：田沟和小闸口', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_rill_a', '旱地：两道小水并成一道', {'half': 1, 'up': 1.0, 'tip': 16}),
        ('zc_verge_bend_a', '旱地：小河拐弯', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_sink_a', '旱地：小水钻进石头底下', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_weir_a', '旱地：旧石堰', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_verge_steps_a', '旱地：下到塘边的石级', {'half': 1, 'up': 1.0, 'tip': 16}),
        ('zc_verge_wallow_a', '旱地：牲口踩烂的塘边', {'half': 1, 'up': 1.0, 'tip': 16}), ('zc_foot_rubble_a', '路脚坡：一堆乱石顶到路沿', {'half': 1, 'up': 1.0, 'tip': 12, 'base': 1, 'also': [('zc_verge_calm_a', [0, 0, 0])], 'note': '石板缺了、断了的底下；地是 28·1'}),
        ('zc_foot_mud_a', '路脚坡：一坡泥爬到路沿', {'half': 1, 'up': 1.0, 'tip': 12, 'base': 1, 'also': [('zc_verge_calm_a', [0, 0, 0])], 'note': '水沟口、坡口边上；地是 28·1'}), ('zc_foot_sod_a', '路脚坡：一片草皮从路沿盖下去', {'half': 1, 'up': 1.0, 'tip': 12, 'base': 1, 'also': [('zc_verge_calm_a', [0, 0, 0])], 'note': '长草的泥路边；地是 28·1'})]),
    ('29_路里头那半边', '路和桥（十）：路里头那半边，人身后那两三米。一件盖住两截路的后头', [
        ('zc_inner_still_a', '路里头：最安静的一样，隔在当中用', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用，人贴着里头走就用它'}), ('zc_inner_ledge_a', '路里头：山石露出来，凿平了当路', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用'}), ('zc_inner_cobble_a', '路里头：拿河滩上的石头补的', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用'}),
        ('zc_inner_heave_a', '路里头：树根拱起来的', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用'}), ('zc_inner_pool_a', '路里头：沉下去一块，汪着水', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用'}), ('zc_inner_silt_a', '路里头：后坡上冲下来一摊泥', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用'}),
        ('zc_inner_drain_a', '路里头：暗沟塌了盖板', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用，口子对着 17·10'}), ('zc_inner_fork_a', '路里头：岔出去一条小路', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用，一间房最多一回'}),
        ('zc_inner_bare_a', '路里头：石板叫人撬走了，撬下来的分两摞码在后头', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用'}), ('zc_inner_drop_a', '路里头：后坡上滚下来一块大石头', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用，后头真有崖有坡'}),
        ('zc_inner_push_a', '路里头：后坡往前挤，石板骑着石板', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用，后头是坡'}), ('zc_inner_void_a', '路里头：底下掏空了，塌出一个窟窿', {'half': 1, 'up': 0.44, 'tip': 20, 'note': '石板路用，一屏最多一件'}), ('zc_inner_lap_a', '路里头：后沿叫水冲塌了', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用，后头是水'}),
        ('zc_inner_kerb_a', '路里头：压着一溜大条石', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用，后头是水'}), ('zc_inner_shelf_a', '路里头：天生的石头台子', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '石板路用，后头是水'}), ('zc_inner_fade_a', '路里头：石板变泥', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '右半边放 7·18'}),
        ('zc_inner_join_a', '路里头：泥变石板', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '左半边放 24·1'}), ('zc_inner_turf_a', '路里头：草皮往路上爬', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '泥路用'}), ('zc_inner_rut_a', '路里头：岔出去的老车道', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '泥路用'}),
        ('zc_inner_stones_a', '路里头：捡出来扔在里头的石头', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '泥路用'}), ('zc_inner_seep_a', '路里头：荒田里的水漫过来', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '泥路用，后头是荒田'}), ('zc_inner_ghost_a', '路里头：早先铺的石板陷下去了', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '泥路用'}),
        ('zc_inner_cut_a', '路里头：挖路留下的土坎，塌得只剩三截', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '泥路用，后头是坡'}), ('zc_inner_gully_a', '路里头：后头下来一道水，拐两个弯', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '泥路用，后头是坡'}), ('zc_inner_spread_a', '路里头：坡上滑下来的一舌泥', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '泥路用，后头是坡'}),
        ('zc_inner_scree_a', '路里头：山上滚下来的碎石头', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '泥路用，挨着崖脚'}), ('zc_inner_slough_a', '路里头：泥岸让水啃了三口', {'half': 1, 'up': 0.18, 'tip': 20, 'note': '泥路用，后头是水'})]),
]
