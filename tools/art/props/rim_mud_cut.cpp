// 水边·地底的泥滩，往里缺一口的那块：底下让水泡软了，当中两米多宽的一块泥岸坐下去，大半叫水冲走了。后头留一道弯弯的陡坎，半米来高，看得见一层一层的淤泥；水一直进到坎脚下，只剩三四坨泥块歪在水里。
// 人身后还剩半截老泥台，三拃高，左头也是塌出来的一道坎，跟前歪着塌下来的一坨；往右慢慢矮下去。
// 接口跟 rim_mud 一样。人踩的面是 y = 0，水面在 -0.60，底下做到 -0.98。
#include "core.hpp"
static const box BOX = {{-2.24f, -1.04f, -1.30f}, {2.24f, 0.56f, 3.30f}};
// 小水沟走的折线：x、z、多宽
#define RUNS_A {-1.76f, 0.76f, 0.009f}, {-1.60f, 1.00f, 0.011f}, {-1.68f, 1.30f, 0.014f}, {-1.50f, 1.66f, 0.019f}, {-1.54f, 2.16f, 0.028f}, {-1.34f, 2.80f, 0.050f}
#define RUNS_B {-1.84f, 1.36f, 0.008f}, {-1.70f, 1.56f, 0.010f}, {-1.51f, 1.70f, 0.014f}
#define RUNS_C {1.60f, 1.30f, 0.014f}, {1.50f, 1.62f, 0.020f}, {1.62f, 2.00f, 0.030f}, {1.50f, 2.60f, 0.055f}
// 滴水砸的坑
#define PITS_ {0.86f, 0.18f, 0.050f}, {1.02f, 0.30f, 0.034f}, {0.76f, 0.36f, 0.024f}, {1.10f, 0.10f, 0.020f}, {0.94f, 0.46f, 0.018f}
// 陷在泥里的石头
#define FALLS \
	{{ 1.44f, -0.130f, 1.02f}, {0.17f, 0.100f, 0.13f},  0.55f,  0.14f,  0.18f, 21, 0.04f}, \
	{{-0.70f, -0.560f, 2.26f}, {0.22f, 0.130f, 0.17f}, -0.30f,  0.26f, -0.20f, 22, 0.05f}, \
	{{ 0.86f, -0.580f, 2.72f}, {0.26f, 0.140f, 0.18f},  0.40f, -0.10f,  0.16f, 23, 0.05f}, \
	{{ 1.14f, -0.600f, 2.46f}, {0.10f, 0.070f, 0.08f}, -0.60f,  0.16f,  0.10f, 24, 0.03f}, \
	{{-1.70f, -0.480f, 2.10f}, {0.12f, 0.080f, 0.10f},  0.20f,  0.12f,  0.22f, 25, 0.03f}, \
	{{-0.95f, -0.030f, -0.35f}, {0.10f, 0.055f, 0.08f},  0.70f,  0.10f,  0.12f, 26, 0.03f}, \
	{{ 0.24f, -0.500f, 1.06f}, {0.10f, 0.065f, 0.08f},  0.30f,  0.20f, -0.14f, 27, 0.02f},
#define OWN_SEED 40.0f
#define OWN_MUD
#define OWN_CUT
#define OWN_BACK
#include "rim_mud.hpp"
static float own_back(float x, float z) {
	const float e = x + 0.34f + 0.42f * (z + 1.0f) + 0.10f * gn(V(x * 2.0f, 0.3f, z * 2.6f), 521) + 0.050f * facets(V(x, 0.3f, z), 0.18f, 522);          // 左头那道坎
	const float foot = -0.66f + 0.17f * gn(V(x * 1.9f, 0.7f, 0.2f), 523) + 0.05f * gn(V(x * 5.0f, 0.7f, 0.2f), 524), front = step01(0.0f, 0.24f, foot - z + 0.035f * facets(V(x, 0.7f, z), 0.15f, 531));          // 跟前也塌得一弯一弯的
	const float shelf = 0.31f * step01(-0.03f, 0.09f, e) * std::pow(sat(1.0f - (x - 0.05f) / 1.62f), 0.75f) * front * (1.0f + 0.12f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 532));
	const float rub = 0.085f * step01(0.16f, 0.02f, std::fabs(foot - z)) * step01(-0.55f, -0.30f, x) * step01(1.2f, 0.7f, x) * sat(0.35f + 1.6f * gn(V(x * 5.5f, 0.6f, z * 5.5f), 533));          // 坎脚下塌下来的碎泥
	const float u = (x + 0.86f) * 0.96f + (z + 1.02f) * 0.28f, v = (z + 1.02f) * 0.96f - (x + 0.86f) * 0.28f, r = std::fmin(0.29f - std::fabs(u), 0.19f - std::fabs(v)) + 0.050f * facets(V(u, 0.5f, v), 0.19f, 525) + 0.02f * gn(V(u * 7.0f, 0.5f, v * 7.0f), 526);
	const float lump = (0.170f - 0.24f * u + 0.12f * v + 0.02f * gn(V(x * 5.0f, 0.2f, z * 5.0f), 527)) * step01(-0.03f, 0.05f, r);                          // 塌下来那一坨，往右歪着
	return std::fmax(std::fmax(shelf, rub), lump);
}
static const float CX = 0.04f, CZ = 2.42f;
static float scar(float x, float z) {                                               // 离陡坎多远：里头是正的
	const float a = std::atan2(x - CX, CZ - z), r = std::hypot(x - CX, (z - CZ) * 0.96f);
	return 1.60f + 0.13f * gn(V(a * 1.6f, 0.4f, 0.7f), 471) + 0.05f * gn(V(a * 5.0f, 0.4f, 0.7f), 472) + 0.022f * gn(V(x * 9.0f, 0.4f, z * 9.0f), 473) - r;
}
// 还没冲走的几坨：在哪、多大、转多少、多高、往右抬多少（负的是往右低）、往镜头这边低多少
struct clod { float x, z, rx, rz, turn, top, tip, back; };
static const clod CLOD[] = {{-0.46f, 1.40f, 0.44f, 0.27f, 0.30f, -0.400f, -0.24f, 0.16f}, {0.58f, 1.62f, 0.31f, 0.22f, -0.55f, -0.475f, -0.30f, 0.12f}, {0.02f, 1.92f, 0.20f, 0.14f, 0.20f, -0.545f, 0.20f, 0.10f}, {-1.02f, 1.80f, 0.16f, 0.13f, -0.70f, -0.530f, -0.20f, 0.10f}};
static float bank(float x, float z, float* a) { *a = std::atan2(x - CX, CZ - z); return scar(x, z) - 0.60f * step01(0.92f, 1.34f, std::fabs(*a)) - 9.0f * step01(CZ + 0.4f, CZ + 0.9f, z); }          // 两头慢慢收没
static float own_mud(float y, float x, float z, float* pool, float* edge) {
	if (z > 2.4f || std::fabs(x) > 1.66f) return y;
	float b; const float s = bank(x, z, &b); if (s < -0.40f || s > 0.05f) return y;
	// 坎后头：要裂没裂的两道缝，缝外头那条已经沉下去一点
	const float e = s + 0.05f * gn(V(x * 3.0f, 0.2f, z * 3.0f), 486) + 0.015f * gn(V(x * 11.0f, 0.2f, z * 11.0f), 487), on = step01(-0.62f, -0.40f, b) * step01(0.40f, 0.16f, b);
	const float c1 = step01(0.013f, 0.003f, std::fabs(e + 0.130f)) * on, c2 = step01(0.009f, 0.002f, std::fabs(e + 0.260f)) * step01(-0.12f, 0.08f, b) * step01(0.66f, 0.44f, b);
	*edge = std::fmax(*edge, bell(s + 0.010f, 0.016f));
	return y - 0.045f * c1 - 0.030f * c2 - 0.012f * step01(-0.15f, -0.10f, e) * on;
}
static float own_cut(float d, v3 p) {
	if (p.z > 3.2f || std::fabs(p.x) > 1.70f) return d;
	if (p.z < -0.40f) return p.y > 0.0f ? d + 0.016f * strata(p.y + 0.05f * p.x + 0.012f * gn(p * 2.0f, 493), p, 0.050f, 495, 0.7f) * step01(0.0f, 0.04f, p.y) : d;          // 后头那截老泥台，断面上也是一层一层的
	float a; const float x = p.x, z = p.z, s = bank(x, z, &a); if (s < -0.25f) return d;
	// 坎的立面：一层一层的淤泥，粗的那几层让水掏进去；坎脚往里凹一点
	const float w = s + 0.026f * strata(p.y + 0.03f * x + 0.012f * gn(p * 2.0f, 493), p, 0.050f, 490, 0.7f) + 0.012f * facets(p, 0.09f, 494) + 0.045f * bell(p.y + 0.50f, 0.09f);
	// 坎脚下一溜塌下来的烂泥，往外就没进水里了
	const float row = s + 0.05f * gn(V(x * 2.6f, 0.2f, z * 2.6f), 474) + 0.016f * gn(V(x * 10.0f, 0.2f, z * 10.0f), 475);
	float g = -0.520f - 0.170f * step01(0.02f, 0.50f, row) - 0.10f * step01(1.2f, 1.9f, row) + 0.030f * gn(V(x * 2.2f, 0.6f, z * 2.8f), 482) + 0.012f * gn(V(x * 7.0f, 0.6f, z * 8.0f), 483);
	for (const clod& k : CLOD) {
		const float c = std::cos(k.turn), n = std::sin(k.turn), dx = x - k.x, dz = z - k.z, u = c * dx + n * dz, v = c * dz - n * dx;
		if (std::fabs(u) > k.rx + 0.2f || std::fabs(v) > k.rz + 0.2f) continue;
		const float e = std::fmin(k.rx - std::fabs(u), k.rz - std::fabs(v)) + 0.045f * facets(V(u * 1.4f, k.x, v * 1.4f), 0.20f, 488) + 0.030f * gn(V(x * 6.0f, 0.2f, z * 6.0f), 489) + 0.016f * strata(p.y - 0.25f * u, p, 0.045f, 491, 0.7f);
		const float top = k.top + k.tip * u - k.back * v + 0.012f * gn(V(x * 5.0f, 0.3f, z * 5.0f), 484) - 0.035f * step01(0.10f, 0.0f, e);
		g = std::fmax(g, mix(-0.90f, top, step01(-0.035f, 0.012f, e)));
	}
	return smax(d, std::fmin(w, (p.y - g) * 0.72f), 0.006f);
}
