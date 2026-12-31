// 路前头的地，第十件：塌了的田埂墙。早年两家的地，当中拿捡出来的石头干垒了一道齐膝高的矮墙，斜着从右后头走到左前头。塌得差不多了，剩一层两层，一半陷在土里；当中有一截整个散开，是人天天从那儿跨过去跨塌的。
// 谁做的：种地的人，从地里捡一块垒一块。上坡那边年年淤土，跟墙一样高了，下坡那边低一脚。
// 怎么坏的：土从后头推，墙往下坡那边歪，一块一块滚下去，躺在草里。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 104;
#define VERGE_TOP -0.22f
#include "verge.hpp"
static const trail WALL = {{6.95f, 0, 2.55f}, {6.05f, 0, 3.15f}, {5.20f, 0, 4.05f}, {4.15f, 0, 5.05f}, {3.35f, 0, 6.25f}, {2.25f, 0, 7.35f}, {1.35f, 0, 9.05f}, {0.95f, 0, 10.60f}};
static inline float gap(float s) { return step01(4.05f, 4.45f, s + 0.0f) * step01(5.75f, 5.35f, s); }          // 散开的那一截
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.3f, 3.5f, z * 1.3f), 10508), v = z + 0.24f * gn(V(x * 1.3f, 6.5f, z * 1.3f), 10508);
	const float n = gn(V(u * 1.15f, 0.5f, v * 0.95f), 10509) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.5f), 10518) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 10519);
	return step01(0.02f, 0.22f, n) * (0.50f + 0.9f * sat(n));
}
// 墙往左后头是上坡（正的），往右前头是下坡（负的）
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.7f, z); float s; const float t = WALL.at(x, z, &s) + 0.06f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 10510);
	y += far * (0.050f * gn(V(x * 0.55f, 0.5f, z * 0.42f), 10503) + 0.028f * gn(V(x * 1.6f, 0.5f, z * 1.2f), 10504) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 10505));
	const float up = 0.125f * (0.75f + 0.5f * gn(V(s * 0.6f, 0.5f, 0.5f), 10511)) * mix(1.0f, 0.35f, gap(s));
	y += far * (up * step01(-0.26f, 0.10f, t) * step01(3.2f, 0.9f, t) - 0.045f * bell(t + 0.42f, 0.24f));                       // 上坡那边淤高了，下坡那边墙脚一溜洼
	y += far * 0.105f * tufts(x, z) * step01(0.16f, 0.45f, std::fabs(t));
	y -= far * 0.045f * bell(t * 0.55f + (s - 4.90f) * 0.10f, 0.30f) * gap(s);                                                                    // 跨过去踩低了
	y += far * (0.210f * bell(std::hypot((x - 6.35f) / 1.20f, (z - 8.95f) / 0.90f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 10506), 0.80f));
	return y;
}
static float WATER(float, float) { return -9.0f; }
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.42f
#define STONE_LEAN 0.16f
static float BRIGHT(float x, float z) { float s; const float t = WALL.at(x, z, &s) + 0.04f * gn(V(x * 4.0f, 0.5f, z * 4.0f), 10530); return step01(-0.30f, -0.18f, t) * step01(0.26f, 0.12f, t) * step01(0.2f, 0.9f, s) * step01(WALL.end() - 0.2f, WALL.end() - 1.0f, s) * mix(1.0f, 0.6f, gap(s)); }
static float SPARED(float x, float z) { return mix(1.0f, 0.3f, tufts(x, z)); }
static mixes TILT(float x, float z) {
	float s; const float t = WALL.at(x, z, &s); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.26f * step01(0.10f, 0.35f, std::fabs(t)) - 0.30f * step01(0.22f, 0.08f, std::fabs(t)) - 0.35f * bell(t, 0.4f) * gap(s) - 0.20f * step01(2.1f, 1.5f, z); m.grit = 0.16f * bell(t + 0.30f, 0.22f) - 0.14f; m.litter = 0.12f * bell(t + 0.40f, 0.18f) - 0.05f;
	return m;
}
static void STONES(std::vector<block>& q) {
	// 还在的：顺着墙走，长的横着放；底下一层埋半截，上头一层有一块没一块
	float s = 0.25f; int id = 10540;
	for (int i = 0; i < 40 && s < WALL.end() - 0.3f; i++) {
		const float L = 0.13f + 0.17f * std::pow(rnd1(i, 10541), 1.2f); s += L; if (gap(s) > 0.4f) { s += L; continue; }
		const v3 c = WALL.pos(s); const float w = WALL.yaw(s), o = 0.07f * (rnd1(i, 10542) - 0.5f) - 0.02f, x = c.x - o * std::sin(w), z = c.z + o * std::cos(w), h = 0.080f + 0.050f * rnd1(i, 10543), g = set_on(x, z);
		q.push_back({V(x, g + h * 0.42f, z), V(L * 0.96f, h, 0.135f + 0.05f * rnd1(i, 10544)), w + 0.16f * (rnd1(i, 10545) - 0.5f), 0.06f + 0.16f * rnd1(i, 10546), 0.12f * (rnd1(i, 10547) - 0.5f), id++, 0.78f + 0.2f * rnd1(i, 10548), 1 + i % 3, 0, 0.72f + 0.22f * rnd1(i, 10549), 0, 0, i % 3 ? 0.014f : 0.0f, i % 7 == 3 ? 0.30f : 0.0f});
		if (rnd1(i, 10550) < 0.52f && s < 8.2f) {
			const float L2 = L * (0.62f + 0.5f * rnd1(i, 10551)), h2 = 0.052f + 0.040f * rnd1(i, 10552), o2 = o + 0.04f + 0.06f * (rnd1(i, 10553) - 0.5f), a = 0.09f * (rnd1(i, 10554) - 0.5f);
			q.push_back({V(c.x - o2 * std::sin(w) + a * std::cos(w), g + h * 1.40f + h2 * 0.86f, c.z + o2 * std::cos(w) + a * std::sin(w)), V(L2, h2, 0.115f), w + 0.30f * (rnd1(i, 10555) - 0.5f), 0.05f + 0.18f * rnd1(i, 10556), 0.20f * (rnd1(i, 10557) - 0.5f), id++, 0.80f, 1 + (i + 1) % 3, 0, 0.78f + 0.2f * rnd1(i, 10558), 0, 0, i % 2 ? 0.012f : 0.0f, 0});
		}
		s += L;
	}
	// 滚下去的：下坡那边，越远越少；散开的那一截最多
	for (int i = 0; i < 46; i++) {
		const bool in = i < 18; const float a = in ? 4.1f + 1.7f * rnd1(i, 10560) : 0.4f + (WALL.end() - 0.9f) * rnd1(i, 10560), o = -(0.24f + (in ? 1.15f : 0.75f) * std::pow(rnd1(i, 10561), 1.5f)) + (in && i % 5 == 0 ? 0.40f : 0.0f), w = WALL.yaw(a), r = 0.050f + 0.085f * std::pow(rnd1(i, 10562), 1.4f); const v3 c = WALL.pos(a); const float x = c.x - o * std::sin(w), z = c.z + o * std::cos(w); if (x < 0.45f || x > 7.5f || z < 1.7f || z > 10.05f) continue;
		drop_stone(q, x, z, V(r * (1.15f + 0.6f * rnd1(i, 10563)), r * (0.55f + 0.3f * rnd1(i, 10564)), r), 6.28f * rnd1(i, 10565), 0.5f * (rnd1(i, 10566) - 0.5f), 0.6f * (rnd1(i, 10567) - 0.5f), id++, 0.30f + 0.18f * rnd1(i, 10568), 0.70f + 0.25f * rnd1(i, 10569), 1.0f, 1 + i % 3, i % 2 ? 0.012f : 0.0f);
	}
	for (int i = 0; i < 22; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 10580), z = 1.75f + 8.1f * rnd1(i, 10581); float s2; if (std::fabs(WALL.at(x, z, &s2)) < 1.0f) continue;
		const float r = 0.028f + 0.080f * std::pow(rnd1(i, 10582), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 10583)), r * (0.55f + 0.3f * rnd1(i, 10584)), r), 6.28f * rnd1(i, 10585), 0.4f * (rnd1(i, 10586) - 0.5f), 0.4f * (rnd1(i, 10587) - 0.5f), id++, 0.25f + 0.25f * rnd1(i, 10588), 0.65f + 0.3f * rnd1(i, 10589), 1.0f, 1, 0.0f);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"
