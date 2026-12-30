// 崖和大石台的底子：还是 limestone.hpp 那种石灰岩，只是大了十倍，花纹也放大到隔着几米看的尺寸。
// 大形不是一块一块垒起来的（那样像砌的墙），是从一整块大料上一刀一刀掰掉的：每一处缺口由几个断面围出来，断面都顺着同一组节理。
// 单位米，y 朝上，z 朝镜头。人走的面 y = 0，路底下的台面 y = -0.60。
//
// 崖和崖怎么接：不对断面。每块到头都往里折，折成一道竖的裂缝，再多伸 15 厘米，相邻两块在缝里插进去。
#pragma once
#include "core.hpp"
#include "erode.hpp"
#include <cstdlib>

static const float SHELF = -0.60f;                          // 路底下的台面
// 先看形的时候格子放粗（DRAFT=1），出成品用细的
static inline bool draft() { const char* s = std::getenv("DRAFT"); return s && s[0] && s[0] != '0'; }
static inline float cellof(float fine) { return draft() ? fine * 2.0f : fine; }

static inline plane thru(v3 n, v3 at) { n = norm(n); return {n, dot(n, at)}; }                     // 过这一点、朝这边的面
static inline float out(v3 p, const plane& q) { return dot(q.n, p) - q.d; }
// 几个面围住的一块（里头是负的），棱揉圆 k；k = 0 就是利棱
static inline float inside(v3 p, const plane* q, int n, float k = 0.0f) {
	float r = out(p, q[0]);
	for (int i = 1; i < n; i++) r = k > 0 ? smax(r, out(p, q[i]), k) : std::fmax(r, out(p, q[i]));
	return r;
}
static inline float carve(float d, float hole, float k = 0.02f) { return smax(d, -hole, k); }      // 掰掉一块
// 断面不是镜子一样平的：大的弯一点，小的再弯一点
static inline v3 warped(v3 p, float big, float amt, int s) {
	v3 q = p * (1.0f / big);
	return p + V(gn(q, s), 0.55f * gn(q + V(31, 0, 0), s + 1), gn(q + V(0, 47, 0), s + 2)) * amt;
}

// ---------------- 节理 ----------------
// 这块石头只沿三组面裂开：层理（up）、朝两边的竖缝（rt）、朝镜头的面（fw）。石头是一格一格松动过的：每一格沿这三个方向各错开一点，
// 于是一刀掰下去，断口的边是一级一级折着走的，不是一条直线；大面上只留下几道浅浅的坎。
struct jointed { v3 rt, up, fw, size, slip; int seed; };
static inline jointed grain(v3 up, float yaw_deg, v3 size, v3 slip, int seed) {
	float a = yaw_deg * 0.01745329f;
	up = norm(up);
	v3 fw = V(std::sin(a), 0, std::cos(a)); fw = norm(fw - up * dot(fw, up));
	return {cross(up, fw), up, fw, size, slip, seed};
}
struct block { v3 slip; uint32_t id; float gap; };          // 错开多少、几号、离最近的缝多远（米）
static inline block jog(v3 p, const jointed& j) {
	v3 q = p + V(gn(p * 0.8f, j.seed + 61), gn(p * 0.8f + V(9, 0, 0), j.seed + 62), gn(p * 0.8f + V(0, 9, 0), j.seed + 63)) * (0.16f * j.size.y);
	float y = dot(q, j.up) / j.size.y; int row = (int)std::floor(y);
	float x = dot(q, j.rt) / (j.size.x * mix(0.7f, 1.4f, rnd(hsh(row, 1, 2, j.seed)))) + 7.3f * rnd(hsh(row, 5, 2, j.seed)); int col = (int)std::floor(x);
	float z = dot(q, j.fw) / j.size.z + 5.1f * rnd(hsh(row, col, 9, j.seed)); int lay = (int)std::floor(z);
	uint32_t h = hsh(row, col, lay, j.seed);
	block b;
	b.id = h;
	b.slip = j.rt * (j.slip.x * (rnd(mixh(h + 1)) * 2 - 1)) + j.up * (j.slip.y * (rnd(mixh(h + 2)) * 2 - 1)) + j.fw * (j.slip.z * (rnd(mixh(h + 3)) * 2 - 1));
	float fx = x - col, fy = y - row;
	b.gap = std::fmin(std::fmin(fx, 1 - fx) * j.size.x, std::fmin(fy, 1 - fy) * j.size.y);
	return b;
}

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
