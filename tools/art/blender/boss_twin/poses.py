"""拿来检查的几个架子（只为了看关节和布，不是招式）。poses.py w|m 输出.png [near]   near 是关节近看。"""
import sys
from PIL import Image
from pose import *
W_ = dict(弓步=dict(root=(0, 0, 1.12), hips=(0, 12, 0), spine=(0, 6, 0), chest=(0, 4, -20), head=(0, -14, 16), LF=(.62, .12, 0, 8, 0), RF=(-.62, -.14, 0, -18, 32), RH=(.72, -.18, 1.75), RE=(-.2, -.9, -.5), RHF=((1, 0, .08), (0, .1, 1)), LH=(-.55, .62, 1.55), LE=(-.6, .4, -.3), fist='R'),
 后仰=dict(root=(.12, 0, 1.36), hips=(0, -22, 0), spine=(0, -20, 0), chest=(0, -18, 0), neck=(0, -12, 0), head=(0, -10, 0), LF=(.16, .10, 0, 4, 0), RF=(-.02, -.10, 0, -10, 8), LH=(-.72, .55, 2.0), LE=(-.2, .8, -.4), RH=(-.55, -.5, 1.25), RE=(-.4, -.6, -.4)),
 抬手=dict(root=(0, 0, 1.44), chest=(0, -4, 0), LF=(.10, .10, 0, 4, 0), RF=(-.10, -.10, 0, -6, 10), LH=(.14, .34, 2.76), LE=(.1, .9, .2), RH=(.30, -.34, 1.95), RE=(-.2, -.9, -.6), RHF=((.8, .2, .3), (.3, -.3, 1)), fist='R'),
 屈肘=dict(root=(0, 0, 1.40), chest=(0, 6, 10), head=(0, 6, -10), LF=(.22, .10, 0, 6, 0), RF=(-.24, -.12, 0, -12, 18), LH=(.22, .12, 2.06), LE=(.1, 1, -.5), RH=(.24, -.06, 1.72), RE=(-.2, -1, -.4), fist='LR'))
M_ = dict(弓步=dict(root=(0, 0, 1.10), hips=(0, 14, 0), spine=(0, 6, 0), chest=(0, 4, -24), head=(0, -16, 20), LF=(.60, .18, 0, 14, 0), RF=(-.70, -.20, 0, -28, 28), RH=(.80, -.22, 1.80), RE=(-.2, -.9, -.5), RHF=((1, 0, .05), (0, .1, 1)), LH=(-.60, .68, 1.55), LE=(-.6, .4, -.3), fist='R'),
 后仰=dict(root=(.05, 0, 1.40), hips=(0, -12, 0), spine=(0, -12, 0), chest=(0, -12, 0), neck=(0, -6, 0), head=(0, 8, 0), LF=(.26, .20, 0, 24, 0), RF=(-.20, -.22, 0, -24, 8), LH=(.70, .45, 1.75), LE=(-.2, .8, -.5), RH=(.55, -.62, 1.45), RE=(-.4, -.6, -.4)),
 抬手=dict(root=(0, 0, 1.47), LF=(.10, .22, 0, 22, 0), RF=(-.10, -.22, 0, -22, 6), LH=(.10, .42, 2.95), LE=(.1, .9, .2), RH=(.34, -.44, 2.0), RE=(-.2, -.9, -.6), RHF=((.8, .2, .3), (.3, -.3, 1)), fist='R'),
 屈肘=dict(root=(0, 0, 1.42), chest=(0, 6, 10), head=(0, 6, -10), LF=(.22, .20, 0, 20, 0), RF=(-.26, -.22, 0, -24, 16), LH=(.30, .14, 2.12), LE=(.1, 1, -.5), RH=(.30, -.08, 1.78), RE=(-.2, -1, -.4), fist='LR'))
def main(who, out, near=False):
    B = Body(who, 4096 if near else 2048); SW = Sword('白' if who == 'w' else '黑'); ims = []
    for n, S in (W_ if who == 'w' else M_).items():
        h, R = run(B, S); it = [B.item(h, R)]+([SW.item(B, h, R, 'R')] if S.get('fist') == 'R' else [])
        if not near:
            ims.append([draw(it, yaw=y, pitch=-4, W_=600, H=790, cx=0, cz=585, scale=.6, ss=2) for y in (60, -120)]); continue
        for j, y in dict(弓步=(('shin_L', 40), ('hand_R', -30)), 后仰=(('spine', 90),), 抬手=(('uarm_L', 20), ('uarm_L', 200)), 屈肘=(('farm_L', 60), ('farm_R', -50)))[n]: c = at(h[B.i[j]], y); ims.append(draw(it, yaw=y, W_=430, H=430, cx=c[0], cz=c[1], scale=1.9, ss=2))
    Image.fromarray(np.vstack([strip([q[0] for q in ims]), strip([q[1] for q in ims])]) if not near else np.vstack([strip(ims[:4]), np.full((8, 4*430+3*8, 3), 222, np.uint8), np.pad(strip(ims[4:]), ((0, 0), (0, 4*430+3*8-strip(ims[4:]).shape[1]), (0, 0)), constant_values=222)])).save(out)
if __name__ == '__main__': main(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
