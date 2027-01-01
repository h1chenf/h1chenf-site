// 石板路：四米一截、两米来深，左右两头是同一个断面，甲乙两截怎么排都接得上。
// 镜头几乎贴着地看，路面只剩一条窄边，看得清楚的是朝镜头的断口。从上往下四层：
//   石板厚薄不一、一块一块崩掉的断口；底下掏空的一道黑影；垒路基的石头；滑下来的土。
// 路面上矮的地方汪着水，水面是平的，被高出来的石板截成几段。走路的那一面是 y = 0。
// 用它的 .cpp 先写好：
//   VAR         第几截（0 是头一截；别的只有两头和头一截一样，中间各是各的）
//   S[]、N、FRONT   石板，前 FRONT 块是朝镜头那一排
//   FALLEN[]    掉在坡上、坡脚的
//   GROUND_UNDER    写了它：这一份只当底子（形、料子都给，不收尾），上头再盖别的，见 ash.hpp
#pragma once
#define FLOOR_Y -0.60f
#include "core.hpp"
static const float LEN = 4.0f;
#ifndef GROUND_BOX
#define GROUND_BOX {{-0.44f, -0.74f, -1.16f}, {4.04f, 0.10f, 1.60f}}
#endif
static const box BOX = GROUND_BOX;
#include "erode.hpp"

// 靠右头的四十厘米，慢慢换成左头往外多做的那一段；左头的四十厘米，慢慢从大家一样的换成自己的
static inline float hand(float x) { return step01(LEN - 0.40f, LEN - 0.02f, x); }
static inline float own(float x) { return VAR ? step01(0.06f, 0.46f, x) : 0.0f; }
template <class T> static inline auto vary(v3 p, T f) -> decltype(f(p, 0)) {
	float w = own(p.x);
	if (w <= 0) return f(p, 0);
	auto b = f(p, VAR * 1000);
	return w >= 1 ? b : mix(f(p, 0), b, w);
}
template <class T> static inline auto loop(v3 p, T f) -> decltype(f(p, 0)) {
	float w = hand(p.x);
	if (w <= 0) return vary(p, f);
	auto b = vary(p - V(LEN, 0, 0), f);
	return w >= 1 ? b : mix(vary(p, f), b, w);
}
static inline float gnl(v3 p, float k, int s) { return loop(p, [&](v3 q, int o) { return gn(q * k, s + o); }); }
static inline float facetl(v3 p, v3 k, float big, int s) { return loop(p, [&](v3 q, int o) { return facets(q * k, big, s + o); }); }

static const float WATER = -0.010f;                                       // 水面多高
static inline float groove(v3 p) { return bell(p.z - 0.30f - 0.06f * gnl(V(p.x, 0, 0), 1.0f, 5), 0.27f); }     // 人踩出来的一道浅洼

// 离最近的石板多远；which 是哪一块，over 是比那一块的面高多少
static float slabs(v3 p, int* which, float* over) {
	float d = 9.0f; int w = 0; float o = 0;
	if (p.y > 0.12f) { if (which) *which = 0; if (over) *over = p.y; return p.y - 0.03f; }
	v3 e = p + V(gnl(p, 3.0f, 11), 0, gnl(p, 3.0f, 12)) * 0.050f;
	bool got = false; float dip = 0, bump = 0, thick = 0, rag = 0;          // 几样起伏大家共用，只算一次
	for (int i = 0; i < N; i++) for (int r = -1; r <= 1; r++) {
		const slab& s = S[i];
		v3 q = e - V((s.x0 + s.x1) * 0.5f + r * LEN, 0, (s.z0 + s.z1) * 0.5f);
		float hx = (s.x1 - s.x0) * 0.5f, hz = (s.z1 - s.z0) * 0.5f, out = std::fmax(std::fabs(q.x) - hx, std::fabs(q.z) - hz);
		if (out > 0.22f) { if (out - 0.17f < d) { d = out - 0.17f; w = i; o = p.y - s.up; } continue; }       // 断口最多往外鼓十七厘米
		if (!got) {
			got = true;
			dip = 0.015f * groove(p); bump = 0.005f * gnl(p, 2.3f, 13) + 0.0025f * gnl(p, 7.0f, 17); thick = 0.90f + 0.45f * gnl(p, 2.7f, 14);
			rag = 0.006f * facetl(p, V(1, 1, 1), 0.075f, 23) + 0.009f * loop(p, [](v3 u, int k) { return chips(u, 0.060f, 24 + k); });
		}
		bool front = i < FRONT;
		float t = s.up + s.roll * q.x + s.pitch * q.z - (front ? dip : 0.0f) + bump;
		t += front ? 0.015f * step01(-0.34f, -0.10f, q.z - hz) : 0.012f * step01(-0.68f, -0.92f, p.z);          // 边上高一点，水存得住
		// 朝镜头那头是断的：一块一块崩掉，深浅差十来厘米；缺一两个角
		float brk = 0.0f;
		if (front && q.z > hz - 0.30f) brk = loop(p, [&](v3 u, int k) { return 0.120f * chips(V(u.x, u.y * 0.6f, 0.31f * i + 0.15f * u.z), 0.25f, 21 + k) + 0.034f * chips(V(u.x, u.y, 0.31f * i + 0.3f * u.z), 0.090f, 22 + k); });
		float side = std::fmax(std::fmax(q.x - hx - s.sr * q.z, -q.x - hx + s.sl * q.z), std::fmax(-q.z - hz, q.z - hz + brk));
		float a = 0.785f + 0.5f * (rnd1(i, 31) - 0.5f), cx = (rnd1(i, 32) < 0.5f ? -1.0f : 1.0f);
		if (front) side = std::fmax(side, (cx * q.x - hx) * std::cos(a) + (q.z - hz) * std::sin(a) + 0.05f + 0.17f * rnd1(i, 33));
		side += rag;
		float y = std::fmax(p.y - t, t - s.thick * thick - p.y);
		float v = smax(side, y, 0.020f);
		if (v < d) { d = v; w = i; o = p.y - t; }
	}
	if (which) *which = w;
	if (over) *over = o;
	return d;
}

// 一块敲过的石头：大致方的，随便削掉几刀
static float hewn(v3 e, v3 r, uint32_t h) {
	float v = brick(e, r, 0.018f);
	for (int q = 0; q < 4; q++) {
		v3 n = norm(V((rnd(mixh(h + 21 + q * 5)) - 0.5f) * 1.6f, (rnd(mixh(h + 22 + q * 5)) - 0.45f) * 1.5f, 0.15f + 0.8f * rnd(mixh(h + 23 + q * 5))));
		float far = std::fabs(n.x) * r.x + std::fabs(n.y) * r.y + std::fabs(n.z) * r.z;
		v = smax(v, dot(e, n) - far * (0.70f + 0.16f * rnd(mixh(h + 24 + q * 5))), 0.008f);
	}
	return v;
}
// 垒路基的石头：大块、少几块，歪着，一多半让土埋了。远看是黑乎乎一整条，亮的只留石板那道断口
static float rubble(v3 p) {
	float r = 9.0f;
	if (p.z < 0.30f || p.y > -0.08f) return std::fmax(0.10f, std::fmax(0.42f - p.z, p.y + 0.18f));
	for (int row = 0; row < 2; row++) {
		const int M = row ? 7 : 8;
		const float W = LEN / M;
		int c = (int)std::floor(p.x / W - row * 0.5f);
		for (int i = c - 1; i <= c + 1; i++) {
			int k = ((i % M) + M) % M;
			uint32_t h = hsh(k, row, 7, 600 + ((VAR && k > 1 && k < M - 2) ? 1000 * VAR : 0));
			if (rnd(mixh(h + 9)) < (row ? 0.45f : 0.20f)) continue;
			v3 half = V(W * (0.26f + 0.30f * rnd(h)), (row ? 0.070f : 0.066f) + 0.075f * rnd(mixh(h + 1)), 0.16f);
			v3 at = V((i + row * 0.5f + 0.5f + 0.30f * (rnd(mixh(h + 2)) - 0.5f)) * W, (row ? -0.490f : -0.300f) + 0.10f * (rnd(mixh(h + 3)) - 0.5f), (row ? 0.80f : 0.665f) + 0.11f * (rnd(mixh(h + 4)) - 0.5f));
			v3 e = into(p - at, 0.55f * (rnd(mixh(h + 5)) - 0.5f), 0.34f * (rnd(mixh(h + 6)) - 0.5f), 0.62f * (rnd(mixh(h + 7)) - 0.5f));
			r = std::fmin(r, hewn(e, half, h));
		}
	}
	return r;
}
static float fallen(v3 p) {
	float r = 9.0f;
	int i = 0;
	for (const chunk& c : FALLEN) {
		i++;
		if (c.hx <= 0) continue;
		v3 q = p - V(c.x, c.y, c.z);
		if (len(q) > c.hx + c.hy + c.hz) { r = std::fmin(r, len(q) - (c.hx + c.hy + c.hz) * 0.8f); continue; }
		r = std::fmin(r, hewn(into(q, c.yaw, c.pitch, c.roll), V(c.hx, c.hy, c.hz), hsh(i, 5, VAR, 77)));
	}
	return r;
}
static float stones(v3 p) {
	float d = std::fmin(rubble(p), fallen(p));
	if (d > 0.08f || d < -0.10f) return d;
	return d + 0.012f * facetl(p, V(1, 1.2f, 1), 0.105f, 53) + 0.004f * facetl(p, V(1, 1, 1), 0.040f, 54);
}
// 土：石板底下掏进去一截，石头缝里填着，往下滑成一个坡；有几处滑下来一摊，把石头埋了一半
static float earth(v3 p) {
	float lean = 0.50f + 0.17f * step01(-0.17f, -0.34f, p.y) + 0.60f * sqr(step01(-0.32f, -0.72f, p.y)) + 0.030f * gnl(V(p.x, p.y, 0), 3.3f, 42);
	lean += (0.27f * step01(-0.12f, 0.36f, gnl(V(p.x, 0, 0), 1.25f, 44)) + 0.05f * gnl(V(p.x, 0, 0), 2.6f, 45)) * bell(p.y + 0.47f, 0.20f);
	float plug = -0.032f + 0.030f * step01(0.52f, 0.70f, p.z) + 0.022f * step01(-0.70f, -0.90f, p.z);          // 石板缝里的土，靠边的地方堵得高
	return std::fmax((p.z - lean) * 0.72f, p.y - plug - 0.006f * gnl(p, 6.0f, 43));
}
static float base(v3 p) {
	float d = slabs(p, nullptr, nullptr), b = earth(p);
	if (b < 0.14f && b > -0.16f) b += 0.016f * gnl(p, 7.0f, 55) + 0.006f * gnl(p, 21.0f, 56);
	return smin(std::fmin(d, stones(p)), b, 0.014f);
}

#ifndef GROUND_UNDER
extern "C" void prepare() {
	fill(G, BOX.lo, BOX.hi, 0.005f, [](v3 p) { return base(p); }, 3.0f);
	auto where = [](v3 p, v3 n) { return step01(0.02f, -0.05f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * step01(0.95f, 0.6f, n.y) * step01(0.5f, 0.7f, p.z); };
	erode(G, 90000, 200, 0.00010f, 0.016f, 0.30f, 0.45f, 2, where);
	soften(G, 2, 0.35f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 5);
}
#endif
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
#ifndef GROUND_HAND
#define GROUND_HAND(x) hand(x)                                            // 上头盖了别的、两头断面不一样的，右头就别借左头的了
#endif
static float body(v3 p) {
	float w = GROUND_HAND(p.x);
	return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, 0, 0)), w);
}

static float bed(v3 p) { return p.y + 0.35f + 0.010f * gn(p * 3.0f, 71); }
static float fresh(v3 p) { return 0.8f * step01(0.18f, 0.30f, gn(p * 2.6f, 91)) * step01(0.62f, 0.72f, p.z); }
static const crack CRACK[] = {
	{norm(V(0.92f, 0.05f, 0.40f)), 0.62f, 0.040f, 1.0f, 141},
	{norm(V(0.80f, 0.05f, -0.60f)), 1.55f, 0.040f, 1.0f, 151},
	{norm(V(0.97f, 0.10f, 0.20f)), 2.42f, 0.030f, 0.8f, 161},
};
static const seam SEAM[] = {{0.270f, 0.014f, 0.015f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.14f, 0.030f, -0.02f, -0.15f, 1}, {1, 2.52f, 0.016f, -0.03f, -0.18f, 2}, {1, 3.05f, 0.022f, -0.02f, -0.13f, 3}};
static float crown(v3) { return 0.0f; }
static float sore(v3 p) { return step01(-0.04f, -0.12f, p.y); }
static const float FILM = 0.8f;
static const float PITS = 0.45f;
#define OWN_SKIN
#define FOOT(p) ((p).y + 0.66f)
#include "limestone.hpp"

// 是石板、是石头还是土：0 石板，1 石头，2 土
static int what(v3 p, float* over, int* which = nullptr) {
	float d = slabs(p, which, over);
	if (d < 0.010f) return 0;
	float s = stones(p), e = earth(p);
	return d < s && d < e ? 0 : (s < 0.010f || s < e ? 1 : 2);
}
// 离这块石板左右两侧的面多远：负的在石板里头
static float side_of(v3 p, int i) {
	const slab& s = S[i];
	v3 e = p + V(gnl(p, 3.0f, 11), 0, gnl(p, 3.0f, 12)) * 0.050f;
	float hx = (s.x1 - s.x0) * 0.5f, near = 9.0f, best = -9.0f;
	for (int r = -1; r <= 1; r++) {
		float x = e.x - (s.x0 + s.x1) * 0.5f - r * LEN, z = e.z - (s.z0 + s.z1) * 0.5f;
		if (std::fabs(x) < near) { near = std::fabs(x); best = std::fmax(x - hx - s.sr * z, -x - hx + s.sl * z); }
	}
	return best;
}
// 面上汪着的水：水面平的，雨点打出一点点皱。返回比水面高多少，没水的地方很高
static float pond(v3 p) {
	if (p.y < -0.045f || p.y > 0.06f || p.z > 0.80f || p.z < -0.92f) return 9.0f;
	if (body(V(p.x, WATER - 0.030f, p.z)) > 0.0f) return 9.0f;                      // 底下得有东西托着
	return p.y - WATER - 0.0007f * gnl(p, 21.0f, 341) - 0.0003f * gnl(p, 55.0f, 342);
}
static float one_skin(v3 p, int off) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	float o; int k = what(p, &o);
	v3 u = p + V(0, 0, off * 0.017f);                                       // 甲乙两截的细纹不一样
	if (k < 2) {
		float r = rock_skin(p);
		// 面上让脚磨平了：细坑浅，凿痕还剩一点点
		if (k == 0 && o > -0.03f) r = mix(r, d + 0.0011f * fbm(u * 30.0f, 3, 301) + 0.0016f * gn(V(u.x * 9.0f + u.z * 60.0f, 0, u.z * 8.0f), 303) * step01(-0.1f, 0.3f, gn(u * 2.0f, 305)), 0.75f * step01(-0.03f, -0.006f, o));
		return r;
	}
	// 土：一团一团，嵌着砂粒，还有些核桃大的碎石头露出半个
	cell c = worley(u * 34.0f, 311), g = worley(u * 95.0f, 313), b = worley(u * V(10.0f, 13.0f, 10.0f), 317);
	d -= 0.0130f * step01(0.36f, 0.20f, b.f1 + 0.10f * gn(u * 60.0f, 318)) * (rnd(b.id) < 0.34f ? 1.0f : 0.0f);
	return d - 0.0060f * fbm(u * 17.0f, 3, 315, 0.55f) - 0.0040f * step01(0.6f, 0.1f, c.f1) - 0.0030f * step01(0.45f, 0.1f, g.f1) * (rnd(g.id) < 0.5f ? 1.0f : 0.0f) * step01(0.0f, 0.3f, gn(u * 4.0f, 329));
}
#ifndef GROUND_UNDER
static float skin(v3 p) {
	float d = loop(p, one_skin);
	if (d < 0.05f) d = std::fmin(d, std::fmax(pond(p), -0.004f));
	return d;
}
static float filled(v3 p) { float d = body(p); return d < 0.05f ? std::fmin(d, std::fmax(pond(p), -0.004f)) : d; }          // 网格照这个建：水把缝填平了
#endif
static Paint blend(Paint a, Paint b, float t) { return {mix(a.alb, b.alb, t), mix(a.rough, b.rough, t), mix(a.damp, b.damp, t)}; }
static inline Paint mix(Paint a, Paint b, float t) { return blend(a, b, t); }

static Paint ground_paint(v3 p, v3 n, float ao, float cave, float edge) {                          // 石板、石头、土本来的颜色，没有水
	return loop(p, [&](v3 q, int off) {
		float fl = FLOW.at(q + n * (FLOW.h * 0.3f));
		float o; int w = 0, k = what(q, &o, &w);
		v3 u = q + V(0, 0, off * 0.017f);
		Paint c;
		if (k < 2) {
			c = rock_paint(q, n, fl * (k ? 0.3f : 1.0f), ao, cave, edge);
			float top = k == 0 ? step01(-0.03f, -0.004f, o) * step01(0.5f, 0.9f, n.y) : 0.0f;
			c.alb = c.alb * (k ? 0.40f * mix(1.0f, 0.60f, step01(-0.26f, -0.60f, q.y)) : mix(0.88f, 0.125f * (1.0f + 0.9f * fbm(V(u.x * 2.3f, 0, u.z * 5.0f), 3, 351) + 0.5f * step01(0.1f, 0.4f, gn(V(u.x * 7.0f, 0, u.z * 13.0f), 353))), top));      // 路面让脚和雨磨得发黑，断口还是石头本来的颜色
			c.rough = mix(c.rough, 1.0f, top); c.damp = mix(c.damp, 0.12f, top);
			// 石板缝两侧糊着泥。逆光正打在上头，不压暗就一道缝一撮白，像撒了纸屑：三道里留一道浅的
			if (!k) c.alb = c.alb * mix(1.0f, rnd1(w * 2 + (n.x > 0), 79) < 0.34f ? 0.46f : 0.17f, step01(-0.032f, -0.008f, side_of(q, w)) * step01(0.003f, -0.007f, o));
		} else {
			float low = step01(-0.42f, -0.60f, q.y);
			float t = 0.098f * (1.0f + 0.40f * fbm(u * 4.0f, 3, 321) + 0.22f * gn(u * 46.0f, 323)) * (1.0f + 0.7f * edge) * mix(1.0f, 0.55f, cave) * mix(1.0f, 0.62f, low);
			c.alb = V(1.12f, 1.0f, 0.84f) * t; c.rough = 0.92f; c.damp = 0.55f + 0.35f * low;
			cell g = worley(u * 95.0f, 313), b = worley(u * V(10.0f, 13.0f, 10.0f), 317);
			c.alb = mix(c.alb, V(0.150f, 0.147f, 0.140f) * (0.65f + 0.6f * rnd(mixh(b.id + 3))) * mix(1.0f, 0.5f, cave) * mix(1.0f, 0.62f, low), step01(0.36f, 0.27f, b.f1 + 0.10f * gn(u * 60.0f, 318)) * (rnd(b.id) < 0.34f ? 1.0f : 0.0f));
			c.alb = mix(c.alb, V(0.26f, 0.26f, 0.25f), 0.6f * step01(0.0f, 0.3f, gn(u * 4.0f, 329)) * step01(0.40f, 0.20f, g.f1) * (rnd(g.id) < 0.5f ? 1.0f : 0.0f) * (rnd(mixh(g.id)) < 0.5f ? 1.0f : 0.0f));
		}
		// 苔：石板缝里、石头朝天的肩上
		float lip = step01(0.05f, 0.35f, gn(u * 3.6f, 331) + 0.25f * gn(u * 15.0f, 333) + 0.35f * cave) * (k == 0 ? step01(-0.012f, -0.03f, o) * step01(0.1f, 0.5f, n.y) : step01(0.15f, 0.65f, n.y));
		c.alb = mix(c.alb, V(0.080f, 0.102f, 0.050f) * (1.0f + 0.8f * gn(u * 75.0f, 335) + 0.5f * edge) * mix(1.0f, 0.35f, cave), 0.85f * lip);
		c.rough = mix(c.rough, 0.96f, 0.85f * lip);
		return c;
	});
}
static Paint watered(Paint c, v3 p, v3 n) {                                                   // 汪着水的地方盖上水
	float h = pond(p);
	if (h < 0.05f && n.y > 0.8f) {
		// 水边一圈湿的，发黑；水面映着天，贴着看是亮的：这道亮画在颜色图里，哪间房的光都认得出是水。雨点打皱的地方断开
		c.alb = c.alb * mix(1.0f, 0.55f, step01(0.018f, 0.0f, h)); c.damp = std::fmax(c.damp, 0.6f * step01(0.012f, 0.0f, h));
		// 一道一道横着断开，中间亮、边上淡，别像刷了白漆
		float calm = step01(-0.30f, 0.30f, gnl(V(p.x * 0.8f, 0, p.z * 3.0f), 3.1f, 361) + 0.55f * gnl(V(p.x, 0, p.z * 5.0f), 8.0f, 362));
		float deep = step01(0.001f, 0.009f, body(p));
		c = blend(c, {V(0.30f, 0.305f, 0.31f) * mix(0.16f, 1.0f, calm) * mix(0.55f, 1.0f, deep), 0.32f, 0.35f}, step01(0.0016f, 0.0002f, h));
	}
	return c;
}
#ifndef GROUND_UNDER
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { (void)flow; return watered(ground_paint(p, n, ao, cave, edge), p, n); }
#include "kernels.hpp"
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) out[((size_t)k * ny + j) * nx + i] = filled(V(ox + i * h, oy + j * h, oz + k * h));
}
#endif
