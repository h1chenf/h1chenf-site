// 平路甲九：路底下的老山石从上到下裂着一道大缝，上头窄、底下宽，人侧着身子都进得去。铺路的人挑了一块最长的石板横着搭过去，后来缝越张越开，石板最外头那一溜从当中扯断了，断的两头各跟着一边走，当中空出半米；泥和草把空当塞上了。缝里卡着一块从上头掉下来的石头，卡在半当腰，下不去也上不来。
// 谁做的：缝是山自己裂的，不知道多少年了。怎么坏的：左边那半座山一年一年往外走，石板底下垫的几片都压碎了。
// 影子：路沿走到当中断开半米，豁口里鼓着一团软的泥，上头一把草，底下耷拉着泥和草根；再往下是一整面黑石头，当中一道又黑又直的大缝，斜着，缝里悬着一块石头，四面不靠地。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.92f, -1.16f}, {4.04f, 0.17f, 1.72f}};
static const int VAR = 93;
static const slab S[] = {
	{0.02f, 0.59f, -0.14f, 0.99f, 0.150f,  0.001f,  0.010f,  0.004f,  0.00f, -0.04f},
	{0.64f, 1.18f, -0.13f, 0.97f, 0.124f, -0.007f,  0.009f,  0.010f, -0.04f, -0.05f},
	{2.92f, 3.37f, -0.12f, 0.99f, 0.135f, -0.007f,  0.006f,  0.012f,  0.03f, -0.05f},
	{3.42f, 3.99f, -0.12f, 0.99f, 0.150f,  0.000f, -0.003f,  0.000f, -0.05f,  0.00f},
	{1.24f, 2.86f, -0.11f, 0.35f, 0.138f,  0.003f,  0.004f,  0.010f, -0.05f,  0.03f},                  // 长石板留在路上的里半边，没断
	{0.36f, 1.31f, -0.99f, -0.18f, 0.128f, -0.001f, -0.007f,  0.007f,  0.00f, -0.04f},
	{1.36f, 2.60f, -1.03f, -0.17f, 0.144f, -0.003f,  0.016f,  0.005f, -0.04f,  0.03f},
	{2.65f, 3.51f, -1.00f, -0.17f, 0.133f, -0.003f,  0.008f,  0.016f,  0.03f,  0.04f},
	{3.56f, 4.32f, -1.03f, -0.18f, 0.123f, -0.004f,  0.008f, -0.005f,  0.04f,  0.00f},
};
static const int N = 9, FRONT = 4;
static const block BLOCK[] = {
	{V(1.512f, -0.046f - 0.060f, 0.700f), V(0.278f, 0.060f, 0.310f), -0.120f, 0.060f, -0.095f, 9949, 0.36f, 3, 0, 1.00f, 0, 0.05f, 0.010f, 0},              // 扯断了的两头：左边跟着那半座山往左走、往外栽，右边搁在原处，翘起来一点
	{V(2.600f, -0.004f - 0.068f, 0.690f), V(0.272f, 0.068f, 0.300f),  0.050f, 0.026f,  0.036f, 9950, 0.36f, 2, 0, 0.98f, 0, 0.05f, 0.010f, 0},
	{V(1.440f, -0.176f, 0.840f), V(0.150f, 0.016f, 0.130f),  0.080f, 0.020f, -0.020f, 9951, 0.76f, 2, 0, 0.66f, 0, 0, 0.004f, 0},              // 垫在长石板两头的
	{V(2.560f, -0.164f, 0.850f), V(0.170f, 0.020f, 0.130f), -0.110f, 0.020f,  0.016f, 9952, 0.74f, 1, 0, 0.70f, 0, 0, 0.004f, 0},
	{V(1.330f, -0.172f, 0.900f), V(0.070f, 0.014f, 0.070f),  0.400f, 0.040f,  0.060f, 9953, 0.80f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(2.900f, -0.745f, 1.420f), V(0.120f, 0.050f, 0.085f),  0.420f, 0.120f,  0.100f, 9954, 0.72f, 3, 0, 0.70f, 0, 0, 0.010f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 2;
#include "crag.hpp"
// 两半山石：层往左下斜。左边那半往外走了一掌，也低了一点；缝的两壁对得上，那边凸这边就凹
static inline float bedc(v3 p) { return 0.98f * p.y + 0.16f * p.x - 0.05f * p.z + 0.022f * gn(p * 1.5f, 9961); }
static inline float mid_(v3 p) { return p.x - 1.960f - 0.300f * (p.y + 0.40f) - 0.10f * (p.z - 0.8f) - 0.110f * gn(V(0.5f, p.y * 2.2f, p.z * 1.3f), 9962) - 0.036f * gn(V(0.5f, p.y * 8.0f, p.z * 5.0f), 9963) - 0.012f * chips(V(0.3f * p.x, p.y, p.z), 0.090f, 9964); }          // 缝的正中
static inline float half_(v3 p) { return 0.105f + 0.150f * step01(-0.20f, -0.80f, p.y) + 0.030f * step01(0.5f, 1.1f, p.z); }                    // 半宽：上头窄，底下宽
static float wall_(v3 p) {
	const float c = mid_(p); const bool left = c < 0.0f; v3 q = p; if (left) { q.z -= 0.075f; q.y += 0.030f; }
	const float l = bedc(q) / 0.150f + 0.40f * gn(V(q.x * 0.7f, left ? 0.5f : 3.5f, 0.5f), 9965) + 20.0f; const int m = (int)std::floor(l); const float t = step01(0.70f, 1.0f, l - m), k = left ? 0.0f : 7.0f;
	const auto out_ = [&](int n) { return rnd1(n * 3 + (int)k, 9966) * step01(-0.3f, 0.2f, gn(V(q.x * 0.9f + 1.7f * n, 0.5f, 0.5f), 9970)); };          // 上下两层各算各的再过渡，不然交界的地方跳一下，跟格子斜着碰就是一溜锯齿
	const float in = mix(out_(m), out_(m + 1), t);
	const float side = std::fmax(0.50f + 0.35f * std::fmin(q.y, 0.0f) + 0.09f * gn(V(0.5f, q.y * 4.0f, q.z * 2.0f), 9967) - q.x, q.x - 3.52f - 0.30f * std::fmin(q.y, 0.0f) - 0.09f * gn(V(1.5f, q.y * 4.0f, q.z * 2.0f), 9968));
	// 前脸：几大面，各朝各的，往下慢慢出来
	const float turn = left ? 0.10f * (q.x - 1.20f) : -0.13f * (q.x - 2.70f), big = 0.060f * gn(V(q.x * 1.6f, q.y * 1.2f, 0.5f), 9969);
	float z = q.z - (0.960f + turn + big - 0.24f * std::fmin(q.y + 0.15f, 0.0f)) + 0.120f * in;
	z += 0.075f * std::fmax(chips(V(q.x, q.y, 0.4f * q.z), 0.300f, 9971) - 0.06f, 0.0f) + 0.030f * std::fmax(chips(q, 0.110f, 9972), 0.0f);
	float d = smax(smax(z * 0.95f, side, 0.030f), q.y + 0.150f - 0.012f * gn(V(q.x * 3.0f, 0.5f, q.z * 3.0f), 9973), 0.010f);
	d = smax(d, half_(p) - std::fabs(c), 0.010f);
	return d + 0.009f * gn(V(5.0f * q.x + 1.7f * q.y, 5.0f * q.y - 1.4f * q.x, 5.0f * q.z), 9974);
}
// 卡在缝里的：头大脚小，两边都让石壁咬着
static const crag CHOCK[] = {{V(1.935f, -0.430f, 0.900f), 0.40f, V(0.45f, 0.86f, 0.10f), 0.110f, 0.022f, 9981,
	{{0.18f, 0.96f, 0.10f, 0.125f}, {0.92f, -0.36f, 0.12f, 0.150f}, {-0.93f, -0.34f, 0.10f, 0.150f}, {0.10f, 0.16f, 0.98f, 0.170f}, {-0.62f, 0.60f, 0.50f, 0.165f}, {0.05f, -0.98f, 0.18f, 0.135f}, {0.0f, 0.1f, -1.0f, 0.18f}, {0.70f, 0.42f, 0.58f, 0.170f}}, 8, 0.05f, 0.030f}};
static inline float gap_(v3 p) { return std::fabs(mid_(p)) - half_(p); }
static float dig(v3 p) { return 0.30f * step01(0.46f, 0.74f, p.x) * step01(3.56f, 3.32f, p.x) * step01(-0.84f, -0.72f, p.y); }
static float cut(v3 p) { return p.y < -0.13f && p.x > 1.2f && p.x < 2.8f ? std::fmax(std::fmax(gap_(p) + 0.02f, -0.30f - p.z), p.y + 0.150f) : 9.0f; }          // 缝往里一直通到路心底下，黑的
// 塞在豁口里的泥：上头一坨一坨不平，比石板低一点，往外鼓着；底下没东西托，耷拉成长短不一的几绺
static inline float clump(float x, float z) { return 0.030f * gn(V(x * 5.2f, 0.5f, z * 5.2f), 9975) + 0.014f * gn(V(x * 13.0f, 0.5f, z * 13.0f), 9976); }
static float stuffed(v3 p) {
	if (p.x < 1.55f || p.x > 2.50f || p.z < 0.24f || p.y > 0.10f || p.y < -0.46f) return 9.0f;
	const float x = p.x + 0.020f * gn(V(p.y * 9.0f, 0.5f, p.z * 6.0f), 9977), u = (x - 2.030f) / 0.36f;
	const float top = -0.052f + clump(x, p.z) - 0.030f * u * u - 0.050f * sqr(step01(0.76f, 0.98f, p.z)), low = -0.185f - 0.050f * gn(V(x * 6.5f, 0.5f, p.z * 2.0f), 9978) - 0.060f * step01(0.05f, 0.4f, gn(V(x * 11.0f, 0.5f, p.z * 3.0f), 9979)) * step01(0.60f, 0.80f, p.z);
	const float out = 0.900f + 0.050f * gn(V(x * 3.3f, p.y * 4.0f, 0.5f), 9980) - 0.35f * std::fmax(-0.12f - p.y, 0.0f) + 0.012f * gn(p * 17.0f, 9985);
	return smax(smax(p.y - top, low - p.y, 0.030f), smax(p.z - out, std::fabs(x - 2.030f) - 0.40f, 0.020f), 0.030f);
}
static float extra(v3 p, int* k) { const float a = std::fmin(wall_(p), crags(p, CHOCK, 1)), b = stuffed(p); *k = b < a ? 34 : 4; return std::fmin(a, b); }
#define ROCK_BED(p) bedc(p)
#define ROCK_LIP(p) (-0.15f - (p).y)
#define ROUGH_PITS 0.32f
#define BOTTOM(p) ((p).x < 0.50f || (p).x > 3.55f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.66f - 0.060f * ((p).z + 1.1f))
#define PLUG 0.06f
#define GULLY 0.4f
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int) { return d + 0.0060f * chips(p, 0.050f, 9986) + 0.0045f * gn(p * 30.0f, 9987) + 0.0040f * step01(0.10f, 0.45f, gn(p * V(26.0f, 7.0f, 26.0f), 9988)); }
static Paint extra_paint(v3 p, v3 n, float, float cave, float edge, int) {
	const float g = 1.0f + 0.30f * gn(p * V(4.0f, 9.0f, 4.0f), 9989) + 0.22f * gn(p * 31.0f, 9990) + 0.5f * edge; return {V(1.04f, 0.98f, 0.88f) * (0.050f * g * mix(1.0f, 0.42f, cave)), 0.95f, 0.32f};
}
static const inkline INK[] = {{1, 1.20f, 0.024f, 0.00f, -0.15f, 1}, {1, 2.89f, 0.024f, 0.00f, -0.15f, 2}};
#include "pave.hpp"
// 泥上长的一把枯草，沿口上往下搭的几缕（表里高写成负的是往下搭的：歪到 1.0，straw.py 就让它挂下去）
extern "C" int stubs(float* out, int cap) {
	static const float T[][4] = {{1.86f, 0.62f, 0.030f, 0.150f}, {2.02f, 0.72f, 0.038f, 0.230f}, {2.16f, 0.58f, 0.032f, 0.170f}, {2.10f, 0.84f, 0.030f, 0.120f}, {1.94f, 0.80f, 0.026f, 0.100f}, {2.26f, 0.76f, 0.024f, 0.090f}, {1.78f, 0.78f, 0.022f, 0.070f},
		{1.90f, 0.90f, 0.030f, -0.20f}, {2.10f, 0.92f, 0.034f, -0.26f}, {2.24f, 0.89f, 0.026f, -0.15f}};
	const int n = sizeof(T) / sizeof(T[0]); int c = 0;
	for (int i = 0; i < n; i++) {                                          // cap 写 0 是先来问一共几丛
		const float x = T[i][0], z = T[i][1]; float y = 0.09f; while (y > -0.30f && stuffed(V(x, y, z)) > 0.0f) y -= 0.004f; if (y <= -0.30f) continue;
		const float r[8] = {x, y - 0.012f, z, T[i][2], std::fabs(T[i][3]), T[i][3] < 0 ? 1.0f : 0.20f + 0.25f * rnd1(i, 9991), T[i][3] < 0 ? 1.57f + 0.7f * (rnd1(i, 9992) - 0.5f) : 6.28f * rnd1(i, 9992), -(9993.0f + i)}; if (c < cap) for (int k = 0; k < 8; k++) out[8 * c + k] = r[k]; c++;
	}
	return c;
}
