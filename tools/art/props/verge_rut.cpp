// 路前头的地，头一件：岔出去的泥车道。从路沿上填出来一道土坡，车从这儿下去，两道车辙弯着往左下走出画外，辙里汪着水，亮成两条断断续续的斜线。
// 谁做的：车轮碾出来的；下坡那一段拿石头挡过边，最烂的那个坑里垫了一块翻过来的旧石板，后来又往另一道辙里扔了几块毛石。
// 怎么坏的：下雨天还走车，越碾越深；坡的左边让雨水冲垮了一角，挡边的石头滚下去两块。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 21;
#define VERGE_TOP 0.10f
#include "verge.hpp"
static const trail WAY = {{6.40f, 0, 0.70f}, {6.12f, 0, 1.90f}, {5.62f, 0, 3.10f}, {4.86f, 0, 4.70f}, {4.02f, 0, 6.40f}, {3.10f, 0, 8.30f}, {2.05f, 0, 10.60f}};
static inline float crest(float s, float under) {                          // 土坡的背：从路面往下，走出去三米半落到地上
	static const float K[][2] = {{0.0f, -0.030f}, {0.45f, -0.050f}, {1.1f, -0.190f}, {1.9f, -0.420f}, {2.7f, -0.600f}, {3.6f, -0.705f}};
	int i = 0; while (i < 4 && s > K[i + 1][0]) i++;
	const float y = mix(K[i][1], K[i + 1][1], sat((s - K[i][0]) / (K[i + 1][0] - K[i][0])));
	return mix(y, under, step01(2.9f, 4.0f, s));
}
static inline float rut_off(float s, int k) { return (k ? 0.630f : -0.630f) + 0.060f * gn(V(s * 0.75f, k * 3.1f, 0.5f), 2201) + 0.022f * gn(V(s * 2.6f, k * 3.1f, 0.5f), 2202); }
// 烂草墩子：一片一片连着，边上陡，当中平，高高低低
static inline float tufts(float x, float z) {
	const float u = x + 0.22f * gn(V(x * 1.4f, 3.5f, z * 1.4f), 2208), v = z + 0.22f * gn(V(x * 1.4f, 6.5f, z * 1.4f), 2208);
	const float n = gn(V(u * 1.25f, 0.5f, v * 0.85f), 2209) + 0.45f * gn(V(u * 3.1f, 0.5f, v * 2.4f), 2218) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 2219);
	return step01(0.02f, 0.20f, n) * (0.55f + 0.9f * sat(n)) ;
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 3.0f, z);
	// 大起伏：左边一片烂草墩子，右边一道挖出来的旧土埂，压得暗
	y += far * (0.050f * gn(V(x * 0.55f, 0.5f, z * 0.40f), 2203) + 0.030f * gn(V(x * 1.5f, 0.5f, z * 1.1f), 2204) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 2205));
	const float ridge = z - 5.2f - 0.55f * (x - 7.0f) + 0.35f * gn(V(x * 0.9f, 0.5f, z * 0.3f), 2206);
	y += 0.230f * bell(ridge, 0.75f + 0.25f * gn(V(x * 1.2f, 1.5f, 0.5f), 2207)) * step01(5.75f, 6.9f, x) * step01(8.0f, 7.4f, x) + 0.120f * bell(z - 8.6f, 0.9f) * step01(5.4f, 6.8f, x);
	const float tuft = tufts(x, z);
	y += 0.210f * bell(std::hypot((x - 0.75f) / 1.15f, (z - 9.35f) / 0.85f) + 0.20f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 2223), 0.80f) + 0.150f * bell(std::hypot((x - 6.10f) / 1.30f, (z - 9.60f) / 0.70f) + 0.20f * gn(V(x * 1.3f, 4.5f, z * 1.3f), 2223), 0.80f);
	// 车道
	float s; const float t = WAY.at(x, z, &s);
	const float lane = std::fabs(t);
	y += far * 0.115f * tuft * step01(1.00f, 1.55f, lane);
	const float flat = y - 0.035f, wide = 0.98f + 0.14f * gn(V(s * 1.1f, 0.5f, t > 0 ? 3.5f : 7.5f), 2210) - (t < 0 ? 0.42f * bell(s - 1.75f, 0.42f) : 0.0f);      // 左边垮掉的那一角
	const float top = crest(s, flat), slump = std::pow(std::fmax(lane - wide, 0.0f), 1.15f) * (0.86f + 0.30f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 2211)) + 0.045f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 2220) * step01(wide, wide + 0.3f, lane);
	y = mix(smax(y, top - slump, 0.10f), mix(y, std::fmin(y, flat + 0.05f * step01(0.8f, 1.2f, lane)), step01(1.40f, 0.95f, lane)), step01(3.0f, 4.2f, s));
	y -= 0.060f * bell(s - 8.35f, 0.75f) * step01(1.15f, 0.55f, std::fabs(t + 0.12f));                              // 车都从这儿陷过：两道辙塌成了一片
	y += 0.022f * bell(t - 0.02f, 0.30f) * step01(0.4f, 1.2f, s);                                               // 当中一道埂
	for (int k = 0; k < 2; k++) {
		const float u = std::fabs(t - rut_off(s, k)), w = 0.142f + 0.055f * gn(V(s * 1.25f, k * 5.3f, 0.5f), 2212) + 0.016f * gn(V(s * 4.5f, k * 5.3f, t > rut_off(s, k) ? 0.5f : 3.5f), 2221), on = step01(0.25f, 0.9f, s);
		const float deep = 0.090f + 0.045f * gn(V(s * 0.95f, k * 7.7f, 0.5f), 2213) + 0.018f * gn(V(s * 3.1f, k * 7.7f, 0.5f), 2214);
		const bool near_ = t > rut_off(s, k);                                                                // 朝镜头那一边
		y -= on * std::fmax(deep, 0.035f) * step01(w * 1.25f, w * 0.60f, u);
		y += on * std::fmax((near_ ? 0.004f : 0.034f) + (near_ ? 0.030f : 0.055f) * gn(V(s * 1.7f, k * 2.2f, near_ ? 1.5f : 4.5f), 2215), 0.0f) * bell(u - w * 1.60f, w * 0.50f);      // 泥多半往后头那边挤；近的这边低，看得见水
	}
	{ const float o = 0.70f + 0.20f * step01(4.0f, 6.0f, s) + 0.05f * gn(V(s * 1.1f, 0.5f, 0.5f), 2222), u = std::fabs(t - o); y -= 0.050f * step01(3.8f, 4.8f, s) * step01(9.2f, 8.0f, s) * step01(0.125f, 0.055f, u); }      // 早先的一道旧辙，浅，岔到右边去了
	for (int i = 0; i < 11; i++) {                                                                              // 牛蹄印：两瓣，一前一后
		const float a = 1.7f + 0.72f * i + 0.18f * rnd1(i, 2216), o = 0.13f * (i & 1 ? 1.0f : -1.0f) + 0.07f * (rnd1(i, 2217) - 0.5f), ds = s - a, dt = t - o;
		if (std::fabs(ds) > 0.12f || std::fabs(dt) > 0.10f) continue;
		const float e = std::sqrt(sqr(ds / 0.075f) + sqr((std::fabs(dt) - 0.024f) / 0.030f)); y -= 0.045f * step01(1.15f, 0.75f, e); y += 0.012f * bell(e - 1.5f, 0.30f);
	}
	return y;
}
static float WATER(float, float) { return -9.0f; }
static const float STONE_LIT = 0.78f;
static float BRIGHT(float x, float z) { float s; const float t = std::fabs(WAY.at(x, z, &s)); return step01(1.04f, 0.82f, t + 0.10f * gn(V(x * 2.1f, 0.5f, z * 2.1f), 2230) + 0.05f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 2231)); }
static float SPARED(float x, float z) { float s; const float t = std::fabs(WAY.at(x, z, &s)); return (t < 0.95f && s > 1.0f ? 0.35f : 1.0f) * mix(1.0f, 0.25f, tufts(x, z)); }
static mixes TILT(float x, float z) {
	float s; const float t = std::fabs(WAY.at(x, z, &s)); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.30f * step01(1.0f, 1.7f, t) - 0.9f * step01(1.15f, 0.85f, t) - 0.30f * step01(2.4f, 1.6f, z);
	m.grit = 0.30f * step01(3.6f, 2.2f, s) * step01(1.6f, 1.0f, t) + 0.16f * bell(t - 0.95f, 0.25f) - 0.10f;
	m.litter = 0.20f * step01(0.9f, 1.4f, t) - 0.10f;
	return m;
}
static void STONES(std::vector<block>& q) {
	// 垫坑的旧石板：翻过来的，斜着搭在左边那道辙上；一角压断了
	const v3 a = WAY.pos(5.35f); const float ya = WAY.yaw(5.35f);
	q.push_back({V(a.x - 0.56f, set_on(a.x - 0.56f, a.z - 0.10f) + 0.085f, a.z - 0.10f), V(0.480f, 0.052f, 0.275f), ya + 0.30f, 0.085f, -0.060f, 2301, 0.45f, 2, 0, 0.95f, 0.008f, 0, 0.010f, 0.35f});
	// 右边那道辙里扔的几块毛石
	for (int i = 0; i < 6; i++) { const float s = 6.55f + 0.21f * i; const v3 c = WAY.pos(s); const float o = rut_off(s, 1) + 0.10f * (rnd1(i, 2302) - 0.5f); const float w = WAY.yaw(s); drop_stone(q, c.x + o * std::sin(w), c.z - o * std::cos(w) * 1.0f, V(0.075f + 0.045f * rnd1(i, 2303), 0.050f + 0.020f * rnd1(i, 2304), 0.060f + 0.030f * rnd1(i, 2305)), 3.0f * rnd1(i, 2306), 0.2f * (rnd1(i, 2307) - 0.5f), 0.3f * (rnd1(i, 2308) - 0.5f), 2310 + i, 0.22f, 0.75f + 0.2f * rnd1(i, 2309)); }
	// 土坡两边挡土的石头；左边垮了的地方滚下去两块
	struct kerb { float s, o; v3 half; float roll, deep; };
	static const kerb K[] = {{0.78f, -1.30f, {0.27f, 0.19f, 0.20f}, 0.10f, 0.52f}, {1.32f, -1.42f, {0.19f, 0.15f, 0.16f}, -0.16f, 0.30f}, {2.35f, -1.22f, {0.27f, 0.12f, 0.18f}, 0.08f, 0.34f}, {2.98f, -1.16f, {0.17f, 0.10f, 0.14f}, -0.05f, 0.35f}, {3.62f, -1.18f, {0.14f, 0.09f, 0.12f}, 0.12f, 0.40f},
		{0.70f, 1.26f, {0.24f, 0.17f, 0.18f}, 0.12f, 0.50f}, {1.36f, 1.36f, {0.30f, 0.15f, 0.20f}, -0.08f, 0.34f}, {2.12f, 1.22f, {0.18f, 0.13f, 0.15f}, 0.10f, 0.36f}, {2.95f, 1.16f, {0.21f, 0.10f, 0.15f}, 0.02f, 0.42f}};
	for (int i = 0; i < 9; i++) { const v3 c = WAY.pos(K[i].s); const float w = WAY.yaw(K[i].s); drop_stone(q, c.x + K[i].o * std::sin(w), c.z - K[i].o * std::cos(w), K[i].half, w + 1.1f * (rnd1(i, 2320) - 0.5f), 0.34f * (rnd1(i, 2321) - 0.5f), K[i].roll, 2330 + i, K[i].deep, 0.80f + 0.2f * rnd1(i, 2322), 1.0f, 4, 0.016f); }
	drop_stone(q, 4.05f, 2.75f, V(0.23f, 0.15f, 0.17f), 0.5f, 0.25f, -0.30f, 2341, 0.28f, 0.9f); drop_stone(q, 3.55f, 3.45f, V(0.16f, 0.12f, 0.13f), -0.7f, -0.15f, 0.35f, 2342, 0.30f, 0.85f);
	// 右边土埂上露半截的大石头，压着右下角
	drop_stone(q, 6.95f, 6.15f, V(0.42f, 0.24f, 0.30f), 0.35f, 0.10f, -0.16f, 2343, 0.42f, 0.85f, 1.0f, 3, 0.022f); drop_stone(q, 7.25f, 6.95f, V(0.20f, 0.13f, 0.16f), -0.5f, 0.05f, 0.20f, 2344, 0.40f, 0.8f);
	// 地里零散露着的
	for (int i = 0; i < 46; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 2350), z = 1.75f + 8.1f * rnd1(i, 2351); float s; const float t = std::fabs(WAY.at(x, z, &s)); if (t < 1.02f) continue;
		const float r = 0.032f + 0.085f * std::pow(rnd1(i, 2352), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 2353)), r * (0.55f + 0.3f * rnd1(i, 2354)), r), 6.28f * rnd1(i, 2355), 0.4f * (rnd1(i, 2356) - 0.5f), 0.4f * (rnd1(i, 2357) - 0.5f), 2360 + i, 0.25f + 0.25f * rnd1(i, 2358), 0.65f + 0.3f * rnd1(i, 2359), 1.0f, 1, 0.0f);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define STONE_WALK(id) ((id) == 0)
#include "verge_skin.hpp"
