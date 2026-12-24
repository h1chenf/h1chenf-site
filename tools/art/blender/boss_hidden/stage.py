"""隐藏 BOSS 站上通用招谱的台子（../anim/score.py）。招谱照主角的尺寸写，这里换算成他的（1.9 米）；剑在右手，左手可以上柄，写法和主角一样。

  import stage; stage.join()                      # 之后 skills5.perform('cuzhu', 'hidden', player=True) 就是他打
  s.mesh() → 面、每个面属于哪一件（s.r.pieces 的序号；再往后两个是剑、线环）；s.verts(k) → 第 k 格全部顶点

除了 body3 那些控制量，一格里还能写（在 Move.control 的结果 c 里加，或者事后改 st）：
  c['ring'] = (环心, 3x3 朝向, 大小)               不写 = 自己飘在背后，慢半拍跟着人。收环、套人、当盾，都从这里摆
  c['curl_R'] / c['curl_L'] = 0..1               手空着时手指弯多少
  st['off'] = {件名: (3x3, 平移, 绕哪一点)}         这块壳离开身子；写 None 是不见了。各块现在的中心：s.r.centers(st)
壳飞走以后，底下的黑影自动恢复原来的粗细。飞壳时把「缝线_…」里缝着它的那条也藏掉，就是线断了。"""
import os, sys, numpy as np
import rig
from rig import B, Rig, Body, unit
sys.path.insert(0, os.path.abspath(rig.ANIM))
import score
from score import HERO_LEG, HeroStage, Stage, wheel
HANG = ((.06, .305, -.425), (.22, .06, -.97), (0., -1., .15))      # 左手空着垂在身侧：手腕离胸口多远，指尖、掌心朝哪（长衣宽，手要离身子远一点）
class HiddenStage(HeroStage):
    who, H, boss = 'hidden', 1.90, True; _rig = None
    def __init__(s, *a, **k):
        s.B, s.Feet = B, B.Feet
        if HiddenStage._rig is None: HiddenStage._rig = Rig()
        r = s.r = HiddenStage._rig; i = r.i; leg = r.L['tR']+r.L['sR']; s.kleg = leg/HERO_LEG[1]; s.karm = (r.L['uR']+r.L['fR'])/.533; s.hip0 = float(r.rh[i['foot_R']][2]+r.rh[i['hips']][2]-r.rh[i['thigh_R']][2]); s.stand = {'R': (.164, -.118, 0.), 'L': (-.03, .118, 0.)}; Stage.__init__(s, *a, **k)
    def fy(s, y): a = abs(y); return float(np.copysign(a*1.12 if a < .16 else .179+(a-.16)*s.kleg, y))
    def make(s, name, n):
        keep = B.Body; B.Body = Body      # HeroStage.make 里用的是 self.B.Body
        try: m = super().make(name, n)
        finally: B.Body = keep
        m.hand_free('L', [(0, *HANG)]); return m
    def ready(s, t, x=0., turn=0., **k):
        from skills3 import READY
        n, th = s.near('A', wheel(), -46.); q = dict(READY, yaw=turn, look=(turn, 0, 1), pel=s.ppel((x+.007, 0, .888)), grip=(.10, -.30, -.50), th=th, n=n); q.update(k); s.m.key(t, **q); s.note('A', n, th); return s
    def mesh(s): r = s.r; a, b = len(r.V), len(r.SV); return np.concatenate([r.T, r.ST+a, r.RT+a+b]), np.concatenate([r.I, r.SI, r.RI])
    def verts(s, k): st = s.m.frames[k]; return np.concatenate([*s.r.skin(st), s.r.ring(st)])
def join():
    """把他加进通用招谱里能上场的人。"""
    import skills5; skills5.STAGES['hidden'] = HiddenStage; return HiddenStage
