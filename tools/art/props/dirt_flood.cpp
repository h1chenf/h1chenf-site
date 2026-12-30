// 泥路肆：低洼的一截，常年汪着水。走的人搁了两块厚木板，头对头，底下拿石头垫着，走上去还是一样平。
// 谁做的：住在附近的人，板子是拆下来的旧料，一块上头还留着卯眼。怎么坏的：水从前沿豁口漫出去，顺着坎往下淌，冲掉了草皮，在坎脚摊开一小片石子；左边那块板子一头裂了。
// 影子：路面一整条照着天，亮的，当中横着两道黑的长条；前沿一道矮矮的黑泥埂，右边豁一口。
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.3f
#define NICKS 40
#define SOIL_STONES 0.0f
#define MELT 1
#define POND_MOST 0.12f
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -0.76f, -1.16f}, {4.04f, 0.14f, 1.86f}};
static const int VAR = 41;
static const float CELL = 0.0060f;
static inline float under_water(float x) { return step01(0.30f, 0.75f, x) * step01(3.70f, 3.25f, x); }
#define MUD_RUT(x) (1.0f - 0.92f * under_water(x))
#define MUD_POOL {2.00f, -0.12f, 1.70f, 0.92f}
#define MUD_MORE(x, z, y) bund(x, z, y)
static float bund(float x, float z, float y);
// 四边一圈踩出来的矮泥埂把水兜住，水面只比板子低两厘米：镜头差不多平着看，埂高了水就看不见了
// 水从右边这一口漫出去，往下冲出一道槽，脚下摊开一片
static const float GAP_X = 2.92f;
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.24f, -0.045f, -0.03f, 0.150f}, {0.44f, 0.020f, 0.01f, 0.095f}, {0.82f, -0.030f, 0.00f, 0.130f}, {1.24f, 0.030f, 0.03f, 0.080f}, {1.46f, -0.038f, -0.03f, 0.165f}, {2.10f, -0.020f, 0.00f, 0.120f}, {2.44f, 0.022f, 0.02f, 0.090f}, \
	{2.72f, 0.045f, 0.03f, 0.050f}, {3.10f, -0.035f, -0.02f, 0.160f}, {3.36f, 0.040f, 0.02f, 0.085f}, {3.62f, -0.015f, 0.00f, 0.125f}, {3.80f, 0.000f, 0.00f, 0.125f}}
static float chute(v3 p, float y);
#define MUD_BITE(p, y) chute(p, y)
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static float bund(float x, float z, float y) {
	const float in = under_water(x), w = 0.035f * gn(V(x * 2.3f, 0.5f, z * 0.7f), 4111) + 0.012f * gn(V(x * 7.0f, 0.5f, z * 3.0f), 4112), top = -0.006f + 0.010f * gn(V(x * 3.1f, 1.5f, z * 2.0f), 4113) - 0.016f * bell(x - GAP_X, 0.13f);
	const float ring = std::fmax(std::fmax(bell(z - 0.735f - w, 0.095f), bell(z + 1.02f - w, 0.12f)) * step01(0.18f, 0.40f, x) * step01(3.82f, 3.60f, x), std::fmax(bell(x - 0.40f - 1.4f * w, 0.13f), bell(x - 3.60f - 1.4f * w, 0.13f)));
	return mix(y, std::fmax(y, top), sat(1.25f * ring)) - 0.012f * in * (1.0f - sat(1.25f * ring));
}
static float chute(v3 p, float y) {
	const float x = p.x - GAP_X - 0.10f * (-y) - 0.04f * gn(V(0.5f, y * 4.0f, 0.5f), 4101), n = gn(p * V(5.0f, 4.0f, 5.0f), 4102);
	return 0.150f * bell(x + 0.03f * n, 0.150f) * step01(-0.62f, -0.40f, y) * step01(0.02f, -0.06f, y) - 0.34f * bell(x + 0.05f * n, 0.30f) * sqr(step01(-0.46f, -0.70f, y));
}
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	// 垫在板子底下的
	{V(0.690f, -0.112f, 0.040f), V(0.105f, 0.054f, 0.165f),  0.200f,  0.020f, 0.030f,  4101, 0.70f, 2, 0, 0.78f, 0, 0, 0, 0},
	{V(1.320f, -0.118f, 0.110f), V(0.085f, 0.056f, 0.140f), -0.300f, -0.030f, -0.020f, 4102, 0.80f, 1, 0, 0.72f, 0, 0, 0, 0},
	{V(1.990f, -0.112f, 0.080f), V(0.155f, 0.052f, 0.190f),  0.080f,  0.030f, 0.020f,  4103, 0.60f, 2, 0, 0.84f, 0, 0, 0, 0},
	{V(2.700f, -0.118f, 0.020f), V(0.090f, 0.056f, 0.150f),  0.350f,  0.020f, -0.030f, 4104, 0.80f, 2, 0, 0.70f, 0, 0, 0, 0},
	{V(3.360f, -0.112f, 0.010f), V(0.110f, 0.054f, 0.170f), -0.150f, -0.020f, 0.020f,  4105, 0.70f, 1, 0, 0.80f, 0, 0, 0, 0},
	// 水里露个头的
	{V(1.640f, -0.110f, 0.520f), V(0.080f, 0.060f, 0.066f),  0.500f,  0.150f, 0.100f,  4111, 0.88f, 2, 0, 0.82f, 0, 0, 0, 0},
	{V(1.050f, -0.112f, -0.560f), V(0.120f, 0.070f, 0.085f), -0.200f, 0.050f, -0.150f, 4112, 0.86f, 2, 0, 0.76f, 0, 0, 0, 0},
	{V(3.020f, -0.120f, -0.480f), V(0.070f, 0.056f, 0.060f), 0.900f, 0.100f, 0.080f,   4113, 0.90f, 1, 0, 0.80f, 0, 0, 0, 0},
	// 豁口里冲出来的、坎脚下的石子滩
	{V(2.840f, -0.200f, 0.900f), V(0.078f, 0.050f, 0.060f),  0.400f,  0.200f, 0.150f,  4121, 0.88f, 2, 0, 0.84f, 0, 0, 0, 0},
	{V(3.030f, -0.310f, 0.900f), V(0.062f, 0.042f, 0.052f), -0.600f,  0.150f, -0.100f, 4122, 0.90f, 1, 0, 0.78f, 0, 0, 0, 0},
	{V(2.900f, -0.430f, 0.980f), V(0.090f, 0.055f, 0.070f),  0.200f,  0.250f, 0.120f,  4123, 0.88f, 2, 0, 0.72f, 0, 0, 0, 0},
	{V(2.980f, -0.600f, 1.360f), V(0.110f, 0.062f, 0.085f), -0.300f,  0.200f, -0.120f, 4124, 0.88f, 2, 0, 0.80f, 0, 0, 0, 0},
	{V(3.190f, -0.640f, 1.480f), V(0.070f, 0.044f, 0.058f),  0.700f,  0.120f, 0.150f,  4125, 0.90f, 1, 0, 0.74f, 0, 0, 0, 0},
	{V(2.760f, -0.648f, 1.500f), V(0.064f, 0.040f, 0.052f),  0.100f,  0.100f, -0.080f, 4126, 0.90f, 2, 0, 0.86f, 0, 0, 0, 0},
	{V(3.070f, -0.668f, 1.620f), V(0.052f, 0.032f, 0.044f), -0.900f,  0.080f, 0.100f,  4127, 0.90f, 1, 0, 0.70f, 0, 0, 0, 0},
	{V(3.330f, -0.672f, 1.580f), V(0.046f, 0.030f, 0.038f),  0.400f,  0.100f, 0.060f,  4128, 0.90f, 1, 0, 0.82f, 0, 0, 0, 0},
	{V(2.600f, -0.670f, 1.400f), V(0.040f, 0.028f, 0.034f), -0.300f,  0.150f, -0.140f, 4129, 0.90f, 1, 0, 0.76f, 0, 0, 0, 0},
	{V(0.980f, -0.610f, 1.200f), V(0.120f, 0.066f, 0.090f),  0.300f,  0.100f, 0.100f,  4131, 0.88f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(1.560f, -0.330f, 0.905f), V(0.070f, 0.044f, 0.055f), -0.100f,  0.100f, -0.100f, 4132, 0.90f, 2, 0, 0.58f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static const float RINGW = 0.016f, RELIEF = 0.0040f;
static const knot KNOT[] = {{0.42f, 88.0f, 0.020f}, {1.05f, 92.0f, 0.026f}, {10.36f, 86.0f, 0.024f}, {11.10f, 95.0f, 0.018f}};
static const split SPLIT[] = {{95.0f, -0.05f, 0.62f, 0.0080f, 0.060f, 1}, {82.0f, 0.70f, 1.50f, 0.0050f, 0.030f, 2}, {99.0f, 10.55f, 11.50f, 0.0070f, 0.055f, 3}, {84.0f, 10.02f, 10.40f, 0.0050f, 0.030f, 4}};
#include "beams.hpp"
const beam BEAM[] = {
	{V(0.500f, -0.031f, 0.030f), V(2.035f, -0.027f, 0.105f), 0.142f, 0.028f,  0.020f, 61, 0.10f, 0.004f, 1, 0, 0.030f, 0.00f, 0.92f, 0.12f},
	{V(2.085f, -0.030f, 0.075f), V(3.560f, -0.032f, -0.010f), 0.158f, 0.030f, -0.015f, 62, 0.06f, 0.005f, 0, 2, 0.000f, 0.030f, 1.04f, 0.10f},
};
const int NBM = 2;
const slot SLOT[] = {{1, 1, 0.20f, 0.030f, 0.055f, 0.026f, 0.10f}, {1, 1, 1.22f, -0.070f, 0.011f, 0.011f, 0.10f}, {0, 1, 1.40f, 0.050f, 0.010f, 0.010f, 0.10f}};         // 旧料上的卯眼、钉眼
const int NSL = 3;
static const bool SET = pose();
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	int w; float d = beams(p, &w); *k = 20 + std::max(w, 0);
	if (p.y < -0.32f && p.z > 0.8f) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
#include "way.hpp"
#include "dirt.hpp"
static float soil_near(v3 p) { return p.y + 0.075f; }                      // 板子底面挨着水，常年是湿的
static float trodden(v3 p) { return 0.95f * bell(p.z - 0.05f, 0.12f); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.24f) * (1.0f - under_water(p.x)); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3 p, float d, int k) { return beam_skin(p, d, k - 20, G.up(p, 0.010f)); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) { return beam_paint(p, n, flow, cave, edge, k - 20); }
#include "dirtskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? -0.5f : AT.kind >= 20 ? -0.5f : p.y - mud_top(p); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -0.25f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
