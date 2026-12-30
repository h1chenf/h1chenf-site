"""三个人 × 站走跑劈，纯黑影子排一张；还没算出来的先空着"""
import sys, pickle; from peek import *
rows = []
for k in '甲乙丙':
    ims = []
    for nm, W, cx in (('calm', 300, .0), ('walkr_48', 360, 0), ('runr_10', 460, 0), ('duanyue_21', 640, .35)):
        f = WORK/f'm_{k}_{nm}.pkl'
        if not f.exists(): ims.append(np.full((520, W, 3), 200, np.uint8)); continue
        res, E = pickle.load(open(f, 'rb')); V, Q = merged(res); c = E[0][1][0]+cx if nm != 'calm' else 0.; ims.append(np.asarray(sil(V, Q, 0, W=W, H=520, cz=.88, cx=c, scale=.52)).astype(np.uint8))
    rows.append(strip(ims))
Image.fromarray(np.vstack(rows)).save(sys.argv[1])
