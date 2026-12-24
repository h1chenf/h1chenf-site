"""从头搭一个人：大形 → 照三视图推褶 → 减到游戏面数。build.py w|m，二十来秒；存细模和轻模给 bake.py 用。"""
import sys, time, pickle
from bake import W
import low
def main(who):
    t = time.time()
    if who == 'w': import white as c
    else: import black as c
    parts, f = c.base(); parts = c.detail(parts, c.painter(parts)); pickle.dump(parts, open(W+who+'_细.pkl', 'wb')); L = low.low(parts, who); pickle.dump(L, open(W+who+'_轻.pkl', 'wb')); print(who, {p['name']: len(p['F']) for p in L}, '共', sum(len(p['F']) for p in L), '面', round(time.time()-t, 1), '秒')
if __name__ == '__main__': main(sys.argv[1])
