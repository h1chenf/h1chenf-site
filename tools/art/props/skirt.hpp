// 贴墙根、阶角的一溜碎石：背是平的（z = 0 那一面贴着墙、贴着石阶的立面），底埋在地里，两头收没，哪儿都接得上。
// 石头是真的靠着墙滚出来的（settle.py 名字 --wall 0），底下垫着一层泥和碎渣，把墙跟地那条直缝盖住。
// 用它的 .cpp 先写好：
//   BOX、LONG    盒子；从正中往两边多远收没（米）
//   toss()       每块多大、从哪儿掉（loose.hpp）
//   silt(p)      泥面有多高（米），两头和外沿自己要落到地底下去
//   #define CLODS 再写 clods(p)：泥不光是一溜坡，还有一块一块拱起来的大泥块
//   #include "settled/<名字>.inc" 写在 loose.hpp 后头
#pragma once
#include "erode.hpp"
#include "loose.hpp"
static float silt(v3 p);
// 从大到小一拨一拨往下撒：几块、半长从多小到多大、从哪一段掉、离墙多远、往右推多快。chunky 越大越方，越小越扁
// 一块大的斜靠着墙：面朝哪儿（n）、长的那头往哪边（u），脚陷进地里几厘米，后沿刚好挨着墙。它不参加滚，别的往它身上落
static void lean(loose& s, v3 n, v3 u, float x, float sink, float back) {
	s.ay = norm(n); s.ax = norm(u - s.ay * dot(u, s.ay)); s.az = cross(s.ax, s.ay); s.kind = 2;
	v3 lo = {9, 9, 9};
	for (int j = 0; j < 600; j++) {
		float y = 1 - 2 * (j + 0.5f) / 600, a = j * 2.39996323f, l = std::sqrt(1 - y * y), t = 9;
		v3 d = V(l * std::cos(a), y, l * std::sin(a));
		for (int k = 0; k < s.n; k++) { float c = dot(s.h[k].n, d); if (c > 1e-4f) t = std::fmin(t, s.h[k].d / c); }
		v3 e = s.ax * (d.x * t) + s.ay * (d.y * t) + s.az * (d.z * t);
		lo.y = std::fmin(lo.y, e.y); lo.z = std::fmin(lo.z, e.z);
	}
	s.at = V(x, -lo.y - sink, -lo.z + back);
}
// 滚到盒子外头去的不要（贴墙的件就这么深）；卡在大石头后头、墙上半腰的小块也不要，从前头看像伸出来的钩子
static void keep_in(float x, float z, float high = 9) { for (loose& s : PILE) if (s.kind != 2 && (std::fabs(s.at.x) + s.r.x > x || s.at.z + s.r.x > z || s.at.y > high)) s.at.y = -90; }
struct lot { int n; float lo, hi, x0, x1, z0, z1, push, chunky; };
static void sprinkle(const lot* L, int m, int salt) {
	int s = (int)PILE.size();
	for (int j = 0; j < m; j++) for (int i = 0; i < L[j].n; i++, s++) {
		const lot& q = L[j];
		auto k = [&](int a) { return rnd1(a, s * 31 + salt); };
		float big = mix(q.lo, q.hi, sqr(k(1)));                                              // 小的多，大的少
		loose b = rubble(V(big, big * (q.chunky * (0.75f + 0.5f * k(2))), big * (0.62f + 0.32f * k(3))), s + salt % 97);
		turn(b, 6.28f * k(4), 1.3f * (k(5) - 0.5f), 1.3f * (k(6) - 0.5f));
		b.at = V(mix(q.x0, q.x1, k(7)), 0.0f, mix(q.z0, q.z1, k(8)) + b.rad);
		b.push = V(q.push * (0.6f + 0.8f * k(9)), 0, -0.10f * k(10));
		for (b.at.y = b.rad + 0.02f;; b.at.y += 0.02f) {
			bool ok = true;
			for (const loose& o : PILE) if (len(o.at - b.at) < o.rad + b.rad) { ok = false; break; }
			if (ok) break;
		}
		PILE.push_back(b);
	}
}
#ifdef ON_WALL
static float leaning(v3 q, float d);                                                          // 斜靠着的那块自己有形：大面要平，别一块块地拼（像龟壳）
#endif
static float stone_of(const loose& s, int i, v3 q, float d) {                                // 光光的多面体上加断口
	if (d > 0.08f) return d;
#ifdef ON_WALL
	if (s.kind == 2) return leaning(q, d);
#endif
	float k = s.r.x;
	d += 0.055f * k * facets(q + V(i * 1.7f, 0, 0), k * 0.85f, 41) + 0.030f * k * chips(q + V(0, i * 1.3f, 0), k * 0.34f, 42);
	if (k > 0.07f) d -= 0.045f * k * strata(q.y + i, q, 0.030f + 0.10f * k, 43 + i, 0.5f);
	return d;
}
static float stones(v3 p) {
	float d = 9;
	for (int i = 0; i < (int)PILE.size(); i++) {
		const loose& s = PILE[i];
		float far = len(p - s.at) - s.rad;
		if (far > d || far > 0.3f) { d = std::fmin(d, far + 0.02f); continue; }
		v3 q = inside(s, p);
		d = std::fmin(d, stone_of(s, i, q, hull_of(s, q)));
	}
	return d;
}
#ifdef CLODS
static float clods(v3 p);                                                                       // 泥里拱起来的大泥块自己有形（断面是平的），.cpp 里写
static inline float mud_d(v3 p) { float m = (p.y - silt(p)) * 0.78f; return m > 0.35f ? m : smin(m, clods(p), 0.010f); }
#else
static inline float mud_d(v3 p) { return (p.y - silt(p)) * 0.78f; }
#endif
#ifdef NOWALL
static float base(v3 p) { return smin(stones(p), mud_d(p), 0.010f); }
#else
static float base(v3 p) { return smax(smin(stones(p), mud_d(p), 0.010f), 0.0005f - p.z, 0.001f); }      // 背后贴着墙，一刀切平
#endif
static bool is_mud(v3 p) { return p.y < 0.30f && mud_d(p) < stones(p) - 0.0015f; }
static int part_of(v3 p) { const owner& o = whose(p); return is_mud(p) || o.i < 0 || o.d > 0.05f ? 0 : o.i + 1; }      // 敲哪块只掉哪块的
static float lie(v3 p) { const owner& o = whose(p); return o.d < 0.05f && o.i >= 0 ? o.q.y + 0.37f * o.i : p.y; }
static float torn(v3 p) { const owner& o = whose(p); return o.i < 0 || o.d > 0.03f || PILE[o.i].kind == 2 || rnd1(o.face, o.i * 7 + 91) < 0.35f ? 0.0f : 0.70f; }
static float gutter(v3) { return 0.0f; }
static float fresh(v3 p) { const owner& o = whose(p); return o.i < 0 || o.d > 0.03f || is_mud(p) || PILE[o.i].kind == 2 ? 0.0f : rnd1(o.face, o.i * 7 + 91) < 0.35f ? 0.0f : 0.16f; }
