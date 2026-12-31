// 路里头那半边，拾陆（泥路用）：后头荒田里的水漫过来，路里头一大片浅水，人只剩靠外那一溜干的可走。
// 谁做的：种田的人。怎么坏的：田埂塌了没人补，水顺着两个豁口淌到路上，退不回去；水里的土一墩一墩化开，只剩草根多的几墩还露着头。
// 影子：贴着路一条平平的水，高低只差一指；水里几墩矮土、几把枯草；后沿那道土棱断成三截，豁口那儿水一直通到后头。
static const int VAR = 177;
#define INNER_MUD(x) 1.0f
#define OWN_WATER
#include "inner.hpp"
static const float POOL = 0.004f;                                      // 水面：比人走的那一溜低四厘米
// 地不是挖出来的坑：路里头这一带本来就跟水面差不多高，高一指的露着，低一指的泡着，水边是自己长出来的
static inline float level(float z) { static const float K[][2] = {{-4.00f, -0.120f}, {-3.55f, -0.045f}, {-3.25f, 0.012f}, {-2.92f, 0.034f}, {-2.62f, 0.004f}, {-2.30f, -0.016f}, {-1.92f, -0.018f}, {-1.66f, 0.004f}, {-1.45f, 0.032f}, {-1.20f, 0.041f}, {-0.95f, 0.046f}}; return knots(K, 11, z); }
static inline float raw(float x, float z) {
	const float wx = x + 0.16f * gn(V(x * 1.7f, 0.5f, z * 2.3f), 17701), wz = z + 0.10f * gn(V(x * 1.7f, 4.5f, z * 2.3f), 17702), band = step01(-1.30f, -1.85f, z);
	const float n = 0.040f * gn(V(wx * 0.95f, 0.5f, wz * 1.9f), 17703) + 0.027f * gn(V(wx * 2.4f, 0.5f, wz * 3.9f), 17704) + 0.012f * gn(V(wx * 6.1f, 0.5f, wz * 8.3f), 17705) + 0.006f * gn(V(x * 14.0f, 0.5f, z * 17.0f), 17706);
	const float in = 0.030f * (bell((x - 2.20f + 0.5f * (z + 3.0f)) , 0.40f) + bell(x - 5.75f - 0.4f * (z + 3.0f), 0.58f)) * step01(-2.45f, -2.85f, z);      // 田埂塌了的两个豁口
	return level(wz) + n * mix(0.16f, 1.0f, band) - in - 0.020f * bell(x - 2.72f, 0.30f) * bell(z + 1.72f, 0.20f);
}
static float WATER(float x, float z) { return z < -1.2f && x > 0.45f && x < 7.6f ? POOL : -9.0f; }
static float LAND(float x, float z, float) {
	float y = raw(x, z); const float up = y - POOL;
	y += 0.020f * step01(0.004f, 0.013f, up) * step01(-1.55f, -1.90f, z);                                                                      // 露头的靠草根抱着，边上一道小坎；没草根的早化了
	y -= 0.016f * step01(-0.002f, -0.016f, up);                                                                                                // 泡着的再低一点，水才盖得住
	return y;
}
static float SPARED(float x, float z) { return 0.30f * step01(-1.6f, -2.1f, z) * step01(0.012f, 0.030f, raw(x, z) - POOL); }
static mixes TILT(float x, float z) {
	const float up = set_on(x, z) - POOL, u = step01(0.004f, -0.006f, up) * step01(-1.35f, -1.6f, z), in = step01(-1.9f, -2.6f, z); mixes m{0, 0, 0};
	m.sod = -0.30f + 0.46f * in * step01(0.006f, 0.022f, up) - 0.5f * step01(0.004f, -0.008f, up); m.grit = 0.02f - 0.2f * u; m.litter = -0.06f + 0.24f * bell(up - 0.006f, 0.009f) * step01(-1.3f, -1.6f, z); m.bar = 0.65f * step01(0.010f, -0.006f, up) * step01(-1.35f, -1.6f, z); return m;
}
static float BRIGHT(float x, float z) { return mix(0.75f, 0.22f, step01(-1.45f, -2.1f, z)) * (1.0f - 0.5f * step01(0.002f, -0.010f, set_on(x, z) - POOL)); }
static void STONES(std::vector<block>& q) {
	PAVED = 0;
	drop_stone(q, 4.020f, -1.700f, V(0.125f, 0.072f, 0.095f), 0.5f, 0.08f, 0.10f, 17721, 0.34f, 0.78f, 1.0f, 3, 0.010f);
	drop_stone(q, 3.060f, -2.560f, V(0.170f, 0.085f, 0.120f), 1.2f, -0.06f, 0.10f, 17722, 0.24f, 0.76f, 1.0f, 3, 0.012f);
	drop_stone(q, 6.720f, -2.520f, V(0.105f, 0.070f, 0.085f), 0.2f, 0.10f, -0.12f, 17723, 0.22f, 0.76f, 1.0f, 2, 0.010f);
	drop_stone(q, 5.060f, -2.920f, V(0.145f, 0.090f, 0.110f), 2.0f, 0.06f, 0.12f, 17724, 0.26f, 0.72f, 1.0f, 3, 0.012f);
	for (int i = 0; i < 34; i++) { const float x = 0.30f + 7.4f * rnd1(i, 17731), z = -1.20f - 1.9f * rnd1(i, 17732), r = 0.010f + 0.028f * std::pow(rnd1(i, 17733), 2.2f); drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 17734), 0.4f * (rnd1(i, 17735) - 0.5f), 0.4f * (rnd1(i, 17736) - 0.5f), 17740 + i, 0.36f, 0.62f + 0.3f * rnd1(i, 17737), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {                              // 草长在露头的地方：水里的几墩一两把矮的，后沿断棱上高的
	for (int i = 0, k = 0; i < 260 && k < 26; i++) {
		const float x = 0.45f + 7.1f * rnd1(i, 17781), z = -1.75f - 1.55f * rnd1(i, 17782), up = set_on(x, z) - POOL; if (up < 0.020f) continue; const bool back = z < -2.70f; if (!back && rnd1(i, 17786) < 0.35f) continue; k++;
		tuft_at(q, x, z, 0.024f + 0.020f * rnd1(i, 17783), back ? 0.120f + 0.120f * rnd1(i, 17784) : 0.075f + 0.075f * rnd1(i, 17784), 0.25f + 0.60f * rnd1(i, 17785), 6.28f * rnd1(i, 17787), 17800 + i);
	}
}
#include "inner_skin.hpp"
