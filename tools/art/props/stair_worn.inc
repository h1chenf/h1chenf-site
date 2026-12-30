// 往后山上去的长石阶，头一道（上晒坪的那道）：三十六级大石头踏步，当中让几百年的脚磨出一道弯弯的槽，一级一级往下塌，像水从山上流下来。
// 谁做的：村里人一块一块从山上抬下来垒的，有的一整条，有的两三块拼。左边垒了一道挡土的石头，右边留一条走水的暗沟。
// 怎么坏的：走坏的。前沿磨圆了、塌了；有两级实在踩不得，换过新石头，平平的，跟上下都不一样；有一级从当中裂开，两半往里歪；有一处左边两级的石头让水掏空，滚下去了。
#include "core.hpp"
static const float U0 = 2.10f, RUN = 0.44444f, RISE = 0.166667f;            // 平地两米一，往后一级四十四厘米，升十六厘米七
static const int NSTEP = 36, VAR = 30;
static const float USPLIT = 2.10f + 0.44444f * 16.0f - 0.004f;                // 上下两截在第十六级的立面那儿断开
#if HALF == 0
static const box BOX = {{-2.36f, -0.40f, -9.60f}, {2.24f, 3.80f, 0.10f}};
#elif HALF == 1
static const box BOX = {{-2.36f, 2.00f, -18.62f}, {2.24f, 7.15f, -8.80f}};
#else
static const box BOX = {{-2.36f, -0.40f, -18.62f}, {2.24f, 7.15f, 0.10f}};
#endif
#ifndef CELL
#define CELL 0.0100f
#endif
#include "stair.hpp"
static float wander(float u) { return 0.30f * std::sin(u * 0.74f + 0.6f + 0.8f * gn(V(u * 0.22f, 0.5f, 0.5f), 3051)) * step01(0.4f, 3.0f, u) + 0.08f * gn(V(u * 1.1f, 0.5f, 0.5f), 3052) - 0.03f; }              // 左一下右一下地拐：上山的人顺着省力的地方走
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
		{-1.66f, 2.72f, 0.20f, {0.40f, 0.34f, 0.44f},  0.34f, -0.06f, -0.14f, 3, 1.00f, 0.018f},
		{-1.52f, 6.10f, 0.36f, {0.40f, 0.21f, 0.58f},  0.42f, -0.10f, -0.60f, 3, 1.08f, 0.024f},                     // 上头垮下来的，斜靠着，一个大面朝右上
		{-1.70f, 9.35f, 0.30f, {0.42f, 0.42f, 0.50f}, -0.22f,  0.05f, -0.10f, 2, 0.95f, 0.030f},
		{-1.62f, 13.55f, 0.16f, {0.34f, 0.30f, 0.52f}, 0.28f, -0.05f, -0.24f, 3, 1.05f, 0.016f},
		{-1.72f, 16.85f, 0.38f, {0.40f, 0.40f, 0.42f}, 0.12f,  0.04f, -0.12f, 2, 1.00f, 0.024f}};
	int s = 4100;
	for (const rock& b : BIG) put(b.x, b.u, b.over, b.h, b.yaw, b.pitch, b.roll, s++, 0.95f, b.broken, b.tone, b.ply);
	auto taken = [&](float u, float hz) { for (const rock& b : BIG) if (std::fabs(u - b.u) < b.h.z + 0.55f * hz) return true; return false; };
	for (float u = 1.50f; u < 18.4f; ) {                                                  // 底下一溜，挨着踏步
		const float a = rnd1(s, 3065), b = rnd1(s, 3066), c = rnd1(s, 3067), hz = 0.11f + 0.24f * a * a, hy = 0.10f + 0.16f * b * (0.5f + a), hx = 0.13f + 0.15f * c;
		if (!taken(u + hz, hz) && !(u > 11.7f && u < 12.5f)) put(-1.25f - hx - 0.07f * c, u + hz, -0.01f + hy * 0.70f, V(hx, hy, hz), 0.9f * (a - 0.4f), 0.24f * (b - 0.5f), 0.34f * (c - 0.7f), s, 0.9f + 0.1f * a, 2, 0.90f + 0.20f * b);
		u += 2.0f * hz + 0.01f + 0.10f * c * c; s++;
	}
	for (float u = 1.95f; u < 18.3f; ) {                                                   // 上头那层，东一块西一块
		const float a = rnd1(s, 3065), b = rnd1(s, 3066), c = rnd1(s, 3067), hz = 0.10f + 0.19f * a, hy = 0.08f + 0.13f * b;
		if (c > 0.38f && !taken(u + hz, hz) && !(u > 11.3f && u < 13.0f)) put(-1.66f + 0.08f * b, u + hz, 0.30f + 0.20f * b, V(0.14f + 0.12f * c, hy, hz), 1.1f * (a - 0.4f), 0.34f * (b - 0.5f), 0.44f * (c - 0.8f), s, 1.0f, 2, 0.95f + 0.15f * a);
		u += 2.0f * hz + 0.05f + 0.55f * a * c; s++;
	}
	// 右边走水的暗沟外头：长条石顺着坡躺，一条搭一条，断了几条、歪了几条
	const float slope = std::atan(RISE / RUN);
	static const rock KERB[] = {
		{1.76f, 2.62f,  0.07f, {0.16f, 0.15f, 0.62f},  0.03f, 0.02f, 0.05f, 1, 0.95f, 0.012f},
		{1.74f, 3.98f,  0.02f, {0.14f, 0.16f, 0.66f}, -0.05f, -0.03f, -0.06f, 2, 0.88f, 0.010f},
		{1.79f, 5.22f,  0.10f, {0.17f, 0.13f, 0.50f},  0.06f, 0.04f, 0.10f, 1, 1.00f, 0.016f},
		{1.70f, 7.02f, -0.05f, {0.15f, 0.15f, 0.58f},  0.20f, -0.05f, 0.26f, 2, 0.92f, 0.012f},                       // 这条滑进沟里半边
		{1.80f, 8.30f,  0.06f, {0.17f, 0.17f, 0.60f}, -0.04f, 0.02f, 0.02f, 1, 0.96f, 0.014f},
		{1.76f, 9.62f,  0.11f, {0.15f, 0.14f, 0.55f},  0.05f, -0.02f, 0.08f, 2, 1.02f, 0.010f},
		{1.78f, 12.05f, 0.05f, {0.18f, 0.16f, 0.68f},  0.02f, 0.03f, -0.04f, 1, 0.94f, 0.014f},
		{1.74f, 13.42f, 0.09f, {0.15f, 0.15f, 0.56f}, -0.06f, -0.02f, 0.06f, 2, 0.98f, 0.012f},
		{1.79f, 14.66f, 0.03f, {0.16f, 0.14f, 0.52f},  0.08f, 0.05f, 0.12f, 1, 0.90f, 0.010f},
		{1.77f, 16.50f, 0.08f, {0.17f, 0.16f, 0.64f}, -0.03f, 0.00f, 0.03f, 2, 1.00f, 0.016f},
		{1.75f, 17.86f, 0.06f, {0.15f, 0.15f, 0.55f},  0.04f, 0.02f, 0.05f, 1, 0.95f, 0.012f}};
	for (const rock& b : KERB) put(b.x, b.u, b.over, b.h, b.yaw, slope + b.pitch, b.roll, s++, 0.70f, b.broken, b.tone, b.ply);
	for (int i = 0; i < 12; i++) { const float a = rnd1(s, 3065), b = rnd1(s, 3066), hz = 0.09f + 0.10f * a; put(1.66f + 0.16f * b, 2.3f + 15.6f * (i + a) / 12.0f, -0.06f + 0.06f * b, V(0.10f + 0.06f * b, 0.09f, hz), 1.2f * (a - 0.5f), 0.3f * (b - 0.5f), 0.3f * (a - 0.5f), s++, 1.0f, 2, 0.9f); }
	// 滚下来的两块踏步，一块卡在沟里，一块躺在底下
	put(1.42f, 10.75f, -0.02f, V(0.17f, 0.10f, 0.36f), 0.30f, 0.34f, 0.52f, 4302, 0.50f, 2, 0.95f, 0.010f);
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
	const float left = y + 0.50f * step01(-1.22f, -1.72f, x) * step01(0.15f, 2.40f, u) - 1.05f * std::pow(std::fmax(-1.74f - x, 0.0f) / 0.62f, 1.4f) + 0.07f * gn(V(x * 1.4f, 0.5f, u * 0.9f), 3082) + 0.035f * gn(V(x * 3.6f, 0.5f, u * 3.0f), 3083);
	const float ditch = y - 0.20f + 0.05f * gn(V(x * 2.0f, 2.5f, u * 1.4f), 3084) + 0.30f * step01(1.52f, 1.80f, x) - 0.80f * std::pow(std::fmax(x - 1.82f, 0.0f) / 0.42f, 1.4f);
	const float flat = step01(2.2f, 1.4f, u);
	float h = mix(mid, left, step01(-1.14f, -1.30f, x)); h = mix(h, mix(ditch, y - 0.10f + 0.26f * step01(1.45f, 1.96f, x) + 0.02f * gn(V(x * 3.0f, 0.5f, u * 3.0f), 3085), flat), step01(1.12f, 1.24f, x));
	return h - 0.10f * step01(0.12f, -0.08f, u);
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stair_skin.hpp"
