"""把石板路、泥路连成一长条，一屏接一屏地拍：看接缝、看亮暗、看有没有重样的挨在一起。
python stage/strip_ways.py 出单子的夹子
出两套单子：strip_wet_01…（路前头是水，水边上的件散着摆）、strip_dry_01…（路前头是旱地，八米一块挨着摆）。
一屏 18.6 米宽，隔 17 米拍一张。一间房里不会这么满，这是验货用的，不是摆房间的样子。
"""
import json, os, random, sys
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
# 平时的镜头里，底下让水一挡，只剩最外头那一排石板。大写的十四截路沿是断开的，小写的是直的：一屏（四截半）里至少有一截断的，直的别连着过三截（主美 12-31 定的）
STONE = 'long ROOT hang vein RAG drum two SPLIT wall pair SILT hole slant PULL mass log BOULDER pier one CLEFT wedge mill HEAVE cob rope SAG rock brace BITE shard fall SPILL jut DOWN board PATCH flake CUT'.split()
MUD = 'stone rut root cobble wash log rock turf split flood wall hump wattle tier trunk slump midden span gully crust back'.split()
ROAD = [{'heave': 'zc_slab_heave'}.get(n.lower(), 'zc_pave_' + n.lower()) for n in STONE] + ['zc_dirt_' + n for n in MUD]
APART = [('zc_brink_row', 'zc_pave_patch')]                             # 都是一溜竖条，别放在同一屏
WET = [('rocks', 4.4), ('silt', 8), ('wall', 4.2), ('weir', 5.6), ('gap', 3.8), ('tiles', 4.8), ('row', 4.2), ('grit', 8), ('pier', 5.6), ('spit', 4), ('clod', 5), ('lintel', 5.2), ('shard', 8), ('fan', 4.4), ('wash', 4), ('spur', 4.8),
       ('mire', 5.4), ('slab', 3.6), ('crib', 4.6), ('delta', 6), ('road', 5.2), ('halves', 4.8), ('cobble', 5.2), ('ledge', 4.4), ('wrack', 5.4), ('tufa', 5)]
DRY = 'path rut terrace calm karst field sink bend drain drift weir furrow block pool lane hewn edge gully shelf wallow footing rill fan skid slip planks ditch yard steps dyke'.split()
LONG = 4 * len(ROAD); R = random.Random(20); STEP = 17.0; N = int(LONG / STEP + 0.99)
spare = LONG - 4 - sum(w for _, w in WET); share = [R.uniform(0.35, 1.0) for _ in WET]; k = spare / sum(share)
while True:
    x = 2.0; brink = []
    for (n, w), q in zip(WET, share): x += q * k * 0.5; brink.append(['zc_brink_' + n, x + w / 2, w]); x += w + q * k * 0.5
    if all(abs(bx - 4 * ROAD.index(b) - 2) > 16 for a, b in APART for n, bx, _ in brink if n == a): break
    R.shuffle(WET); share = [R.uniform(0.35, 1.0) for _ in WET]; k = spare / sum(share)
def road(i): return ROAD[i % len(ROAD)]
for kind in ('wet', 'dry'):
    turn = 0 if kind == 'wet' else 23                                   # 旱地那一套，路错开二十三截，换一批件挨着
    for j in range(N):
        c = 9.4 + STEP * j; row = []
        for i in range(int((c - 14) // 4), int((c + 14) // 4) + 1): row.append([road(i + turn), round(4 * i + 2 - c, 3), 0])
        if kind == 'wet': row += [[n, round(bx - c, 3), 0] for n, bx, w in brink if abs(bx - c) < 9.6 + w / 2]
        else: row += [['zc_verge_' + DRY[i % len(DRY)], round(8 * i + 4 - c, 3), 0] for i in range(int((c - 14) // 8), int((c + 14) // 8) + 1)]
        name = 'strip_%s_%02d' % (kind, j + 1)
        land = {'tex': '@STOCK@/tex', 'path': False, 'bank': False, 'back': False}; land.update({'water': -0.31, 'water_z': [1.02, 18.0]} if kind == 'wet' else {'water': -0.95, 'water_z': [-60, -3]})
        json.dump({'land': land, 'bed': {'line': '-20,0 20,0', 'gaps': [], 'water': -0.95, 'x': [-20, 20], 'bare': True}, 'dress': {'back': 38, 'front': 0, 'stones': 0, 'seed': 300 + j, 'span': [-20, 20]}, 'row': row,
                   'shots': [{'name': name, 'view': 10.5, 'at': [0, 0, 0], 'hero': [round(R.uniform(-6.5, 6.5), 2), 0.1], 'wait': 6}], 'near': []}, open(f'{OUT}/{name}.json', 'w'), ensure_ascii=False)
print(len(ROAD), '截路，', LONG, '米，', N, '张；水边的件盖住', round(sum(w for _, w in WET)), '米')
