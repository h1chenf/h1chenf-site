// 路前头的地，第七件：山水冲出来的乱石沟。平常只有细细两股水，一股从左后头来，一股从右后头来，到当中并成一股，带着一路的石头往镜头这边淌；下大雨的时候整条沟都是水，石头就是那时候滚下来的。
// 谁做的：水。后来有人把几块大的搬到一边，想腾出一条路，搬了一半不搬了。
// 怎么坏的：两股水中间剩下一个尖尖的土嘴，草皮还在上头，底下已经掏空了。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 27;
#define VERGE_TOP -0.30f
#include "verge.hpp"
static const trail A = {{1.05f, 0, 0.70f}, {1.25f, 0, 1.90f}, {1.95f, 0, 3.20f}, {3.00f, 0, 4.55f}, {3.85f, 0, 5.85f}, {4.05f, 0, 7.30f}, {3.60f, 0, 8.90f}, {3.05f, 0, 10.70f}};       // 主沟
static const trail B = {{6.95f, 0, 0.70f}, {6.80f, 0, 1.80f}, {6.05f, 0, 2.85f}, {5.05f, 0, 3.95f}, {4.30f, 0, 5.00f}, {3.92f, 0, 5.95f}};                                               // 岔过来的那股
static inline float tufts(float x, float z) {
	const float u = x + 0.25f * gn(V(x * 1.3f, 3.5f, z * 1.3f), 3408), v = z + 0.25f * gn(V(x * 1.3f, 6.5f, z * 1.3f), 3408);
	const float n = gn(V(u * 1.10f, 0.5f, v * 0.95f), 3409) + 0.45f * gn(V(u * 2.8f, 0.5f, v * 2.5f), 3418) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 3419);
	return step01(0.02f, 0.22f, n) * (0.50f + 0.9f * sat(n));
}
struct brook { float t, s, w; int k; };                                    // 离当中多远（几倍沟宽），走了多远，沟多宽，哪一股
static brook brook_at(float x, float z) {
	float sa, sb; const float a = A.at(x, z, &sa), b = B.at(x, z, &sb), wob = 0.10f * gn(V(x * 1.5f, 0.5f, z * 1.5f), 3410) + 0.05f * gn(V(x * 4.0f, 0.5f, z * 4.0f), 3411);
	const float wa = 0.62f + 0.34f * step01(4.5f, 6.5f, sa) + 0.12f * gn(V(sa * 0.9f, a > 0 ? 0.5f : 3.5f, 0.5f), 3412), wb = 0.46f + 0.10f * gn(V(sb * 0.9f, b > 0 ? 0.5f : 3.5f, 0.5f), 3413), ta = (std::fabs(a) + wob) / wa, tb = (std::fabs(b) + wob) / wb;
	return ta < tb ? brook{ta, sa, wa, 0} : brook{tb, sb + 0.9f, wb, 1};
}
static inline float level(float s) { return -0.800f - 0.0115f * s - 0.020f * step01(2.6f, 2.8f, s) - 0.026f * step01(4.9f, 5.1f, s) - 0.018f * step01(7.7f, 7.9f, s); }          // 水面一截一截往下跌
static float LAND(float x, float z, float y) {
	const float far = step01(1.4f, 2.8f, z); const brook q = brook_at(x, z);
	y += far * (0.050f * gn(V(x * 0.58f, 0.5f, z * 0.45f), 3403) + 0.028f * gn(V(x * 1.6f, 0.5f, z * 1.2f), 3404) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 3405));
	y += far * 0.130f * tufts(x, z) * step01(1.25f, 1.9f, q.t);
	y += 0.090f * bell(q.t - 1.55f, 0.55f) * step01(1.2f, 2.0f, z) * (0.6f + 0.8f * gn(V(x * 0.8f, 0.5f, z * 0.8f), 3414));                      // 沟两边淤高了一点
	// 当中那个土嘴：夹在两股水中间，高出来一块平顶
	const float nose = std::hypot((x - 4.10f) / 1.75f, (z - 2.75f) / 1.55f) + 0.16f * gn(V(x * 1.4f, 0.5f, z * 1.4f), 3415); y += 0.105f * step01(1.02f, 0.86f, nose) * step01(1.02f, 1.22f, q.t) * step01(1.3f, 2.0f, z);
	y += 0.270f * bell(std::hypot((x - 0.95f) / 1.10f, (z - 8.55f) / 1.15f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 3406), 0.80f) + 0.170f * bell(std::hypot((x - 6.6f) / 1.05f, (z - 8.9f) / 1.10f) + 0.2f * gn(V(x * 1.3f, 4.5f, z * 1.3f), 3406), 0.80f);
	// 沟：两岸陡，底下平，石子铺的滩里再冲出弯弯的一道
	const float L = level(q.s), thal = 0.30f * std::sin(q.s * 1.9f + (q.k ? 1.3f : 0.0f)) + 0.16f * gn(V(q.s * 1.3f, q.k * 3.1f, 0.5f), 3416); float s2; const float side = (q.k ? B.at(x, z, &s2) : A.at(x, z, &s2)) / q.w;
	const float bed = L + 0.022f + 0.050f * step01(0.10f, 0.50f, std::fabs(side - thal)) - 0.085f * step01(0.42f, 0.12f, std::fabs(side - thal)) + 0.024f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 3417) + 0.014f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 3420);
	return mix(y, std::fmin(y, bed), step01(1.10f, 0.94f, q.t) * step01(0.9f, 1.4f, z));
}
static float WATER(float x, float z) { const brook q = brook_at(x, z); return q.t < 1.02f ? level(q.s) : -9.0f; }
static const float STONE_LIT = 0.84f;
static float BRIGHT(float x, float z) { const brook q = brook_at(x, z); return step01(1.12f, 0.92f, q.t) * (q.k ? 0.55f : 1.0f); }                        // 主沟亮，岔过来的那股暗一半
static float SPARED(float x, float z) { const brook q = brook_at(x, z); return mix(1.0f, 0.3f, tufts(x, z)) * step01(0.95f, 1.25f, q.t); }
static mixes TILT(float x, float z) {
	const brook q = brook_at(x, z); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.34f * step01(1.15f, 1.6f, q.t) - 0.9f * step01(1.10f, 0.95f, q.t) - 0.25f * step01(2.2f, 1.6f, z);
	m.grit = 0.75f * step01(1.05f, 0.85f, q.t) + 0.20f * bell(q.t - 1.2f, 0.2f) - 0.12f;
	m.litter = 0.22f * bell(q.t - 1.04f, 0.10f) - 0.06f;
	return m;
}
static void STONES(std::vector<block>& q) {
	// 沟里的：越往下越多，大的挤在跌水的坎上，一块卡一块
	static const float STEP[3] = {2.70f, 5.00f, 7.80f};
	int id = 0;
	for (int k = 0; k < 3; k++) for (int i = 0; i < 7; i++, id++) {
		const float s = STEP[k] + 0.12f * (rnd1(id, 3430) - 0.4f), o = (-0.78f + 0.26f * i + 0.10f * (rnd1(id, 3431) - 0.5f)) * (k == 0 ? 0.62f : 0.90f), r = 0.085f + 0.085f * rnd1(id, 3432); const v3 c = A.pos(s); const float w = A.yaw(s), x = c.x + o * std::sin(w), z = c.z - o * std::cos(w);
		if (std::fabs(o) < 0.13f && rnd1(id, 3433) < 0.75f) continue;                                     // 留个口子给水过
		q.push_back({V(x, level(s) + 0.01f + 0.030f * rnd1(id, 3434), z), V(r * 1.30f, r * 0.85f, r), 6.28f * rnd1(id, 3435), 0.4f * (rnd1(id, 3436) - 0.5f), 0.5f * (rnd1(id, 3437) - 0.5f), 3440 + id, 1.0f, 4, 0, 0.82f + 0.18f * rnd1(id, 3438), 0, 0, 0.010f, 0});
	}
	for (int i = 0; i < 74; i++) {
		const bool b = rnd1(i, 3470) < 0.26f; const trail& T = b ? B : A; const float s = 0.8f + (T.end() - 1.2f) * std::pow(rnd1(i, 3471), b ? 1.0f : 0.75f), o = (rnd1(i, 3472) - 0.5f) * 1.75f * (b ? 0.45f : 0.62f + 0.25f * step01(4.5f, 6.5f, s)), r = 0.028f + 0.095f * std::pow(rnd1(i, 3473), 2.0f); const v3 c = T.pos(s); const float w = T.yaw(s), x = c.x + o * std::sin(w), z = c.z - o * std::cos(w);
		if (x < 0.3f || x > 7.7f || z < 1.5f || z > 10.15f) continue;
		drop_stone(q, x, z, V(r * (1.05f + 0.5f * rnd1(i, 3474)), r * (0.60f + 0.3f * rnd1(i, 3475)), r), 6.28f * rnd1(i, 3476), 0.4f * (rnd1(i, 3477) - 0.5f), 0.4f * (rnd1(i, 3478) - 0.5f), 3480 + i, 0.30f, 0.72f + 0.28f * rnd1(i, 3479), 1.0f, 4, 0.0f);
	}
	// 搬到边上的几块大的，码了一半
	drop_stone(q, 5.35f, 6.55f, V(0.36f, 0.23f, 0.28f), 0.35f, 0.08f, -0.10f, 3601, 0.36f, 0.94f, 1.0f, 3, 0.020f); drop_stone(q, 5.05f, 7.25f, V(0.29f, 0.20f, 0.23f), -0.5f, 0.10f, 0.14f, 3602, 0.34f, 0.90f, 1.0f, 3, 0.016f); drop_stone(q, 5.55f, 7.55f, V(0.24f, 0.15f, 0.19f), 1.1f, -0.06f, 0.10f, 3603, 0.32f, 0.88f, 1.0f, 2, 0.014f);
	for (int i = 0; i < 26; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 3610), z = 1.75f + 8.1f * rnd1(i, 3611); if (brook_at(x, z).t < 1.25f) continue;
		const float r = 0.030f + 0.080f * std::pow(rnd1(i, 3612), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 3613)), r * (0.55f + 0.3f * rnd1(i, 3614)), r), 6.28f * rnd1(i, 3615), 0.4f * (rnd1(i, 3616) - 0.5f), 0.4f * (rnd1(i, 3617) - 0.5f), 3620 + i, 0.25f + 0.25f * rnd1(i, 3618), 0.65f + 0.3f * rnd1(i, 3619), 1.0f, 1, 0.0f);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"
