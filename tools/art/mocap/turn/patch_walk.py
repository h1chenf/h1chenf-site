"""走着、站着掉头：两只脚都在半空转好再落地，踩着的时候少碾。接在 patch_run3.py 后面打。 patch_walk.py loco.py"""
import sys
p=sys.argv[1]; s=open(p,encoding="utf-8").read()
def rep(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:240]); s=s.replace(a,b)
rep("""    SPIN = 15.0                                                 # 转到一半时一个 tick 转多少度
""","""    SPIN = 15.0                                                 # 转到一半时一个 tick 转多少度
    # 真人走着、站着掉头（CMU 38_04、39_11）：里侧那只脚先张开，在半空转好了再落地，落地时比胯多转三四十度；
    # 外侧那只钉着的脚让人从它上面转过去，自己碾得很少，胯转过它五十来度就提起来，跟着迈出去。所以转到一半时两只脚是张着的，不是并排拧着的。
    PLANTED, OPENED = 42.0, 130.0                               # 转到一半时：钉着的那只、先张开的那只，脚尖各朝哪（0 = 原来的方向，180 = 新方向）

    def _off_yaw(self, t, y, sg, n, sd, end=None):
        \"\"\"钉着的那只脚提起来以后，在半空跟着人转正：t 离地、那时朝 y；end = 落地时朝哪。\"\"\"
        e, T = TOE * SIDE[sd] if end is None else end, min(9.0, n - t)
        return Curve([(t, y, -7.0 * sg), (t + T * 0.33, e + (y - e) * 0.53), (t + T * 0.72, e + (y - e) * 0.10), (t + T, e, 0)] + ([(n, e, 0)] if n > t + T + 0.1 else []))
""")
# 站着：前半
rep("""        mid = Pin(self.m, self.MID, dict(R=dict(ball=(h, y), yaw=68.0), L=dict(ball=(-h, y), yaw=112.0)))
""","""        mid = Pin(self.m, self.MID, dict(R=dict(ball=(h, y), yaw=self.PLANTED), L=dict(ball=(-h, y), yaw=self.OPENED)))
""")
rep("""        s.foot["R"].on_a(n, [(2.5, -9), (n, -10, 0)], yaw=[(2, 6), (n, 68, 12)], slide=""","""        s.foot["R"].on_a(n, [(2.5, -9), (n, -10, 0)], yaw=[(2, 2), (n, self.PLANTED, 9)], slide=""")
rep("""[(6.0, -8, 4), (n, -5, 3)], yaw=[(6.0, 104, 6), (n, 110, 6)])
        s.cloth_kw = self.SPUN""","""[(6.0, -8, 4), (n, -5, 3)], yaw=[(6.0, self.OPENED - 4, 4), (n, self.OPENED, 4)])
        s.cloth_kw = self.SPUN""")
# 站着：后半
rep("""yaw=[(0, r["yaw"], -6), (5, yw + 5), (7, yw, 0), (n, yw, 0)])
        s.foot["L"].on_a(1.0, [(1.0, -16, -5)]).arc(7.0, [(4, -0.08, 0.040, -18, 0.0)]).on(n, IDLE_FEET["L"]["ball"], [(7.0, -5, 3), (9, 0, 0)])
""","""yaw=[(0, r["yaw"], -4), (5, yw + 20), (9, yw, 0), (n, yw, 0)])
        l, end = M.leg("L", A.n)["yaw"], IDLE_FEET["L"]["yaw"]
        s.foot["L"].on_a(1.0, [(1.0, -16, -5)], yaw=[(1.0, l - 10, -12)]).arc(7.0, [(4, -0.08, 0.040, -18, 0.0)], yaw=Curve([(1.0, l - 10, -12), (5.0, end + 26), (7.0, end + 4, -3)])).on(
            n, IDLE_FEET["L"]["ball"], [(7.0, -5, 3), (9, 0, 0)], yaw=[(7.0, end + 4, -3), (9.0, end, 0), (n, end, 0)])
""")
# 走着：前半
rep("""dict(R=dict(ball=(-h, -0.10), yaw=-112.0), L=dict(ball=(h, -0.10), yaw=-68.0))), 0.0, vel,""","""dict(R=dict(ball=(-h, -0.10), yaw=-self.OPENED), L=dict(ball=(h, -0.10), yaw=-self.PLANTED))), 0.0, vel,""")
rep("""        ya, yb = 68.0 * sg, 112.0 * sg                          # 转到一半时：前脚、后脚朝哪
""","""        ya, yb = self.PLANTED * sg, self.OPENED * sg            # 转到一半时：前脚、后脚朝哪
""")
rep("""yaw=[(n * 0.35, toe(A) + 5 * sg), (n, ya, 12 * sg)],
""","""yaw=[(n * 0.35, toe(A) + 2 * sg), (n, ya, 8 * sg)],
""")
rep("""[(n - 1.2, -9, 4), (n, -5, 3)], yaw=[(n - 1.2, 104 * sg, 6 * sg), (n, 110 * sg, 6 * sg)])
""","""[(n - 1.2, -9, 4), (n, -5, 3)], yaw=[(n - 1.2, yb - 5 * sg, 4 * sg), (n, yb, 4 * sg)])
""")
rep("""[(tl, 7, -4), (tl + 1.8, 0, 0), (n - 1.5, -7), (n, -10, 0)], yaw=[(tl, 14 * sg), (n, ya, 12 * sg)])
            if abs(slip) < 0.012:
                s.foot[A].on_a(n, [(tl, -14), (n - 1.5, -9), (n, -5, 3)], yaw=[(2.5, 10 * sg), (n, yb - 2 * sg, 10 * sg)],
                               slide=[(0, (0.0, 0.0)), (n, (slip, yB - g["ball"][1] * 0 - W.leg(A, q)["ball"][1]))])
            else:
                s.foot[A].on_a(tl - 1.0, [(tl - 1.0, -30, -5)], yaw=[(tl - 1.0, 14 * sg, 9 * sg)])
                s.foot[A].arc(n - 0.6, []).on(n, E + np.array([-h, yB]), [(n - 0.6, -8, 4), (n, -5, 3)], yaw=[(n - 0.6, 106 * sg, 6 * sg), (n, 110 * sg, 6 * sg)])
""","""[(tl, 7, -4), (tl + 1.8, 0, 0), (n - 1.5, -7), (n, -10, 0)], yaw=[(tl, ya - 16 * sg, 2 * sg), (n, ya, 6 * sg)])      # 往前落的这只脚落地前就先撇过来
            s.foot[A].on_a(tl - 1.0, [(tl - 1.0, -30, -5)], yaw=[(tl - 1.0, 14 * sg, 11 * sg)])
            tm = (tl - 1.0 + n - 0.6) / 2                       # 在半空转过去：提起来三四厘米，别贴着地拖
            s.foot[A].arc(n - 0.6, [(tm, (at + X0 - h) / 2 - s.root(tm) - s.pose(tm)["pel"][0], 0.038, -24, (yB + W.leg(A, q)["ball"][1]) / 2)]).on(n, E + np.array([-h, yB]), [(n - 0.6, -8, 4), (n, -5, 3)], yaw=[(n - 0.6, yb - 3 * sg, 4 * sg), (n, yb, 4 * sg)])
""")
# 接着走
rep("""        s.foot[P].on_b([(0, M.leg(P, A.n)["ang"][3], 3), (3, 0, 0), (9, 0, 0)], y0=M.leg(P, A.n)["ball"][1], yaw=[(0, M.leg(P, A.n)["yaw"], -8 * sg), (6, 4 * sg), (9, TOE * SIDE[P], 0), (n, TOE * SIDE[P], 0)])
        s.foot[O].on_a(3.0, [(3.0, -34, -9)], yaw=[(3.0, M.leg(O, A.n)["yaw"] - 34 * sg, -14 * sg)]).off(n, [(7, 8, 60, 0), (11.5, 29, 62, -12), (16, 34, 22, -7)])
""","""        heel = [(t, W.leg(P, s.phi_b(t))["ang"][3]) for t in (9.0, 12.0, 15.0)]      # 脚跟什么时候抬，照走路自己的来，不然膝盖要绷直好几格
        s.foot[P].on_b([(0, M.leg(P, A.n)["ang"][3], 3), (3, 0, 0)] + heel, y0=M.leg(P, A.n)["ball"][1], yaw=[(0, M.leg(P, A.n)["yaw"], -4 * sg), (6, 20 * sg), (12, TOE * SIDE[P] + 4 * sg), (16, TOE * SIDE[P], 0), (n, TOE * SIDE[P], 0)])
        yo = M.leg(O, A.n)["yaw"] - 26 * sg
        s.foot[O].on_a(3.0, [(3.0, -34, -9)], yaw=[(3.0, yo, -13 * sg)]).off(n, [(7, 8, 60, 0), (11.5, 29, 62, -12), (16, 34, 22, -7)], yaw=self._off_yaw(3.0, yo, sg, n, O))
""")
# 接着跑
rep("""yaw=[(5, 6 * sg, -4 * sg), (8, TOE * SIDE[P], 0), (to, TOE * SIDE[P], 0)]).off(n, [])
        s.foot[O].on_a(2.2, [(2.2, -24, -11)], yaw=[(2.2, r["yaw"] - 26 * sg, -14 * sg)]).off(n, [(6.6, 12, 82, 8), (10.6, 44, 101, -2), (14.6, 60, 88, -9), (18.4, 56, 67, -12)])
""","""yaw=[(5, 22 * sg, -5 * sg), (10, TOE * SIDE[P] + 2 * sg), (max(to, 11.0), TOE * SIDE[P], 0)]).off(n, [])
        yo = r["yaw"] - 22 * sg
        s.foot[O].on_a(2.2, [(2.2, -24, -11)], yaw=[(2.2, yo, -13 * sg)]).off(n, [(6.6, 12, 82, 8), (10.6, 44, 101, -2), (14.6, 60, 88, -9), (18.4, 56, 67, -12)], yaw=self._off_yaw(2.2, yo, sg, n, O))
""")
# 刚落地就掉头
rep("""        s.foot["R"].on_a(n, [(2.5, -9), (n, -10, 0)], yaw=[(2, 6), (n, 68, 12)])
""","""        s.foot["R"].on_a(n, [(2.5, -9), (n, -10, 0)], yaw=[(2, 2), (n, self.PLANTED, 9)])
""")
rep("""[(n - 1.0, -8, 4), (n, -5, 3)], yaw=[(n - 1.0, 104, 6), (n, 110, 6)])
""","""[(n - 1.0, -8, 4), (n, -5, 3)], yaw=[(n - 1.0, self.OPENED - 4, 4), (n, self.OPENED, 4)])
""")
# 跑着掉头，出来接走、接站住：原来蹬死的那只脚也是带着没转完的角度离地
rep("""        s.foot[O].on_a(to, [(to, -52, -9)], yaw=[(to, TOE * SIDE[O] + 10 * sg, -6 * sg)]).off(n, [(9, 2, 66, 4), (14.5, 28, 64, -11), (19.8, 34, 22, -7)])
""","""        s.foot[O].on_a(to, [(to, -52, -9)], yaw=[(to, 52 * sg, -12 * sg)]).off(n, [(9, 2, 66, 4), (14.5, 28, 64, -11), (19.8, 34, 22, -7)], yaw=self._off_yaw(to, 52 * sg, sg, n, O))
""")
rep("""            s.foot[O].on_a(3.0, [(3.0, -34, -9)], yaw=[(3.0, TOE * SIDE[O] + 18 * sg, -9 * sg)]).arc(11.5, [(7.0, -0.22, 0.050, -26)]).on(""","""            s.foot[O].on_a(3.0, [(3.0, -34, -9)], yaw=[(3.0, 66 * sg, -13 * sg)]).arc(11.5, [(7.0, -0.22, 0.050, -26)], yaw=self._off_yaw(3.0, 66 * sg, sg, 11.5, O, F[O]["yaw"])).on(""")
rep("""            s.foot[O].on_a(4.0, [(4.0, -48, -9)], yaw=[(4.0, TOE * SIDE[O] + 14 * sg, -8 * sg)]).arc(15.0, [(8.0, -0.10, 0.085, -26), (11.8, 0.13, 0.060, 4)]).on(""","""            s.foot[O].on_a(4.0, [(4.0, -48, -9)], yaw=[(4.0, 56 * sg, -12 * sg)]).arc(15.0, [(8.0, -0.10, 0.085, -26), (11.8, 0.13, 0.060, 4)], yaw=self._off_yaw(4.0, 56 * sg, sg, 15.0, O, F[O]["yaw"])).on(""")
# 接进走路、跑步的那只脚：落稳以后脚跟什么时候抬，照循环自己的来
rep("""        ks = [k for k in keys if k[0] < q.n - 0.01]
        dy = None if y0""","""        ks = [k for k in keys if k[0] < q.n - 0.01]
        t = (ks[-1][0] if ks else self.t) + 3.0
        while isinstance(q.b, Loop) and t <= q.n - 2.5:         # 落稳以后脚跟几时抬，照循环自己的来。不然脚一直平踩到最后，膝盖要绷直好几格
            h = q.b.leg(self.sd, q.phi_b(t))
            if h["on"]:
                ks.append((t, float(h["ang"][3])))
            t += 3.0
        dy = None if y0""")
rep("""        s.foot[lead].on(n, R0, [(0, 14, -8), (2.5, 0, 0), (9, 0, 0), (n, W.leg(lead, pb)["ang"][3], self._slope(W, lead, pb))],
""","""        s.foot[lead].on(n, R0, [(0, 14, -8), (2.5, 0, 0)] + [(t, W.leg(lead, s.phi_b(t))["ang"][3]) for t in (9.0, 12.0, 15.0)] + [(n, W.leg(lead, pb)["ang"][3], self._slope(W, lead, pb))],
""")
open(p,"w",encoding="utf-8").write(s); print("ok")
