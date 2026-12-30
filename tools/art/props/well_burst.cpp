// 井壁·塌了半边的一截：隔壁是个空洞，右边那面墙连着后墙的一角塌进去了，露出墙有多厚、岩层一层一层断在哪；顶上那层松了，往下耷拉着，底下堆着几块大的。
// 后墙右边原先也有一路脚窝，上到半截就断在塌口上。右边是空的：后头垫雾，或者接一间洞。
#include "core.hpp"
static const box BOX = {{-4.20f, -0.16f, -3.30f}, {4.20f, 5.80f, 1.90f}};
#define OFF 3.0f
#define LIFTS 0.0f, 1.02f, 1.66f, 2.62f, 3.24f, 4.34f
#define BEDS {1.04f, false, 0.20f, 0.06f, 0.10f, 0.24f, 0.10f, 0.0f}, {1.11f, true, 0.00f, 0.24f, 0.0f, 0.02f, 0.30f, 0.0f}, {2.06f, false, 0.38f, -0.25f, 0.0f, 0.30f, 0.20f, 0.0f}, {3.10f, false, 0.12f, 0.42f, 0.40f, 0.20f, 0.10f, 0.0f}, \
	{3.17f, true, -0.04f, 0.46f, 0.0f, 0.0f, 0.2f, 0.0f}, {4.30f, false, 0.28f, 0.12f, -0.30f, 0.20f, 0.1f, 0.0f}, {9.0f, false, 0.18f, -0.10f, 0.0f, 0.26f, 0.12f, 0.0f}
#define WIDE(y, side) (side < 0 ? 0.36f * step01(2.06f, 2.16f, y) * step01(3.40f, 2.90f, y) : 0.0f)
static float gone(v3 p, float b, int i);
#define KEEP(p, b, i) gone(p, b, i)
#define HOLES(s, y) footholds(s, y, 0.98f, 0.20f, 0.52f, 4.60f, 5)
static float heap_(v3 p, float d);
#define MORE(p, d) heap_(p, d)
// 塌口边上跟着松了一片，离得远的还是凿的时候那样
#define BARE(s, y) step01(0.18f, 0.27f, gn(V((s) * 0.62f + 1.3f, (y) * 0.8f, 0.3f), 311) + 0.16f * gn(V((s) * 2.3f, (y) * 2.6f, 0.3f), 312) + 0.34f * step01(0.35f, 1.5f, (s) + 0.25f * ((y) - 2.8f)) * step01(1.2f, 2.2f, y) - 0.40f * step01(-0.1f, -0.7f, s))
#define CRACKS {norm(V(0.90f, 0.28f, 0.2f)), -0.35f, 0.06f, 1.0f, 148}, {norm(V(0.90f, 0.24f, 0.2f)), -3.10f, 0.05f, 0.7f, 149}
#define FRESH(p) torn(p)
static float torn(v3 p);
#define OWN_FALLS
#include "well.hpp"
// 塌口：每一层断在哪（后墙那儿量的往左让半米），断面转过来朝着镜头
static const float CUT[] = {99.0f, 99.0f, 2.60f, 1.70f, 1.00f, 0.66f, 0.52f, 2.85f, 99.0f}, SKEW_[] = {0, 0, 0, -0.55f, 0.20f, 0, -0.30f, 0.85f, 0};
static float gone(v3 p, float b, int i) {
	if (i <= 1 || i == BED_N - 1) return -9.0f;
	const float jag = 0.12f * facets(p * V(0.6f, 1, 1), 0.70f, 391) + 0.05f * gn(V(i * 3.1f, p.z * 1.9f, 0.7f), 392) + 0.018f * facets(p, 0.24f, 393);
	return (p.x - CUT[i] + 0.44f * (p.z + 0.6f) + SKEW_[i] * (b - bed_mid(i)) + jag) / std::sqrt(1.0f + sqr(0.44f) + sqr(SKEW_[i]));
}
static float torn(v3 p) {                                                          // 新崩开的断面比老石头浅
	if (p.x < -0.6f || p.y < 0.45f || p.y > TALL - 0.45f) return 0.0f;
	const float b = bed(p); int i = 0; while (i < BED_N - 1 && b > bed_top(i)) i++;
	return 0.7f * step01(-0.10f, -0.02f, gone(p, b, i)) * step01(-0.20f, 0.15f, gn(p * 0.9f + V(0, 9, 4), 91));
}
static const fallen B[] = {
	{{ 2.86f, 1.42f, -0.30f}, {0.76f, 0.46f, 0.64f},  0.24f, -0.08f, -0.17f, 21, 0.020f},          // 最大的一块，压在断茬上
	{{ 1.96f, 1.24f, -0.92f}, {0.40f, 0.25f, 0.34f}, -0.50f,  0.10f,  0.24f, 24, 0.018f},
	{{ 3.70f, 1.26f,  0.30f}, {0.44f, 0.30f, 0.34f},  0.60f,  0.12f,  0.12f, 22, 0.018f},
	{{ 3.44f, 1.92f, -0.62f}, {0.46f, 0.27f, 0.36f}, -0.30f,  0.10f, -0.36f, 25, 0.016f},
	{{ 2.34f, 1.12f,  0.42f}, {0.23f, 0.14f, 0.19f},  0.80f,  0.20f, -0.16f, 26, 0.014f},
	{{ 2.10f, 4.06f, -0.90f}, {1.22f, 0.16f, 0.80f},  0.10f,  0.05f, -0.16f, 28, 0.016f},          // 顶上松了的那一层：左头还插在石头里，右头耷拉下来
};
static float blocks_d(v3 p) {
	float d = 9.0f;
	for (const fallen& k : B) {
		const float big = k.r.x + k.r.y + k.r.z; if (len(p - k.at) > big + 0.3f) { d = std::fmin(d, len(p - k.at) - big); continue; }
		const v3 q = into(p - k.at, k.yaw, k.pitch, k.roll);
		d = std::fmin(d, fallen_d(p, k) - 0.022f * strata(q.y + 0.1f * k.seed, q, 0.16f, 91 + k.seed, 0.6f) * step01(0.92f, 0.70f, std::fabs(q.y) / k.r.y));
	}
	return d;
}
static float sill(float x, float z) { return 1.05f + 0.08f * step01(2.0f, 3.2f, x) + 0.04f * gn(V(x * 1.7f, 0.2f, z * 1.7f), 63); }
static float heap_(v3 p, float d) {
	if (p.x < 0.5f) return d;
	d = std::fmin(d, blocks_d(p));
	if (p.y > 0.9f && p.y < 1.6f && p.x > 1.5f) {                                    // 台沿上散着的碎石
		auto on = [](float x, float z) { return step01(1.75f, 2.1f, x) * step01(4.0f, 3.8f, x) * step01(1.15f, 0.90f, z) * step01(-2.6f, -2.3f, z); };
		d = std::fmin(d, scree(p, 0.120f, 329, [&](float x, float z) { return 0.55f * on(x, z); }, sill));
		d = std::fmin(d, scree(p, 0.055f, 333, [&](float x, float z) { return 0.70f * on(x, z); }, sill));
	}
	return d;
}
static v3 turned(v3 p, v3& n) { return blocks_d(p) < 0.03f ? follow(B, p, n) : facing(p, n); }
