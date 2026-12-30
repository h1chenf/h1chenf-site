"""数一数资产库里每件多大、多少面"""
import json, struct, sys, glob, os
for f in sorted(glob.glob(sys.argv[1] + '/*.glb')):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); A = g['accessors']
    for m in g['meshes']:
        t = 0; lo = [9] * 3; hi = [-9] * 3
        for p in m['primitives']:
            t += A[p['indices']]['count'] // 3; a = A[p['attributes']['POSITION']]
            lo = [min(x, y) for x, y in zip(lo, a['min'])]; hi = [max(x, y) for x, y in zip(hi, a['max'])]
        print('%-12s %.2f × %.2f × %.2f  %5d 面  脚下 %.2f' % (m['name'], *[h - l for h, l in zip(hi, lo)], t, lo[1]))
