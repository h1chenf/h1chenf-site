// 路前头的地，第九件：荒了的旱地。一垄一垄的犁沟斜着从右后头往左前头走，垄背让几年的雨淋得塌了，高高低低，长着草；最右边那一垄犁到半截就停了，犁头在那儿拐了个弯，再没人接着犁。
// 谁做的：种地的人，牛拉的犁，沟走得不直，见了石头就绕一下。
// 怎么坏的：没人种了。雨水顺着沟往低处冲，靠左有一条沟冲得最深，里头一截一截汪着水。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 103;
#define VERGE_TOP -0.30f
#include "verge.hpp"
static const float WIDE = 0.585f;                                          // 一垄多宽
// 顺着垄走是 u（往左前头），横着数垄是 c（往右前头，一垄是 1）
static inline float along(float x, float z) { return -(x - 4.0f) * 0.560f + (z - 5.6f) * 0.828f; }
static inline float count(float x, float z) {
	const float u = along(x, z), v = (x - 4.0f) * 0.828f + (z - 5.6f) * 0.560f;
	const float bend = 0.055f * sqr(u) * 0.55f + 0.10f * gn(V(u * 0.45f, 0.5f, v * 0.25f), 10402) + 0.035f * gn(V(u * 1.4f, 0.5f, v * 0.6f), 10403) + 0.16f * bell(std::hypot((x - 4.95f) / 0.85f, (z - 6.10f) / 0.75f), 0.8f) * (v > 0.62f ? 1.0f : -1.0f) * 0.0f;
	return (v - bend) / WIDE;
}
static inline float quit(float x, float z) { const float c = count(x, z), u = along(x, z); return step01(3.35f, 3.65f, c) * step01(-0.10f, 0.35f, u + 0.55f * (c - 4.0f)); }          // 右前头没犁完的那块
static inline float tufts(float x, float z) {
	const float u = x + 0.22f * gn(V(x * 1.5f, 3.5f, z * 1.5f), 10408), v = z + 0.22f * gn(V(x * 1.5f, 6.5f, z * 1.5f), 10408);
	const float n = gn(V(u * 1.35f, 0.5f, v * 1.10f), 10409) + 0.45f * gn(V(u * 3.2f, 0.5f, v * 2.8f), 10418) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 10419);
	return step01(0.06f, 0.26f, n) * (0.45f + 0.9f * sat(n));
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.5f, 2.9f, z), c = count(x, z), u = along(x, z), f = c - std::floor(c); const int i = (int)std::floor(c);
	y += far * (0.050f * gn(V(x * 0.52f, 0.5f, z * 0.40f), 10404) + 0.020f * gn(V(x * 1.7f, 0.5f, z * 1.3f), 10405));
	const float head = step01(2.15f, 2.75f, z + 0.18f * gn(V(x * 1.6f, 0.5f, 0.5f), 10406)), field = head * (1.0f - quit(x, z));          // 挨着路那一条、右前头那一块没犁
	// 一垄：左边（背光）陡，右边缓，是犁铧翻过去的；高低一垄一个样，走着走着塌一截
	const float t = f < 0.36f ? step01(0.0f, 0.36f, f) : step01(1.0f, 0.36f, f), high = (0.096f + 0.046f * (rnd1(i + 60, 10410) - 0.5f)) * (0.66f + 0.62f * gn(V(u * 0.85f, i * 3.1f, 0.5f), 10411) + 0.26f * gn(V(u * 2.6f, i * 3.1f, 0.5f), 10412));
	float g = y + field * std::fmax(high, 0.022f) * ((0.35f * std::pow(t, 0.85f) + 0.65f * t * t * (3.0f - 2.0f * t)) * 2.0f - 0.9f);          // 垄背让雨淋圆了，不是一道尖
	g += field * t * (0.028f * chips(V(x, 0.4f, z), 0.150f, 10413) + 0.016f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 10414));          // 土坷垃
	g -= field * (i == -2 ? 1.0f : i == 1 ? 0.35f : 0.0f) * 0.085f * bell(f < 0.5f ? f : f - 1.0f, 0.16f) * (0.8f + 0.5f * gn(V(u * 1.3f, 0.5f, 0.5f), 10415));      // 冲得最深的那条沟
	g += far * 0.085f * tufts(x, z) * mix(1.0f, 0.35f + 0.65f * t, field);
	// 没犁的那块：硬，平，草多；犁头停下来的地方翻出来一堆
	g += far * 0.045f * quit(x, z) + 0.100f * bell(std::hypot((x - 5.62f) / 0.34f, (z - 5.75f) / 0.30f) + 0.25f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 10416), 0.85f);
	g += far * (0.150f * bell(std::hypot((x - 1.30f) / 1.10f, (z - 9.65f) / 0.80f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 10417), 0.80f));
	return g;
}
static float WATER(float, float) { return -9.0f; }
static const float STONE_LIT = 0.70f;
static float BRIGHT(float x, float z) {                                     // 亮的只有那条汪着水的沟，和它右边那一垄的背
	const float c = count(x, z) + 0.05f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 10430) + 0.03f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 10431); return step01(-2.42f, -2.26f, c) * step01(-1.46f, -1.62f, c) * step01(2.2f, 2.9f, z) * step01(9.9f, 9.2f, z);
}
static float SPARED(float x, float z) { return 0.55f * mix(1.0f, 0.3f, tufts(x, z)); }
static mixes TILT(float x, float z) {
	const float c = count(x, z), f = c - std::floor(c), t = f < 0.36f ? f / 0.36f : (1.0f - f) / 0.64f, field = step01(2.15f, 2.75f, z) * (1.0f - quit(x, z)); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = mix(0.30f, 0.20f * step01(0.35f, 0.85f, t) - 0.34f * step01(0.45f, 0.10f, t) - 0.12f, field); m.grit = -0.16f + 0.10f * field; m.litter = 0.10f * field * step01(0.35f, 0.10f, t) - 0.04f;
	return m;
}
static void STONES(std::vector<block>& q) {
	drop_stone(q, 4.95f, 6.10f, V(0.230f, 0.140f, 0.180f), 0.7f, 0.10f, -0.14f, 10441, 0.44f, 0.80f, 1.0f, 3, 0.014f, 0.0f);          // 犁绕不过去的那块
	drop_stone(q, 5.75f, 5.98f, V(0.130f, 0.080f, 0.100f), -0.4f, 0.14f, 0.18f, 10442, 0.34f, 0.84f, 1.0f, 2, 0.012f);                // 犁出来、撂在地头的
	drop_stone(q, 5.93f, 5.72f, V(0.090f, 0.055f, 0.072f), 0.9f, -0.10f, -0.12f, 10443, 0.30f, 0.84f, 1.0f, 2, 0.0f);
	drop_stone(q, 5.50f, 6.22f, V(0.075f, 0.050f, 0.060f), 1.7f, 0.10f, 0.10f, 10444, 0.30f, 0.86f, 1.0f, 2, 0.0f);
	for (int i = 0; i < 46; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 10450), z = 1.75f + 8.1f * rnd1(i, 10451), r = 0.026f + 0.075f * std::pow(rnd1(i, 10452), 2.4f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 10453)), r * (0.55f + 0.3f * rnd1(i, 10454)), r), 6.28f * rnd1(i, 10455), 0.4f * (rnd1(i, 10456) - 0.5f), 0.4f * (rnd1(i, 10457) - 0.5f), 10460 + i, 0.30f + 0.25f * rnd1(i, 10458), 0.65f + 0.3f * rnd1(i, 10459), 1.0f, 1, 0.0f);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"
