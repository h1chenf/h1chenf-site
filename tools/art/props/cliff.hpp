// 崖和大石台的底子：还是 limestone.hpp 那种石灰岩，只是大了十倍，花纹也放大到隔着几米看的尺寸。
// 大形不是一块一块垒起来的（那样像砌的墙），是从一整块大料上一刀一刀掰掉的：每一处缺口由几个断面围出来，断面都顺着同一组节理。
// 单位米，y 朝上，z 朝镜头。人走的面 y = 0，路底下的台面 y = -0.60。
//
// 崖和崖怎么接：不对断面。每块到头都往里折，折成一道竖的裂缝，再多伸 15 厘米，相邻两块在缝里插进去。
#pragma once
#include "core.hpp"
#include "erode.hpp"
#include <cstdlib>

static inline int clampi(int x, int a, int b) { return x < a ? a : (x > b ? b : x); }
static const float SHELF = -0.60f;                          // 路底下的台面
// 先看形的时候格子放粗（DRAFT=1），出成品用细的
static inline bool draft() { const char* s = std::getenv("DRAFT"); return s && s[0] && s[0] != '0'; }
static inline float cellof(float fine) { return draft() ? fine * 2.0f : fine; }
// 只看一小块、用细格子：ZOOM=x0,y0,z0,x1,y1,z1（米）。存下来的格子不认这个，换一块看要换 TAPER_PROPS 或者删 keep/
static inline box part(const box& all) {
	const char* s = std::getenv("ZOOM"); box b = all;
	if (s && s[0]) std::sscanf(s, "%f,%f,%f,%f,%f,%f", &b.lo.x, &b.lo.y, &b.lo.z, &b.hi.x, &b.hi.y, &b.hi.z);
	return b;
}
static inline int drops(const box& b, float each) { return (int)((b.hi.x - b.lo.x) * (b.hi.z - b.lo.z) * each); }      // 一平米地上落多少滴

static inline plane thru(v3 n, v3 at) { n = norm(n); return {n, dot(n, at)}; }                     // 过这一点、朝这边的面
static inline float out(v3 p, const plane& q) { return dot(q.n, p) - q.d; }
// 几个面围住的一块（里头是负的），棱揉圆 k；k = 0 就是利棱
static inline float inside(v3 p, const plane* q, int n, float k = 0.0f) {
	float r = out(p, q[0]);
	for (int i = 1; i < n; i++) r = k > 0 ? smax(r, out(p, q[i]), k) : std::fmax(r, out(p, q[i]));
	return r;
}
static inline float carve(float d, float hole, float k = 0.02f) { return smax(d, -hole, k); }      // 掰掉一块
// 崖的两头、断面的边不许是一条直线：顺着高低一级一级进进出出，一级约 h 米高，每级自己再歪一点。返回 0 到 1
static inline float notches(float y, float h, int seed) {
	float t = y / h; int i = (int)std::floor(t); float f = t - i;
	return mix(rnd1(i, seed), rnd1(i + 1, seed), step01(0.80f, 0.97f, f)) + 0.22f * (f - 0.5f) * (rnd1(i, seed + 7) - 0.35f);
}
// 照着画好的轮廓立起来：离这个多边形多远（里头是负的），点按顺序排，x 往右 y 往上
static inline float poly_d(float x, float y, const float (*q)[2], int n) {
	float d = 1e9f; bool in_ = false;
	for (int i = 0, j = n - 1; i < n; j = i++) {
		const float ex = q[j][0] - q[i][0], ey = q[j][1] - q[i][1], wx = x - q[i][0], wy = y - q[i][1], t = clampf((wx * ex + wy * ey) / (ex * ex + ey * ey), 0.0f, 1.0f);
		d = std::fmin(d, sqr(wx - ex * t) + sqr(wy - ey * t)); if ((q[i][1] > y) != (q[j][1] > y) && x < q[i][0] + (y - q[i][1]) / (q[j][1] - q[i][1]) * ex) in_ = !in_;
	}
	return in_ ? -std::sqrt(d) : std::sqrt(d);
}
// 断面不是镜子一样平的：大的弯一点，小的再弯一点
static inline v3 warped(v3 p, float big, float amt, int s) {
	v3 q = p * (1.0f / big);
	return p + V(gn(q, s), 0.55f * gn(q + V(31, 0, 0), s + 1), gn(q + V(0, 47, 0), s + 2)) * amt;
}

// ---------------- 节理 ----------------
// 这块石头只沿三组面裂开：层理（up）、朝两边的竖缝（rt）、朝镜头的面（fw）。石头是一格一格松动过的：每一格沿这三个方向各错开一点，
// 于是一刀掰下去，断口的边是一级一级折着走的，不是一条直线；大面上只留下几道浅浅的坎。
struct jointed { v3 rt, up, fw, size, slip; int seed; float bend; };       // bend = 缝弯多少（占一格高的几成）
static inline jointed grain(v3 up, float yaw_deg, v3 size, v3 slip, int seed, float bend = 0.16f) {
	float a = yaw_deg * 0.01745329f;
	up = norm(up);
	v3 fw = V(std::sin(a), 0, std::cos(a)); fw = norm(fw - up * dot(fw, up));
	return {cross(up, fw), up, fw, size, slip, seed, bend};
}
static inline v3 moved(const jointed& j, int row, int col, int lay) {                       // 这一格错开多少
	uint32_t h = hsh(row, col, lay, j.seed);
	float much = rnd(mixh(h + 7)); much = much < 0.42f ? 0.0f : (much < 0.84f ? 0.55f : 1.5f);                    // 小一半没动过，几格连成一大片；少数错得多
	if (much == 0) return V(0, 0, 0);
	return (j.rt * (j.slip.x * (rnd(mixh(h + 1)) * 2 - 1)) + j.up * (j.slip.y * (rnd(mixh(h + 2)) * 2 - 1)) + j.fw * (j.slip.z * (rnd(mixh(h + 3)) * 2 - 1))) * much;
}
static inline v3 bent(v3 p, const jointed& j) {
	const float fr = 1.4f / j.size.y;
	return p + V(gn(p * fr, j.seed + 61), gn(p * fr + V(9, 0, 0), j.seed + 62), gn(p * fr + V(0, 9, 0), j.seed + 63)) * (j.bend * j.size.y);
}
// 离格子边不到 w 的地方，两边各占几成：正好在边上一边一半
static inline float share(float f, float size, float w, int* next) {
	float a = f < 0.5f ? f : 1 - f; *next = f < 0.5f ? -1 : 1; a *= size;
	return a < w ? 0.5f * (1.0f - step01(0.0f, w, a)) : 0.0f;
}
// 这一点所在的那格错开多少。格和格的交界在 w 米里过渡：不过渡的话，跟缝差不多平行的面会碎成一片小台阶。gap 给离最近的缝多远
static inline v3 slipped(v3 p, const jointed& j, float* gap = nullptr, float w = 0.022f) {
	v3 q = bent(p, j), acc = V(0, 0, 0);
	float y = dot(q, j.up) / j.size.y; int row = (int)std::floor(y), nr; float wr = share(y - row, j.size.y, w, &nr);
	float near = std::fmin(y - row, 1 - (y - row)) * j.size.y;
	for (int a = 0; a < 2; a++) {
		float A = a ? wr : 1 - wr; if (A <= 0) continue;
		int r = a ? row + nr : row;
		float sx = j.size.x * mix(0.7f, 1.4f, rnd(hsh(r, 1, 2, j.seed)));
		float x = dot(q, j.rt) / sx + 7.3f * rnd(hsh(r, 5, 2, j.seed)); int col = (int)std::floor(x), nc; float wc = share(x - col, sx, w, &nc);
		if (!a) near = std::fmin(near, std::fmin(x - col, 1 - (x - col)) * sx);
		for (int b = 0; b < 2; b++) {
			float B = b ? wc : 1 - wc; if (B <= 0) continue;
			int c = b ? col + nc : col;
			float z = dot(q, j.fw) / j.size.z + 5.1f * rnd(hsh(r, c, 9, j.seed)); int lay = (int)std::floor(z), nl; float wl = share(z - lay, j.size.z, w, &nl);
			acc = acc + moved(j, r, c, lay) * (A * B * (1 - wl));
			if (wl > 0) acc = acc + moved(j, r, c, lay + nl) * (A * B * wl);
		}
	}
	if (gap) *gap = near;
	return acc;
}
// 格和格之间的缝：有的地方张着，有的地方合着。返回往里凹多少米
static inline float joint_gap(v3 p, float gap, float deep, float wide, int s) {
	float how = step01(0.16f, 0.42f, gn(p * 0.75f + V(0, 0, (float)s), s));
	return deep * how * bell(gap + 0.006f * gn(p * 14.0f, s + 1), wide * (0.6f + 0.8f * how));
}

// ---------------- 劈碎 ----------------
// 一整块石头沿那三组裂面一刀一刀劈：先劈大的，劈出来的两半再各劈各的，越靠近断口劈得越碎（broken 说了算），大面上劈几刀就停。
// 每劈一刀，两半各挪一点、各歪一点，所以相邻的两块既不齐平、也不朝着同一个方向，看着就不像砌的。露出来的侧面就是裂面自己，是平的。
struct shards {
	struct node { int axis = -1, kid[2] = {0, 0}; float at = 0, deep = 0, wide = 0, reach = 0; uint32_t h = 0; float sx = 0, sy = 0, c0 = 0, tx = 0, ty = 0; float lo[3], hi[3]; };
	v3 rt, up, fw, o; float bend = 0.1f; int seed = 1; std::vector<node> a;
	v3 in(v3 p) const { p = p - o; return V(dot(p, rt), dot(p, up), dot(p, fw)); }
};
struct chop { v3 calm, least; float slip, lean, open, bend; };      // 干净处一块多大、碎处一块多小（横、高、厚，米）；每块挪自己大小的几成；歪几度；几成的缝张着；缝弯多少（米）
template <class T> static int split_(shards& s, float* lo, float* hi, uint32_t h, shards::node me, const chop& c, T broken) {
	const float z[3] = {hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]};
	v3 m = V(lo[0] + z[0] * 0.5f, lo[1] + z[1] * 0.5f, lo[2] + z[2] * 0.5f);
	float b = broken(s.o + s.rt * m.x + s.up * m.y + s.fw * m.z);
	const float need[3] = {mix(c.calm.x, c.least.x, b), mix(c.calm.y, c.least.y, b), mix(c.calm.z, c.least.z, b)};
	int k = 0; float most = 0;
	for (int i = 0; i < 3; i++) { float r = z[i] / need[i] * mix(0.80f, 1.25f, rnd(mixh(h + 21 + i))); if (r > most) most = r, k = i; }
	int id = (int)s.a.size(); me.h = h; s.a.push_back(me);
	if (most < 1.45f || s.a.size() > 60000) {
		shards::node& n = s.a[id];
		n.lo[0] = n.hi[0] = n.sx; n.lo[1] = n.hi[1] = n.sy; n.lo[2] = 1e9f; n.hi[2] = -1e9f;
		for (int q = 0; q < 4; q++) { float v = n.c0 + n.tx * (q & 1 ? lo[0] : hi[0]) + n.ty * (q & 2 ? lo[1] : hi[1]); n.lo[2] = std::fmin(n.lo[2], v); n.hi[2] = std::fmax(n.hi[2], v); }
		return id;
	}
	float t = lo[k] + z[k] * mix(0.30f, 0.70f, rnd(mixh(h + 31)));
	float o_ = rnd(mixh(h + 33)), big = std::cbrt(z[0] * z[1] * z[2]);
	s.a[id].axis = k; s.a[id].at = t;
	if (o_ < c.open) { s.a[id].deep = mix(0.08f, 0.30f, rnd(mixh(h + 34))) * sat(big * 0.6f); s.a[id].wide = mix(0.010f, 0.034f, rnd(mixh(h + 35))) * sat(0.4f + big * 0.4f); }
	for (int w = 0; w < 2; w++) {
		float l2[3] = {lo[0], lo[1], lo[2]}, h2[3] = {hi[0], hi[1], hi[2]}; (w ? l2 : h2)[k] = t;
		uint32_t g = mixh(h * 2654435761u + 77 + w);
		float sm = std::fmin(std::fmin(h2[0] - l2[0], h2[1] - l2[1]), 2.2f), much = rnd(mixh(g + 7)); much = (much < 0.36f ? 0.0f : much < 0.86f ? 0.6f : 1.35f) * (0.75f + 0.9f * b);
		auto R = [&](int i) { return rnd(mixh(g + i)) * 2 - 1; };
		shards::node n = me; n.axis = -1;
		n.sx += R(1) * 0.75f * c.slip * sm * much; n.sy += R(2) * 0.60f * c.slip * sm * much; n.c0 += R(3) * c.slip * sm * much;
		float ex = R(4) * c.lean * 0.01745f * much * 0.8f, ey = R(5) * c.lean * 0.01745f * much, cx = (l2[0] + h2[0]) * 0.5f, cy = (l2[1] + h2[1]) * 0.5f;
		ex *= std::fmin(1.0f, 2.4f / (h2[0] - l2[0])); ey *= std::fmin(1.0f, 2.4f / (h2[1] - l2[1]));                         // 大块歪不了多少，不然边上错出去半米
		n.tx += ex; n.ty += ey; n.c0 -= ex * cx + ey * cy;
		int kid = split_(s, l2, h2, g, n, c, broken);
		s.a[id].kid[w] = kid;
	}
	shards::node &n = s.a[id]; const shards::node &u = s.a[n.kid[0]], &v = s.a[n.kid[1]];
	n.reach = 0.03f;
	for (int i = 0; i < 3; i++) { n.lo[i] = std::fmin(u.lo[i], v.lo[i]); n.hi[i] = std::fmax(u.hi[i], v.hi[i]); n.reach = std::fmax(n.reach, (n.hi[i] - n.lo[i]) * 1.15f); }
	return id;
}
template <class T> static shards shatter(v3 at, v3 half, v3 up, float yaw_deg, const chop& c, int seed, T broken) {
	if (const char* e = std::getenv("SEED")) seed += 100 * std::atoi(e);                 // 挑哪一种劈法：SEED=1、2、3… 各看一眼
	jointed j = grain(up, yaw_deg, V(1, 1, 1), V(0, 0, 0), seed);
	shards s; s.rt = j.rt; s.up = j.up; s.fw = j.fw; s.o = at; s.bend = c.bend; s.seed = seed;
	float lo[3] = {-half.x, -half.y, -half.z}, hi[3] = {half.x, half.y, half.z};
	split_(s, lo, hi, mixh(seed * 7919 + 13), {}, c, broken);
	return s;
}
static float NARROW = 0.022f;                                      // 张着的缝窄到这个（半边，米）就当它合上了：不到两格宽的缝格子记不住，一格漏一格不漏，正面看是一串黑点像拉链。pour() 按格子大小自己定
static float CAP = 0.45f;                                          // 离这儿比 CAP 米还远的邻居不问：填格子只要跟前这一点准。pour() 按格子大小自己定
template <class S> static float piece_(const shards& s, int i, v3 q, v3 p, const S& shape) {
	const shards::node& n = s.a[i];
	if (n.axis < 0) return shape(p + s.rt * n.sx + s.up * n.sy + s.fw * (n.c0 + n.tx * q.x + n.ty * q.y));
	float a = (n.axis == 0 ? q.x : n.axis == 1 ? q.y : q.z) - n.at, h = std::fabs(a);
	float near = piece_(s, n.kid[a > 0], q, p, shape), gap = 0;
	if (n.deep > 0 && h < 0.06f) {                                    // 张着的缝：走一段断一段，越往里越窄
		float how = step01(-0.10f, 0.26f, gn(p * 0.55f + V(rnd(n.h) * 40.0f, 0, 0), s.seed + 5));
		const float w = n.wide * how * sat(1.0f + near / n.deep);
		if (w > NARROW) gap = w, near = std::fmax(near, std::fmin(w - h, near + n.deep * how));
	}
	if (h >= n.reach || h + gap >= std::fabs(near)) return near;      // 邻居那块够不着这儿。缝张着的时候，对面那块从缝的那一边才算起：当它顶到缝正中，一道缝就成了两道更窄的，格子记不住，漏成一串黑点
	if (h >= CAP) return clampf(near, -h, h);                         // 没去问，只敢说最近不过 h
	float far = piece_(s, n.kid[a <= 0], q, p, shape);
	return near < 0 ? std::fmax(near, -(far > 0 ? h : std::sqrt(h * h + far * far))) : std::fmin(near, far < 0 ? h + gap : std::sqrt(h * h + far * far));
}
// 劈碎了的形状离这一点多远：shape 是没劈以前的形状
template <class S> static inline float cracked(v3 p, const shards& s, const S& shape) {
	v3 q = s.in(p) + V(gn(p * 0.45f, s.seed + 61), gn(p * 0.45f + V(9, 0, 0), s.seed + 62), gn(p * 0.45f + V(0, 9, 0), s.seed + 63)) * s.bend
		+ V(gn(p * 1.9f, s.seed + 64), gn(p * 1.9f + V(9, 0, 0), s.seed + 65), gn(p * 1.9f + V(0, 9, 0), s.seed + 66)) * (s.bend * 0.22f);
	return piece_(s, 0, q, p, shape);
}

// ---------------- 土 ----------------
// 土断开不走平面：一粒一粒揉圆了的疙瘩，疙瘩中间是尖沟。返回 -0.5（沟底）到 0.5（疙瘩顶），size 是一粒多大（米）
static inline float crumbs(v3 p, float size, int s) { float f = worley(p * (1.0f / size), s).f1; return 0.5f - sat(1.45f * f * f); }

// ---------------- 掉下来的石块 ----------------
struct lump { v3 at, r; float yaw, pitch, roll; int seed; };       // 歪歪扭扭的方块，角和棱都敲掉一点，没有两块一样
struct lumpq { v3 at; float yaw, pitch, roll, far; int n; plane q[16]; };
static lumpq knock(const lump& b) {
	lumpq o{b.at, b.yaw, b.pitch, b.roll, len(b.r) * 1.05f, 0, {}};
	auto R = [&](int i) { return rnd(hsh(i, b.seed, 3, 77)); };
	const float r[3] = {b.r.x, b.r.y, b.r.z};
	int c = 0;
	for (int a = 0; a < 3; a++) for (int s = -1; s <= 1; s += 2) {
		float t[3] = {(R(c + 1) - 0.5f) * 0.42f, (R(c + 2) - 0.5f) * 0.42f, (R(c + 3) - 0.5f) * 0.42f};
		t[a] = (float)s;
		o.q[o.n++] = side(t[0], t[1], t[2], r[a] * (0.90f + 0.16f * R(c + 4)));
		c += 5;
	}
	for (int i = 0; i < 8; i++) {
		float t[3] = {(i & 1 ? 1.0f : -1.0f) * (0.35f + R(c)), (i & 2 ? 1.0f : -1.0f) * (0.35f + R(c + 1)), (i & 4 ? 1.0f : -1.0f) * (0.35f + R(c + 2))};
		v3 n = norm(V(t[0], t[1], t[2]));
		o.q[o.n++] = {n, (std::fabs(n.x) * r[0] + std::fabs(n.y) * r[1] + std::fabs(n.z) * r[2]) * (0.70f + 0.27f * R(c + 3))};
		c += 4;
	}
	return o;
}
static inline float lump_d(v3 p, const lumpq& b, float k = 0.012f) {
	v3 e = p - b.at;
	float l = len(e) - b.far;
	if (l > 0.35f) return l;
	return inside(into(e, b.yaw, b.pitch, b.roll), b.q, b.n, k);
}

// ---------------- 大雨沟 ----------------
// 一簇沟从沿口下来：上头几股细的，往下并进一股大的。每股是一道圆底的槽，槽和槽碰上的地方自己就是一道利脊。
// u 横着在哪儿，s 离沿口多远（往下），返回往里凹多少米
struct fan { float from, to; int n, keep; float deep, run, lean; int seed; };      // 从哪到哪、几股、并进第几股、多深、冲多远、每往下一米往右偏多少
static inline float fan_d(float u, float s, const fan& f) {
	if (s < -0.6f || u < f.from - 0.8f + std::fmin(f.lean * s, 0.0f) || u > f.to + 0.8f + std::fmax(f.lean * s, 0.0f)) return 0.0f;
	const float step = (f.to - f.from) / f.n;
	auto path = [&](int i) {
		float c = f.from + (i + 0.5f + 0.42f * (rnd1(i, f.seed) - 0.5f)) * step;
		return c + f.lean * s + 0.22f * step * gn(V(s * 0.9f / step * 0.5f, i * 3.7f, (float)f.seed), 311);
	};
	float trunk = path(f.keep), best = 0;
	for (int i = 0; i < f.n; i++) {
		float r1 = rnd1(i, f.seed + 5), r2 = rnd1(i, f.seed + 9), r3 = rnd1(i, f.seed + 13);
		bool main_ = i == f.keep;
		float long_ = f.run * (main_ ? 1.0f : 0.30f + 0.45f * r1), c = path(i);
		float w = step * (main_ ? 0.78f : 0.46f + 0.26f * r2) * mix(0.80f, main_ ? 1.35f : 1.0f, sat(s / f.run * 1.6f));
		if (!main_ && r3 > 0.35f) c = mix(c, trunk, step01(0.35f * long_, 1.05f * long_, s));                         // 往大的那股里并
		float a = (u - c) / w;
		if (a * a >= 1.0f) continue;
		float D = f.deep * (main_ ? 1.0f : 0.40f + 0.40f * r2) * (1.0f - step01(0.60f, 1.05f, s / long_)) * step01(-0.55f, 0.08f, s);
		best = std::fmax(best, D * (1.0f - a * a));
	}
	return best;
}

// 棱在哪儿：格子里的形状跟周围一圈的平均比，凸的地方是正的。reach 看多大一圈（米）
static inline float jut(const field& f, v3 p, float reach) {
	float m = f.at(p + V(reach, 0, 0)) + f.at(p - V(reach, 0, 0)) + f.at(p + V(0, reach, 0)) + f.at(p - V(0, reach, 0)) + f.at(p + V(0, 0, reach)) + f.at(p - V(0, 0, reach));
	return (m / 6.0f - f.at(p)) / reach;
}

// fill() 的快版：六格一大块、三格一小块、一格，三级地问，离表面远的整块填一个数
template <class T> static void pour(field& f, v3 lo, v3 hi, float cell, T fn, float slack = 1.5f) {
	f.size(lo, hi, cell);
	const int M = 6, S = 3;
	const float big = M * f.h * 0.87f, mid = S * f.h * 0.87f, far = big * std::fmax(slack, 1.3f) + 0.012f, close = mid * std::fmax(slack, 1.3f) + 0.012f, was = CAP, was_ = NARROW;
	auto shy = [](float d, float r) { return d > 0 ? std::fmax(d - r, r * 0.2f) : std::fmin(d + r, -r * 0.2f); };                      // 整块填一个数时按离表面最近的那个角算，宁可报近
	CAP = far * 1.03f; NARROW = 1.0f * f.h;
	#pragma omp parallel for schedule(dynamic, 1) collapse(2)
	for (int K = 0; K < f.nz; K += M) for (int J = 0; J < f.ny; J += M) for (int I = 0; I < f.nx; I += M) {
		const float c = fn(f.o + V(I + M * 0.5f, J + M * 0.5f, K + M * 0.5f) * f.h); const bool skip = std::fabs(c) > far;
		for (int kk = K; kk < std::min(K + M, f.nz); kk += S) for (int jj = J; jj < std::min(J + M, f.ny); jj += S) for (int ii = I; ii < std::min(I + M, f.nx); ii += S) {
			const float a_ = skip ? c : (float)fn(f.o + V(ii + S * 0.5f, jj + S * 0.5f, kk + S * 0.5f) * f.h); const bool pass = skip || std::fabs(a_) > close; const float e = shy(a_, skip ? big : mid);
			for (int k = kk; k < std::min(kk + S, f.nz); k++) for (int j = jj; j < std::min(jj + S, f.ny); j++) for (int i = ii; i < std::min(ii + S, f.nx); i++) {
				float rim = std::max({3.0f - i, 3.0f - (f.nx - 1 - i), 3.0f - (f.ny - 1 - j), 3.0f - k, 3.0f - (f.nz - 1 - k)}) * f.h;
				float v = pass ? e : (float)fn(f.o + V((float)i, (float)j, (float)k) * f.h);
				if (!(v > -1e6f && v < 1e6f)) { std::fprintf(stderr, "形状函数算坏了\n"); std::abort(); }
				f.a[((size_t)k * f.ny + j) * f.nx + i] = std::max(v, rim);
			}
		}
	}
	CAP = was; NARROW = was_;
}

// 淋雨只记“磨掉了多少”，再加回没磨过的形状上：直接用淋过的格子，利的棱早糊圆了。keep = 没淋过的那一份也留下
static field WORN;
template <class S, class T> static void storm(const box& B, float cell, S shape, int n, int steps, float bite, float wide, float fade, int seed, T where, float slack = 1.5f, field* keep = nullptr) {
	field f;
	pour(f, B.lo, B.hi, cell, shape, slack);
	if (keep) *keep = f;
	WORN = f;
	erode(f, n, steps, bite, wide, fade, 0.55f, seed, where);
	#pragma omp parallel for
	for (size_t i = 0; i < f.a.size(); i++) { float w = f.a[i] - WORN.a[i]; f.a[i] = 0.16f * (1.0f - std::exp(-std::fmax(w, 0.0f) / 0.16f)); }
	// 粗格子的台阶印揉掉
	const size_t Y = f.nx, Z = (size_t)f.nx * f.ny;
	for (int q = 0; q < 2; q++) {
		std::memcpy(WORN.a.data(), f.a.data(), f.a.size() * sizeof(float));
		#pragma omp parallel for schedule(static)
		for (int z = 1; z < f.nz - 1; z++) for (int y = 1; y < f.ny - 1; y++) for (int x = 1; x < f.nx - 1; x++) {
			size_t i = z * Z + y * Y + x;
			WORN.a[i] = f.a[i] * 0.34f + 0.11f * (f.a[i - 1] + f.a[i + 1] + f.a[i - Y] + f.a[i + Y] + f.a[i - Z] + f.a[i + Z]);
		}
		f.a.swap(WORN.a);
	}
	WORN = std::move(f);
}

// 重新量离表面多远，表面本身一点不动。redistance 每一轮都把表面挪一点点，跟格子歪着的平面会一格一格地起伏，斜光底下像织了一层布纹：
// 这里先把挨着表面的那两三圈按“数 ÷ 坡度”一次量准、钉死，再往外推
static void remeasure(field& f, int rounds) {
	const std::vector<float> s0 = f.a; std::vector<float> t(f.a.size()); std::vector<uint8_t> pin(f.a.size(), 0);
	const size_t Y = f.nx, Z = (size_t)f.nx * f.ny;
	#pragma omp parallel for schedule(static)
	for (int z = 1; z < f.nz - 1; z++) for (int y = 1; y < f.ny - 1; y++) for (int x = 1; x < f.nx - 1; x++) {
		const size_t i = z * Z + y * Y + x; const float v = s0[i], a = s0[i - 1], b = s0[i + 1], c = s0[i - Y], d = s0[i + Y], e = s0[i - Z], g = s0[i + Z];
		const bool beside = !(v * a > 0 && v * b > 0 && v * c > 0 && v * d > 0 && v * e > 0 && v * g > 0); float q = 0.5f * std::sqrt(sqr(b - a) + sqr(d - c) + sqr(g - e));
		if (!beside && std::fabs(v) > 2.6f * q) continue;
		if (beside) q = std::max({q, std::fabs(b - v), std::fabs(v - a), std::fabs(d - v), std::fabs(v - c), std::fabs(g - v), std::fabs(v - e), 1e-7f});
		f.a[i] = v / q * f.h; pin[i] = 1;
	}
	for (int r = 0; r < rounds; r++) {
		std::memcpy(t.data(), f.a.data(), t.size() * sizeof(float));
		#pragma omp parallel for schedule(static)
		for (int z = 1; z < f.nz - 1; z++) for (int y = 1; y < f.ny - 1; y++) for (int x = 1; x < f.nx - 1; x++) {
			const size_t i = z * Z + y * Y + x; if (pin[i]) continue;
			const float v = f.a[i], w0 = s0[i], a = v - f.a[i - 1], b = f.a[i + 1] - v, c = v - f.a[i - Y], d = f.a[i + Y] - v, e = v - f.a[i - Z], g = f.a[i + Z] - v; float G2;
			if (w0 > 0) G2 = std::max(sqr(std::max(a, 0.f)), sqr(std::min(b, 0.f))) + std::max(sqr(std::max(c, 0.f)), sqr(std::min(d, 0.f))) + std::max(sqr(std::max(e, 0.f)), sqr(std::min(g, 0.f)));
			else G2 = std::max(sqr(std::min(a, 0.f)), sqr(std::max(b, 0.f))) + std::max(sqr(std::min(c, 0.f)), sqr(std::max(d, 0.f))) + std::max(sqr(std::min(e, 0.f)), sqr(std::max(g, 0.f)));
			t[i] = v - 0.45f * w0 / std::sqrt(w0 * w0 + f.h * f.h) * (std::sqrt(G2) - f.h);
		}
		f.a.swap(t);
	}
}

// 细的那场雨：水都往窄缝里挤，一道缝里会磨出一串绳结一样的印子，所以一处最多只许磨掉 most 米
template <class T> static void drizzle(field& f, int n, int steps, float bite, float wide, float fade, float most, int seed, T where) {
	const std::vector<float> was = f.a;
	erode(f, n, steps, bite, wide, fade, 0.50f, seed, where);
	#pragma omp parallel for
	for (size_t i = 0; i < was.size(); i++) { float w = f.a[i] - was[i]; if (w > 0) f.a[i] = was[i] + most * (1.0f - std::exp(-w / most)); }
}

// 中等的碎，加在 d 上：棱上一片一片崩掉（只崩凸出来的地方），新断口上是贝壳一样的小斜面，老的面上是一片一片接着的大斜面，顺着层薄薄起一点坎。
// near 是已经揉过的粗格子，用来认哪儿是棱；f 新断口几成，y 岩层里的高低
static inline float crumble(float d, const field& near, v3 p, float f, float y) {
	if (std::fabs(d) > 0.20f) return d;
	float e = std::fmax(jut(near, p, 0.08f), 0.8f * jut(near, p, 0.18f)), edge = step01(0.05f, 0.24f, e + 0.14f * gn(p * 2.3f, 501));
	float a = chips(p * V(1.0f, 1.25f, 1.0f), 0.23f, 503), b = chips(p, 0.090f, 505);
	d += edge * (0.085f * std::fmax(a + 0.10f, 0.0f) + 0.026f * std::fmax(b + 0.15f, 0.0f));                         // 崩掉
	d += (1 - f) * (0.030f * chips(p * V(1.0f, 0.72f, 1.0f), 0.62f, 517) + 0.012f * chips(p, 0.20f, 519) * step01(-0.05f, 0.25f, gn(p * 0.9f, 521)));
	d += f * (0.034f * chips(p * V(1, 1.4f, 1), 0.42f, 507) + 0.013f * chips(p, 0.15f, 509) * step01(-0.15f, 0.2f, gn(p * 1.3f, 523)) + 0.010f * facets(p * V(1, 1.6f, 1), 0.55f, 525));     // 新断口
	d += (1 - f) * 0.012f * gn(V(0.3f, y * 6.0f, 0.7f), 511) * step01(0.0f, 0.35f, gn(p * V(0.9f, 1.4f, 0.9f), 513));   // 薄层
	return d;
}
