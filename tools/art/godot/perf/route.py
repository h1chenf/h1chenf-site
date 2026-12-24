import sys, csv, statistics as st
for f in sys.argv[1:]:
    R = list(csv.DictReader(open(f))); print('==', f.split('/')[-1], len(R), '帧')
    seg = []; 
    for r in R:
        k = (r['room'], r['state'])
        if not seg or seg[-1][0] != k: seg.append((k, []))
        seg[-1][1].append(r)
    for k, rs in seg:
        ms = sorted(float(r['ms']) for r in rs); n = len(ms)
        if n < 1: continue
        print('%-10s %-6s %5d帧 %6.2fs  中位 %6.1f  p95 %6.1f  p99 %6.1f  最大 %7.1f @x=%s  >33ms %d  静态内存 %s MB 贴图 %s MB' % (k[0], k[1], n, sum(ms)/1000, ms[n//2], ms[int(n*.95)], ms[int(n*.99)], ms[-1], max(rs, key=lambda r: float(r['ms']))['x'], sum(m > 33 for m in ms), rs[-1]['static_mb'], rs[-1]['tex_mb']))
