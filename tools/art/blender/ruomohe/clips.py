"""《烛城》濡墨鹤 · 动作表（anim.py 读）。招式本身是 Gemini 定的（点墨 / 拖笔 / 鹤步折返 / 悬针 + 修脚失衡、斩颈处决），
这里只管“怎么动”：每一段的关键拍、节奏、哪里慢半拍、出招判定的时段。

每拍：t 秒、pose（poses.POSES 的名字，或直接一个字典）、set（在它上面改几项）、shift（整个姿势平移几米）、
      ease（从上一拍到这一拍的缓动；可以按部位给 {"pos": .., "rot": .., "*": 其余}）、
      off（这一拍各部位提前 / 推后多少秒：pos rot neck beak legF legB fx）、only（这一拍只给哪几个部位）、
      arc / spline（髋走的路）、lift / slide（脚怎么挪；倒挂时两拍都抓着梁的脚自动贴着梁挪）、label（逐帧图上标的名字）。
每段：fps、loop（循环）、move（整段放完鹤挪了几米，负 = 往前）、breath（呼吸）、shake（[(t0, t1, 幅度米)] 腿发软的抖）、
      events（[(t, 名字)]：金芒、滴墨、墨点炸开……游戏里在这一帧起特效。喙碰地、拔出来、脚蹭地的，写真碰到的那一刻，
             别抄关键拍的 t：snap、slide 这些缓动比关键拍早到好几格，墨会晚；打完包 taper 的自检会对）、
      hits（出招判定：t0..t1 秒内 part 这一段有伤害；dmg 几滴血、heavy = 架不住只能闪、id 同一招只算一次）。
防僵的规矩（用户 12-17 点评）：先蓄后发、头领身随、颈喙慢半拍、两腿不同步；任何时候两膝不往里并（内八）。
"""

REST = {}                     # 静止站姿（就是原画那个站姿）
BEAM_Z = 4.52                 # 倒挂时脚抓的挑梁（藏在檐后）
EAVE_TIP = (-0.84, 2.42)      # 倒挂时喙尖垂到的地方；急啄扎下去的 x 就是它
GRIP = ((-0.80, BEAM_Z), (-0.70, BEAM_Z))    # 急啄时两脚挪到扎点正上方抓梁

# 急啄的前半段（倒挂 → 滴墨 → 颈收进檐影、脚挪到扎点上方 → 绷住）：喙尖一直对着扎点（钉在它正上方往上提）
WINDUP = [
    dict(t=0.0, pose="xuanzhen_2"),
    dict(t=0.55, label="收颈", pose="xuanzhen_2", ease="io",
         set=dict(hips=(-0.20, 4.16), neck=[235, 215, 190, 170], stretch=1.15, beak=270,
                  ankF=(-0.62, BEAM_Z), ankB=(-0.30, BEAM_Z), pin=(EAVE_TIP[0], 3.15))),
    dict(t=1.0, label="绷", pose="xuanzhen_2", ease="io",
         set=dict(hips=(-0.24, 4.17), neck=[235, 215, 190, 170], stretch=1.1, beak=270,
                  ankF=GRIP[0], ankB=GRIP[1], pin=(EAVE_TIP[0], 3.30))),
]

CLIPS = {
    # ---------------------------------------------------------------- 待机、走、转身、受击
    # 待机：只是呼吸。身子一起一伏，颈一节一节慢慢传过去，喙最后跟；墨丝自己晃
    "idle": dict(fps=12, loop=True, breath=1.3, breath_t=2.0, neck_wave=0.025, keys=[
        dict(t=0.0, pose=REST),
        dict(t=2.0, pose=REST),
    ]),
    # 腿快撑不住（失衡快满了）：腿一帧一帧地抖，喘得快
    "idle_shaky": dict(fps=12, loop=True, breath=0.8, breath_t=1.0, shake=[(0.0, 1.0, 0.026)], keys=[
        dict(t=0.0, pose=REST, set=dict(hips=(-0.11, 1.80))),
        dict(t=1.0, pose=REST, set=dict(hips=(-0.11, 1.80))),
    ]),
    # 踱步：一步 0.54 米、0.75 秒，高抬腿；头像鹭鸶那样稳在空中、一顿一顿往前送（喙尖钉住，颈自己伸缩）
    "walk": dict(fps=12, loop=True, move=-1.072, neck_wave=0.02, keys=[
        dict(t=0.0, label="踩", pose=REST, spline=True, ease="lin",
             set=dict(hips=(-0.12, 1.84), torso=96, pin=(-1.615, 2.80))),
        dict(t=0.5, pose=REST, only=("neck", "beak"), ease="lin", set=dict(pin=(-1.715, 2.80), beak=189)),
        dict(t=0.375, label="过腿", pose=REST, spline=True, ease="lin", only=("pos", "rot", "legF", "legB", "fx"),
             set=dict(hips=(-0.388, 1.89), torso=97, ankB=(-0.30, 0.52), footB=60, bendB=-1)),
        dict(t=0.75, label="踩", pose=REST, spline=True, ease={"neck": "io", "beak": "io", "*": "lin"},
             set=dict(hips=(-0.656, 1.84), torso=96, ankB=(-0.798, 0.08), pin=(-2.151, 2.80))),
        dict(t=1.25, pose=REST, only=("neck", "beak"), ease="lin", set=dict(pin=(-2.251, 2.80), beak=189)),
        dict(t=1.125, label="过腿", pose=REST, spline=True, ease="lin", only=("pos", "rot", "legF", "legB", "fx"),
             set=dict(hips=(-0.924, 1.89), torso=97, ankB=(-0.798, 0.08), ankF=(-0.84, 0.52), footF=60, bendF=-1)),
        dict(t=1.5, label="踩", pose=REST, spline=True, ease={"neck": "io", "beak": "io", "*": "lin"},
             set=dict(hips=(-1.192, 1.84), torso=96, ankF=(-1.334, 0.08), ankB=(-0.798, 0.08), pin=(-2.687, 2.80))),
    ]),
    # 转身：先往下一坐（蓄），身子在原地拧过去（侧—正—侧），再站直；放完游戏里把鹤左右翻过来
    "turn": dict(fps=12, neck_wave=0.03, keys=[
        dict(t=0.0, pose=REST),
        dict(t=0.17, label="坐", pose=REST, set=dict(hips=(-0.12, 1.74), torso=98, stretch=0.92, yaw=40), ease="io"),
        dict(t=0.42, label="拧", pose=REST, set=dict(hips=(-0.12, 1.77), torso=95, stretch=0.95, yaw=150), ease="io",
             off=dict(neck=0.04, beak=0.06)),
        dict(t=0.58, label="站", pose=REST, set=dict(yaw=180), ease="io", off=dict(neck=0.04, beak=0.06)),
    ]),
    # 挨刀：身子往后一缩、颈往后一甩，喙一扬；然后回来（带一点回弹）
    "hit": dict(fps=12, neck_wave=0.03, keys=[
        dict(t=0.0, pose=REST),
        dict(t=0.083, label="缩", pose=REST, ease="snap",
             set=dict(hips=(-0.07, 1.82), torso=87, neck=[124, 106, 106, 108], beak=182)),
        dict(t=0.42, pose=REST, ease="back_s", off=dict(neck=0.04, beak=0.06)),
    ]),

    # ---------------------------------------------------------------- 点墨
    # 起手先“看”一下（头微抬），再缩成 Z；Z 一成形喙尖亮金芒，蓄 0.33 秒（这段能看到、能架）；
    # 两帧刺出（第一帧就到九成），颈冲过头一点再回；收颈慢，是破绽；最后两脚收回原地
    "dianmo": dict(fps=12, neck_wave=0.025, keys=[
        dict(t=0.0, pose=REST),
        dict(t=0.25, label="看", pose=REST, ease="io",
             set=dict(hips=(-0.10, 1.89), torso=90, neck=[118, 100, 100, 104], beak=186)),
        dict(t=0.75, label="缩成Z", pose="dianmo_1", ease="io", off=dict(beak=-0.05, neck=0.04)),
        dict(t=1.083, label="蓄满", pose="dianmo_1", ease="io",
             set=dict(hips=(0.18, 0.88), neck=[36, 36, 36, 36], stretch=1.95)),
        dict(t=1.25, label="刺", pose="dianmo_2", ease="snap", set=dict(stretch=2.45),
             lift={"F": 0.08, "B": 0.0}, off=dict(beak=-0.02, legB=0.04)),
        dict(t=1.417, label="停", pose="dianmo_2", ease="io"),
        dict(t=1.75, label="收颈", pose="dianmo_2", ease="io", off=dict(neck=0.05, beak=0.07),
             set=dict(hips=(-0.15, 1.60), torso=118, neck=[150, 122, 106, 100], stretch=1.2, beak=186, wind=0)),
        dict(t=2.25, label="站回", pose=REST, ease="io", lift={"F": 0.14, "B": 0.0},
             off=dict(legB=-0.12, neck=0.05, beak=0.08)),
    ], events=[(0.75, "glint")],
        hits=[dict(t0=1.12, t1=1.42, part="thrust", dmg=1, heavy=False, id="dianmo")]),
    # 点墨被架住：喙被磕下去斜插进地（钉住），卡着拔三下，第三下拔出来带起一蓬墨，往后一仰再站回
    "dianmo_stuck": dict(fps=12, neck_wave=0.03, keys=[
        dict(t=0.0, pose="dianmo_2"),
        dict(t=0.167, label="插地", pose="dianmo_3", ease="in", set=dict(pin=(-2.42, -0.06))),
        dict(t=0.33, label="震", pose="dianmo_3", ease="out", set=dict(hips=(-0.36, 1.26), torso=193, pin=(-2.42, -0.06))),
        dict(t=0.58, label="拔", pose="dianmo_3", ease="io", set=dict(hips=(-0.20, 1.38), torso=201, beak=231, pin=(-2.42, -0.06))),
        dict(t=0.75, pose="dianmo_3", ease="io", set=dict(hips=(-0.38, 1.22), pin=(-2.42, -0.06))),
        dict(t=0.96, label="拔", pose="dianmo_3", ease="io", set=dict(hips=(-0.14, 1.44), torso=205, beak=229, pin=(-2.42, -0.06))),
        dict(t=1.12, pose="dianmo_3", ease="io", set=dict(hips=(-0.36, 1.24), pin=(-2.42, -0.06))),
        dict(t=1.33, label="猛拔", pose="dianmo_3", ease="io", set=dict(hips=(-0.02, 1.54), torso=212, beak=226, pin=(-2.42, -0.06))),
        dict(t=1.42, label="拔出", pose="dianmo_3", ease="snap",
             set=dict(hips=(-0.02, 1.56), torso=116, neck=[150, 130, 116, 106], stretch=1.4, beak=170, wind=-20)),
        dict(t=1.75, label="仰", pose="dianmo_3", ease="io", off=dict(neck=0.04, beak=0.06),
             set=dict(hips=(-0.06, 1.70), torso=100, neck=[126, 106, 100, 102], stretch=1.0, beak=190, wind=0)),
        dict(t=2.25, label="站回", pose=REST, ease="io", lift={"F": 0.14, "B": 0.0}, off=dict(legB=-0.12)),
    ], events=[(0.167, "stuck"), (1.32, "pop")]),

    # ---------------------------------------------------------------- 拖笔
    # 低头蘸水（喙先下去）→ 抬一下、两脚撑开（蓄）→ 一下压低成横扫的架子 → 贴地滑 1.4 米，喙尖贴着地拖（钉在地面高度）
    # → 滑停，两脚往中间收、起身，最后扬喙甩水（喙最晚到）
    "tuobi": dict(fps=12, neck_wave=0.025, move=-1.48, keys=[
        dict(t=0.0, pose=REST),
        dict(t=0.5, label="蘸水", pose="tuobi_1", ease="io", off=dict(beak=-0.06, neck=-0.03)),
        dict(t=0.75, pose="tuobi_1", ease="io", set=dict(hips=(-0.18, 1.47), beak=258)),
        dict(t=0.96, label="抬", pose="tuobi_1", ease="io",
             set=dict(hips=(0.0, 1.60), torso=150, neck=[200, 215, 225, 230], stretch=1.4, beak=215,
                      ankF=(-0.45, 0.08), ankB=(0.40, 0.08)), lift={"F": 0.12, "B": 0.0}),
        dict(t=1.12, label="压低", pose="tuobi_2", ease="in", set=dict(pin=(-2.90, 0.10)), slide=True),
        dict(t=1.62, label="横扫", pose="tuobi_2", ease="out", shift=-1.4, set=dict(pin=(-2.90, 0.10)), slide=True),
        dict(t=1.96, label="起身", pose="tuobi_3", ease="io", shift=-0.375, lift={"B": 0.25, "F": 0.0},
             off=dict(legB=-0.05, neck=0.06, beak=0.10)),
        dict(t=2.3, label="甩水", pose="tuobi_3", ease="out", shift=-0.375, set=dict(beak=148, neck=[108, 100, 94, 90])),
        dict(t=2.9, label="站回", pose=REST, ease="io", shift=-1.48, off=dict(neck=0.05, beak=0.08)),
    ], events=[(0.5, "dip"), (1.12, "trail_on"), (1.62, "trail_off"), (2.25, "flick")],
        hits=[dict(t0=1.08, t1=1.66, part="beak_low", dmg=1, heavy=True, id="tuobi")]),

    # ---------------------------------------------------------------- 鹤步折返
    # 重心挪到后腿、前腿收起（蓄）→ 踢 → 收 → 再踢（更高）→ 落脚 → 两脚贴地往后滑开、低头盯人
    # → 扬颈（头往后上方拉，喙先瞄好 45°）→ 两帧扎下去「落墨」，喙尖钉在地里顿一下，墨点炸开 → 拔起、站回
    "hebu": dict(fps=12, neck_wave=0.025, keys=[
        dict(t=0.0, pose=REST),
        dict(t=0.17, label="收腿", pose=REST, ease="io",
             set=dict(hips=(0.12, 1.87), torso=84, neck=[112, 98, 98, 100], beak=182, ankF=(-0.30, 0.70), footF=40,
                      ankB=(0.20, 0.08)), lift={"B": 0.0}),
        dict(t=0.29, label="踢", pose="hebu_1", ease="snap", off=dict(neck=0.04, beak=0.06)),
        dict(t=0.46, label="收", pose="hebu_1", ease="io", set=dict(hips=(0.12, 1.85), torso=80, ankF=(-0.45, 0.85), footF=35)),
        dict(t=0.58, label="再踢", pose="hebu_1", ease="snap", set=dict(ankF=(-1.55, 1.25), torso=70), off=dict(neck=0.04, beak=0.06)),
        dict(t=0.79, label="落脚", pose="hebu_1", ease="io",
             set=dict(hips=(0.10, 1.78), torso=95, ankF=(-0.15, 0.08), footF=0, neck=[130, 140, 150, 160], stretch=1.1, beak=192)),
        dict(t=1.12, label="倒滑", pose="hebu_2", ease="out", slide=True),
        dict(t=1.55, label="扬颈", pose="hebu_2", ease="io", off=dict(beak=-0.06),
             set=dict(hips=(0.66, 1.62), torso=108, neck=[95, 70, 55, 45], stretch=1.5, beak=230, wind=0)),
        dict(t=1.72, label="蓄", pose="hebu_2", ease="io",
             set=dict(hips=(0.70, 1.64), torso=106, neck=[92, 66, 50, 40], stretch=1.55, beak=228, wind=0)),
        dict(t=1.89, label="落墨", pose="hebu_3", ease="snap", set=dict(pin=(-2.49, 0.0)), lift={"F": 0.10, "B": 0.0}),
        dict(t=2.1, label="顿", pose="hebu_3", ease="io", set=dict(hips=(-0.27, 1.27), pin=(-2.49, 0.0))),
        dict(t=2.45, label="拔起", pose="hebu_3", ease="io", off=dict(neck=0.05, beak=0.07),
             set=dict(hips=(-0.10, 1.60), torso=125, neck=[150, 130, 115, 105], stretch=1.4, beak=190, wind=0)),
        dict(t=2.95, label="站回", pose=REST, ease="io", lift={"F": 0.12, "B": 0.0}, off=dict(legB=-0.1)),
    ], events=[(0.29, "kick"), (0.58, "kick"), (0.767, "slide"), (1.05, "slide_off"), (1.80, "burst")],
        hits=[dict(t0=0.22, t1=0.36, part="footF", dmg=1, heavy=True, id="kick1"),     # 不亮金芒的都架不住（金芒 = 能架）
              dict(t0=0.52, t1=0.66, part="footF", dmg=1, heavy=True, id="kick2"),
              dict(t0=1.80, t1=2.12, part="beak", dmg=2, heavy=True, id="luomo"),
              dict(t0=1.89, t1=2.05, part="burst", dmg=1, heavy=True, id="luomo_burst")]),

    # ---------------------------------------------------------------- 悬针（半血二阶段）
    # 上檐：站定 → 蓄力（眼睛先到：喙先抬起来指檐口，身子再沉）→ 蹬地（爆发）→ 空中翻身（越来越慢到顶）
    #       → 勾檐（颈和喙晚到，甩出去）→ 回荡落成倒挂
    "xuanzhen_up": dict(fps=12, neck_wave=0.025, keys=[
        dict(t=0.00, label="站定", pose="xuanzhen_0"),
        dict(t=0.50, label="蓄力", pose="xuanzhen_1a", ease="io", off=dict(beak=-0.14, neck=-0.08)),
        dict(t=0.667, label="沉到底", pose="xuanzhen_1a", ease="io", set=dict(hips=(0.36, 1.32))),
        dict(t=0.75, label="蹬地", pose="xuanzhen_1b", ease="snap", off=dict(beak=-0.02, legF=0.02, legB=0.03), spline=True),
        # 往上冲：身子还没翻，腿往后下拖，头先往前探（领着翻）
        dict(t=0.917, label="往上冲", pose="xuanzhen_1b", spline=True, ease={"pos": "out", "rot": "in", "*": "io"},
             set=dict(hips=(0.06, 2.72), torso=130, neck=[122, 128, 135, 142], stretch=1.45, beak=140,
                      ankF=(0.36, 1.47), ankB=(0.58, 1.10), footF=40, footB=30)),
        dict(t=1.167, label="翻身", pose="xuanzhen_1c", ease={"pos": "out", "rot": "io", "*": "io"},
             off=dict(neck=0.03, beak=0.05, legF=0.02, legB=0.05), spline=True),
        dict(t=1.25, pose="xuanzhen_1c", only=("legF",), ease="io", set=dict(hips=(-0.20, 3.73), ankF=(0.0, 4.42), bendF=0.0)),
        dict(t=1.333, label="勾檐", pose="xuanzhen_1d", ease="io", off=dict(neck=0.06, beak=0.10), spline=True),
        # 勾住后颈和喙像钟摆回荡一下：往左过头一点，再垂直
        dict(t=1.583, label="回荡", pose="xuanzhen_2", ease="io", set=dict(neck=[256, 259, 263, 266], beak=262), off=dict(neck=0.04, beak=0.07)),
        dict(t=1.833, label="停稳", pose="xuanzhen_2", ease="io", off=dict(neck=0.03, beak=0.05)),
        dict(t=2.083, label="倒挂", pose="xuanzhen_2"),
    ]),
    # 倒挂：身子藏在檐影里，只垂下颈和喙，像钟摆一样很慢地晃
    "hang": dict(fps=12, loop=True, neck_wave=0.06, keys=[
        dict(t=0.0, pose="xuanzhen_2", set=dict(neck=[264, 268.5, 273, 274], beak=274)),
        dict(t=1.0, pose="xuanzhen_2", set=dict(neck=[260, 263.5, 267, 266], beak=266)),
        dict(t=2.0, pose="xuanzhen_2", set=dict(neck=[264, 268.5, 273, 274], beak=274)),
    ]),
    # 倒挂着沿梁挪（往前 / 往后 0.8 米）：脚一前一后在梁上倒腾，垂着的颈落在后面、停下时荡过头
    "hang_fwd": dict(fps=12, neck_wave=0.05, move=-0.8, keys=[
        dict(t=0.0, pose="xuanzhen_2"),
        dict(t=0.375, label="挪", pose="xuanzhen_2", shift=-0.4, ease="io",
             set=dict(neck=[272, 277, 281, 282], beak=283, ankF=(-0.70, BEAM_Z), ankB=(0.50, BEAM_Z))),
        dict(t=0.75, label="停", pose="xuanzhen_2", shift=-0.8, ease="io", off=dict(legB=-0.08),
             set=dict(neck=[266, 268, 268, 267], beak=266, ankF=(-0.30, BEAM_Z))),
    ]),
    "hang_back": dict(fps=12, neck_wave=0.05, move=0.8, keys=[
        dict(t=0.0, pose="xuanzhen_2"),
        dict(t=0.375, label="挪", pose="xuanzhen_2", shift=0.4, ease="io",
             set=dict(neck=[252, 255, 259, 258], beak=257, ankB=(0.50, BEAM_Z), ankF=(-0.70, BEAM_Z))),
        dict(t=0.75, label="停", pose="xuanzhen_2", shift=0.8, ease="io", off=dict(legF=-0.08),
             set=dict(neck=[264, 270, 273, 273], beak=274, ankB=(0.10, BEAM_Z))),
    ]),
    # 急啄：先从喙尖滴一滴墨（落点预告，0.7 秒落地）→ 颈往上收进檐影（蓄）→ 落地后 0.4 秒，腿一松颈一拉成一根竖针扎下
    # → 扎在地里顿一下 → 收回倒挂
    "strike": dict(fps=12, neck_wave=0.03, keys=WINDUP + [
        dict(t=1.18, label="啄", pose="xuanzhen_3", ease="snap",
             set=dict(hips=(-0.84, 2.86), ankF=GRIP[0], ankB=GRIP[1], pin=(EAVE_TIP[0], -0.03))),
        dict(t=1.33, label="扎", pose="xuanzhen_3", ease="io",
             set=dict(hips=(-0.84, 2.90), ankF=GRIP[0], ankB=GRIP[1], pin=(EAVE_TIP[0], -0.03))),
        dict(t=1.75, label="收", pose="xuanzhen_2", ease="io", off=dict(neck=0.05, beak=0.07),
             set=dict(neck=[250, 252, 258, 264], stretch=1.4, beak=268)),
        dict(t=2.0, pose="xuanzhen_2", ease="io"),
    ], events=[(0.083, "drop"), (1.10, "strike")],
        hits=[dict(t0=1.10, t1=1.40, part="beak", dmg=2, heavy=True, id="xuanzhen")]),
    # 第三下：同样扎下去，但拔不出来——往上一挣，换成卡住挣扎的架子（一脚勾梁、一腿乱蹬）
    "stuck": dict(fps=12, neck_wave=0.03, keys=WINDUP + [
        dict(t=1.18, label="啄", pose="xuanzhen_3", ease="snap",
             set=dict(hips=(-0.84, 2.86), ankF=GRIP[0], ankB=GRIP[1], pin=(EAVE_TIP[0], -0.05))),
        dict(t=1.42, label="拔不出", pose="xuanzhen_3", ease="io",
             set=dict(hips=(-0.80, 3.00), ankF=GRIP[0], ankB=GRIP[1], pin=(EAVE_TIP[0], -0.05))),
        dict(t=1.75, label="卡住", pose="xuanzhen_4", ease="io", set=dict(pin=(EAVE_TIP[0], -0.05))),
    ], events=[(0.083, "drop"), (1.10, "strike"), (1.42, "stuck")],
        hits=[dict(t0=1.10, t1=1.40, part="beak", dmg=2, heavy=True, id="xuanzhen")]),
    # 卡住挣扎（循环 = 大输出窗口）：往上挣两下，乱蹬的那条腿一收一蹬，喙尖一直钉在石里
    "struggle": dict(fps=12, loop=True, neck_wave=0.03, keys=[
        dict(t=0.0, pose="xuanzhen_4", set=dict(pin=(EAVE_TIP[0], -0.05))),
        dict(t=0.375, label="挣", pose="xuanzhen_4", ease="io",
             set=dict(hips=(-0.36, 3.08), torso=246, ankB=(0.30, 3.70), footB=95, pin=(EAVE_TIP[0], -0.05))),
        dict(t=0.75, pose="xuanzhen_4", ease="io",
             set=dict(hips=(-0.50, 2.72), ankB=(0.85, 2.95), footB=40, pin=(EAVE_TIP[0], -0.05))),
        dict(t=1.125, label="挣", pose="xuanzhen_4", ease="io",
             set=dict(hips=(-0.34, 3.04), torso=248, ankB=(0.45, 3.60), footB=85, pin=(EAVE_TIP[0], -0.05))),
        dict(t=1.5, pose="xuanzhen_4", ease="io", set=dict(pin=(EAVE_TIP[0], -0.05))),
    ]),
    # 拔出、落地：猛一拔（墨蓬起来）→ 颈弹起、身子往上荡 → 松脚，头往前上方甩、两腿往下摆（空中翻正）→ 落地蹲一下缓冲 → 站起
    "free": dict(fps=12, neck_wave=0.03, move=-0.53, keys=[
        dict(t=0.0, pose="xuanzhen_4", set=dict(pin=(EAVE_TIP[0], -0.05))),
        dict(t=0.17, label="猛拔", pose="xuanzhen_4", ease="io",
             set=dict(hips=(-0.36, 3.10), torso=245, ankB=(0.10, BEAM_Z), footB=160, pin=(EAVE_TIP[0], -0.05))),
        dict(t=0.33, label="弹起", pose="xuanzhen_4", ease="snap",
             set=dict(hips=(-0.30, 3.30), torso=222, neck=[250, 236, 216, 200], stretch=1.6, beak=250, ankB=(0.10, BEAM_Z))),
        dict(t=0.5, label="松脚", pose="xuanzhen_4", ease="io",
             set=dict(hips=(-0.42, 2.95), torso=196, neck=[205, 190, 176, 165], stretch=1.4, beak=215,
                      ankF=(0.25, 3.85), ankB=(0.55, 3.55), footF=60, footB=70, rag=0.8, wind=-15)),
        dict(t=0.79, label="翻正", pose=REST, ease="in",
             set=dict(hips=(-0.50, 2.25), torso=128, neck=[150, 140, 130, 120], stretch=1.3, beak=200,
                      ankF=(-0.40, 0.75), ankB=(0.0, 0.85), footF=-30, footB=-20, rag=0.6, wind=-10)),
        dict(t=1.0, label="落地", pose=REST, ease="in", off=dict(legB=0.04),
             set=dict(hips=(-0.55, 1.20), torso=120, neck=[140, 125, 115, 110], stretch=1.1, beak=192,
                      ankF=(-0.80, 0.08), ankB=(-0.25, 0.08), bendB=-1)),
        dict(t=1.17, label="缓冲", pose=REST, ease="out", off=dict(neck=0.04, beak=0.06),
             set=dict(hips=(-0.52, 1.05), torso=116, neck=[160, 140, 128, 118], stretch=1.1, beak=200,
                      ankF=(-0.80, 0.08), ankB=(-0.25, 0.08), bendB=-1)),
        dict(t=1.67, label="站起", pose=REST, ease="io", shift=-0.53, off=dict(neck=0.08, beak=0.1)),
    ], events=[(0.17, "pop"), (1.0, "land")]),

    # ---------------------------------------------------------------- 修脚失衡、处决
    # 跪折：先腿一软（头反而一抬）→ 两腿像断伞骨往两边折下去（越来越快）→ 触底弹一下 → 头最后垂到面前
    "kneel": dict(fps=12, neck_wave=0.03, keys=[
        dict(t=0.0, pose=REST),
        dict(t=0.12, label="腿软", pose=REST, ease="io", set=dict(hips=(-0.10, 1.70), torso=98, neck=[122, 104, 100, 104], beak=182)),
        dict(t=0.42, label="跪折", pose="shiheng_1", ease="in", slide=True, off=dict(neck=0.06, beak=0.10)),
        dict(t=0.55, label="弹", pose="shiheng_1", ease="out", set=dict(hips=(0.05, 0.63), torso=147)),
        dict(t=0.75, pose="shiheng_1", ease="io", off=dict(neck=0.04, beak=0.06)),
    ], events=[(0.42, "kneel")]),
    # 跪着喘（重击窗口）：大口喘、腿抖
    "kneel_hold": dict(fps=12, loop=True, breath=2.0, breath_t=1.5, shake=[(0.0, 1.5, 0.008)], keys=[
        dict(t=0.0, pose="shiheng_1", set=dict(beak=209)),
        dict(t=1.5, pose="shiheng_1", set=dict(beak=209)),
    ]),
    # 起身：后脚先收、撑；再收前脚、站起；颈和喙最后才抬起来
    "getup": dict(fps=12, neck_wave=0.03, keys=[
        dict(t=0.0, pose="shiheng_1"),
        dict(t=0.33, label="撑", pose="shiheng_1", ease="io", lift={"B": 0.15},
             set=dict(hips=(0.0, 0.85), torso=135, neck=[180, 195, 205, 215], beak=205, ankB=(0.60, 0.08))),
        dict(t=0.62, label="起", pose=REST, ease="io", lift={"F": 0.12, "B": 0.0},
             set=dict(hips=(-0.08, 1.45), torso=110, neck=[150, 130, 120, 115], stretch=1.1, beak=195,
                      ankF=(-0.40, 0.08), ankB=(0.45, 0.08), bendB=-1)),
        dict(t=1.0, label="站", pose=REST, ease="io", lift={"F": 0.0, "B": 0.0}, off=dict(neck=0.08, beak=0.10, legB=0.04)),
    ]),
    # 斩颈 / 死：颈一抽 → 软下来砸到地上（喙平躺）→ 弹一下 → 身子塌下去、两腿再往两边滑；之后游戏里化成墨
    "death": dict(fps=12, neck_wave=0.04, keys=[
        dict(t=0.0, pose="shiheng_1"),
        dict(t=0.083, label="斩", pose="shiheng_1", ease="snap",
             set=dict(hips=(0.05, 0.62), torso=142, neck=[150, 138, 130, 124], stretch=1.3, beak=158)),
        dict(t=0.33, label="一抽", pose="shiheng_1", ease="out",
             set=dict(hips=(0.05, 0.64), torso=140, neck=[146, 134, 126, 120], stretch=1.3, beak=150)),
        dict(t=0.62, label="颈落", pose="shiheng_1", ease="in",
             set=dict(neck=[238, 254, 266, 272], stretch=1.4, beak=196, pin=(-1.85, 0.03))),
        dict(t=0.75, pose="shiheng_1", ease="out",
             set=dict(neck=[234, 250, 262, 268], stretch=1.4, beak=194, pin=(-1.85, 0.13))),
        dict(t=0.9, pose="shiheng_1", ease="in",
             set=dict(neck=[238, 254, 266, 272], stretch=1.4, beak=196, pin=(-1.85, 0.03))),
        dict(t=1.4, label="塌", pose="shiheng_1", ease="in", slide=True,
             set=dict(hips=(0.17, 0.46), torso=164, neck=[244, 258, 268, 272], stretch=1.3, beak=195,
                      ankF=(-1.02, 0.08), ankB=(1.48, 0.08), rag=0.4, pin=(-1.85, 0.03))),
        dict(t=1.55, pose="shiheng_1", ease="out", slide=True,
             set=dict(hips=(0.17, 0.49), torso=163, neck=[244, 258, 268, 272], stretch=1.3, beak=195,
                      ankF=(-1.02, 0.08), ankB=(1.48, 0.08), rag=0.4, pin=(-1.85, 0.03))),
        dict(t=1.92, label="不动", pose="shiheng_1", ease="io", slide=True,
             set=dict(hips=(0.17, 0.47), torso=164, neck=[244, 258, 268, 272], stretch=1.3, beak=195,
                      ankF=(-1.02, 0.08), ankB=(1.48, 0.08), rag=0.4, pin=(-1.85, 0.03))),
    ], events=[(0.083, "cut"), (0.62, "neck_down")]),
}

# 逐帧图分组（给用户看）：每组一张图
SHEETS = [
    ("待机、踱步、转身、挨刀", ["idle", "walk", "turn", "hit", "idle_shaky"]),
    ("点墨", ["dianmo", "dianmo_stuck"]),
    ("拖笔", ["tuobi"]),
    ("鹤步折返", ["hebu"]),
    ("悬针", ["xuanzhen_up", "hang", "hang_fwd", "strike", "stuck", "struggle", "free"]),
    ("修脚失衡、处决", ["kneel", "kneel_hold", "getup", "death"]),
]

# 逐帧图上每段的名字和一句话说明
INFO = {
    "idle": ("待机（循环）", "只有呼吸：身子一起一伏，颈一节一节传上去，喙最后跟；墨丝自己晃"),
    "idle_shaky": ("腿发抖（失衡快满了，循环）", "不加条：腿一帧一帧地抖、喘得快，就是快跪了"),
    "walk": ("踱步（循环，一圈走 1.07 米）", "高抬腿，抬起的腿膝往后折（不和撑地的腿并膝）；头稳在空中、一顿一顿往前送"),
    "turn": ("转身", "先往下一坐，身子在原地拧过去，再站直；放完游戏里把鹤左右翻过来"),
    "hit": ("挨刀", "身子一缩、颈往后一甩、喙一扬，再回来"),
    "dianmo": ("点墨", "先看一眼 → 缩成 Z（喙尖亮金芒，这段能架）→ 两帧刺出 3 米 → 收颈慢（破绽）→ 脚收回原地"),
    "dianmo_stuck": ("点墨被架住 · 卡地", "喙被磕下去斜插进地，拔三下才拔出（约 1.2 秒），带起一蓬墨，往后一仰再站回"),
    "tuobi": ("拖笔（整段往前 1.5 米）", "低头蘸水 → 抬一下、两脚撑开 → 压低贴地滑 1.4 米，喙尖贴着地拖（只能跳）→ 起身、扬喙甩水"),
    "hebu": ("鹤步折返", "重心挪到后腿 → 踢、收、再踢（更高）→ 往后滑开、低头盯人 → 扬颈瞄好 45° → 两帧扎下「落墨」，顿一下 → 拔起"),
    "xuanzhen_up": ("悬针 · 上檐（半血二阶段开场）", "慢蓄、快蹬、顶上一顿、勾住回荡；翻身时收着的那条腿膝转出画面，不和另一条并膝"),
    "hang": ("倒挂（循环）", "身子藏在檐影里，只垂颈和喙，像钟摆一样很慢地晃"),
    "hang_fwd": ("倒挂挪步（往前 0.8 米；往后那段一样）", "两脚在梁上一前一后倒腾，垂着的颈落在后面、停下时荡过头"),
    "strike": ("急啄（一下）", "喙尖先滴一滴墨（0.7 秒落地 = 落点）→ 颈收进檐影、脚挪到落点正上方 → 落地后 0.4 秒竖针扎下 → 顿一下收回"),
    "stuck": ("第三下卡住", "同样扎下去，拔不出来：往上一挣，换成一脚勾梁、一腿乱蹬的架子"),
    "struggle": ("卡住挣扎（循环，大输出窗口）", "往上挣两下，乱蹬的腿一收一蹬，喙尖一直钉在石里"),
    "free": ("拔出、落地（落在前面 0.5 米）", "猛一拔（墨蓬起来）→ 颈弹起 → 松脚，头往前上方甩、腿往下摆，空中翻正 → 落地蹲一下 → 站起"),
    "kneel": ("失衡 · 跪折", "先腿一软（头反而一抬）→ 两腿像断伞骨往两边折下去，越来越快 → 触底弹一下 → 头最后垂到面前"),
    "kneel_hold": ("跪着喘（循环，重击窗口）", "大口喘、腿抖；头在主角刀的高度"),
    "getup": ("起身", "后脚先收、撑；再收前脚站起；颈和喙最后才抬起来"),
    "death": ("斩颈 · 倒下", "刀过颈的一下头往上一抽 → 颈软下来砸到地上、弹一下，喙平躺 → 身子塌下去；之后游戏里化成墨"),
}
