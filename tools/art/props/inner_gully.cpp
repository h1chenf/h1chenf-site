// 路里头那半边，拾玖（泥路用）：后头下来一道水，把路里头冲开一个豁口，水钻进路底下去了。
// 谁做的：雨水。怎么坏的：头一年一道小沟，后来的人往里扔了三块石头想垫住，水绕着石头又掏深了一层，边上塌得一块一块的。
// 影子：后沿断开一个口子，一道弯弯的黑沟从口子里下来，拐两个弯，越走越窄，到人脚边一个小水窝就没了；沟里一线水，三块扁石头歪在里头。
static const int VAR = 180;
#define INNER_MUD(x) 1.0f
#define OWN_WATER
#include "inner.hpp"
static const trail RUN{V(5.30f, 0, -4.20f), V(5.05f, 0, -3.60f), V(4.30f, 0, -3.12f), V(4.05f, 0, -2.72f), V(4.42f, 0, -2.34f), V(4.18f, 0, -1.98f), V(3.55f, 0, -1.72f)};      // 水走的道
static inline float cut_(float x, float z, float* s, float* t) {       // 沟：1 沟底，0 沟外；t = 离正中多远
	const float d = RUN.at(x, z, s), u = sat(*s / RUN.end()); *t = d;
	const float w = mix(0.40f, 0.13f, std::pow(u, 0.8f)) * (1.0f + 0.35f * gn(V(*s * 1.7f, d > 0 ? 0.5f : 3.5f, 0.5f), 18001) + 0.16f * gn(V(*s * 5.5f, d > 0 ? 0.5f : 3.5f, 0.5f), 18002));
	return step01(w + 0.10f, w * 0.40f, std::fabs(d) + 0.030f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 18003));
}
static inline float hole(float x, float z) { return step01(1.0f, 0.25f, std::hypot((x - 3.42f) / 0.40f, (z + 1.70f) / 0.20f) + 0.22f * gn(V(x * 3.6f, 0.5f, z * 5.0f), 18004)); }      // 水钻进去的地方
static inline float bedline(float s) { return mix(-0.150f, -0.085f, sat(s / RUN.end())) + 0.010f * gn(V(s * 2.1f, 0.5f, 0.5f), 18005); }
static float WATER(float x, float z) { float s, t; const float k = cut_(x, z, &s, &t); if (hole(x, z) > 0.15f && z > -1.95f) return -0.052f; return k > 0.30f ? bedline(s) + 0.022f : -9.0f; }
static float LAND(float x, float z, float y) {
	const float in = step01(-1.70f, -2.60f, z), n = gn(V(x * 0.8f, 0.5f, z * 1.5f), 18011), m = gn(V(x * 2.5f, 0.5f, z * 3.4f), 18012);
	y += in * (0.028f * n + 0.020f * m) + hump(x, z, 2.60f, -3.02f, 1.00f, 0.42f, 0.090f) + hump(x, z, 6.55f, -2.98f, 0.95f, 0.42f, 0.105f) + hump(x, z, 3.45f, -2.55f, 0.42f, 0.26f, 0.040f);
	float s, t; const float k = cut_(x, z, &s, &t);
	y = mix(y, bedline(s) + 0.016f * m, k);
	y += 0.030f * bell(k - 0.42f, 0.16f) * step01(0.02f, 0.30f, gn(V(s * 3.1f, t > 0 ? 0.5f : 5.5f, 0.5f), 18013)) * step01(-2.0f, -2.6f, z);                 // 沟边塌下去、搁在半腰的土
	return mix(y, -0.100f, hole(x, z));
}
static float SPARED(float x, float z) { float s, t; const float k = cut_(x, z, &s, &t); return 0.40f * step01(-1.5f, -2.0f, z) * (1.0f - step01(0.02f, 0.25f, k)); }
static mixes TILT(float x, float z) {
	float s, t; const float k = cut_(x, z, &s, &t), in = step01(-1.9f, -2.6f, z), bank = bell(k - 0.45f, 0.22f); mixes m{0, 0, 0};
	m.sod = -0.28f + 0.46f * in * (1.0f - k) - 0.35f * bank; m.grit = 0.03f + 0.42f * step01(0.75f, 0.98f, k); m.litter = -0.06f + 0.14f * in + 0.12f * bank; m.bar = 0.35f * step01(0.6f, 0.9f, k); return m;
}
static float BRIGHT(float x, float z) { float s, t; const float k = cut_(x, z, &s, &t); return mix(0.75f, 0.22f, step01(-1.5f, -2.3f, z)) * (1.0f - 0.4f * k); }
static void STONES(std::vector<block>& q) {
	PAVED = 0;
	// 扔进沟里想垫住的三块扁石头：一块横着卡在沟沿上，一块头朝下栽着，一块躺在沟底
	q.push_back({V(4.86f, -0.012f, -3.36f), V(0.300f, 0.052f, 0.170f), 0.62f, 0.16f, -0.13f, 18021, 0.80f, 3, 0.0f, 0.80f, 0.0f, 0.0f, 0.010f, 0.0f});
	q.push_back({V(4.12f, -0.060f, -2.88f), V(0.235f, 0.048f, 0.165f), -0.85f, 0.42f, 0.10f, 18022, 0.80f, 3, 0.0f, 0.82f, 0.0f, 0.0f, 0.010f, 0.0f});
	q.push_back({V(4.36f, -0.078f, -2.22f), V(0.170f, 0.042f, 0.120f), 0.30f, 0.10f, 0.12f, 18023, 0.85f, 2, 0.0f, 0.78f, 0.0f, 0.0f, 0.008f, 0.0f});
	drop_stone(q, 3.180f, -1.840f, V(0.110f, 0.066f, 0.085f), 0.6f, 0.08f, 0.10f, 18024, 0.32f, 0.80f, 1.0f, 3, 0.010f);
	drop_stone(q, 5.720f, -2.780f, V(0.180f, 0.110f, 0.130f), 0.4f, 0.10f, -0.10f, 18025, 0.30f, 0.80f, 1.0f, 3, 0.014f);
	drop_stone(q, 3.560f, -3.020f, V(0.150f, 0.090f, 0.110f), 1.6f, -0.08f, 0.12f, 18026, 0.32f, 0.76f, 1.0f, 3, 0.012f);
	drop_stone(q, 6.380f, -2.300f, V(0.090f, 0.055f, 0.070f), 2.2f, 0.10f, 0.08f, 18027, 0.30f, 0.76f, 1.0f, 2, 0.008f);
	for (int i = 0; i < 30; i++) { float s = 0.35f + (RUN.end() - 0.5f) * rnd1(i, 18031); const v3 p = RUN.pos(s); const float w = mix(0.22f, 0.07f, s / RUN.end()), r = 0.014f + 0.040f * std::pow(rnd1(i, 18032), 2.0f); drop_stone(q, p.x + 2.0f * w * (rnd1(i, 18033) - 0.5f), p.z + 2.0f * w * (rnd1(i, 18034) - 0.5f), V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 18035), 0.4f * (rnd1(i, 18036) - 0.5f), 0.3f, 18040 + i, 0.26f, 0.62f + 0.3f * rnd1(i, 18037), 1.0f, 1, 0); }      // 水洗出来的石子
	for (int i = 0; i < 24; i++) { const float x = 0.30f + 7.4f * rnd1(i, 18081), z = -1.20f - 1.7f * rnd1(i, 18082), r = 0.010f + 0.028f * std::pow(rnd1(i, 18083), 2.2f); drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 18084), 0.4f * (rnd1(i, 18085) - 0.5f), 0.4f * (rnd1(i, 18086) - 0.5f), 18100 + i, 0.36f, 0.62f + 0.3f * rnd1(i, 18087), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {
	for (int i = 0, k = 0; i < 120 && k < 22; i++) {                     // 沟沿上的往沟里耷拉，两边土棱上的立着
		const float x = 0.55f + 6.9f * rnd1(i, 18091), z = -2.05f - 1.30f * rnd1(i, 18092); float s, t; const float c = cut_(x, z, &s, &t); if (c > 0.04f) continue; const bool lip = std::fabs(t) < 0.62f; if (!lip && rnd1(i, 18096) < 0.45f) continue; k++;
		const float to = t > 0 ? RUN.yaw(s) + 1.57f : RUN.yaw(s) - 1.57f; tuft_at(q, x, z, 0.026f + 0.022f * rnd1(i, 18093), 0.090f + 0.120f * rnd1(i, 18094) * (z < -2.6f ? 1.4f : 0.8f), lip ? 0.75f : 0.30f, lip ? to : 6.28f * rnd1(i, 18095), 18150 + i);
	}
}
#include "inner_skin.hpp"
