// 掏空了底的石阶：水边上的一段，六级大石板。浪年年在一个高低上掏，石板底下掏空了，当年打在底下的松木桩全露出来，歪着顶着石板。四米升一米。
// 谁做的：修渡口的人，烂泥地里先打松木桩，桩头上再搁石板。怎么坏的：土让水淘走，桩子歪了，第二级的石板从当中断开，前半截栽进水里；还有一块整个滑下去，斜插在左前头，只露一个角。
// 看点：一级一级斜着上去，水面往上、石板往下夹出一个三角的黑窝，越往右越高；黑里头几根歪桩子；石板沿上搭着水草，湿的，一绺一绺垂到水里。水面归房间放，离左头的路面高 0.2 到 0.35 米正好。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define ROUND
static const float LEN = 4.0f, RISE = 1.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 1.12f, 1.86f}};
static const int VAR = 35;
static const float CELL = 0.0062f;
static const slab S[] = {
	{0.02f, 0.42f, -0.10f, 0.99f, 0.160f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.66f, 3.99f, -0.14f, 1.02f, 0.170f, RISE + 0.002f, 0.012f, 0.008f, -0.02f, 0.00f},
	{0.36f, 0.52f, -1.02f, -0.14f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.68f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static inline float R(float x, float dy) { return (x - R0) / (R1 - R0) * RISE + dy; }
static const block BLOCK[] = {
	// 六级石板。第二级断了：靠里那半还在原处，朝镜头那半栽下去
	{V(0.735f, 0.056f, -0.010f), V(0.330f, 0.092f, 1.010f),  0.016f, 0.024f, 0.010f, 401, 0.36f, 1, 0, 0.94f, 0.022f, 0.07f, 0.020f, 0},
	{V(1.290f, 0.224f, -0.350f), V(0.345f, 0.088f, 0.660f), -0.020f, 0.020f, -0.012f, 402, 0.38f, 1, 0, 1.04f, 0.022f, 0.04f, 0.016f, 0},
	{V(1.262f, 0.118f, 0.680f), V(0.338f, 0.088f, 0.350f),  0.050f, 0.290f, 0.060f, 403, 0.40f, 2, 0, 1.04f, 0.0f, 0.09f, 0.024f, 0},
	{V(1.862f, 0.392f, 0.010f), V(0.335f, 0.096f, 1.040f),  0.028f, 0.052f, -0.036f, 404, 0.34f, 2, 0, 0.90f, 0.026f, 0.10f, 0.028f, -0.30f},
	{V(2.440f, 0.560f, -0.030f), V(0.345f, 0.090f, 0.985f), -0.014f, 0.022f, 0.014f, 405, 0.40f, 1, 0, 1.06f, 0.024f, 0.06f, 0.018f, 0},
	{V(3.010f, 0.724f, 0.000f), V(0.330f, 0.094f, 1.015f),  0.012f, 0.026f, -0.010f, 406, 0.32f, 1, 0, 0.92f, 0.024f, 0.08f, 0.024f, 0},
	{V(3.480f, 0.894f, -0.030f), V(0.250f, 0.092f, 0.980f), -0.018f, 0.020f, 0.008f, 407, 0.38f, 2, 0, 1.02f, 0.020f, 0.05f, 0.020f, 0},
	// 滑下去斜插着的那块
	{V(0.700f, 0.090f, 1.440f), V(0.335f, 0.075f, 0.240f), -0.220f, 0.240f, -0.420f, 411, 0.44f, 3, 0, 0.86f, 0, 0.08f, 0.022f, 0},
	// 黑窝里头剩下的石头，和右头还没掏到的那截路基
	{V(2.200f, 0.110f, 0.080f), V(0.210f, 0.125f, 0.200f),  0.200f, 0.060f, 0.160f, 421, 0.92f, 2, 0, 0.40f, 0, 0, 0.018f, 0},
	{V(2.880f, 0.160f, 0.060f), V(0.190f, 0.145f, 0.190f), -0.260f, 0.050f, 0.320f, 422, 0.92f, 2, 0, 0.42f, 0, 0, 0.018f, 0},
	{V(3.330f, 0.330f, 0.520f), V(0.170f, 0.120f, 0.190f),  0.140f, 0.040f, 0.180f, 423, 0.86f, 2, 0, 0.48f, 0, 0, 0.018f, 0},
	{V(3.560f, 0.650f, 0.720f), V(0.180f, 0.120f, 0.200f), -0.180f, 0.040f, 0.300f, 424, 0.90f, 1, 0, 0.44f, 0, 0, 0.018f, 0},
	{V(3.560f, 0.400f, 0.900f), V(0.220f, 0.105f, 0.190f),  0.060f, 0.100f, 0.260f, 425, 0.86f, 2, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(3.080f, 0.080f, 1.260f), V(0.170f, 0.095f, 0.140f),  0.500f, 0.120f, 0.200f, 426, 0.88f, 2, 0, 0.52f, 0, 0, 0.016f, 0},
	{V(1.420f, -0.330f, 1.260f), V(0.150f, 0.085f, 0.120f), -0.400f, 0.100f, 0.200f, 427, 0.88f, 2, 0, 0.60f, 0, 0, 0.016f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), TREADS = 7;
static const float RINGW = 0.013f, RELIEF = 0.0060f;
static const knot KNOT[] = {{0.90f, 30.0f, 0.020f}, {21.02f, 80.0f, 0.022f}, {30.95f, 100.0f, 0.020f}};
static const split SPLIT[] = {{ 70.0f, 0.50f, 1.00f, 0.0070f, 0.030f, 1}, {110.0f, 20.70f, 21.18f, 0.0070f, 0.030f, 2}, {80.0f, 30.80f, 31.36f, 0.0070f, 0.030f, 3}, {60.0f, 40.60f, 41.15f, 0.0070f, 0.030f, 4}};
#include "beams.hpp"
const beam BEAM[] = {                                                  // 桩子，从左往右。没有两根一样粗、一样歪。前排顶在石板的沿底下，露在亮里
	{V(1.640f, -0.720f, 0.900f), V(1.670f, 0.296f, 0.900f), 0.062f, 0.058f, 0.300f, 51, 1.00f, 0, 0, 2, 0.00f, 0.030f, 1.20f, 0.35f},
	{V(2.130f, -0.720f, 0.820f), V(2.010f, 0.300f, 0.900f), 0.055f, 0.060f, 1.100f, 52, 1.00f, 0, 0, 1, 0.00f, 0.020f, 1.34f, 0.45f},
	{V(2.335f, -0.720f, 0.900f), V(2.375f, 0.472f, 0.860f), 0.070f, 0.066f, -0.500f, 53, 1.00f, 0, 0, 1, 0.00f, 0.020f, 1.24f, 0.25f},
	{V(2.540f, -0.720f, 0.760f), V(2.850f, 0.632f, 0.900f), 0.058f, 0.054f, 0.700f, 54, 1.00f, 0, 0, 1, 0.00f, 0.030f, 1.40f, 0.30f},             // 歪得最狠的
	{V(3.230f, -0.720f, 1.250f), V(3.120f, 0.660f, 1.170f), 0.064f, 0.068f, 0.200f, 55, 1.00f, 0, 0, 3, 0.00f, 0.060f, 1.16f, 0.40f},             // 让石板挤到外头来的，头上撕断了
	{V(2.560f, -0.720f, 0.260f), V(2.520f, 0.472f, 0.250f), 0.056f, 0.052f, 0.900f, 56, 1.00f, 0, 0, 1, 0.00f, 0.020f, 0.80f, 0.30f},             // 靠里一排的
	{V(3.000f, -0.720f, 0.180f), V(3.040f, 0.632f, 0.210f), 0.052f, 0.056f, -0.300f, 57, 1.00f, 0, 0, 1, 0.00f, 0.020f, 0.84f, 0.30f},
};
const int NBM = 7;
const slot SLOT[] = {{-1, 0, 0, 0, 0, 0, 0}};
const int NSL = 1;
static const bool SET = pose();
// 浪掏出来的横窝：高低是平的，不跟着石阶走
static float dig(v3 p) {
	const float x = p.x + 0.06f * gn(V(p.y * 5.0f, 0.5f, 0.5f), 1801), y = p.y + 0.030f * gn(V(p.x * 2.6f, 0.5f, 0.5f), 1802);
	const float in = step01(1.00f, 1.42f, x) * step01(3.56f, 3.30f, x), slot_ = step01(-0.10f, 0.06f, y) * step01(0.86f, 0.70f, y);
	return in * slot_ * (0.62f + 0.10f * gn(V(p.x * 2.1f, 0.5f, 0.5f), 1803) + 0.05f * gn(V(p.x * 6.0f, p.y * 3.0f, 0.5f), 1804));
}
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { int w; const float d = beams(p, &w); *k = 20 + std::max(w, 0); return d; }
#define PLUG 0.200f
#define GULLY 0.5f
#include "way.hpp"
static float soil_near(v3 p) { return earth(p); }
static float trodden(v3) { return 0.0f; }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.10f, 0.50f); }
static float FRESH(v3 p) { return 0.55f * step01(0.10f, 0.03f, std::fabs(p.z - 0.315f)) * step01(0.40f, 0.33f, std::fabs(p.x - 1.28f)) * step01(0.0f, 0.1f, p.y); }          // 断板的茬
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 2.62f, 0.026f, 0.64f, 0.46f, 1}, {1, 3.14f, 0.030f, 0.80f, 0.40f, 2}, {1, 1.92f, 0.018f, 0.46f, 0.30f, 3}};
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int k) { return beam_skin(p, d, k - 20, G.up(p, 0.010f)); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) { return beam_paint(p, n, flow, cave, edge, k - 20); }
// 水泡着的那一截：一层滑腻腻的绿泥，黑，湿，光；上沿毛毛糙糙的，再往上一道干了的白印
static void slime(v3 p, v3 n, Paint& c);
#define LAST_COAT(p, n, c) slime(p, n, c)
#include "stonework.hpp"
static void slime(v3 p, v3 n, Paint& c) {
	const float y = p.y + 0.050f * gn(V(p.x * 2.4f, 0.5f, p.z * 2.4f), 1811) + 0.022f * gn(p * V(9.0f, 0.0f, 9.0f) + V(0, 0.5f, 0), 1812) + 0.010f * gn(p * V(30.0f, 0.0f, 30.0f) + V(0, 0.5f, 0), 1813), flat = step01(0.6f, 0.9f, n.y), clean = 1.0f - 0.55f * foot_worn(p) * flat;
	const float low = AT.kind >= 20 ? 0.085f : 0.0f, wet = step01(0.475f - low, 0.415f - low, y) * clean, ring = step01(0.440f, 0.475f, y) * step01(0.560f, 0.485f, y) * (1.0f - flat) * step01(-0.40f, 0.05f, gn(V(p.x * 2.2f, 0.5f, p.z * 2.2f), 1814));
	c.alb = mix(c.alb, V(0.052f, 0.058f, 0.040f) * (1.0f + 0.45f * gn(p * 26.0f, 1815) + 0.25f * gn(p * 90.0f, 1816)), 0.80f * wet); c.rough = mix(c.rough, 0.40f, 0.80f * wet); c.damp = mix(c.damp, 0.90f, wet);
	c.alb = mix(c.alb, V(0.270f, 0.262f, 0.240f), 0.50f * ring); c.rough = mix(c.rough, 0.90f, 0.6f * ring); c.damp = mix(c.damp, 0.2f, 0.6f * ring);
}
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < TREADS && AT.id != 2 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.30f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
// 搭在石板沿上的水草，一绺一行：x、沿口多高、沿口多靠外、这一绺多宽、垂多长（负的 = 往下垂）、往哪边飘、没用、种子
extern "C" int stubs(float* out, int cap) {
	static const float W[17][3] = {{0.560f, 0.040f, -0.160f}, {0.985f, 0.050f, -0.200f}, {1.600f, 0.045f, -0.180f}, {1.940f, 0.060f, -0.200f}, {2.030f, 0.070f, -0.260f}, {2.120f, 0.040f, -0.150f}, {2.220f, 0.036f, -0.240f},
		{2.480f, 0.070f, -0.380f}, {2.570f, 0.055f, -0.290f}, {2.650f, 0.030f, -0.170f}, {2.790f, 0.036f, -0.220f}, {2.960f, 0.060f, -0.500f}, {3.040f, 0.075f, -0.410f}, {3.120f, 0.040f, -0.260f}, {3.290f, 0.030f, -0.180f}, {3.420f, 0.050f, -0.300f}, {3.480f, 0.030f, -0.190f}};
	int n = 0;
	for (int i = 0; i < 17; i++) {
		// 从前头往里找石板的沿，再从上头往下找面
		const float x = W[i][0]; float top = 1.2f, z = 1.30f; const auto slabs_only = [](v3 q) { int w; const float d = blocks(BLOCK, q, &w, nullptr); return w >= 0 && w < 7 ? d : 9.0f; };
		for (int s = 0; s < 400 && slabs_only(V(x, top, 0.80f)) > 0.0f; s++) top -= 0.004f;
		for (int s = 0; s < 200 && slabs_only(V(x, top - 0.035f, z)) > 0.0f; s++) z -= 0.004f;
		for (int s = 0; s < 60 && slabs_only(V(x, top, z - 0.030f)) > 0.0f; s++) top -= 0.004f;
		if (top < -0.2f || z < 0.7f) continue;
		if (n < cap) { float* o = out + n * 8; o[0] = x; o[1] = top + 0.004f; o[2] = z; o[3] = W[i][1]; o[4] = W[i][2]; o[5] = 0.10f * (rnd1(i, 1821) - 0.35f); o[6] = 0; o[7] = 400 + i; } n++;
	}
	return n;
}
