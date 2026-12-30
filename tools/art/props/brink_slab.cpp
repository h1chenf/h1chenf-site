// 路沿底下水边上，壹：一段路沿塌进水里。三块压边的条石像推倒的骨牌，一块比一块低，最外头那块只剩一层皮在水上；石头后头是跟着垮下来的毛石和泥。
// 谁做的：铺路的人压的边。怎么坏的：水把底下的泥一点一点舔走，底下一空，三块一起往外栽。
// 影子：从左上往右下一条斜线，三截，截截不一样斜。
#define VERGE_TOP 0.10f
#define VERGE_LEN 3.6f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.05f}}
static const int VAR = 31;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
static float LAND(float x, float z, float y) {
	const float u = x + 0.10f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 3101), v = z + 0.10f * gn(V(x * 1.6f, 4.5f, z * 1.6f), 3102);
	const float a = std::hypot((u - 1.35f) / 1.18f, (v - 0.84f) / 1.02f), b = std::hypot((u - 2.45f) / 0.86f, (v - 1.34f) / 0.72f);
	const float h = std::fmax(mix(-0.085f, -0.66f, step01(0.15f, 1.12f, a)), mix(-0.330f, -0.66f, step01(0.25f, 1.10f, b)));
	return std::fmax(y, h) + 0.034f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 3103) + 0.018f * gn(V(x * 6.5f, 0.5f, z * 6.5f), 3104);
}
static const float STONE_LIT = 0.74f;
static float BRIGHT(float x, float z) { return std::fmax(step01(0.62f, 0.40f, std::fabs((z - 1.10f) - 0.42f * (x - 0.75f))), 0.25f); }
static float SPARED(float, float) { return 0.8f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = 0.20f * step01(0.12f, 0.20f, y) - 0.4f * step01(0.10f, 0.02f, y); m.grit = 0.25f * step01(0.14f, 0.02f, y); m.litter = 0.35f * bell(y - 0.035f, 0.020f) - 0.15f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(0.80f, -0.078f, 1.130f), V(0.440f, 0.066f, 0.270f),  0.09f, 0.15f, -0.13f, 3101, 0.45f, 2, 0, 0.98f, 0.016f, 0, 0.008f, 0.0f});
	q.push_back({V(1.640f, -0.196f, 1.400f), V(0.460f, 0.070f, 0.295f), -0.20f, 0.20f, -0.30f, 3102, 0.45f, 2, 0, 0.90f, 0.018f, 0, 0.010f, 0.0f});
	q.push_back({V(2.560f, -0.336f, 1.830f), V(0.520f, 0.064f, 0.310f),  0.27f, 0.07f, 0.055f, 3103, 0.45f, 3, 0, 0.94f, 0.012f, 0, 0.008f, 0.32f});
	q.push_back({V(2.180f, -0.215f, 1.150f), V(0.230f, 0.055f, 0.200f),  0.75f, 0.10f, 0.46f, 3104, 0.55f, 2, 0, 0.92f, 0, 0, 0.008f, 0.0f});                  // 断下来的半截，斜着卡在后头
	struct bit { float x, z, a, b, c, deep; }; static const bit B[] = {{0.28f, 1.22f, 0.13f, 0.09f, 0.10f, 0.35f}, {1.18f, 1.62f, 0.12f, 0.08f, 0.11f, 0.30f}, {1.20f, 1.13f, 0.10f, 0.08f, 0.09f, 0.30f}, {2.02f, 1.85f, 0.15f, 0.10f, 0.12f, 0.35f}, {0.72f, 1.62f, 0.10f, 0.07f, 0.09f, 0.35f}, {2.62f, 1.30f, 0.14f, 0.10f, 0.12f, 0.35f}, {3.10f, 1.52f, 0.09f, 0.07f, 0.08f, 0.30f}, {1.60f, 1.98f, 0.08f, 0.06f, 0.07f, 0.30f}};
	for (int i = 0; i < 8; i++) drop_stone(q, B[i].x, B[i].z, V(B[i].a, B[i].b, B[i].c), 6.28f * rnd1(i, 3111), 0.5f * (rnd1(i, 3112) - 0.3f), 0.7f * (rnd1(i, 3113) - 0.7f), 3120 + i, B[i].deep, 0.70f + 0.25f * rnd1(i, 3114), 1.0f, 3, 0.012f);
	for (int i = 0; i < 26; i++) { const float x = 0.25f + 3.0f * rnd1(i, 3115), z = 1.10f + 0.95f * rnd1(i, 3116), r = 0.018f + 0.040f * std::pow(rnd1(i, 3117), 2.0f); drop_stone(q, x, z, V(r * 1.4f, r * 0.8f, r), 6.28f * rnd1(i, 3118), 0.4f * (rnd1(i, 3119) - 0.5f), 0.4f * (rnd1(i, 3120) - 0.5f), 3140 + i, 0.30f, 0.6f + 0.35f * rnd1(i, 3121), 1.0f, 1, 0); }
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define STONE_WALK(id) ((id) < 4)
#include "verge_skin.hpp"
