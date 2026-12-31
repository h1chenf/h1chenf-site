// 路沿底下水边上，玖：路基漏出来的石子。底下哪儿空了，碎石一年一年往外淌，淌成歪歪的一扇，前头已经铺进水里；大的滚得远，躺在扇子边上，半截泡着。
// 谁做的：修路时候填的碎石，后来自己跑出来的。怎么坏的：路沿底下那个口子越掏越大，涨水的时候水从那儿往里灌，退水又带出来一批。
// 影子：右头贴着路沿高起来一堆，一条直坡往左下斜进水里，坡脚上稀稀拉拉几颗大的。
#define VERGE_TOP 0.02f
#define VERGE_LEN 4.4f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.45f}}
#define KNOCKS 340
static const int VAR = 110;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
// 石子自己待得住的坡：从口子（右后头）往外，走一步矮半步；顺着左前头那边淌得最远
static inline float heap(float x, float z) {
	const float mouth = clampf(x, 2.35f, 3.62f), ox = x - mouth, oz = z - 0.90f, a = std::atan2(oz, -ox), b = x * 0.9f + z * 0.7f, r = std::hypot(ox, oz) * (1.0f + 0.17f * gn(V(b * 1.5f, 0.5f, z * 0.8f), 11201) + 0.06f * gn(V(b * 4.6f, 0.5f, z * 2.6f), 11202)), run = mix(0.95f, 2.45f, step01(1.95f, 0.45f, a)) * step01(-0.05f, 0.30f, a + 0.25f);
	return -0.105f - 0.030f * gn(V(x * 1.7f, 3.5f, 0.5f), 11208) - 0.040f * bell(z - 0.98f, 0.16f) - 0.46f * std::pow(r / std::fmax(run, 0.25f), 1.10f) + 0.045f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 11207) * step01(0.05f, 0.4f, r) - 0.05f * step01(0.92f, 1.05f, r / std::fmax(run, 0.25f));
}
static float LAND(float x, float z, float y) {
	const float h = heap(x, z), lobe = 0.020f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 11203) + 0.009f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 11204);
	return std::fmax(y, h + lobe) + 0.006f * gn(V(x * 15.0f, 0.5f, z * 15.0f), 11205);
}
static const float STONE_LIT = 0.68f;
#define STONE_DIM 0.46f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { const float t = (z - 1.62f) + 0.46f * (x - 2.1f) + 0.06f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 11206); return step01(0.42f, 0.16f, std::fabs(t)); }
static float SPARED(float, float) { return 0.03f; }          // 石子堆不冲沟，水往下漏
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float in = step01(-0.60f, -0.50f, heap(x, z)); m.sod = -0.8f * in; m.grit = 0.62f * in; m.litter = -0.10f; return m; }
static void STONES(std::vector<block>& q) {
	int id = 11210;
	// 滚到坡脚的：大的在外头
	static const float BIG[][7] = {{0.62f, 1.62f, 0.165f, 0.110f, 0.130f, 0.40f, 0.18f}, {0.98f, 2.26f, 0.125f, 0.090f, 0.100f, -0.50f, 0.22f}, {1.62f, 2.62f, 0.150f, 0.105f, 0.115f, 0.80f, 0.10f}, {2.34f, 2.72f, 0.085f, 0.065f, 0.075f, 0.10f, 0.16f}, {0.34f, 2.10f, 0.080f, 0.062f, 0.068f, 1.10f, 0.14f}, {2.92f, 2.44f, 0.110f, 0.080f, 0.090f, -0.30f, 0.12f}, {3.78f, 1.92f, 0.095f, 0.070f, 0.080f, 0.60f, 0.20f}, {1.28f, 1.44f, 0.095f, 0.060f, 0.075f, 0.20f, 0.26f}};
	for (const auto& b : BIG) { const float g = std::fmax(set_on(b[0], b[1]), -0.46f), up = g + b[3] * 1.50f, low = std::fmin(g - 0.03f, -0.44f); q.push_back({V(b[0], 0.5f * (up + low), b[1]), V(b[2], 0.5f * (up - low), b[4]), b[5], b[6], 0.16f * (rnd1(id, 11211) - 0.5f), id, 0.80f + 0.15f * rnd1(id, 11212), 1 + id % 3, 0, 0.72f + 0.24f * rnd1(id, 11213), 0, 0, id % 2 ? 0.012f : 0.0f, id % 5 == 1 ? 0.24f : 0.0f}); id++; }
	for (int i = 0; i < 170; i++) {
		const float a = 0.10f + 1.9f * rnd1(i, 11220), f = 0.10f + 0.92f * std::sqrt(rnd1(i, 11221)), R = mix(0.95f, 2.45f, step01(1.95f, 0.45f, a)), x = 2.35f + 1.27f * rnd1(i, 11229) * step01(0.5f, 1.4f, a) - R * f * std::cos(a), z = 0.90f + R * f * std::sin(a); if (x < 0.2f || x > 4.15f || z < 1.02f || z > 3.2f || set_on(x, z) < -0.44f) continue;
		const float r = (0.018f + 0.050f * std::pow(rnd1(i, 11222), 1.8f)) * mix(0.8f, 1.35f, f); drop_stone(q, x, z, V(r * (1.1f + 0.5f * rnd1(i, 11223)), r * (0.55f + 0.3f * rnd1(i, 11224)), r), 6.28f * rnd1(i, 11225), 0.5f * (rnd1(i, 11226) - 0.4f), 0.5f * (rnd1(i, 11227) - 0.5f), id++, 0.24f, 0.62f + 0.35f * rnd1(i, 11228), 1.0f, 1, 0);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"
