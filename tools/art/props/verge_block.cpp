// 路前头的地，第十六件：山崩下来的大石头。六块，最大的有半人高，叠着、靠着停在路前头，越往左前头越小；石头当中夹着一条窄窄的亮，是水从石头底下钻过去，斜着绕出来的。
// 谁做的：山。那年下了七天雨，上头那道崖掉了一角。怎么坏的：最大的那块摔下来的时候裂成两半，裂口还新着；它砸出来的坑里汪着水。
// 影子：右后头一大块黑，斜顶；往左前头矮下去，几块各朝各的方向歪着；当中弯弯一道亮。石头的顶都是斜的，一边高一边低，不并排，不对称。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 114;
#define VERGE_TOP 0.12f
#include "verge.hpp"
#include "crag.hpp"
static const crag ROCK[] = {
	// 最大的，裂成两半：左半还立着，右半往右后倒开一点
	{V(5.300f, -0.960f, 4.700f), 1.45f, V(0.42f, 0.88f, 0.20f), 0.190f, 0.045f, 61, {{0.36f, 0.90f, 0.24f, 0.560f}, {-0.80f, 0.40f, 0.44f, 0.780f}, {0.96f, 0.10f, 0.28f, 0.520f}, {0.10f, 0.16f, 0.98f, 0.620f}, {-0.96f, 0.02f, -0.28f, 0.900f}, {-0.10f, 0.20f, -1.00f, 0.740f}, {-0.36f, 0.70f, 0.62f, 0.640f}, {0.30f, 0.66f, -0.68f, 0.700f}, {0.00f, -1.00f, 0.00f, 0.500f}}, 9, 0.090f, 0.030f},
	{V(6.420f, -0.860f, 4.380f), 1.20f, V(0.62f, 0.76f, 0.18f), 0.170f, 0.040f, 62, {{0.62f, 0.76f, 0.18f, 0.470f}, {-0.95f, 0.20f, 0.24f, 0.420f}, {0.90f, 0.20f, 0.38f, 0.520f}, {0.06f, 0.12f, 0.99f, 0.560f}, {0.10f, 0.20f, -1.00f, 0.640f}, {-0.40f, 0.90f, 0.10f, 0.520f}, {0.50f, 0.30f, 0.80f, 0.600f}, {0.00f, -1.00f, 0.00f, 0.420f}}, 8, 0.070f, 0.026f},
	// 靠在它左前头的一条长的，一头翘着
	{V(3.720f, -0.830f, 5.900f), 1.05f, V(-0.30f, 0.93f, 0.22f), 0.120f, 0.032f, 63, {{-0.30f, 0.93f, 0.22f, 0.330f}, {-0.86f, -0.10f, 0.50f, 0.740f}, {0.30f, 0.16f, 0.94f, 0.360f}, {0.92f, 0.34f, 0.18f, 0.660f}, {-0.34f, 0.16f, -0.93f, 0.380f}, {-0.60f, 0.50f, 0.62f, 0.600f}, {0.00f, -1.00f, 0.00f, 0.340f}}, 7, 0.060f, 0.022f},
	// 左前头三块，一块比一块小
	{V(2.050f, -0.790f, 7.150f), 0.72f, V(0.24f, 0.90f, -0.36f), 0.105f, 0.028f, 64, {{0.24f, 0.90f, 0.34f, 0.330f}, {-0.76f, 0.30f, 0.58f, 0.440f}, {0.60f, 0.10f, 0.80f, 0.400f}, {0.93f, 0.30f, -0.20f, 0.480f}, {-0.90f, 0.10f, -0.42f, 0.460f}, {0.10f, 0.16f, -1.00f, 0.420f}, {-0.30f, 0.80f, -0.50f, 0.380f}, {0.00f, -1.00f, 0.00f, 0.320f}}, 8, 0.050f, 0.018f},
	{V(6.950f, -0.810f, 7.700f), 0.78f, V(-0.50f, 0.84f, 0.20f), 0.095f, 0.026f, 65, {{-0.50f, 0.84f, 0.20f, 0.300f}, {-0.90f, 0.06f, 0.42f, 0.420f}, {0.24f, 0.20f, 0.95f, 0.360f}, {0.95f, 0.28f, 0.10f, 0.330f}, {0.10f, 0.10f, -0.99f, 0.440f}, {0.30f, 0.90f, 0.30f, 0.340f}, {0.00f, -1.00f, 0.00f, 0.300f}}, 7, 0.045f, 0.016f},
	{V(3.150f, -0.840f, 8.800f), 0.56f, V(0.10f, 0.96f, 0.26f), 0.080f, 0.022f, 66, {{0.34f, 0.90f, 0.26f, 0.235f}, {-0.94f, 0.20f, 0.28f, 0.370f}, {-0.20f, 0.12f, 0.97f, 0.270f}, {0.80f, 0.20f, 0.56f, 0.330f}, {0.30f, 0.10f, -0.95f, 0.330f}, {-0.46f, 0.86f, -0.20f, 0.260f}, {0.00f, -1.00f, 0.00f, 0.260f}}, 7, 0.036f, 0.014f},
};
static const int ROCKS = sizeof(ROCK) / sizeof(ROCK[0]);
static const trail SEEP = {{7.45f, 0, 2.60f}, {6.30f, 0, 3.05f}, {4.90f, 0, 3.20f}, {4.05f, 0, 3.90f}, {4.25f, 0, 4.85f}, {4.45f, 0, 5.70f}, {4.90f, 0, 6.60f}, {4.70f, 0, 7.70f}, {4.10f, 0, 8.70f}, {4.35f, 0, 10.60f}};
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.4f, 3.5f, z * 1.4f), 11808), v = z + 0.24f * gn(V(x * 1.4f, 6.5f, z * 1.4f), 11808);
	const float n = gn(V(u * 1.20f, 0.5f, v * 1.00f), 11809) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.6f), 11818) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 11819);
	return step01(0.04f, 0.24f, n) * (0.45f + 0.9f * sat(n));
}
static float seep(float x, float z, float* s) { const float a = SEEP.at(x, z, s) + 0.07f * gn(V(x * 1.9f, 0.5f, z * 1.9f), 11801) + 0.03f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 11802); return std::fabs(a) / (0.27f + 0.16f * bell(*s - 7.4f, 1.0f) + 0.12f * gn(V(*s * 1.1f, 0.5f, 0.5f), 11803)); }
static inline float level(float s) { return -0.800f - 0.0070f * s; }
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.4f, z); float s; const float t = seep(x, z, &s);
	y += far * (0.050f * gn(V(x * 0.62f, 0.5f, z * 0.48f), 11804) + 0.022f * gn(V(x * 1.7f, 0.5f, z * 1.3f), 11805)) + far * 0.090f * tufts(x, z) * step01(1.2f, 1.9f, t);
	for (int i = 0; i < ROCKS; i++) {                                                     // 砸下来的坑：跟前陷进去，前头那边拱起来一道
		const crag& c = ROCK[i]; const float r = std::hypot(x - c.at.x, (z - c.at.z) * 1.05f) / c.R + 0.14f * gn(V(x * 1.8f, i * 3.1f, z * 1.8f), 11806);
		y += c.R * (0.085f * bell(r - 1.02f, 0.20f) * step01(-0.6f, 0.5f, (z - c.at.z) / c.R) - 0.060f * step01(0.90f, 0.60f, r));
	}
	const float L = level(s), bed = L - 0.035f + 0.024f * gn(V(x * 3.4f, 0.5f, z * 3.4f), 11807);
	return mix(y, std::fmin(y, bed), step01(1.16f, 0.90f, t) * step01(1.9f, 2.6f, z));
}
static float WATER(float x, float z) { float s; const float t = seep(x, z, &s); return t < 1.25f && z > 2.0f ? level(s) : -9.0f; }
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.42f
#define STONE_LEAN 0.12f
#define HUSH_ROCK 1
static float BRIGHT(float x, float z) { float s; const float t = seep(x, z, &s); return step01(1.15f, 0.92f, t); }
static float SPARED(float x, float z) { float s; const float t = seep(x, z, &s); return 0.35f * mix(1.0f, 0.3f, tufts(x, z)) * step01(0.95f, 1.25f, t); }
static mixes TILT(float x, float z) {
	float s; const float t = seep(x, z, &s); mixes m{0.0f, 0.0f, 0.0f}; float near_ = 9.0f; for (const crag& c : ROCK) near_ = std::fmin(near_, std::hypot(x - c.at.x, z - c.at.z) / c.R);
	m.sod = 0.28f * step01(1.1f, 1.5f, t) - 0.8f * step01(1.05f, 0.9f, t) - 0.35f * step01(1.35f, 1.0f, near_); m.grit = 0.45f * step01(1.45f, 1.05f, near_) + 0.35f * step01(1.0f, 0.8f, t) - 0.16f; m.litter = 0.10f * bell(near_ - 1.1f, 0.15f) - 0.03f;
	return m;
}
static void STONES(std::vector<block>& q) {
	for (int i = 0; i < 88; i++) {                                                        // 摔碎了崩出来的：多在大石头左前头，越远越小
		const int c = i % ROCKS; const float a = 0.9f + 2.2f * rnd1(i, 11820), d = ROCK[c].R * (0.62f + 0.95f * std::pow(rnd1(i, 11821), 1.3f)), x = ROCK[c].at.x + d * std::cos(a), z = ROCK[c].at.z + d * std::sin(a); if (x < 0.4f || x > 7.6f || z < 1.7f || z > 10.1f) continue;
		const float r = (0.030f + 0.105f * std::pow(rnd1(i, 11822), 2.0f)) * (c < 3 ? 1.0f : 0.75f); drop_stone(q, x, z, V(r * (1.0f + 0.6f * rnd1(i, 11823)), r * (0.55f + 0.35f * rnd1(i, 11824)), r), 6.28f * rnd1(i, 11825), 0.5f * (rnd1(i, 11826) - 0.5f), 0.5f * (rnd1(i, 11827) - 0.5f), 11830 + i, 0.24f + 0.2f * rnd1(i, 11828), 0.66f + 0.3f * rnd1(i, 11829), 0.95f, 3, 0.012f);
	}
	for (int i = 0; i < 20; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 11930), z = 1.75f + 8.1f * rnd1(i, 11931), r = 0.026f + 0.060f * std::pow(rnd1(i, 11932), 2.4f);
		drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 11933)), r * (0.55f + 0.3f * rnd1(i, 11934)), r), 6.28f * rnd1(i, 11935), 0.4f * (rnd1(i, 11936) - 0.5f), 0.4f * (rnd1(i, 11937) - 0.5f), 11940 + i, 0.30f + 0.25f * rnd1(i, 11938), 0.65f + 0.3f * rnd1(i, 11939), 1.0f, 1, 0.0f);
	}
}
static int which_(v3 p) { int w = 0; crags(p, ROCK, ROCKS, &w); return w; }
static float extra(v3 p, int* k) { *k = 4; return crags(p, ROCK, ROCKS); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
static inline float bed_(v3 p) { const crag& c = ROCK[which_(p)]; return dot(p - c.at, norm(c.bed)) + 0.012f * gn(p * 1.7f, 11950); }
#define ROCK_BED(p) bed_(p)
#define ROCK_LIP(p) (-0.30f - (p).y)
#define ROUGH_PITS 0.40f
#include "verge_skin.hpp"
