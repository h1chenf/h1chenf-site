"""所有招式合成一张表：名字 → 编排函数。"""

import moves_dance, moves_extra, moves_flow1, moves_flow2, moves_phase1, moves_phase2, moves_set1, moves_show

MOVES = {
    **moves_phase1.MOVES,
    **moves_phase2.MOVES,
    **moves_extra.MOVES,
    **moves_flow1.MOVES,
    **moves_set1.MOVES,
    **moves_flow2.MOVES,
    **moves_show.MOVES,
    **moves_dance.MOVES,
}
