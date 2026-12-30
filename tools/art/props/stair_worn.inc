// 往后山上去的长石阶，头一道（上晒坪的那道）：三十六级大石头踏步，顺着山势往左一让、再往右一拐；当中让几百年的脚磨出一道弯弯的槽，一级一级往下塌，像水从山上流下来。
// 谁做的：村里人一块一块从山上抬下来垒的，有的一整条，有的两三块拼。左边垒了一道挡土的石头，右边留一条走水的暗沟。
// 怎么坏的：走坏的。前沿磨圆了、塌了；有两级实在踩不得，换过新石头，平平的，跟上下都不一样；有一级从当中裂开，两半往里歪；有一处左边两级的石头让水掏空，滚下去了。
#include "core.hpp"
static const float U0 = 2.10f, RUN = 0.44444f, RISE = 0.166667f;            // 平地两米一，往后一级四十四厘米，升十六厘米七
static const int NSTEP = 36, VAR = 30;
static const float USPLIT = 2.10f + 0.44444f * 16.0f - 0.004f;                // 上下两截在第十六级的立面那儿断开
#if HALF == 0
static const box BOX = {{-2.74f, -0.60f, -9.60f}, {2.26f, 3.80f, 0.10f}};
#elif HALF == 1
static const box BOX = {{-2.74f, 1.80f, -18.62f}, {2.84f, 7.05f, -8.80f}};
#else
static const box BOX = {{-2.74f, -0.60f, -18.62f}, {2.84f, 7.05f, 0.10f}};
#endif
#ifndef CELL
#define CELL 0.0100f
#endif
#define SLOT_L 1.35f                                                        // 槽左边坡缓，朝着右边的光；右边陡
#define SLOT_R 0.62f
#include "stair.hpp"
// 整道石阶顺着山势弯：往左让半步，再往右拐过去。人照直走也踩得着
static float bend(float u) {
	static const float U[] = {0.0f, 2.2f, 5.0f, 8.6f, 12.0f, 15.6f, 19.0f}, X[] = {0.00f, 0.03f, -0.02f, -0.36f, -0.12f, 0.34f, 0.52f};
	if (u <= U[0]) return X[0];
	for (int i = 0; i < 6; i++) if (u < U[i + 1]) { const float h = U[i + 1] - U[i], t = (u - U[i]) / h, a = i ? (X[i + 1] - X[i - 1]) / (U[i + 1] - U[i - 1]) : 0.0f, b = i < 5 ? (X[i + 2] - X[i]) / (U[i + 2] - U[i]) : 0.0f; return ((2 * t - 3) * t * t + 1) * X[i] + ((t - 2) * t + 1) * t * h * a + (3 - 2 * t) * t * t * X[i + 1] + (t - 1) * t * t * h * b; }
	return X[6];
}
static float wander(float u) { return 0.26f * std::sin(u * 0.62f + 0.9f + 0.8f * gn(V(u * 0.22f, 0.5f, 0.5f), 3051)) * step01(0.4f, 3.0f, u) + 0.06f * gn(V(u * 1.1f, 0.5f, 0.5f), 3052) + 0.06f; }              // 左一下右一下地拐：上山的人顺着省力的地方走
static float wide(float u) { return 0.44f + 0.12f * gn(V(u * 0.55f, 1.5f, 0.5f), 3053); }
static float wear(int k) { return k == 9 || k == 24 ? 0.10f : k == 17 ? 1.35f : 0.78f + 0.44f * rnd1(k, 3054); }              // 第九、第二十四级是换过的
static float lifted(int k) { return k == 0 ? 0.012f : k == 9 ? 0.022f : k == 24 ? 0.030f : 0.096f + 0.012f * (2.0f * rnd1(k, 3055) - 1.0f); }
static const std::vector<joints> CUTS = {
	{-0.34f}, {0.52f}, {-0.70f, 0.38f}, {}, {0.16f}, {-0.46f}, {0.66f}, {-0.12f}, {}, {0.44f}, {-0.62f, 0.30f}, {0.02f},
	{0.58f}, {-0.40f}, {}, {-0.74f, 0.50f}, {0.06f}, {0.62f}, {-0.30f}, {0.34f}, {-0.66f}, {-0.48f, 0.56f}, {0.10f}, {}, {-0.36f}, {0.48f},
	{-0.52f}, {-0.44f, 0.28f}, {0.60f}, {-0.16f}, {0.36f}, {-0.60f}, {}, {0.20f}, {-0.42f, 0.54f}, {0.04f}};
static const int NFLAT = 9;                                                  // 脚下平地上的石板几块
static void TREADS(std::vector<block>& q) {
	treads(q, CUTS, -1.19f, 1.17f, 310);
	// 第十七级从当中压断了，两半往里歪成一个浅浅的 V；第二十八级左边那块、第二十七级左边那块滚下去了（挪到路边，见 STONES）
	for (block& b : q) {
		const int k = (int)std::floor((-(b.at.z + b.half.z) - U0) / RUN + 0.5f);
		if (k == 17) { const float s = b.at.x < 0.06f ? -1.0f : 1.0f; b.roll += s * 0.055f; b.at.y -= 0.018f; b.pitch += s > 0 ? 0.045f : 0.010f; b.at.z += s > 0 ? 0.030f : 0.0f; }
		if ((k == 27 || k == 28) && b.at.x < -0.45f) { b.at.y -= 0.085f; b.pitch += 0.17f; b.roll -= 0.10f; b.at.z += 0.12f; b.half.x *= 0.72f; b.at.x -= 0.10f; b.broken = 3; b.yaw += k == 27 ? 0.16f : -0.12f; }
		if (k == 9 || k == 24) { b.rough = 0.22f; b.broken = 0; b.snap = 0; b.pitch = 0.006f; b.tone = 1.12f; }                                                         // 换上去的新石头，剁得平
		if (k == 21 && b.at.x > -0.6f) { b.snap = 0.055f; b.broken = 2; }
	}
}
static void STONES(std::vector<block>& q) {
	TREADS(q);
	// 脚下的平地：大大小小几块旧石板
	static const float F[NFLAT][6] = {{-0.72f, 0.42f, 0.46f, 0.36f, 0.02f, 0.4f}, {0.22f, 0.36f, 0.44f, 0.31f, -0.03f, 0.3f}, {0.92f, 0.45f, 0.24f, 0.40f, 0.04f, 0.5f}, {-0.90f, 1.12f, 0.29f, 0.31f, -0.05f, 0.5f}, {-0.16f, 1.06f, 0.42f, 0.36f, 0.03f, 0.3f}, {0.72f, 1.18f, 0.43f, 0.31f, -0.02f, 0.4f}, {-0.66f, 1.80f, 0.52f, 0.35f, 0.02f, 0.4f}, {0.30f, 1.84f, 0.40f, 0.38f, -0.04f, 0.3f}, {0.98f, 1.86f, 0.24f, 0.34f, 0.05f, 0.5f}};
	for (int i = 0; i < NFLAT; i++) q.push_back({V(F[i][0], 0.012f - 0.075f + 0.008f * (2.0f * rnd1(i, 3060) - 1.0f), -F[i][1]), V(F[i][2], 0.075f, F[i][3]), F[i][4], 0.012f * (2.0f * rnd1(i, 3061) - 1.0f), 0.012f * (2.0f * rnd1(i, 3062) - 1.0f), 4001 + i, F[i][5], rnd1(i, 3063) < 0.4f ? 1 : 0, 0, 0.85f + 0.3f * rnd1(i, 3064), 0, i < 3 ? 0.03f : 0.0f, 0.0f, 0});
	auto put = [&](float x, float u, float over, v3 h, float yaw, float pitch, float roll, int seed, float rough, int broken, float tone, float ply = 0.014f) { q.push_back({V(x, line(u) + over, -u), h, yaw, pitch, roll, seed, rough, broken, 0, tone, 0, 0, ply, 0}); };
	// 左边挡土的：先压几块大石头，当中塞大大小小的，顶上高低差得开。朝右的那个面冲着光
	struct rock { float x, u, over; v3 h; float yaw, pitch, roll; int broken; float tone, ply; };
	static const rock BIG[] = {
		{-1.66f, 2.72f, 0.20f, {0.40f, 0.34f, 0.44f},  0.34f, -0.06f, -0.14f, 3, 0.95f, 0.018f},
		{-1.46f, 7.35f, 0.24f, {0.44f, 0.24f, 0.54f},  0.46f, -0.08f, -0.44f, 3, 0.62f, 0.024f},                     // 上头垮下来的，斜靠着，压住两级的左头
		{-1.70f, 9.55f, 0.26f, {0.46f, 0.40f, 0.46f},  0.40f,  0.08f, -0.18f, 4, 0.85f, 0.034f},                     // 四个角都崩了，往踏步这边歪着，别像只箱子
		{-2.02f, 9.05f, 0.40f, {0.25f, 0.17f, 0.24f}, -0.62f,  0.12f, -0.36f, 3, 0.80f, 0.020f},
		{-1.58f, 14.10f, 0.12f, {0.38f, 0.30f, 0.50f}, 0.28f, -0.05f, -0.30f, 3, 0.80f, 0.016f}};
	int s = 4100;
	for (const rock& b : BIG) put(b.x, b.u, b.over, b.h, b.yaw, b.pitch, b.roll, s++, 0.95f, b.broken, b.tone, b.ply);
	auto taken = [&](float u, float hz) { for (const rock& b : BIG) if (std::fabs(u - b.u) < b.h.z + 0.55f * hz) return true; return false; };
	for (float u = 1.50f; u < 15.6f; ) {                                                  // 底下一溜，挨着踏步
		const float a = rnd1(s, 3065), b = rnd1(s, 3066), c = rnd1(s, 3067), hz = 0.11f + 0.24f * a * a, hy = 0.10f + 0.16f * b * (0.5f + a), hx = 0.13f + 0.15f * c;
		if (!taken(u + hz, hz) && !(u > 4.45f && u < 6.55f) && !(u > 11.2f && u < 13.2f)) put(-1.25f - hx - 0.07f * c, u + hz, -0.01f + hy * 0.70f, V(hx, hy, hz), 0.9f * (a - 0.4f), 0.24f * (b - 0.5f), 0.34f * (c - 0.7f), s, 0.9f + 0.1f * a, 2, 0.90f + 0.20f * b);
		u += 2.0f * hz + 0.01f + 0.10f * c * c; s++;
	}
	for (float u = 1.95f; u < 14.8f; ) {                                                   // 上头那层，东一块西一块
		const float a = rnd1(s, 3065), b = rnd1(s, 3066), c = rnd1(s, 3067), hz = 0.10f + 0.19f * a, hy = 0.08f + 0.13f * b;
		if (c > 0.38f && !taken(u + hz, hz) && !(u > 3.9f && u < 6.9f) && !(u > 10.8f && u < 13.4f)) put(-1.66f + 0.08f * b, u + hz, 0.30f + 0.20f * b, V(0.14f + 0.12f * c, hy, hz), 1.1f * (a - 0.4f), 0.34f * (b - 0.5f), 0.44f * (c - 0.8f), s, 1.0f, 2, 0.95f + 0.15f * a);
		u += 2.0f * hz + 0.05f + 0.55f * a * c; s++;
	}
	// 右边走水的暗沟外头：长条石顺着坡躺，一条搭一条，断了几条、歪了几条
	const float slope = std::atan(RISE / RUN);
	static const rock KERB[] = {
		{1.76f, 2.62f,  0.07f, {0.16f, 0.15f, 0.62f},  0.03f, 0.02f, 0.05f, 1, 0.95f, 0.012f},
		{1.74f, 3.98f,  0.02f, {0.14f, 0.16f, 0.66f}, -0.05f, -0.03f, -0.06f, 2, 0.88f, 0.010f},
		{1.62f, 5.62f, -0.07f, {0.15f, 0.15f, 0.50f},  0.34f, -0.06f, 0.34f, 2, 0.92f, 0.012f},                       // 这条滑进沟里半边
		{1.80f, 7.62f,  0.06f, {0.17f, 0.17f, 0.64f}, -0.04f, 0.02f, 0.02f, 1, 0.96f, 0.014f},
		{1.76f, 9.02f,  0.11f, {0.15f, 0.14f, 0.58f},  0.05f, -0.02f, 0.08f, 2, 1.02f, 0.010f},
		{1.70f, 11.95f, 0.00f, {0.18f, 0.16f, 0.50f},  0.12f, 0.05f, -0.16f, 3, 0.94f, 0.014f},
		{1.76f, 13.42f, 0.05f, {0.15f, 0.15f, 0.56f}, -0.06f, -0.02f, 0.06f, 2, 0.90f, 0.012f}};
	for (const rock& b : KERB) put(b.x, b.u, b.over, b.h, b.yaw, slope + b.pitch, b.roll, s++, 0.70f, b.broken, b.tone, b.ply);
	for (int i = 0; i < 12; i++) { const float a = rnd1(s, 3065), b = rnd1(s, 3066), hz = 0.09f + 0.10f * a; put(1.66f + 0.16f * b, 2.3f + 15.6f * (i + a) / 12.0f, -0.06f + 0.06f * b, V(0.10f + 0.06f * b, 0.09f, hz), 1.2f * (a - 0.5f), 0.3f * (b - 0.5f), 0.3f * (a - 0.5f), s++, 1.0f, 2, 0.9f); }
	// 滚下来的两块踏步，一块卡在沟里，一块躺在底下
	put(1.42f, 10.75f, -0.02f, V(0.17f, 0.10f, 0.36f), 0.30f, 0.34f, 0.52f, 4302, 0.50f, 2, 0.95f, 0.010f);
	put(-1.12f, 12.35f, 0.10f, V(0.30f, 0.15f, 0.26f), 0.55f, 0.20f, -0.22f, 4304, 0.90f, 3, 0.85f, 0.016f);                      // 左边塌下来的，滚到踏步上头停住了
	put(-1.50f, 11.75f, 0.02f, V(0.24f, 0.15f, 0.20f), -0.40f, 0.10f, -0.30f, 4305, 0.95f, 2, 0.85f, 0.016f);
	put(-1.42f, 1.02f, 0.04f, V(0.36f, 0.11f, 0.27f), 0.62f, 0.10f, -0.16f, 4303, 0.50f, 3, 1.00f, 0.010f);
	for (int i = 0; i < 26; i++) {                                                        // 零碎的：沟里、墙脚、塌了的那儿
		const float r = 0.030f + 0.060f * std::pow(rnd1(i, 3068), 1.8f), u = 2.2f + 16.0f * rnd1(i, 3069), x = i < 14 ? 1.22f + 0.30f * rnd1(i, 3070) : i < 20 ? -1.20f + 0.16f * rnd1(i, 3070) : -1.05f + 0.55f * rnd1(i, 3070), v = i < 20 ? u : 14.1f + 0.9f * rnd1(i, 3069);
		q.push_back({V(x, LAND(x, v) + r * 0.35f, -v), V(r * 1.4f, r * 0.8f, r), 6.28f * rnd1(i, 3071), 0.4f * rnd1(i, 3072) - 0.2f, 0.4f * rnd1(i, 3073) - 0.2f, 4400 + i, 1.0f, 1, 0, 0.9f, 0, 0, 0, 0});
	}
}
static float LAND(float x, float u) {
	const int k = tread_at(u); const float s = u - nose(k), y = line(u);
	float mid = RISE * k + (k ? -0.10f : -0.055f) - 0.05f * step01(RUN - 0.10f, RUN, s) * 0.0f;                      // 踏步底下
	const float gone = step01(-0.35f, -0.52f, x) * step01(14.02f, 14.12f, u) * step01(15.05f, 14.90f, u);             // 左边掏空的那一处：土露出来，一道斜坡
	mid = mix(mid, y - 0.10f + 0.05f * gn(V(x * 3.0f, 0.5f, u * 3.0f), 3081), gone);
	const float left = y + (0.24f + 0.20f * gn(V(u * 0.55f, 0.5f, 0.5f), 3089)) * step01(-1.20f, -1.62f, x) * step01(0.15f, 2.40f, u) * step01(17.4f, 14.4f, u) - 0.55f * std::pow(std::fmax(-1.86f - x, 0.0f) / 0.80f, 1.5f) + 0.07f * gn(V(x * 1.4f, 0.5f, u * 0.9f), 3082) + 0.035f * gn(V(x * 3.6f, 0.5f, u * 3.0f), 3083);
	// 左边没石头挡着的两处，土淌下来，把踏步的左头埋了
	const float spill = 0.24f * std::pow(sat(1.0f - std::fabs(u - 5.55f) / 1.25f), 0.8f) * step01(-0.52f, -1.24f, x + 0.12f * gn(V(u * 1.9f, 0.5f, 0.5f), 3086)) + 0.26f * std::pow(sat(1.0f - std::fabs(u - 12.25f) / 1.25f), 0.8f) * step01(-0.46f, -1.24f, x + 0.12f * gn(V(u * 1.9f, 0.5f, 0.5f), 3087));
	const float ditch = y - 0.20f + 0.05f * gn(V(x * 2.0f, 2.5f, u * 1.4f), 3084) + 0.24f * step01(1.46f, 1.78f, x) + 0.10f * step01(17.0f, 14.6f, u) * step01(15.0f, 16.6f, u) - 0.35f * std::pow(std::fmax(x - 1.95f, 0.0f) / 0.50f, 1.5f);
	const float flat = step01(2.2f, 1.4f, u);
	float h = mix(mid, left, step01(-1.14f, -1.30f, x)); h = mix(h, mix(ditch, y - 0.10f + 0.26f * step01(1.45f, 1.96f, x) + 0.02f * gn(V(x * 3.0f, 0.5f, u * 3.0f), 3085), flat), step01(1.12f, 1.24f, x));
	h = std::fmax(h, y - 0.10f + 1.9f * spill + 0.03f * gn(V(x * 3.2f, 4.5f, u * 3.2f), 3088) - 0.30f * step01(0.02f, 0.0f, spill));
	return h - 0.10f * step01(0.12f, -0.08f, u);
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stair_skin.hpp"
