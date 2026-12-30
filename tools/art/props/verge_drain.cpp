// 路前头的地，第二件：石砌的水沟。从路底下的涵洞口钻出来，斜着往右下走出画外；盖板塌了一半，一块断在沟里拦了一道小坎，露出来的水一截一截地亮。
// 谁做的：修路的人砌的，两边两层毛石，上头横着盖长石板，好让牛车从上头过。
// 怎么坏的：沟边的土让水泡软了，靠里那排石头往沟里挤，盖板一头落了空，压断的压断，滑下去的滑下去；后来清沟的人把淤泥都甩在沟那边，堆成一道长草的土埂。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 22;
#define VERGE_TOP -0.34f
#include "verge.hpp"
static const trail WAY = {{2.02f, 0, 0.70f}, {2.12f, 0, 1.70f}, {2.62f, 0, 3.40f}, {3.45f, 0, 5.20f}, {4.55f, 0, 7.10f}, {5.75f, 0, 9.00f}, {6.75f, 0, 10.70f}};
static const float WIDE = 0.300f;                                         // 沟里头半宽
static inline float level(float s) { return -0.862f - 0.034f * step01(4.52f, 4.75f, s) - 0.0035f * s; }          // 水面：塌下去的那块盖板拦了一道坎
static inline float tufts(float x, float z) {
	const float u = x + 0.25f * gn(V(x * 1.3f, 3.5f, z * 1.3f), 2408), v = z + 0.25f * gn(V(x * 1.3f, 6.5f, z * 1.3f), 2408);
	const float n = gn(V(u * 1.05f, 0.5f, v * 0.95f), 2409) + 0.45f * gn(V(u * 2.7f, 0.5f, v * 2.6f), 2418) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 2419);
	return step01(0.02f, 0.22f, n) * (0.50f + 0.9f * sat(n));
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.5f, 3.0f, z);
	float s; const float t = WAY.at(x, z, &s), a = std::fabs(t);
	y += far * (0.040f * gn(V(x * 0.60f, 0.5f, z * 0.45f), 2403) + 0.026f * gn(V(x * 1.6f, 0.5f, z * 1.2f), 2404) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 2405));
	// 清沟甩出来的土埂，在沟那边；沟这边踩平了，低
	const float heap = (0.150f + 0.110f * gn(V(s * 0.75f, 0.5f, 0.5f), 2406)) * bell(t - 1.18f - 0.16f * gn(V(s * 0.9f, 2.5f, 0.5f), 2406), 0.46f) * step01(1.9f, 3.1f, s);
	y += std::fmax(heap, 0.0f) + 0.030f * step01(0.30f, 0.60f, t) * far - 0.030f * bell(t + 0.75f, 0.45f) * far;
	y += far * 0.120f * tufts(x, z) * std::fmax(step01(1.5f, 2.1f, t), step01(1.15f, 1.9f, -t));
	// 左下角一坨黑土坡，右边远处再一坨
	y += 0.300f * bell(std::hypot((x - 1.35f) / 1.55f, (z - 9.55f) / 0.95f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 2423), 0.80f) + 0.130f * bell(std::hypot((x - 6.6f) / 1.0f, (z - 5.4f) / 0.8f) + 0.20f * gn(V(x * 1.3f, 4.5f, z * 1.3f), 2423), 0.80f);
	// 沟：两边是石头砌的，土只挖到石头背后
	const float cut = step01(WIDE + 0.17f, WIDE + 0.06f, a);
	y = mix(y, std::fmin(y, -1.160f + 0.030f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 2407)), cut);
	return y;
}
static float WATER(float x, float z) { float s; const float t = WAY.at(x, z, &s); return std::fabs(t) < WIDE + 0.10f ? level(s) : -9.0f; }
static const float STONE_LIT = 0.86f;
static float BRIGHT(float x, float z) { const float t = WAY.at(x, z) + 0.10f * gn(V(x * 2.3f, 0.5f, z * 2.3f), 2430) + 0.05f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 2430); return step01(0.72f, 0.54f, t) * step01(-1.28f, -1.02f, t); }      // 亮的是沟沿和沟这边踩出来的一溜泥道，挨着黑沟
static float SPARED(float x, float z) { const float t = std::fabs(WAY.at(x, z)); return step01(WIDE + 0.22f, WIDE + 0.5f, t) * mix(1.0f, 0.3f, tufts(x, z)); }
static mixes TILT(float x, float z) {
	float s; const float t = WAY.at(x, z, &s); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.35f * step01(0.7f, 1.2f, t) + 0.25f * step01(1.3f, 2.0f, -t) - 0.7f * bell(t + 0.70f, 0.45f) - 0.30f * step01(2.4f, 1.6f, z);
	m.grit = 0.30f * bell(t + 0.62f, 0.35f) - 0.12f;
	m.litter = 0.22f * bell(t + 0.55f, 0.30f) + 0.05f;
	return m;
}
static void across(std::vector<block>& q, float s, float o, float y, v3 half, float turn, float pitch, float roll, int seed, float tone, int broken, float split = 0.0f, float snap = 0.0f) {       // 横搭在沟上的盖板：长边跨着沟
	const v3 c = WAY.pos(s); const float w = WAY.yaw(s);
	q.push_back({V(c.x + o * std::sin(w), y, c.z - o * std::cos(w)), half, w + 1.5708f + turn, pitch, roll, seed, 0.62f, broken, 0, tone, 0.010f, snap, 0.012f, split});
}
static void STONES(std::vector<block>& q) {
	// 盖板。头几块是给 STONE_WALK 认的，别挪次序
	across(q, 1.62f, 0.02f, -0.742f, V(0.500f, 0.062f, 0.225f),  0.05f,  0.02f,  0.02f, 2501, 0.95f, 2);
	across(q, 2.12f, -0.03f, -0.752f, V(0.480f, 0.056f, 0.235f), -0.06f, -0.03f, -0.03f, 2502, 0.88f, 2, 0.22f);
	across(q, 2.70f, 0.04f, -0.775f, V(0.470f, 0.060f, 0.210f),  0.10f,  0.05f,  0.09f, 2503, 0.92f, 3);
	across(q, 3.38f, 0.10f, -0.870f, V(0.455f, 0.058f, 0.225f),  0.22f,  0.10f, -0.42f, 2504, 1.00f, 2);          // 一头落进沟里，斜着，朝右上的面亮
	across(q, 4.55f, -0.02f, -0.905f, V(0.330f, 0.055f, 0.220f), -0.30f, 0.16f,  0.10f, 2505, 0.90f, 3);         // 断在沟里，拦着水
	across(q, 5.72f, 0.00f, -0.748f, V(0.540f, 0.070f, 0.260f), -0.08f, -0.02f,  0.03f, 2506, 0.98f, 2);           // 还架着的一块，人就从这儿跨过去
	across(q, 7.05f, 0.40f, -0.790f, V(0.300f, 0.056f, 0.215f),  0.16f,  0.06f, -0.20f, 2507, 0.86f, 3);          // 只剩那边半截
	across(q, 7.75f, -0.98f, -0.800f, V(0.440f, 0.054f, 0.220f), 0.75f, 0.05f, 0.04f, 2508, 0.92f, 2, -0.30f);     // 撬起来撂在这边岸上的
	// 涵洞口：一块长石板压着，两边毛石
	q.push_back({V(2.06f, -0.672f, 1.485f), V(0.640f, 0.085f, 0.215f), 0.04f, 0.05f, 0.025f, 2511, 0.80f, 3, 0, 0.90f, 0, 0, 0.018f, 0});
	drop_stone(q, 1.38f, 1.56f, V(0.235f, 0.165f, 0.185f), 0.30f, 0.12f, -0.10f, 2512, 0.42f, 0.85f, 1.0f, 3, 0.016f); drop_stone(q, 2.78f, 1.60f, V(0.260f, 0.150f, 0.190f), -0.25f, 0.10f, 0.12f, 2513, 0.44f, 0.82f, 1.0f, 3, 0.016f); drop_stone(q, 0.92f, 1.72f, V(0.170f, 0.110f, 0.140f), 0.9f, 0.05f, 0.1f, 2514, 0.42f, 0.8f);
	// 两边的砌石，两层；这边上层掉了几块，那边往沟里歪
	int k = 0;
	for (int side = 0; side < 2; side++) for (int row = 0; row < 2; row++) {
		float s = 0.60f + 0.13f * (side + 2 * row);
		while (s < WAY.end() - 0.35f) {
			const int h = k++; const float L = 0.165f + 0.170f * rnd1(h, 2421), m = s + L; s += 2.0f * L + 0.012f;
			if (row && !side && rnd1(h, 2422) < 0.22f) continue;
			const float o = (side ? 1.0f : -1.0f) * (WIDE + 0.105f + 0.025f * (rnd1(h, 2424) - 0.5f) - (side && row ? 0.045f * step01(0.4f, 0.9f, rnd1(h, 2425)) : 0.0f)), w = WAY.yaw(m); const v3 c = WAY.pos(m);
			const float hy = row ? 0.088f + 0.030f * rnd1(h, 2426) : 0.115f, ground = set_on(c.x + 2.0f * o * std::sin(w), c.z - 2.0f * o * std::cos(w)), top = std::fmin(ground + 0.015f + 0.045f * (rnd1(h, 2427) - 0.4f), side ? -0.690f : -0.770f);
			q.push_back({V(c.x + o * std::sin(w), row ? top - hy : -1.045f, c.z - o * std::cos(w)), V(L, hy, 0.115f + 0.035f * rnd1(h, 2428)), w + 0.10f * (rnd1(h, 2429) - 0.5f), 0.16f * (rnd1(h, 2430) - 0.5f), 0.08f * (rnd1(h, 2431) - 0.5f), 2520 + h, 0.90f, 1, 0, 0.70f + 0.30f * rnd1(h, 2432), 0, 0, 0.012f, 0});
		}
	}
	// 滚进沟里的、踢到岸上的
	for (int i = 0; i < 9; i++) { const float s = 2.95f + 6.6f * rnd1(i, 2433), o = 0.36f * (rnd1(i, 2434) - 0.5f), r = 0.055f + 0.060f * rnd1(i, 2435), w = WAY.yaw(s); const v3 c = WAY.pos(s); q.push_back({V(c.x + o * std::sin(w), level(s) - r * 0.45f, c.z - o * std::cos(w)), V(r * 1.3f, r * 0.8f, r), 6.28f * rnd1(i, 2436), 0.3f * (rnd1(i, 2437) - 0.5f), 0.4f * (rnd1(i, 2438) - 0.5f), 2700 + i, 1.0f, 1, 0, 0.8f, 0, 0, 0, 0}); }
	for (int i = 0; i < 44; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 2450), z = 1.80f + 8.0f * rnd1(i, 2451), t = std::fabs(WAY.at(x, z)); if (t < 0.62f) continue;
		const float r = 0.030f + 0.080f * std::pow(rnd1(i, 2452), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 2453)), r * (0.55f + 0.3f * rnd1(i, 2454)), r), 6.28f * rnd1(i, 2455), 0.4f * (rnd1(i, 2456) - 0.5f), 0.4f * (rnd1(i, 2457) - 0.5f), 2720 + i, 0.25f + 0.25f * rnd1(i, 2458), 0.65f + 0.3f * rnd1(i, 2459), 1.0f, 1, 0.0f);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define STONE_WALK(id) ((id) < 8)
#include "verge_skin.hpp"
