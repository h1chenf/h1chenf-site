// 路里头那半边，陆：石板叫人撬走了一截，后来的人拿河滩上捡来的卵石补上，一颗挨一颗栽进土里。车走惯了这一截，当中压出一道洼，洼里汪着水。
// 谁做的：补路的人，手艺一般，大的先放、小的塞缝。怎么坏的：底子没夯，压着压着沉下去，边上松了的几颗滚出来，丢在一边。
// 影子：左右两头是石板，当中一片疙疙瘩瘩的、往下兜着的路面，兜底一线亮水；往里几颗散着的圆石头。
static const int VAR = 163;
#include "inner.hpp"
static inline float patch_(float x, float z) {                         // 补过的那一截：里头 1，外头 0；两边照着断了的石板走，后沿参差
	const float w = 0.10f * gn(V(x * 1.7f, 0.5f, z * 2.3f), 16301) + 0.04f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 16302), e = std::fmax(std::fmax(2.42f - 0.12f * (z + 1.8f) - x, x - 5.62f - 0.10f * (z + 1.8f)), std::fmax(-2.72f - z, z + 1.17f)) + w; return step01(0.05f, -0.05f, e);
}
static inline float sagging(float x, float z) { return 0.052f * bell(std::hypot((x - 3.95f - 0.35f * (z + 1.9f)) / 1.35f, (z + 1.92f) / 0.62f), 0.72f); }
static float LAND(float x, float z, float y) {
	const float in = step01(-2.35f, -3.00f, z), n = gn(V(x * 0.8f, 0.5f, z * 1.5f), 16311), m = gn(V(x * 2.3f, 0.5f, z * 3.0f), 16312);
	y += in * (0.030f * n + 0.022f * m) + hump(x, z, 0.95f, -3.04f, 0.80f, 0.36f, 0.058f) + hump(x, z, 2.65f, -3.14f, 0.70f, 0.32f, 0.046f) + hump(x, z, 5.35f, -3.08f, 0.70f, 0.38f, 0.070f) + hump(x, z, 6.95f, -3.02f, 0.78f, 0.36f, 0.052f);
	const float p = patch_(x, z); return mix(y, -0.030f - sagging(x, z) + 0.008f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 16313), p);
}
static float SPARED(float x, float z) { return 0.5f * step01(-2.2f, -2.8f, z) * (1.0f - patch_(x, z)); }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float in = step01(-2.3f, -2.9f, z), p = patch_(x, z); m.sod = (-0.12f + 0.34f * in) - 0.20f * p; m.grit = 0.10f * (1.0f - in) - 0.06f + 0.16f * p; m.litter = -0.06f + 0.14f * in; return m; }
static float BRIGHT(float, float) { return 0.18f; }
static void STONES(std::vector<block>& q) {
	static const float A[5][6] = {{0.030f, 0.910f, -1.770f, 0.002f, 0.004f, 0.006f}, {0.955f, 1.660f, -1.740f, -0.006f, -0.008f, 0.010f}, {5.700f, 6.400f, -1.750f, -0.004f, 0.008f, 0.012f}, {6.445f, 7.340f, -1.785f, 0.004f, -0.004f, 0.004f}, {7.385f, 7.970f, -1.745f, -0.003f, 0.006f, 0.006f}};
	for (int i = 0; i < 5; i++) flag(q, A[i][0], A[i][1], A[i][2], -1.135f, A[i][3], A[i][4], A[i][5], 0.012f * (rnd1(i, 16321) - 0.5f), 16330 + i, i % 2 ? 2 : 1, 0.94f + 0.12f * rnd1(i, 16322));
	flag(q, 1.705f, 2.360f, -1.775f, -1.140f, -0.012f, -0.040f, 0.010f, 0.030f, 16336, 3, 0.98f);                  // 撬的时候断在这儿，右头往洼里歪
	flag(q, 0.500f, 1.460f, -2.430f, -1.850f, -0.004f, 0.010f, 0.022f, 0.016f, 16337, 2, 0.95f, 0.0f, 0.22f);
	flag(q, 1.510f, 2.180f, -2.390f, -1.840f, -0.014f, -0.026f, 0.014f, -0.030f, 16338, 3, 0.92f);
	flag(q, 5.900f, 6.840f, -2.440f, -1.850f, 0.002f, 0.010f, 0.020f, -0.012f, 16339, 2, 0.98f);
	flag(q, 6.890f, 7.480f, -2.400f, -1.835f, -0.012f, -0.016f, 0.028f, 0.020f, 16340, 2, 0.90f);
	PAVED = (int)q.size();
	// 卵石：先摆大的，再往缝里塞小的。露出来的那一截让脚和车轮磨平了
	struct egg { float x, z, r; }; std::vector<egg> put; int id = 0;
	for (int pass = 0; pass < 3; pass++) for (int i = 0; i < 1500 && id < 210; i++) {
		const int s = i + pass * 5000; const float x = 2.30f + 3.45f * rnd1(s, 16341), z = -2.74f + 1.60f * rnd1(s, 16342), r = pass == 0 ? 0.088f + 0.040f * rnd1(s, 16343) : pass == 1 ? 0.060f + 0.022f * rnd1(s, 16343) : 0.036f + 0.018f * rnd1(s, 16343);
		if (patch_(x, z) < 0.65f) continue; bool clash = false;
		for (const egg& e : put) { const float dx = (x - e.x) * 0.84f, dz = z - e.z; if (dx * dx + dz * dz < sqr((r + e.r) * 0.90f)) { clash = true; break; } }
		for (int k = 0; k < PAVED && !clash; k++) clash = std::fabs(x - q[k].at.x) < q[k].half.x + r * 0.75f && std::fabs(z - q[k].at.z) < q[k].half.z + r * 0.75f;
		if (clash) continue; put.push_back({x, z, r});
		const float up = -0.006f - sagging(x, z) + 0.026f * (rnd1(s, 16344) - 0.55f), hy = r * (0.62f + 0.20f * rnd1(s, 16345)), gone = step01(0.93f, 0.99f, rnd1(s, 16346));                                       // 有几颗不见了，留个坑
		if (gone > 0.5f) continue;
		q.push_back({V(x, up - hy, z), V(r * (1.05f + 0.40f * rnd1(s, 16347)), hy, r * (0.92f + 0.15f * rnd1(s, 16348))), 1.2f * (rnd1(s, 16349) - 0.5f), 0.22f * (rnd1(s, 16350) - 0.5f), 0.22f * (rnd1(s, 16351) - 0.5f), 16500 + id, 0.80f + 0.2f * rnd1(s, 16352), 3, 0.0f, 0.62f + 0.42f * rnd1(s, 16353), 0.0f, 0.0f, 0.0f, 0.0f}); id++;
	}
	// 滚出来的
	drop_stone(q, 4.550f, -2.900f, V(0.120f, 0.085f, 0.100f), 0.4f, 0.10f, 0.10f, 16361, 0.24f, 0.84f, 0.9f, 3, 0.0f);
	drop_stone(q, 3.350f, -2.960f, V(0.095f, 0.070f, 0.080f), 1.7f, -0.10f, 0.12f, 16362, 0.24f, 0.78f, 0.9f, 3, 0.0f);
	drop_stone(q, 5.780f, -2.620f, V(0.105f, 0.075f, 0.085f), 0.9f, 0.08f, -0.12f, 16363, 0.22f, 0.82f, 0.9f, 3, 0.0f);
	drop_stone(q, 7.560f, -2.700f, V(0.130f, 0.085f, 0.105f), 0.2f, 0.06f, 0.14f, 16364, 0.34f, 0.76f, 1.0f, 3, 0.012f);
	for (int i = 0; i < 20; i++) { const float x = 0.35f + 7.3f * rnd1(i, 16371), z = -1.90f - 1.35f * rnd1(i, 16372), r = 0.012f + 0.028f * std::pow(rnd1(i, 16373), 2.0f); if (patch_(x, z) > 0.1f) continue; drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 16374), 0.4f * (rnd1(i, 16375) - 0.5f), 0.4f * (rnd1(i, 16376) - 0.5f), 16380 + i, 0.34f, 0.62f + 0.3f * rnd1(i, 16377), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {
	static const float T[10][4] = {{2.260f, -2.560f, 0.034f, 0.120f}, {0.860f, -2.860f, 0.042f, 0.165f}, {1.420f, -3.080f, 0.038f, 0.145f}, {0.260f, -2.300f, 0.030f, 0.090f}, {2.880f, -3.020f, 0.040f, 0.155f}, {5.020f, -2.920f, 0.042f, 0.160f}, {5.560f, -3.140f, 0.046f, 0.185f}, {6.480f, -2.760f, 0.034f, 0.125f}, {7.180f, -3.000f, 0.042f, 0.165f}, {7.680f, -2.180f, 0.028f, 0.085f}};
	for (int i = 0; i < 10; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.25f + 0.55f * rnd1(i, 16391), 6.28f * rnd1(i, 16392), 16395 + i);
}
#define KNOCKS 260
#include "inner_skin.hpp"
