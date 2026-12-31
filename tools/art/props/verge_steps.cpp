// 路前头的地，第二十六件：下到塘边的石级。从路脚朝人这边、稍稍往左下去五级，又宽又浅，天天挑水的人踩的，当中全踩成了窝；第三级断了一角，最末一级没在水里。底下是一洼子水，边上斜着一块搓衣裳的石板。
// 谁做的：村里人一块一块抬来的。怎么坏的：底下让水泡软了，级跟级慢慢错开，往前头出溜。
// 影子：右后头几道宽宽的横杠，一级低一级，亮一道黑一道，一级比一级近，落进一片平平的亮里。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 129;
#define VERGE_TOP -0.24f
#define NO_EXTRA
#include "verge.hpp"
#include "verge_bits.hpp"
static const v3 S0 = {5.05f, 0, 2.00f}; static const float CO = -0.300f, SI = 0.954f;                 // 石级从哪儿起、朝哪儿下
struct way { float t, o; };                                                                 // t 顺着往下走多远，o 横着偏多少（正的 = 右前头）
static way on_way(float x, float z) { const float dx = x - S0.x, dz = z - S0.z; return {dx * CO + dz * SI, dx * SI - dz * CO}; }
static inline v3 at_way(float t, float o) { return V(S0.x + t * CO + o * SI, 0, S0.z + t * SI - o * CO); }
static const float LEVEL = -0.985f;                                                         // 塘里的水面
static const float DROP[] = {-0.655f, -0.742f, -0.826f, -0.912f, -1.000f};
// 塘：离塘边多远，正的 = 塘里
static const float PX = 3.60f, PZ = 6.70f, RX = 2.60f, RZ = 2.70f;
static float pond_(float x, float z) { const float e = std::hypot((x - PX) / RX, (z - PZ) / RZ) + 0.20f * gn(V(x * 0.8f, 0.5f, z * 0.8f), 13401) + 0.07f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 13402); return 1.0f - e; }
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z), k = pond_(x, z); const way w = on_way(x, z); const float lane = step01(1.10f, 0.72f, std::fabs(w.o)) * step01(-0.15f, 0.10f, w.t) * step01(3.2f, 2.8f, w.t);
	y += far * (swell(x, z, 13403) + 0.095f * tuft(x, z, 13410) * step01(-0.10f, -0.32f, k) * (1.0f - lane));
	const float bed = -1.075f + 0.030f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 13404) + 0.055f * bell(std::hypot((x - 2.3f) / 0.7f, (z - 5.4f) / 0.5f), 0.8f);
	// 塘边：先一道矮坎，坎脚一溜窄滩；靠人那边放平，不然把水挡住
	const float beach = LEVEL + 0.030f + 0.10f * std::fmax(-k, 0.0f) + 0.012f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 13405), front = step01(7.0f, 8.2f, z + 0.3f * (3.6f - x)), lip = 0.10f + 0.05f * gn(V(x * 1.1f, 3.5f, z * 1.1f), 13406) + 0.55f * front;
	y = mix(y, std::fmin(y, beach), step01(-lip - 0.10f, -lip + 0.02f, k) * far);
	y = mix(y, std::fmin(y, bed), step01(-0.02f, 0.16f, k) * far);
	if (lane > 0) { const float u = clampf(w.t / 0.56f, 0.0f, 4.0f); const int i = (int)u; const float g = mix(DROP[i], DROP[std::min(i + 1, 4)], u - i) - 0.085f; y = mix(y, std::fmin(y, g), lane); }          // 石级底下挖的一道槽
	y += far * (0.110f * mound(x, z, 6.95f, 5.60f, 0.65f, 1.6f, 13420) + 0.090f * mound(x, z, 1.35f, 3.30f, 0.85f, 0.9f, 13421));
	return y;
}
static float WATER(float x, float z) { return pond_(x, z) > -0.10f && z > 3.0f ? LEVEL : -9.0f; }
static const float STONE_LIT = 0.82f;
#define STONE_DIM 0.70f
static float BRIGHT(float x, float z) { const way w = on_way(x, z); return std::fmax(step01(-0.12f, 0.02f, pond_(x, z)) * step01(9.2f, 7.6f, z), step01(1.0f, 0.8f, std::fabs(w.o)) * step01(-0.1f, 0.2f, w.t) * step01(3.3f, 2.8f, w.t)); }
static float SPARED(float x, float z) { const way w = on_way(x, z); return mix(0.6f, 0.2f, tuft(x, z, 13410)) * step01(-0.15f, -0.6f, pond_(x, z)) * (std::fabs(w.o) < 1.2f && w.t < 3.2f ? 0.0f : 1.0f); }
static mixes TILT(float x, float z) {
	const float k = pond_(x, z), in = step01(-0.16f, -0.02f, k); const way w = on_way(x, z); const float lane = step01(1.0f, 0.8f, std::fabs(w.o)) * step01(3.2f, 2.8f, w.t); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.34f * step01(-0.10f, -0.36f, k) - 0.9f * in - 0.9f * lane - 0.25f * step01(2.0f, 1.5f, z); m.grit = 0.30f * bell(k + 0.10f, 0.16f) + 0.2f * lane - 0.12f; m.litter = 0.14f * bell(k + 0.06f, 0.14f) - 0.03f; m.bar = 0.5f * in;
	return m;
}
static void STONES(std::vector<block>& q) {
	int id = 13430; struct one { float t, o, hl, hz, yaw, pitch, roll; int broken; };
	// 一级一块或两块；长边横着，踩窝在当中
	static const one S[] = {{0.16f, -0.36f, 0.440f, 0.300f, 0.03f, 0.030f, 0.020f, 2}, {0.18f, 0.44f, 0.330f, 0.290f, -0.05f, 0.020f, -0.030f, 1}, {0.70f, 0.02f, 0.760f, 0.290f, -0.03f, 0.045f, 0.012f, 2}, {1.26f, -0.26f, 0.560f, 0.300f, 0.05f, 0.030f, -0.020f, 3}, {1.34f, 0.58f, 0.230f, 0.270f, -0.20f, 0.110f, 0.090f, 3}, {1.80f, 0.06f, 0.780f, 0.285f, 0.02f, 0.055f, 0.015f, 2}, {2.36f, -0.08f, 0.700f, 0.300f, -0.06f, 0.070f, -0.030f, 2}};
	static const int LV[] = {0, 0, 1, 2, 2, 3, 4};
	const float yaw = std::atan2(-CO, SI);
	for (int i = 0; i < 7; i++) { const one& k = S[i]; const v3 c = at_way(k.t, k.o); q.push_back({V(c.x, DROP[LV[i]] - 0.075f - (i == 4 ? 0.022f : 0.0f), c.z), V(k.hl, 0.075f, k.hz), yaw + k.yaw, k.pitch, k.roll, id++, 0.52f, k.broken, 0, 0.90f, i == 4 ? 0.0f : 0.022f, 0, 0.010f, i == 5 ? -0.24f : 0.0f}); }
	q.push_back({V(5.180f, -0.975f, 4.420f), V(0.150f, 0.070f, 0.110f), 0.8f, 0.25f, 0.12f, id++, 0.74f, 3, 0, 0.84f, 0, 0, 0.014f, 0});          // 断下来的那一角
	q.push_back({V(5.640f, -0.945f, 5.260f), V(0.340f, 0.048f, 0.220f), 0.62f, 0.05f, 0.190f, id++, 0.42f, 2, 0, 0.94f, 0.006f, 0, 0.0f, 0});          // 搓衣裳的石板，斜着伸进水里
	q.push_back({V(5.880f, -0.930f, 5.420f), V(0.120f, 0.085f, 0.140f), 1.1f, 0.05f, 0.05f, id++, 0.80f, 2, 0, 0.72f, 0, 0, 0.014f, 0});
	// 塘边压土的石头，断断续续
	for (int i = 0; i < 15; i++) { const float a = 0.3f + 5.4f * (i + 0.6f * rnd1(i, 13440)) / 15.0f, c = std::cos(a), s = std::sin(a); float r = 0.75f; for (int n = 0; n < 24; n++) { if (pond_(PX + RX * r * c, PZ + RZ * r * s) < -0.05f) break; r += 0.03f; } const float x = PX + RX * r * c, z = PZ + RZ * r * s, h = 0.06f + 0.06f * rnd1(i, 13441); const way w = on_way(x, z); if (x < 0.4f || z < 1.9f || z > 9.6f || (std::fabs(w.o) < 1.05f && w.t < 3.4f) || rnd1(i, 13442) < 0.22f) continue; q.push_back({V(x, LEVEL + 0.012f + 0.02f * rnd1(i, 13443), z), V(h * 1.5f, h * 0.7f, h), 6.28f * rnd1(i, 13444), 0.2f * (rnd1(i, 13445) - 0.5f), 0.2f * (rnd1(i, 13446) - 0.5f), id++, 0.82f, 2, 0, 0.70f + 0.2f * rnd1(i, 13447), 0, 0, 0.014f, 0}); }
	scatter(q, 34, 13460, [](float x, float z) { const way w = on_way(x, z); return pond_(x, z) > -0.02f || (std::fabs(w.o) < 1.0f && w.t < 3.0f) ? 0.0f : 1.0f; });
}
#include "verge_skin.hpp"
