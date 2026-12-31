// 路里头那半边，贰拾贰（泥路用，后头直接是水）：泥岸让水一口一口啃，塌进水里的土块还没化完。
// 谁做的：没人做，水啃的。怎么坏的：水一涨一落，底下的土先掏空，上头带着草根的一层塌下来，歪在水边上。
// 影子：人走的那一溜往里两三步就到了水边；岸边进进出出，三大口啃进来；水边泡着七八块塌下来的土，矮矮的，没有一处高过路面。
static const int VAR = 183;
#define INNER_SEA
#define INNER_MUD(x) 1.0f
#include "inner.hpp"
static inline float bay(float x, float at, float half) { return step01(1.45f, 0.05f, std::fabs((x - at) / half + 0.34f * gn(V(x * 1.9f, at, 0.5f), 18306) + 0.12f * gn(V(x * 6.5f, at, 0.5f), 18307))); }
static inline float shore(float x) { return -2.82f + 0.15f * gn(V(x * 0.9f, 0.5f, 0.5f), 18301) + 0.08f * gn(V(x * 2.9f, 0.5f, 0.5f), 18302) + 0.58f * bay(x, 1.55f, 0.62f) + 0.86f * bay(x, 3.95f, 0.70f) + 0.66f * bay(x, 6.35f, 0.54f); }      // 岸到哪儿为止（z）
static inline float inland(float x, float z) { return z - shore(x) + 0.075f * gn(V(x * 4.2f, 0.5f, z * 4.2f), 18303) + 0.030f * gn(V(x * 12.0f, 0.5f, z * 12.0f), 18304); }
// 塌下来的土块：正中、朝向、半长、半宽、高、歪多少。带着草根的那一面还大致朝上
struct clod { float x, z, yaw, hx, hz, h, tu, tw; int seed; };
static const clod CLOD[] = {{1.36f, -2.56f, 0.30f, 0.32f, 0.18f, 0.205f, 0.20f, -0.26f, 1}, {1.98f, -2.86f, -0.55f, 0.20f, 0.13f, 0.085f, -0.20f, -0.18f, 2}, {3.58f, -2.34f, -0.24f, 0.26f, 0.15f, 0.110f, -0.18f, -0.26f, 3}, {4.18f, -2.50f, 0.62f, 0.38f, 0.21f, 0.255f, 0.16f, -0.28f, 4}, {3.92f, -3.02f, 0.10f, 0.18f, 0.12f, 0.060f, 0.20f, 0.10f, 5}, {6.16f, -2.58f, 0.44f, 0.30f, 0.17f, 0.170f, 0.22f, -0.22f, 6}, {6.72f, -2.88f, -0.38f, 0.19f, 0.13f, 0.075f, -0.22f, -0.12f, 7}};
static inline float clods(float x, float z) {
	float a = -9.0f; for (const clod& c : CLOD) {
		const float dx = x - c.x, dz = z - c.z; if (dx * dx + dz * dz > 0.36f) continue;
		const float u = std::cos(c.yaw) * dx + std::sin(c.yaw) * dz, w = -std::sin(c.yaw) * dx + std::cos(c.yaw) * dz; float d = std::fmin(c.hx - std::fabs(u), c.hz - std::fabs(w));
		for (int k = 0; k < 4; k++) { const float sx = k & 1 ? 1.0f : -1.0f, sz = k & 2 ? 1.0f : -1.0f; d = std::fmin(d, (sx * -u * 0.62f + sz * -w * 0.78f) + 0.62f * c.hx + 0.78f * c.hz - (0.02f + 0.12f * rnd1(k + 4 * c.seed, 18309))); }
		d += 0.030f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 18310) + 0.012f * gn(V(x * 15.0f, 0.5f, z * 15.0f), 18311); if (d <= -0.02f) continue;
		a = std::fmax(a, mix(-0.46f, SEA + c.h + c.tu * u + c.tw * w + 0.014f * gn(V(x * 8.0f, 2.5f, z * 8.0f), 18312), step01(-0.02f, 0.045f, d)));
	}
	return a;
}
static float LAND(float x, float z, float y) {
	static const float K[][2] = {{-0.95f, -0.570f}, {-0.55f, -0.440f}, {-0.30f, -0.345f}, {-0.10f, -0.270f}, {0.00f, -0.130f}, {0.10f, -0.022f}, {0.30f, 0.008f}, {0.60f, 0.030f}};
	const float s = inland(x, z), k = knots(K, 8, clampf(s, -0.95f, 0.60f)), crack = 0.030f * bell(s - 0.27f - 0.05f * gn(V(x * 2.2f, 0.5f, 0.5f), 18313), 0.022f) * step01(0.0f, 0.3f, gn(V(x * 1.1f, 3.5f, 0.5f), 18314) + 0.1f);      // 快塌还没塌的那一溜，裂了缝
	y = std::fmin(y, k) + 0.012f * gn(V(x * 1.9f, 0.5f, z * 2.6f), 18305) * step01(-1.7f, -2.1f, z) - crack;
	return std::fmax(y, clods(x, z));
}
static float SPARED(float x, float z) { return 0.30f * step01(-1.6f, -2.1f, z) * step01(0.16f, 0.30f, inland(x, z)); }      // 岸壁上不让雨冲
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float s = inland(x, z), c = step01(-0.40f, -0.25f, clods(x, z)); m.sod = -0.24f + 0.34f * bell(s - 0.22f, 0.16f) + 0.34f * c; m.grit = 0.02f + 0.18f * bell(s + 0.12f, 0.16f) * (1.0f - c); m.litter = -0.08f + 0.12f * bell(s - 0.14f, 0.05f); return m; }
static float BRIGHT(float, float z) { return mix(0.70f, 0.20f, step01(-1.5f, -2.2f, z)); }
static void STONES(std::vector<block>& q) {
	PAVED = 0;
	drop_stone(q, 5.220f, -2.500f, V(0.190f, 0.075f, 0.130f), 0.9f, 0.12f, 0.14f, 18321, 0.55f, 0.76f, 1.0f, 3, 0.012f);
	drop_stone(q, 2.760f, -2.560f, V(0.150f, 0.060f, 0.105f), 1.9f, -0.10f, 0.14f, 18322, 0.55f, 0.76f, 1.0f, 3, 0.010f);
	drop_stone(q, 4.780f, -2.960f, V(0.150f, 0.090f, 0.120f), 0.3f, 0.10f, -0.08f, 18323, 0.20f, 0.72f, 1.0f, 3, 0.012f);
	for (int i = 0; i < 36; i++) { const float x = 0.30f + 7.4f * rnd1(i, 18331), z = -1.20f - 1.7f * rnd1(i, 18332), r = 0.010f + 0.028f * std::pow(rnd1(i, 18333), 2.2f); drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 18334), 0.4f * (rnd1(i, 18335) - 0.5f), 0.4f * (rnd1(i, 18336) - 0.5f), 18340 + i, 0.36f, 0.62f + 0.3f * rnd1(i, 18337), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {                              // 岸沿上往水里耷拉的，塌下去的土块上也带着；都矮，别挡着后头的水
	for (int i = 0, k = 0; i < 160 && k < 20; i++) { const float x = 0.45f + 7.1f * rnd1(i, 18381), z = -1.80f - 1.10f * rnd1(i, 18382), s = inland(x, z); if (s < 0.09f || s > 0.36f) continue; k++; tuft_at(q, x, z, 0.022f + 0.018f * rnd1(i, 18383), 0.060f + 0.070f * rnd1(i, 18384), 0.55f + 0.45f * rnd1(i, 18385), -1.57f + 1.6f * (rnd1(i, 18386) - 0.5f), 18400 + i); }
	for (const clod& c : CLOD) if (c.h > 0.08f) for (int k = 0; k < 2; k++) tuft_at(q, c.x + c.hx * 0.8f * (rnd1(c.seed * 7 + k, 18388) - 0.5f), c.z + c.hz * 0.7f * (rnd1(c.seed * 7 + k, 18389) - 0.5f), 0.022f, 0.070f + 0.060f * rnd1(c.seed * 7 + k, 18390), 0.75f, -1.57f + 2.4f * (rnd1(c.seed * 7 + k, 18391) - 0.5f), 18600 + c.seed * 7 + k);
}
#include "inner_skin.hpp"
