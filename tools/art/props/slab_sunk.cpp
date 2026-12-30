// 路沉下去一截：底下原来有条暗沟，年头久了，沟帮子往里一挤、盖沟的条石断了，上头的石板往当中塌，左边一整块栽下去，右边那块断成两截，塌出一个豁口。水浅的时候豁口底下汪着一洼，水涨上来就漫过去。
// 谁做的：修这条路的人，沟帮子是毛石干垒的。怎么坏的：水年年从沟里过，把垫脚的土淘走了。
// 前后两排石板不是齐着塌的：后头那排往右错了一截，豁口里看得见它斜着的面，朝着光，亮一片。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define PLUG 0.05f
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -0.78f, -1.16f}, {4.04f, 0.15f, 1.62f}};
static const int VAR = 9;
static const float CELL = 0.0060f;
static const slab S[] = {
	{0.02f, 0.56f, -0.11f, 0.99f, 0.160f,  0.003f, 0.012f, -0.006f,  0.00f, -0.03f},
	{0.61f, 1.02f, -0.07f, 0.92f, 0.145f, -0.010f, 0.030f, -0.030f,  0.04f,  0.05f},
	{3.18f, 3.62f, -0.12f, 1.02f, 0.170f, -0.006f, 0.016f,  0.022f, -0.04f,  0.02f},
	{3.66f, 3.99f, -0.13f, 0.98f, 0.150f,  0.000f, 0.010f,  0.004f,  0.02f,  0.00f},
	{0.36f, 1.30f, -1.02f, -0.17f, 0.150f, -0.005f, -0.010f, -0.008f, 0.03f,  0.05f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f,  0.00f,  0.03f},
};
static const int N = 6, FRONT = 4;
static const block BLOCK[] = {
	{V(1.600f, -0.278f, 0.420f), V(0.600f, 0.096f, 0.560f),  0.040f, 0.050f, -0.330f, 601, 0.36f, 2, 0, 1.00f, 0.012f, 0.10f, 0.026f, 0},          // 前排左边那块，整块往右栽下去
	{V(2.420f, -0.400f, 0.470f), V(0.240f, 0.086f, 0.520f),  0.110f, 0.090f, 0.050f,  602, 0.44f, 2, 0, 0.94f, 0.010f, 0.08f, 0.022f, 0},           // 前排右边那块断了：左半截掉到沟底
	{V(2.900f, -0.152f, 0.440f), V(0.265f, 0.090f, 0.550f), -0.050f, 0.030f, 0.190f,  605, 0.42f, 2, 0, 0.96f, 0.010f, 0.09f, 0.022f, 0},           // 右半截还搭在沟帮子上
	{V(1.980f, -0.235f, -0.600f), V(0.620f, 0.080f, 0.420f), 0.050f,  0.200f, -0.280f, 603, 0.36f, 1, 0, 0.98f, 0.010f, 0, 0.022f, 0},              // 后排左边那块，往右、往镜头这边歪：豁口里看见的就是它，朝着光
	{V(3.060f, -0.170f, -0.600f), V(0.460f, 0.076f, 0.410f), -0.040f, 0.010f, 0.220f, 604, 0.40f, 1, 0, 0.92f, 0.0f, 0, 0.020f, 0},
	// 断成两截的盖沟石：长的一截一头还搭在左沟帮上，短的一截掉在底下
	{V(1.720f, -0.520f, 0.940f), V(0.340f, 0.064f, 0.120f),  0.060f, 0.060f, -0.260f, 611, 0.50f, 2, 0, 0.70f, 0, 0.08f, 0.018f, 0},
	{V(2.460f, -0.610f, 1.020f), V(0.170f, 0.062f, 0.115f), -0.350f, 0.060f, 0.060f,  612, 0.55f, 2, 0, 0.66f, 0, 0.08f, 0.018f, 0},
	// 左沟帮：毛石干垒，往里挤歪了
	{V(1.170f, -0.265f, 0.760f), V(0.190f, 0.070f, 0.190f),  0.150f, 0.030f, -0.100f, 621, 0.85f, 1, 0, 0.56f, 0, 0, 0.020f, 0},
	{V(1.250f, -0.420f, 0.800f), V(0.230f, 0.080f, 0.200f), -0.100f, 0.050f, 0.060f,  622, 0.90f, 2, 0, 0.50f, 0, 0, 0.022f, 0},
	{V(1.200f, -0.585f, 0.880f), V(0.250f, 0.082f, 0.210f),  0.080f, 0.060f, -0.030f, 623, 0.90f, 1, 0, 0.44f, 0, 0, 0.022f, 0},
	// 右沟帮
	{V(3.060f, -0.290f, 0.740f), V(0.170f, 0.078f, 0.200f), -0.200f, 0.040f, 0.120f,  631, 0.90f, 2, 0, 0.54f, 0, 0, 0.020f, 0},
	{V(2.960f, -0.460f, 0.820f), V(0.220f, 0.088f, 0.200f),  0.140f, 0.060f, -0.050f, 632, 0.88f, 1, 0, 0.48f, 0, 0, 0.022f, 0},
	{V(3.040f, -0.610f, 0.920f), V(0.200f, 0.064f, 0.190f), -0.060f, 0.080f, 0.080f,  633, 0.92f, 1, 0, 0.44f, 0, 0, 0, 0},
	// 垫层里的、滚出来的
	{V(0.720f, -0.340f, 0.700f), V(0.150f, 0.100f, 0.160f),  0.400f, 0.050f, 0.150f,  641, 0.95f, 1, 0, 0.48f, 0, 0, 0, 0},
	{V(3.500f, -0.420f, 0.740f), V(0.180f, 0.090f, 0.170f), -0.300f, 0.080f, -0.100f, 642, 0.95f, 2, 0, 0.46f, 0, 0, 0, 0},
	{V(1.600f, -0.610f, 1.200f), V(0.110f, 0.064f, 0.085f),  0.700f, 0.120f, 0.150f,  651, 0.88f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(2.120f, -0.640f, 1.280f), V(0.070f, 0.044f, 0.058f), -0.200f, 0.100f, 0.100f,  652, 0.90f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(2.640f, -0.620f, 1.180f), V(0.090f, 0.052f, 0.070f),  0.300f, 0.150f, -0.150f, 653, 0.88f, 1, 0, 0.56f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static float dig(v3) { return 0.0f; }
// 暗沟：前后通的，两边让沟帮子挡着
static float cut(v3 p) {
	float w = 0.030f * gn(V(0.4f, p.y * 4.0f, p.z * 2.3f), 681) + 0.014f * gn(V(0.4f, p.y * 11.0f, p.z * 9.0f), 682);
	float l = 1.38f + 0.12f * (p.y + 0.40f) + w - p.x, r = p.x - 2.86f + 0.12f * (p.y + 0.40f) + w;
	return std::fmax(std::fmax(l, r), -0.640f + 0.020f * gn(p * V(3.0f, 0, 3.0f), 683) - p.y);
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) {
	float w = hand(p.x);
	return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w);
}
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.55f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.80f, 0.024f, 0.01f, -0.15f, 1}, {1, 3.36f, 0.030f, 0.01f, -0.20f, 2}, {1, 2.72f, 0.014f, -0.12f, -0.30f, 3}};
// 水涨水落：常年泡着的那一截发黑，长着滑腻的绿苔，水线不是一条直线，一缕一缕的；两头挨着接缝的地方收掉，跟旱路接得上
static inline float tide(v3 p) { return inner(p) * step01(-0.175f, -0.275f, p.y + 0.030f * gn(V(p.x * 3.0f, 0.5f, p.z * 3.0f), 691) + 0.022f * gn(V(p.x * 17.0f, p.y * 3.0f, p.z * 17.0f), 692)); }
#define LAST_COAT(p, n, c) if (AT.kind != 2) { const float t = tide(p), g = step01(-0.10f, 0.30f, gn((p) * V(5.0f, 2.0f, 5.0f), 694)); \
	c.alb = mix(c.alb, mix(c.alb * 0.45f, V(0.064f, 0.078f, 0.042f) * (1.0f + 0.7f * edge) * mix(1.0f, 0.4f, cave), 0.25f + 0.40f * g), 0.85f * t); \
	c.rough = mix(c.rough, mix(0.48f, 0.62f, g), t); c.damp = std::fmax(c.damp, 0.90f * t); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 5 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y; }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), p.x < 0.95f || p.x > 3.25f ? -0.25f - 0.154f * (p.z + 1.1f) - p.y : -0.70f - p.y);
	}
}
