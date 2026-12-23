"""彩窗玻璃的贴图：颜色从参考图里每一小片玻璃自己的位置取，铅条的位置不取；一张 2048x1536，三栏。
  python glasstex.py      出 pack/彩窗_底色.png 自发光.jpg 法线.jpg 遮挡粗糙金属.jpg，和整扇窗拼好的 彩窗_光斑.png（打光投影用）"""
import sys, os, numpy as np
from parts import WK
K, W, H = 4.4, 2048, 1536
COLS = (('顶', '中1', '左1', '右1', '边左1', '边右1', '边左2', '边右2'), ('中2', '左2', '右2', '边左3', '边右3', '中3', '左3', '右3'), ('边左4', '边右4', '中4', '左4', '右4', '边左5', '边右5', '中5', '左5', '右5', '底')); TOP = (127., 367., 657.)
def org(cell): i = next(i for i, c in enumerate(COLS) if cell in c); return i*682+341., 4-TOP[i]*K
def guv(cell, x, y): ox, oy = org(cell); return np.stack([(ox+np.asarray(x)*K)/W, (oy+np.asarray(y)*K)/H], 1)
