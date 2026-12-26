"""站上台打的两个人：主角是新工程里真打出来的那一格（上一层 dump.gd 存的 084，架住的姿势），裁缝是她自己那套骨架摆的“平刺”。
裁缝的动作脚本和骨架在她那条分支上（tools/art/blender/boss_tailor），用 TAILOR_BOSS 指过去，TAILOR_DATA 指她的骨架数据。
用法：bodies.py 她      把她摆好，存 FIGHT_WORK/台/她.pkl；几秒
      bodies.py 身      两个人拆成一层层的数（两倍密），火星照在台上、照在身上多少，存 身.npz、火.npz；二十秒上下"""
import json, os, pickle, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import cam, layers, cast
OUT = layers.OUT; BOX = (1340, 1180, 2440, 1860); CLASH = np.float32([-1.655, -.05, 1.61])          # 两个人待的那一块；两片刃咬住的那一点
HERO = os.environ.get('FIGHT_HERO', f'{cam.WORK}/out/084')


def pose():
    """平刺：单腿站着，另一条腿往后平伸，前头那片刃往下压着刺过来。返回 名字 → (点, 三角, 深浅)，人朝左，刃尖正好在 CLASH。"""
    sys.path.insert(0, os.environ['TAILOR_BOSS']); from engine import Body, Rig; import moves_dance as md, preview; from taper_math import wheel
    m = md.book(Body(Rig()), '架住', [('平刺', dict(leg=(-66, 10, 10, 62)), (0., .02, -10), dict(go=2.4, yaw=-16, lean=31, roll=0, p=(.02, 1.57), tor=(-26, 0, -4), look=(0, -9, 1), tiltH=3, R=(md.arm('R', 22, 110, .98), wheel(10), 156), L=(md.arm('L', -8, 8, 1.06), wheel(-4), -9)))]); m.build(); r = m.r; V = preview.verts(r, m.frames[m.real(50)]); n, k = len(r.P), len(r.SV); tip = V[n + k:n + 2 * k]; tip = tip[tip[:, 0].argmax()]
    V = (V - [tip[0], 0, 0]) * [-1, 1, 1] + [CLASH[0] - .05, 0, CLASH[2] - tip[2]]; V[:, 2] -= V[:n, 2].min(); lum = r.FC.mean(1); t, c = np.zeros(n), np.zeros(n); [(np.add.at(t, r.F[:, i], lum), np.add.at(c, r.F[:, i], 1)) for i in range(3)]; t /= np.maximum(c, 1); lab = r.L[r.F[:, 0]]; P = {}
    for name, who in dict(发=('hair',), 头=('head',), 身=('torso', 'tongue', 'under'), 手=('arm_L', 'arm_R'), 摆=('skirt_L', 'skirt_R'), 腿=('leg',)).items(): f = r.F[np.isin(lab, who)]; u, f = np.unique(f, return_inverse=True); P['她_' + name] = (V[u], f.reshape(-1, 3)[:, ::-1], t[u])
    for i, name in enumerate(('后刃', '前刃')): v = V[n + i * k:n + (i + 1) * k]; P['她_' + name] = (v, r.SF[15000:][:, ::-1], np.ones(k)); P['她_柄_' + name] = (v, r.SF[:15000][:, ::-1], np.ones(k) * .5)
    return P
def hero():
    j, b, P = json.load(open(HERO + '.json')), open(HERO + '.bin', 'rb').read(), {}
    for q in j['parts']:
        if q['who'] != '人': continue
        n, m, o = q['verts'], q['tris'], q['from']; V = np.frombuffer(b, np.float32, n * 3, o).reshape(-1, 3).astype(float); V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1); F = np.frombuffer(b, np.int32, m * 3, o + 3 * n * 12).reshape(-1, 3).astype(np.int64); a = '人_' + q['mat']
        if a in P: V0, F0, _ = P[a]; F = np.vstack([F0, F + len(V0)]); V = np.vstack([V0, V])
        P[a] = (V, F, np.ones(len(V)))
    return P
def main(what):
    t = time.time(); say = lambda *a: print(round(time.time() - t, 1), *a, flush=True)
    if '她' in what: P = pose(); pickle.dump(P, open(f'{OUT}/她.pkl', 'wb')); say('摆好了', {n: len(q[1]) for n, q in P.items()}); v = np.concatenate([q[0] for q in P.values()]); say('占多大', v.min(0).round(2), v.max(0).round(2))
    if '身' in what:
        B = {**hero(), **pickle.load(open(f'{OUT}/她.pkl', 'rb'))}; tone = lambda P: {n: (q[0], q[1], np.asarray(q[2])[:, None]) for n, q in P.items()}; cast.load(tone(B), layers.SOFT); A = cast.shape(BOX, .5); A['火'] = cast.glow(A, '火', 8, CLASH, .06); np.savez(f'{OUT}/身.npz', **A); say('身', A['有'].sum())
        P = pickle.load(open(f'{OUT}/件.pkl', 'rb')); P['地_面'] = layers.floor(); cast.load(tone({**P, **B}), layers.SOFT); Z = np.load(f'{OUT}/台.npz'); q = {k: Z[k][::2, ::2] for k in ('有', '朝', '在', '块')}; q['有'] = q['有'] & (np.linalg.norm(q['在'] - CLASH, axis=-1) < 9); np.savez(f'{OUT}/火.npz', 火=cast.glow(q, '火', 8, CLASH, .06), 块=q['块']); say('火照在台上', q['有'].sum())


if __name__ == '__main__': main(sys.argv[1:])
