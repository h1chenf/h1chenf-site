// 路前头的地，第四件：荒掉的水田。一道弯弯的田埂从右后头绕到左边，再折回右下走出画外；埂里头还汪着水，稻茬一行一行立在水里，顺着埂弯。
// 谁做的：种田的人一锹一锹拍出来的埂，走成了路，顶上踩得光溜溜的。
// 怎么坏的：没人种了。埂在左下头叫水冲开一个口子，后来有人拿几块石头堵过，没堵住，水从石头缝里漏出来，外头冲出一小片泥扇子。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 24;
#define VERGE_TOP -0.34f
#include "verge.hpp"
static const trail WAY = {{7.05f, 0, 0.70f}, {6.70f, 0, 1.75f}, {5.35f, 0, 2.70f}, {3.45f, 0, 3.55f}, {2.05f, 0, 4.95f}, {1.75f, 0, 6.65f}, {2.75f, 0, 8.20f}, {4.55f, 0, 9.35f}, {6.30f, 0, 10.70f}};
static const float FLAT = -0.868f, GAP = 9.35f;                              // 田里的水面；豁口在埂上多远的地方
static inline float inner(float t) { return t; }                            // 田在线的右边，埂弯着抱住它
static inline float tufts(float x, float z) {
	const float u = x + 0.25f * gn(V(x * 1.3f, 3.5f, z * 1.3f), 2808), v = z + 0.25f * gn(V(x * 1.3f, 6.5f, z * 1.3f), 2808);
	const float n = gn(V(u * 1.10f, 0.5f, v * 0.95f), 2809) + 0.45f * gn(V(u * 2.8f, 0.5f, v * 2.5f), 2818) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 2819);
	return step01(0.02f, 0.22f, n) * (0.50f + 0.9f * sat(n));
}
// 稻茬：顺着埂一行一行，隔二十四厘米一丛；有的烂没了，有的倒在水里
struct stub { v3 at; float r, tall, lean, dir; int seed; };
static std::vector<stub> STUB;
static bool sow() {
	int id = 0;
	for (int row = 0; row < 15; row++) {
		const float off = 0.66f + 0.265f * row;
		for (float s = 1.6f; s < WAY.end() - 0.2f; s += 0.235f) {
			const int h = id++; const v3 c = WAY.pos(s); const float w = WAY.yaw(s), o = off + 0.05f * (rnd1(h, 2820) - 0.5f), x = c.x + o * std::sin(w) + 0.05f * (rnd1(h, 2821) - 0.5f), z = c.z - o * std::cos(w) + 0.05f * (rnd1(h, 2822) - 0.5f);
			if (x < 0.5f || x > 7.35f || z < 2.2f || z > 10.1f) continue;
			const float t = WAY.at(x, z); if (inner(t) < off - 0.10f) continue;                       // 埂往里弯的地方，两边种的会撞在一起
			const float there = 0.62f + 0.55f * gn(V(x * 0.75f, 0.5f, z * 0.75f), 2823) - 0.05f * step01(8.5f, 9.8f, z); if (rnd1(h, 2824) > there) continue;
			STUB.push_back({V(x, FLAT - 0.055f, z), 0.024f + 0.014f * rnd1(h, 2825), 0.105f + 0.080f * rnd1(h, 2826), 0.20f + 0.65f * std::pow(rnd1(h, 2827), 2.0f), 6.28f * rnd1(h, 2828), h});
		}
	}
	return true;
}
static const bool SOWN = sow();
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.8f, z); float s; const float t = WAY.at(x, z, &s), a = std::fabs(t), in = step01(0.20f, 0.44f, inner(t));
	y += far * (0.046f * gn(V(x * 0.58f, 0.5f, z * 0.45f), 2803) + 0.026f * gn(V(x * 1.6f, 0.5f, z * 1.2f), 2804) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 2805));
	y += far * 0.130f * tufts(x, z) * step01(0.75f, 1.35f, -t);                                              // 埂外头是荒地
	y += 0.290f * bell(std::hypot((x - 0.95f) / 1.30f, (z - 9.50f) / 0.95f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 2806), 0.80f);     // 左下角一坨黑坡
	// 田底：平的，一脚一脚踩出来的坑；水浅，几处泥露头
	const float bed = FLAT - 0.060f + 0.040f * gn(V(x * 0.7f, 0.5f, z * 0.7f), 2807) + 0.026f * gn(V(x * 2.1f, 0.5f, z * 2.1f), 2810) + 0.012f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 2811) + 0.075f * step01(0.16f, 0.40f, gn(V(x * 0.62f, 2.5f, z * 0.62f), 2812));
	y = mix(y, bed, in * step01(1.5f, 2.3f, z + 0.3f * gn(V(x * 1.4f, 0.5f, 0.5f), 2813)));
	{ const float e = x + 0.30f * gn(V(0.5f, 0.5f, z * 0.8f), 2831) + 0.11f * gn(V(x * 2.0f, 0.5f, z * 2.6f), 2832) + 0.04f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 2833); y = mix(y, std::fmax(y, -0.795f + 0.05f * gn(V(x * 1.7f, 0.5f, z * 1.5f), 2834)), in * step01(6.42f, 6.86f, e)); }          // 右头是另一道塌平了的埂，水就停在它跟前
	// 埂：顶上踩平了，朝田里那边直、朝外那边缓；一段宽一段窄
	const float gap = bell(s - GAP, 0.26f), wide = 0.170f + 0.050f * gn(V(s * 0.9f, t > 0 ? 0.5f : 3.5f, 0.5f), 2814) + 0.022f * gn(V(s * 3.7f, t > 0 ? 0.5f : 3.5f, 0.5f), 2815);
	const float crest = -0.655f + 0.026f * gn(V(s * 1.0f, 0.5f, 0.5f), 2816) + 0.011f * gn(V(s * 3.4f, t * 3.0f, 0.5f), 2817) - 0.012f * bell(t, 0.12f) - 0.215f * gap - 0.10f * step01(1.9f, 0.9f, s) * 0.0f;
	const float slope = t > 0 ? 1.35f : 0.62f, over = std::fmax(a - wide, 0.0f);
	const float bund = crest - slope * std::pow(over, 1.10f) - 0.012f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 2829) * step01(0.0f, 0.1f, over);
	y = smax(y, bund, 0.045f);
	y -= 0.050f * std::exp(-sqr((s - GAP) / 0.10f)) * step01(0.95f, 0.5f, -t) * step01(-0.5f, 0.0f, -t);          // 水从口子里漏出去冲的沟
	return y;
}
static float WATER(float x, float z) { float s; const float t = WAY.at(x, z, &s); return inner(t) > 0.12f && z > 1.9f && z < 10.25f && x < 7.30f ? FLAT : -9.0f; }
static const float STONE_LIT = 0.74f;
static float BRIGHT(float x, float z) { float s; const float t = WAY.at(x, z, &s) + 0.035f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 2830); return step01(0.34f, 0.22f, std::fabs(t)); }          // 亮的就是埂顶上踩光的那一溜
static float SPARED(float x, float z) { const float t = WAY.at(x, z); return step01(0.15f, 0.32f, std::fabs(t)) * mix(1.0f, 0.3f, tufts(x, z)) * (inner(t) > 0.35f ? 0.15f : 1.0f); }
static mixes TILT(float x, float z) {
	float s; const float t = WAY.at(x, z, &s), a = std::fabs(t); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.34f * step01(0.5f, 1.1f, -t) + 0.55f * bell(a - 0.30f, 0.09f) - 0.9f * step01(0.24f, 0.12f, a) - 0.8f * step01(0.30f, 0.5f, inner(t)) - 0.25f * step01(2.2f, 1.6f, z);
	m.grit = -0.16f + 0.28f * bell(s - GAP, 0.30f) * step01(-0.1f, 0.3f, -t);
	m.bar = 0.85f * step01(0.32f, 0.50f, inner(t));
	m.litter = 0.18f * bell(inner(t) - 0.42f, 0.10f) - 0.05f;
	return m;
}
static void STONES(std::vector<block>& q) {
	// 堵口子的
	for (int i = 0; i < 8; i++) { const float s = GAP - 0.24f + 0.068f * i; const v3 c = WAY.pos(s); const float w = WAY.yaw(s), o = 0.10f * (rnd1(i, 2840) - 0.5f) + (i % 3 == 0 ? -0.16f : 0.0f), r = 0.070f + 0.055f * rnd1(i, 2841);
		q.push_back({V(c.x + o * std::sin(w), -0.850f + 0.030f * (i & 1) + 0.03f * rnd1(i, 2842), c.z - o * std::cos(w)), V(r * 1.35f, r * 0.85f, r), 6.28f * rnd1(i, 2843), 0.5f * (rnd1(i, 2844) - 0.5f), 0.6f * (rnd1(i, 2845) - 0.5f), 2850 + i, 0.95f, 2, 0, 0.80f + 0.2f * rnd1(i, 2846), 0, 0, 0.014f, 0}); }
	// 从田里捡出来扔在埂边上的一堆，常年没人动，半截长在土里
	for (int i = 0; i < 9; i++) { const float a = 6.28f * rnd1(i, 2860), r = 0.42f * std::sqrt(rnd1(i, 2861)), h = 0.075f + 0.085f * rnd1(i, 2862); drop_stone(q, 2.70f + r * std::cos(a) * 1.2f, 3.02f + r * std::sin(a) * 0.7f, V(h * 1.3f, h * 0.85f, h), 6.28f * rnd1(i, 2863), 0.4f * (rnd1(i, 2864) - 0.5f), 0.5f * (rnd1(i, 2865) - 0.5f), 2870 + i, 0.28f, 0.70f + 0.25f * rnd1(i, 2866), 1.0f, 2, 0.012f); }
	drop_stone(q, 6.30f, 6.70f, V(0.36f, 0.21f, 0.27f), 0.45f, 0.08f, -0.14f, 2881, 0.42f, 0.85f, 1.0f, 3, 0.020f);                          // 田当中搬不走的一块
	for (int i = 0; i < 34; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 2883), z = 1.75f + 8.1f * rnd1(i, 2884), t = WAY.at(x, z); if (t > -0.42f) continue;
		const float r = 0.030f + 0.080f * std::pow(rnd1(i, 2885), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 2886)), r * (0.55f + 0.3f * rnd1(i, 2887)), r), 6.28f * rnd1(i, 2888), 0.4f * (rnd1(i, 2889) - 0.5f), 0.4f * (rnd1(i, 2890) - 0.5f), 2900 + i, 0.25f + 0.25f * rnd1(i, 2891), 0.65f + 0.3f * rnd1(i, 2892), 1.0f, 1, 0.0f);
	}
}
// 一丛稻茬：底下一把攥着，往上散开，齐齐割断过，这几年烂得长长短短
static float straw(v3 p, int* which) {
	float d = 9.0f; *which = -1; if (p.y > FLAT + 0.20f || p.y < FLAT - 0.20f) return std::fabs(p.y - FLAT) - 0.17f;
	for (const stub& b : STUB) {
		const float ex = p.x - b.at.x, ez = p.z - b.at.z, h = std::hypot(ex, ez); if (h > 0.30f) { d = std::fmin(d, h - 0.17f); continue; }
		const float y = p.y - b.at.y, u = sat(y / b.tall), cx = ex - b.lean * 0.6f * y * std::cos(b.dir), cz = ez - b.lean * 0.6f * y * std::sin(b.dir), a = std::atan2(cz, cx), r = std::hypot(cx, cz);
		const float top = b.tall * (0.80f + 0.45f * gn(V(std::cos(a) * 1.7f, b.seed * 0.7f, std::sin(a) * 1.7f), 2893) - 0.5f * r / b.r * 0.12f);
		const float R = b.r * (0.80f + 0.50f * u) * (1.0f + 0.30f * gn(V(std::cos(a) * 2.6f, y * 5.0f + b.seed * 1.3f, std::sin(a) * 2.6f), 2894));
		const float v = smax(r - R, std::fmax(y - top, -0.05f - y), 0.010f) * 0.8f;
		if (v < d) { d = v; *which = b.seed; }
	}
	return d;
}
static float extra(v3 p, int* k) { int w; *k = 10; return straw(p, &w); }
static float extra_skin(v3 p, float d, int) { int w; straw(p, &w); return d + 0.0040f * gn(V(p.x * 150.0f, p.y * 14.0f, p.z * 150.0f), 2895) + 0.0022f * gn(V(p.x * 330.0f, p.y * 20.0f, p.z * 330.0f), 2896); }
static Paint extra_paint(v3 p, v3 n, float, float cave, float edge, int) {
	const float up = step01(FLAT + 0.02f, FLAT + 0.14f, p.y), t = (0.035f + 0.050f * up) * (1.0f + 0.8f * gn(V(p.x * 150.0f, p.y * 14.0f, p.z * 150.0f), 2895) + 0.5f * edge) * mix(1.0f, 0.4f, cave);
	LEANING = 0.35f * step01(0.4f, 0.8f, n.y); return {V(1.10f, 1.0f, 0.82f) * t, 0.90f, 0.35f};
}
#include "verge_skin.hpp"
