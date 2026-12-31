// 平路申：路基的墙往外鼓，要倒，后来的人在当中顶了一个石垛。石垛底下宽、上头窄，石头比墙上的大，颜色也浅，看得出不是一回砌的。墙后来还是动了，石垛跟着往下坐了一点，顶上跟路沿张开一道缝。
// 谁做的：墙是铺路的人砌的，石垛是住边上的人补的，挑了自己搬得动的最大的石头。怎么坏的：石垛右下角的土走了，掉了一块脚石，躺在边上。
// 影子：平平的路沿底下一道矮墙，当中往镜头这边挺出来一个墩子，上窄下宽，右脚缺一块。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.88f, -1.16f}, {4.04f, 0.15f, 1.92f}};
static const int VAR = 70;
static const slab S[] = {
	{0.02f, 0.63f, -0.13f, 0.99f, 0.150f,  0.000f,  0.016f, -0.004f,  0.00f,  0.05f},
	{0.68f, 1.52f, -0.11f, 0.99f, 0.133f, -0.004f, -0.001f, -0.004f,  0.05f,  0.02f},
	{1.57f, 2.64f, -0.13f, 1.00f, 0.134f, -0.008f, -0.012f,  0.004f,  0.02f, -0.02f},
	{2.69f, 3.22f, -0.14f, 0.97f, 0.144f, -0.008f,  0.010f,  0.019f, -0.02f,  0.05f},
	{3.27f, 3.99f, -0.10f, 0.98f, 0.150f,  0.003f, -0.006f,  0.004f,  0.05f,  0.00f},
	{0.36f, 1.34f, -1.01f, -0.15f, 0.144f,  0.003f, -0.004f,  0.021f,  0.00f,  0.03f},
	{1.39f, 2.27f, -1.02f, -0.20f, 0.146f,  0.006f,  0.012f,  0.012f,  0.03f,  0.01f},
	{2.32f, 3.49f, -1.02f, -0.20f, 0.148f,  0.002f,  0.003f,  0.018f,  0.01f,  0.03f},
	{3.54f, 4.32f, -1.03f, -0.20f, 0.130f,  0.004f, -0.003f, -0.003f,  0.03f,  0.00f},
};
static const int N = 9, FRONT = 5;
static inline float bulge(float x, float y) { return 0.080f * bell(x - 2.30f, 0.80f) * bell(y + 0.40f, 0.20f); }
static std::vector<block> make() {
	std::vector<block> q; int id = 7700;
	static const float Y[4] = {-0.222f, -0.356f, -0.494f, -0.628f}, H[4] = {0.062f, 0.068f, 0.066f, 0.064f}, Z[4] = {0.800f, 0.850f, 0.920f, 1.000f};
	for (int r = 0; r < 4; r++) {                                      // 原来的墙
		float x = 0.56f + 0.14f * rnd1(r, 7701); const float end = 3.44f - 0.10f * rnd1(r, 7702);
		for (int k = 0; k < 14 && x < end; k++) {
			const int g = r * 20 + k; float w = 0.17f + 0.30f * std::pow(rnd1(g, 7703), 1.2f); if (end - x - w < 0.12f) w = end - x; const float cx = x + 0.5f * w; x += w + 0.004f;
			if (cx > 2.06f && cx < 2.44f) continue;                     // 让石垛挡着
			q.push_back({V(cx, Y[r] + 0.008f * (rnd1(g, 7704) - 0.5f), Z[r] + bulge(cx, Y[r]) - 0.14f + 0.035f * (rnd1(g, 7705) - 0.5f)), V(0.5f * w, H[r] - 0.005f * rnd1(g, 7706), 0.150f), 0.10f * (rnd1(g, 7707) - 0.5f), 0.05f * (rnd1(g, 7708) - 0.3f), 0.05f * (rnd1(g, 7709) - 0.5f), id++, 0.72f + 0.20f * rnd1(g, 7710), 1 + int(2.5f * rnd1(g, 7711)), 0, 0.44f + 0.16f * rnd1(g, 7712), 0, 0, g % 3 ? 0.012f : 0.0f, 0});
		}
	}
	static const float P[][7] = {          // 石垛：正中左右、正中高低、前脸到哪、半长、半高、转多少、歪多少。上头窄，底下宽
		{2.250f, -0.256f, 1.230f, 0.285f, 0.068f, 0.040f, -0.045f},
		{2.080f, -0.402f, 1.345f, 0.190f, 0.070f, -0.050f, -0.020f}, {2.490f, -0.412f, 1.360f, 0.205f, 0.076f, 0.060f, -0.060f},
		{2.330f, -0.570f, 1.470f, 0.340f, 0.078f, 0.020f, -0.040f}, {1.880f, -0.560f, 1.450f, 0.120f, 0.070f, 0.110f, 0.020f},
		{2.040f, -0.736f, 1.620f, 0.330f, 0.084f, 0.050f, -0.020f}, {2.530f, -0.742f, 1.580f, 0.140f, 0.066f, -0.090f, -0.080f},
	};
	for (const auto& a : P) { const int g = id; q.push_back({V(a[0], a[1], a[2] - 0.215f), V(a[3], a[4], 0.215f), a[5], 0.060f, a[6], id++, 0.58f + 0.16f * rnd1(g, 7721), 2 + g % 2, 0, 0.92f + 0.16f * rnd1(g, 7722), 0, 0, g % 2 ? 0.014f : 0.008f, g == 7700 + 4 ? 0.2f : 0.0f}); }
	for (int j = 0; j < 4; j++) { const int g = id; q.push_back({V(2.02f + 0.60f * rnd1(j, 7731), -0.34f - 0.13f * j, 1.02f + 0.08f * j), V(0.16f, 0.055f, 0.14f), 0.2f * (rnd1(j, 7732) - 0.5f), 0.05f, 0.1f * (rnd1(j, 7733) - 0.5f), id++, 0.82f, 2, 0, 0.60f + 0.1f * rnd1(g, 7734), 0, 0, 0, 0}); }          // 石垛肚子里塞的
	q.push_back({V(2.900f, -0.700f, 1.560f), V(0.175f, 0.072f, 0.130f), 0.420f, 0.140f, 0.160f, id++, 0.62f, 3, 0, 0.98f, 0, 0, 0.012f, 0});          // 掉了的脚石
	q.push_back({V(3.190f, -0.730f, 1.480f), V(0.070f, 0.042f, 0.056f), -0.500f, 0.120f, -0.100f, id++, 0.82f, 2, 0, 0.74f, 0, 0, 0, 0});
	q.push_back({V(2.360f, -0.196f, 1.120f), V(0.120f, 0.020f, 0.070f), 0.100f, 0.030f, 0.060f, id++, 0.80f, 2, 0, 0.70f, 0, 0, 0, 0});          // 缝里塞的薄石片
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size(), PAVE = 0;
static float dig(v3 p) { return 0.17f * step01(0.48f, 0.76f, p.x) * step01(3.52f, 3.28f, p.x) * step01(-0.74f, -0.62f, p.y) - bulge(p.x, p.y) + 0.12f * bell(p.x - 2.66f, 0.16f) * step01(-0.52f, -0.66f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#define BOTTOM(p) (-0.27f - 0.154f * ((p).z + 1.1f))
#define PLUG 0.07f
#define GULLY 0.5f
static const inkline INK[] = {{1, 1.30f, 0.022f, 0.00f, -0.15f, 1}, {1, 2.72f, 0.026f, 0.00f, -0.15f, 2}, {1, 2.30f, 0.036f, -0.24f, -0.60f, 3}};
#include "pave.hpp"
