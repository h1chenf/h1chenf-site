// 路沿底下水边上，贰：路底下让水冲开一道豁口，路基里的毛石、碎石子一股脑涌出来，在水里摊成一把扇子。大的滚不远，堆在口子跟前；小的一路铺到水底下。当中一条水淌出来的弯沟。
// 谁做的：路是人垒的，豁口是雨冲的。怎么坏的：石头缝里的泥先让水掏空，一块石头松了，后头的跟着垮。
// 影子：左边一堆高低不齐的石头，往右越来越矮、越来越碎，贴着水收掉。
#define VERGE_TOP 0.10f
#define VERGE_LEN 3.8f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.05f}}
static const int VAR = 32;
#define KNOCKS 150
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
static const trail RUN({V(1.36f, 0, 0.92f), V(1.60f, 0, 1.28f), V(1.52f, 0, 1.62f), V(1.94f, 0, 2.02f), V(2.02f, 0, 2.60f)});
static inline float fan(float x, float z) {                              // 0 在口子上，1 到了边
	const float u = x - 1.42f - 0.55f * (z - 0.92f) + 0.10f * gn(V(x * 1.4f, 0.5f, z * 1.4f), 3201), v = z - 0.86f + 0.12f * gn(V(x * 1.7f, 3.5f, z * 1.7f), 3202);
	return std::hypot(u / (u > 0 ? 1.75f : 1.30f), v / 1.62f) * (1.0f + 0.10f * gn(V(std::atan2(u, v) * 3.0f, 0.5f, 0.5f), 3203));
}
static float LAND(float x, float z, float y) {
	const float r = fan(x, z); float h = -0.085f - 0.13f * r - 0.45f * r * r;
	h -= 0.055f * bell(RUN.at(x, z), 0.085f) * step01(1.0f, 0.6f, r);
	return std::fmax(y, h) + 0.026f * gn(V(x * 3.1f, 0.5f, z * 3.1f), 3204) + 0.014f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 3205);
}
static const float STONE_LIT = 0.72f;
static float BRIGHT(float x, float z) { return std::fmax(step01(0.36f, 0.16f, std::fabs(RUN.at(x, z)) - 0.10f), 0.55f); }
static float SPARED(float, float) { return 0.5f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; m.grit = 0.75f; m.sod = -0.6f; m.litter = -0.2f; (void)x; (void)z; return m; }
static void STONES(std::vector<block>& q) {
	struct bit { float x, z, a, b, c, yaw, pitch, roll, deep, tone; };
	static const bit B[] = {
		{0.92f, 1.14f, 0.270f, 0.150f, 0.180f,  0.35f, 0.14f,  0.16f, 0.24f, 0.90f}, {1.20f, 1.42f, 0.175f, 0.120f, 0.140f, -0.60f, 0.18f, -0.26f, 0.22f, 0.84f},
		{1.98f, 1.12f, 0.300f, 0.140f, 0.190f, -0.18f, 0.16f, -0.24f, 0.26f, 0.96f}, {2.44f, 1.40f, 0.190f, 0.120f, 0.150f,  0.85f, 0.10f, -0.20f, 0.26f, 0.80f},
		{0.52f, 1.34f, 0.150f, 0.100f, 0.120f,  1.30f, 0.12f,  0.22f, 0.28f, 0.74f}, {1.88f, 1.56f, 0.165f, 0.095f, 0.130f,  0.30f, 0.20f, -0.30f, 0.26f, 0.88f},
		{0.86f, 1.68f, 0.125f, 0.085f, 0.105f, -0.95f, 0.10f, -0.18f, 0.30f, 0.76f}, {2.74f, 1.78f, 0.145f, 0.085f, 0.115f, -0.45f, 0.14f, -0.16f, 0.32f, 0.84f},
		{2.24f, 1.94f, 0.120f, 0.075f, 0.100f,  0.65f, 0.12f, -0.22f, 0.30f, 0.90f}, {1.46f, 1.10f, 0.130f, 0.100f, 0.110f,  0.10f, 0.05f,  0.12f, 0.20f, 0.70f}};
	for (int i = 0; i < 10; i++) drop_stone(q, B[i].x, B[i].z, V(B[i].a, B[i].b, B[i].c), B[i].yaw, B[i].pitch, B[i].roll, 3201 + i, B[i].deep, B[i].tone, 1.0f, i % 3 + 1, 0.014f, i == 2 ? -0.35f : 0.0f);
	for (int i = 0; i < 190; i++) {                                         // 越远越小
		const float a = 6.2832f * rnd1(i, 3211), k = std::sqrt(rnd1(i, 3212)), x = 1.75f + 1.75f * k * std::cos(a), z = 1.60f + 0.95f * k * std::sin(a), f = fan(x, z); if (f > 0.92f || z < 1.0f || x < 0.12f || x > 3.65f) continue;
		if (std::fabs(RUN.at(x, z)) < 0.07f && rnd1(i, 3213) < 0.8f) continue;
		const float r = mix(0.110f, 0.034f, sat(f * 1.25f)) * (0.60f + 0.70f * std::pow(rnd1(i, 3214), 1.5f)); drop_stone(q, x, z, V(r * (1.0f + 0.6f * rnd1(i, 3215)), r * (0.55f + 0.3f * rnd1(i, 3216)), r), 6.28f * rnd1(i, 3217), 0.5f * (rnd1(i, 3218) - 0.3f), 0.6f * (rnd1(i, 3219) - 0.65f), 3230 + i, 0.24f + 0.16f * rnd1(i, 3220), 0.62f + 0.36f * rnd1(i, 3221), 1.0f, i % 2 + 1, 0.008f);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"
