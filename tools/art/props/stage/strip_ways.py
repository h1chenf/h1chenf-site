"""把石板路、泥路连成一长条，一屏接一屏地拍：看接缝、看亮暗、看有没有重样的挨在一起。
python stage/strip_ways.py 出单子的夹子
出两套单子：strip_wet_01…（路前头是水，水边上的件散着摆）、strip_dry_01…（路前头是旱地，八米一块挨着摆）。
一屏 18.6 米宽，隔 17 米拍一张。一间房里不会这么满，这是验货用的，不是摆房间的样子。
"""
import json, os, random, sys
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
# 平时的镜头里，底下让水一挡，只剩最外头那一排石板。大写的十三截路沿是断开的，小写的是直的：一屏（四截半）里至少有一截断的，直的别连着过三截（主美 12-31 定的；rag 那处断口平时的镜头里看不出来，他叫算直的，跟 patch 对调了）
STONE = 'long ROOT hang vein PATCH drum two SPLIT wall pair SILT hole slant PULL mass log BOULDER pier one CLEFT wedge mill HEAVE cob rope SAG rock brace BITE shard fall SPILL jut DOWN board rag flake CUT'.split()
MUD = 'stone rut root cobble wash log rock turf split flood wall hump wattle tier trunk slump midden span gully crust back'.split()
ROAD = [{'heave': 'zc_slab_heave'}.get(n.lower(), 'zc_pave_' + n.lower()) for n in STONE] + ['zc_dirt_' + n for n in MUD]
# 水边的件：多宽、放在几米的地方。断口跟前空着（一摆就把断口挡住了），brink_row 跟 pave_patch 都是一溜竖条，隔开一屏往上。试了几万摆挑出来的这一摆，换了 STONE 的次序要跟着挪
WET = [('slab', 3.6, 2.8), ('shard', 8, 11.93), ('tufa', 5, 23.21), ('weir', 5.6, 37.48), ('cobble', 5.2, 47.61), ('tiles', 4.8, 59.5), ('spit', 4, 69.4), ('fan', 4.4, 74.1), ('wrack', 5.4, 84.41), ('row', 4.2, 93.82), ('gap', 3.8, 98.35),
       ('halves', 4.8, 107.4), ('delta', 6, 120.22), ('crib', 4.6, 130.0), ('rocks', 4.4, 137.98), ('ledge', 4.4, 146.05), ('lintel', 5.2, 156.07), ('mire', 5.4, 162.69), ('grit', 8, 174.3), ('road', 5.2, 181.65), ('clod', 5, 191.02),
       ('spur', 4.8, 197.0), ('pier', 5.6, 205.59), ('silt', 8, 215.59), ('wash', 4, 228.3), ('wall', 4.2, 232.9)]
DRY = 'path rut terrace calm karst field sink bend drain drift weir furrow block pool lane hewn planks gully shelf wallow footing rill fan skid slip edge ditch yard steps dyke'.split()
# 路脚坡：从旱地爬上来接住路沿的三件，叠在旱地上头，一屏一处，隔的远近不一样，要有来由（主美 01-01 定的）：乱石在石板叫人撬走的底下，草皮在长草的泥路边，泥坡在水沟口边上
FEET = [('rubble', 4.8, 58.0), ('sod', 4.7, 90.3), ('mud', 4.6, 176.2)]
LONG = 4 * len(ROAD); R = random.Random(20); STEP = 17.0; N = int(LONG / STEP + 0.99)
SHOW = [4 * i for i, n in enumerate(STONE) if n.isupper()] + [4 * ROAD.index('zc_dirt_' + n) for n in ('gully', 'split', 'span')]
hide = sum(max(0.0, min(x + w / 2, s + 3.7) - max(x - w / 2, s + 0.3)) for _, w, x in WET for s in SHOW)
near = min(abs(x - 4 * ROAD.index('zc_pave_patch') - 2) for n, _, x in WET if n == 'row')
print('水边的件挡住断口', round(hide, 1), '米（一共', 4 * len(SHOW), '米）；brink_row 离 pave_patch', round(near), '米')
def road(i): return ROAD[i % len(ROAD)]
for kind in ('wet', 'dry'):
    turn = 0 if kind == 'wet' else 23                                   # 旱地那一套，路错开二十三截，换一批件挨着
    for j in range(N):
        c = 9.4 + STEP * j; row = []
        for i in range(int((c - 14) // 4), int((c + 14) // 4) + 1): row.append([road(i + turn), round(4 * i + 2 - c, 3), 0])
        if kind == 'wet': row += [['zc_brink_' + n, round(bx - c, 3), 0] for n, w, bx in WET if abs(bx - c) < 9.6 + w / 2]
        else: row += [['zc_verge_' + DRY[i % len(DRY)], round(8 * i + 4 - c, 3), 0] for i in range(int((c - 14) // 8), int((c + 14) // 8) + 1)] + [['zc_foot_' + n, round(x - c, 3), 0] for n, w, x in FEET if abs(x - c) < 9.6 + w / 2]
        name = 'strip_%s_%02d' % (kind, j + 1)
        land = {'tex': '@STOCK@/tex', 'path': False, 'bank': False, 'back': False}; land.update({'water': -0.31, 'water_z': [1.02, 18.0]} if kind == 'wet' else {'water': -0.95, 'water_z': [-60, -3]})
        json.dump({'land': land, 'bed': {'line': '-20,0 20,0', 'gaps': [], 'water': -0.95, 'x': [-20, 20], 'bare': True}, 'dress': {'back': 38, 'front': 0, 'stones': 0, 'seed': 300 + j, 'span': [-20, 20]}, 'row': row,
                   'shots': [{'name': name, 'view': 10.5, 'at': [0, 0, 0], 'hero': [round(R.uniform(-6.5, 6.5), 2), 0.1], 'wait': 6}], 'near': []}, open(f'{OUT}/{name}.json', 'w'), ensure_ascii=False)
print(len(ROAD), '截路，', LONG, '米，', N, '张；水边的件盖住', round(sum(w for _, w, _ in WET)), '米')
