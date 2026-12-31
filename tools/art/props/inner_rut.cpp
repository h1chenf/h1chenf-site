// 路里头那半边，玖（泥路用）：一条老车道从后头斜着并进来。两道车辙从后坡上下来，弯过来，越靠近路越深，辙里汪着长长的两条水。
// 谁做的：往后山拉柴的车。怎么坏的：多少年没车走了，辙边塌了，当中那道土梁上长了草。
// 影子：两条斜着的亮水，断断续续，从右后头一直拉到左前头；辙和辙当中一道矮矮的草梁。
static const int VAR = 166;
#define INNER_MUD(x) 1.0f
#define OWN_WATER
#include "inner.hpp"
static const trail TRACK{V(7.60f, 0, -4.30f), V(6.60f, 0, -3.55f), V(5.30f, 0, -2.85f), V(3.90f, 0, -2.25f), V(2.50f, 0, -1.78f), V(1.20f, 0, -1.48f)};      // 车道正中，走到路边就没了
static inline float lane(float x, float z, float* s) { return TRACK.at(x, z, s); }
static inline float sunk(float x, float z, float* s, float* d) {       // 两道辙：离哪道近，那儿多深
	const float t = lane(x, z, s), g = 0.40f, w = 0.075f + 0.020f * gn(V(*s * 1.3f, 0.5f, 0.5f), 16601); const float a = std::fabs(std::fabs(t) - g + 0.035f * gn(V(*s * 1.9f, t > 0 ? 1.0f : 7.0f, 0.5f), 16602)); *d = a;
	return step01(w + 0.075f, w * 0.45f, a) * step01(-0.05f, 0.5f, *s) * step01(TRACK.end() - 0.05f, TRACK.end() - 0.95f, *s);
}
static float WATER(float x, float z) { float s, d; const float k = sunk(x, z, &s, &d); if (k < 0.25f) return -9.0f; const float t = lane(x, z, nullptr); return (t > 0 ? step01(-0.30f, -0.12f, gn(V(s * 0.75f, 3.5f, 0.5f), 16603)) : step01(-0.16f, 0.04f, gn(V(s * 0.85f, 9.5f, 0.5f), 16603))) > 0.5f ? set_on(TRACK.pos(s).x, TRACK.pos(s).z) - 0.058f : -9.0f; }
static float LAND(float x, float z, float y) {
	const float in = step01(-1.75f, -2.70f, z), n = gn(V(x * 0.8f, 0.5f, z * 1.5f), 16611), m = gn(V(x * 2.4f, 0.5f, z * 3.2f), 16612);
	y += in * (0.026f * n + 0.020f * m) + hump(x, z, 1.75f, -3.02f, 0.95f, 0.40f, 0.105f) + hump(x, z, 3.05f, -3.10f, 0.62f, 0.36f, 0.075f) + hump(x, z, 7.15f, -2.62f, 0.62f, 0.42f, 0.085f) + hump(x, z, 0.75f, -2.72f, 0.42f, 0.28f, 0.050f);
	float s, d; const float k = sunk(x, z, &s, &d), t = std::fabs(lane(x, z, nullptr)), on = step01(-0.05f, 0.5f, s) * step01(TRACK.end() - 0.05f, TRACK.end() - 0.9f, s);
	y = mix(y, y * 0.6f + 0.012f, step01(0.70f, 0.45f, t) * on);                                                                                 // 车道比两边低一点
	y += 0.026f * bell(t, 0.17f) * on * (1.0f + 0.8f * gn(V(s * 2.6f, 0.5f, 0.5f), 16613)) + 0.022f * bell(d - 0.165f, 0.045f) * on * step01(-0.3f, 0.3f, gn(V(s * 2.2f, 5.5f, 0.5f), 16614));      // 当中的土梁、辙边挤出来的泥
	return y - (0.092f + 0.016f * gn(V(s * 3.1f, 7.5f, 0.5f), 16615)) * k;
}
static float SPARED(float, float z) { return 0.45f * step01(-1.5f, -2.1f, z); }
static mixes TILT(float x, float z) { float s, d; const float k = sunk(x, z, &s, &d), t = std::fabs(lane(x, z, nullptr)), in = step01(-1.9f, -2.6f, z), side = step01(0.62f, 0.85f, t); mixes m{0, 0, 0}; m.sod = -0.30f + 0.42f * in * side + 0.34f * bell(t, 0.13f) - 0.4f * k; m.grit = 0.05f - 0.2f * k; m.litter = -0.06f + 0.14f * in; m.bar = 0.55f * k; return m; }
static float BRIGHT(float x, float z) { float s, d; const float k = sunk(x, z, &s, &d); return mix(0.75f, 0.25f, step01(-1.5f, -2.4f, z)) * (1.0f - 0.6f * k); }
static void STONES(std::vector<block>& q) {
	PAVED = 0;
	drop_stone(q, 6.150f, -2.520f, V(0.150f, 0.090f, 0.115f), 0.7f, 0.08f, 0.10f, 16621, 0.32f, 0.80f, 1.0f, 3, 0.012f);
	drop_stone(q, 5.720f, -2.360f, V(0.085f, 0.050f, 0.070f), 1.9f, -0.08f, 0.10f, 16622, 0.32f, 0.76f, 1.0f, 2, 0.010f);
	drop_stone(q, 2.350f, -2.620f, V(0.110f, 0.065f, 0.085f), 0.3f, 0.08f, -0.10f, 16623, 0.34f, 0.78f, 1.0f, 3, 0.010f);
	for (int i = 0; i < 36; i++) { const float x = 0.30f + 7.4f * rnd1(i, 16631), z = -1.20f - 1.9f * rnd1(i, 16632), r = 0.010f + 0.030f * std::pow(rnd1(i, 16633), 2.2f); drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 16634), 0.4f * (rnd1(i, 16635) - 0.5f), 0.4f * (rnd1(i, 16636) - 0.5f), 16640 + i, 0.36f, 0.62f + 0.3f * rnd1(i, 16637), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {
	int id = 0; for (int i = 0; i < 9; i++) { const int h = id++; const float s = 0.9f + 0.50f * i + 0.2f * rnd1(h, 16681); if (s > TRACK.end() - 1.2f || rnd1(h, 16682) < 0.25f) continue; const v3 p = TRACK.pos(s); tuft_at(q, p.x, p.z + 0.05f * (rnd1(h, 16683) - 0.5f), 0.028f + 0.014f * rnd1(h, 16684), 0.075f + 0.075f * rnd1(h, 16685), 0.3f + 0.5f * rnd1(h, 16686), 6.28f * rnd1(h, 16687), 16690 + h); }
	static const float T[11][4] = {{1.420f, -2.920f, 0.046f, 0.185f}, {1.960f, -3.120f, 0.042f, 0.165f}, {2.200f, -2.820f, 0.036f, 0.130f}, {2.980f, -3.040f, 0.044f, 0.170f}, {3.420f, -3.160f, 0.038f, 0.145f}, {0.700f, -2.740f, 0.036f, 0.135f}, {0.980f, -2.560f, 0.030f, 0.100f}, {6.940f, -2.560f, 0.046f, 0.180f}, {7.360f, -2.720f, 0.040f, 0.155f}, {6.600f, -2.380f, 0.030f, 0.100f}, {4.300f, -3.100f, 0.036f, 0.140f}};
	for (int i = 0; i < 11; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.25f + 0.55f * rnd1(i, 16701), 6.28f * rnd1(i, 16702), 16710 + i);
}
#include "inner_skin.hpp"
