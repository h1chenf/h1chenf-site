// 平路酉：路基是三层方石头砌的，当中从上到下裂了一道，顺着石头缝一级一级往右下走，像台阶。右半边整个往外歪了一点、往下坐了一拃；路面最外头那两块石板顺着墙的里沿折断，外半边跟着墙一起掉下去七八厘米，里半边还留在路上。
// 谁做的：好石匠，石头剁得平，缝对得齐，所以一裂就裂得这么利落。怎么坏的：右边底下是填出来的土，坐下去了；左边底下是老山石，没动。
// 影子：路沿走到当中断开一道黑口子，过了口子矮下去一截，越往右越低，到右头又一步抬回来；墙上一道黑的折线接着往下折到墙脚，两边的横缝对不上。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.82f, -1.16f}, {4.04f, 0.15f, 1.72f}};
static const int VAR = 71;
static const slab S[] = {
	{0.02f, 0.57f, -0.11f, 0.98f, 0.150f,  0.003f,  0.011f,  0.006f,  0.00f, -0.02f},
	{0.62f, 1.55f, -0.13f, 0.94f, 0.127f, -0.004f,  0.007f,  0.004f, -0.02f, -0.11f},
	{3.21f, 3.99f, -0.13f, 0.98f, 0.150f,  0.001f,  0.008f,  0.000f, -0.03f,  0.00f},
	{1.63f, 2.50f, -0.10f, 0.40f, 0.127f, -0.006f, 0.008f,  0.010f, -0.09f,  0.03f},                    // 折断以后还留在路上的里半边
	{2.55f, 3.16f, -0.13f, 0.46f, 0.134f,  0.002f,  0.010f,  0.010f,  0.03f, -0.03f},
	{0.36f, 1.24f, -1.03f, -0.18f, 0.133f, -0.009f, -0.006f,  0.002f,  0.00f, -0.02f},
	{1.29f, 2.36f, -1.01f, -0.17f, 0.146f, -0.005f, -0.010f,  0.002f, -0.02f, -0.01f},
	{2.41f, 3.39f, -1.01f, -0.17f, 0.131f, -0.008f,  0.009f,  0.011f, -0.01f, -0.03f},
	{3.44f, 4.32f, -1.00f, -0.16f, 0.146f, -0.009f, -0.008f,  0.007f, -0.03f,  0.00f},
};
static const int N = 9, FRONT = 3;
// 裂缝在每一层走到哪儿、张开多宽
static const float CX[4] = {1.520f, 1.790f, 2.080f, 2.300f}, GAP[4] = {0.150f, 0.118f, 0.086f, 0.056f};
static const float Y[4] = {-0.234f, -0.388f, -0.540f, -0.690f}, H[4] = {0.074f, 0.076f, 0.073f, 0.072f}, Z[4] = {0.905f, 0.950f, 0.998f, 1.050f};
static inline v3 moved(float x, float y) { const float a = -0.040f, dx = x - 2.30f, dy = y + 0.76f; return V(2.30f + dx - a * dy + 0.016f, -0.76f + dy + a * dx - 0.080f, 0.060f + 0.075f * (y + 0.76f) / 0.6f); }          // 右半边转过去一点、往外探一点
static std::vector<block> make() {
	std::vector<block> q; int id = 7800;
	// 跟着墙掉下去的两块外半边：左头挨着口子，右头更低；头一块往口子里歪，后一块往外栽
	q.push_back({V(2.075f, -0.066f - 0.066f, 0.735f), V(0.385f, 0.066f, 0.300f), 0.030f, 0.060f, -0.050f, id++, 0.34f, 2, 0, 0.98f, 0, 0.05f, 0.010f, 0});
	q.push_back({V(2.850f, -0.094f - 0.067f, 0.770f), V(0.330f, 0.067f, 0.290f), -0.040f, 0.090f, -0.030f, id++, 0.36f, 2, 0, 1.00f, 0, 0.04f, 0.010f, 0});
	for (int r = 0; r < 4; r++) for (int side = 0; side < 2; side++) {
		float x = side ? CX[r] + GAP[r] - 0.016f : CX[r]; const float stop = side ? 3.46f + 0.05f * (r % 2) : 0.54f - 0.05f * (r % 2);
		for (int k = 0; k < 8; k++) {
			const int g = r * 20 + side * 10 + k; float w = 0.34f + 0.26f * rnd1(g, 7801); const float left = side ? stop - x : x - stop; if (left < 0.05f) break; if (left - w < 0.16f) w = left;
			const float cx = side ? x + 0.5f * w : x - 0.5f * w; x += side ? w + 0.005f : -w - 0.005f;
			const v3 m = side ? moved(cx, Y[r]) : V(cx, Y[r], 0.0f);
			q.push_back({V(m.x, m.y, Z[r] + m.z - 0.150f + 0.010f * (rnd1(g, 7802) - 0.5f)), V(0.5f * w - 0.001f, H[r], 0.150f), 0.016f * (rnd1(g, 7803) - 0.5f) + (side ? 0.020f : 0.0f), (side ? 0.070f : 0.006f), (side ? -0.040f : 0.0f) + 0.008f * (rnd1(g, 7804) - 0.5f), id++, 0.40f + 0.16f * rnd1(g, 7805), 1 + int(1.99f * rnd1(g, 7806)), 0, 0.64f + 0.16f * rnd1(g, 7807), 0, 0, 0.010f, r == 1 && side && k == 1 ? 0.12f : r == 2 && !side && k == 0 ? -0.15f : 0.0f});
		}
	}
	// 掉进缝里的碎石头；从缝边上崩下来的一块
	q.push_back({V(1.610f, -0.120f, 0.760f), V(0.046f, 0.040f, 0.110f), 0.16f, 0.10f, 0.40f, id++, 0.86f, 2, 0, 0.72f, 0, 0, 0, 0});
	q.push_back({V(1.565f, -0.270f, 0.800f), V(0.032f, 0.060f, 0.080f), 0.10f, 0.05f, 0.30f, id++, 0.86f, 2, 0, 0.56f, 0, 0, 0, 0});
	q.push_back({V(1.830f, -0.440f, 0.860f), V(0.028f, 0.044f, 0.070f), -0.20f, 0.05f, -0.24f, id++, 0.86f, 2, 0, 0.54f, 0, 0, 0, 0});
	q.push_back({V(1.960f, -0.660f, 1.420f), V(0.150f, 0.066f, 0.105f), 0.380f, 0.160f, 0.140f, id++, 0.60f, 3, 0, 0.80f, 0, 0, 0.010f, 0});
	q.push_back({V(1.700f, -0.690f, 1.500f), V(0.060f, 0.038f, 0.050f), -0.700f, 0.100f, -0.100f, id++, 0.80f, 2, 0, 0.70f, 0, 0, 0, 0});
	q.push_back({V(2.360f, -0.700f, 1.460f), V(0.044f, 0.030f, 0.038f), 0.300f, 0.080f, 0.060f, id++, 0.84f, 1, 0, 0.70f, 0, 0, 0, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size(), PAVE = 2;
static inline float zig(v3 p) { const int r = p.y > -0.311f ? 0 : p.y > -0.464f ? 1 : p.y > -0.615f ? 2 : 3; return p.x - CX[r] - 0.4f * GAP[r]; }
static float dig(v3 p) { return (0.17f + 0.34f * bell(zig(p), 0.13f)) * step01(0.46f, 0.74f, p.x) * step01(3.54f, 3.30f, p.x) * step01(-0.80f, -0.70f, p.y); }          // 缝后头的土也空了，看进去是黑的
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#define PLUG 0.07f
#define GULLY 0.4f
#define NEW(p) (0.35f * bell(zig(p), 0.07f) * step01(0.80f, 0.90f, (p).z))
static const inkline INK[] = {{1, 1.56f, 0.040f, 0.00f, -0.40f, 1}, {1, 2.90f, 0.022f, 0.00f, -0.20f, 2}};
#include "pave.hpp"
