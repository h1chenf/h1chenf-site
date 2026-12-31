// 平路甲七：路沿当中少了一块石板，底下的土也塌空了。没有现成的石头，就锯了三块厚木板顺着搭过去，两头压在石板上头刻出来的浅口里，底下横着塞了一根圆木头托着。中间那块让人踩断过一回，断口还翘着，旁边又补了一块窄的。
// 谁做的：头一回是赶车的，拿自己车上的板子；后来那块窄的不知道是谁。怎么坏的：木头不经踩，烂得比石头快。
// 影子：石头的路沿当中嵌着一截木头，薄一层，两头搭在石头上；木板底下黑洞洞的，横着一根圆木的断头朝着人。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.88f, -1.16f}, {4.04f, 0.15f, 1.76f}};
static const int VAR = 91;
static const slab S[] = {
	{0.02f, 0.61f, -0.09f, 1.00f, 0.150f,  0.000f, -0.011f, -0.003f,  0.00f, -0.03f},
	{0.66f, 1.26f, -0.13f, 0.96f, 0.149f, -0.006f, -0.009f, -0.004f, -0.03f,  0.05f},
	{2.62f, 3.37f, -0.11f, 0.97f, 0.150f,  0.002f, -0.007f,  0.012f, -0.04f, -0.00f},
	{3.42f, 3.99f, -0.11f, 0.99f, 0.150f,  0.000f,  0.000f,  0.001f, -0.00f,  0.00f},
	{1.31f, 2.57f, -0.11f, 0.24f, 0.139f, -0.002f,  0.008f,  0.006f,  0.04f, -0.02f},                  // 里头还剩的半条
	{0.36f, 1.41f, -1.01f, -0.18f, 0.150f,  0.002f,  0.012f,  0.001f,  0.00f,  0.02f},
	{1.46f, 2.32f, -1.00f, -0.18f, 0.132f, -0.005f,  0.010f,  0.012f,  0.02f,  0.00f},
	{2.37f, 3.51f, -1.03f, -0.20f, 0.134f,  0.002f, -0.010f,  0.008f,  0.00f,  0.00f},
	{3.56f, 4.32f, -1.03f, -0.18f, 0.139f, -0.009f,  0.003f,  0.009f,  0.00f,  0.00f},
};
static const int N = 9, FRONT = 4;
static const block BLOCK[] = {
	{V(1.080f, -0.295f, 0.820f), V(0.200f, 0.072f, 0.180f),  0.060f, 0.040f, -0.030f, 9801, 0.82f, 2, 0, 0.64f, 0, 0, 0.012f, 0},              // 左边撑着的老路基
	{V(0.900f, -0.445f, 0.880f), V(0.230f, 0.074f, 0.190f), -0.080f, 0.050f,  0.030f, 9802, 0.84f, 2, 0, 0.58f, 0, 0, 0.014f, 0},
	{V(1.180f, -0.600f, 0.980f), V(0.210f, 0.078f, 0.190f),  0.100f, 0.060f, -0.020f, 9803, 0.86f, 1, 0, 0.54f, 0, 0, 0.014f, 0},
	{V(2.840f, -0.290f, 0.830f), V(0.210f, 0.066f, 0.180f), -0.050f, 0.030f,  0.040f, 9804, 0.82f, 1, 0, 0.66f, 0, 0, 0.012f, 0},              // 右边的
	{V(2.920f, -0.432f, 0.890f), V(0.180f, 0.070f, 0.190f),  0.110f, 0.050f, -0.050f, 9805, 0.84f, 2, 0, 0.60f, 0, 0, 0.014f, 0},
	{V(2.800f, -0.590f, 0.990f), V(0.230f, 0.082f, 0.190f), -0.070f, 0.060f,  0.030f, 9806, 0.86f, 2, 0, 0.56f, 0, 0, 0.014f, 0},
	{V(1.760f, -0.700f, 1.260f), V(0.170f, 0.060f, 0.120f),  0.360f, 0.140f,  0.160f, 9807, 0.56f, 3, 0, 0.80f, 0, 0, 0.012f, 0},              // 掉下去的那块石板，剩一半露在外头
	{V(2.150f, -0.725f, 1.180f), V(0.080f, 0.044f, 0.064f), -0.600f, 0.080f, -0.120f, 9808, 0.84f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(1.500f, -0.735f, 1.420f), V(0.058f, 0.036f, 0.046f),  0.800f, 0.080f,  0.100f, 9809, 0.86f, 1, 0, 0.66f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;

static const float RINGW = 0.016f, RELIEF = 0.0055f;
static const knot KNOT[] = {{0.52f, 90.0f, 0.030f}, {1.18f, 70.0f, 0.026f}, {10.40f, 95.0f, 0.032f}, {20.36f, 88.0f, 0.024f}, {30.80f, 90.0f, 0.028f}, {40.30f, 40.0f, 0.030f}};
static const split SPLIT[] = {
	{ 90.0f, 0.02f, 0.62f, 0.0070f, 0.034f, 1}, {88.0f, 10.30f, 10.80f, 0.0075f, 0.034f, 2}, {92.0f, 30.70f, 1.42f + 30.0f, 0.0070f, 0.030f, 3}, {120.0f, 40.05f, 40.50f, 0.0085f, 0.040f, 4}, {250.0f, 40.10f, 40.70f, 0.0080f, 0.040f, 5},
};
#include "beams.hpp"
const beam BEAM[] = {
	{V(1.090f, -0.030f, 0.905f), V(2.800f, -0.028f, 0.890f), 0.105f, 0.034f,  0.010f, 9811, 0.10f, 0.012f, 0, 0, 0.00f, 0.00f, 0.92f, 0.22f},          // 最外头那块整的
	{V(1.130f, -0.034f, 0.665f), V(1.985f, -0.052f, 0.660f), 0.115f, 0.033f, -0.015f, 9812, 0.08f, 0.004f, 0, 3, 0.00f, 0.11f, 0.84f, 0.36f},          // 当中那块踩断了
	{V(2.010f, -0.030f, 0.655f), V(2.780f, -0.034f, 0.672f), 0.112f, 0.033f,  0.020f, 9813, 0.08f, 0.000f, 3, 0, 0.09f, 0.00f, 0.86f, 0.34f},
	{V(1.160f, -0.032f, 0.405f), V(2.760f, -0.034f, 0.395f), 0.095f, 0.030f, -0.012f, 9814, 0.12f, 0.010f, 0, 1, 0.00f, 0.04f, 1.02f, 0.16f},          // 里头那块，后来补的，新一点
	{V(2.040f, -0.155f, 1.130f), V(1.930f, -0.150f, 0.160f), 0.078f, 0.074f,  0.300f, 9815, 1.00f, 0.000f, 1, 2, 0.06f, 0.05f, 0.80f, 0.30f},          // 底下横托着的圆木，断头朝着人
};
const int NBM = 5;
const slot SLOT[] = {{0, 1, 0.09f, 0.040f, 0.0055f, 0.0055f, 0.012f}, {0, 1, 1.62f, -0.030f, 0.0055f, 0.0055f, 0.012f}, {3, 1, 0.08f, 0.02f, 0.0055f, 0.0055f, 0.012f}};          // 钉眼
const int NSL = 3;
static const bool SET = pose();
static inline float gone_(float x) { return step01(1.22f, 1.40f, x) * step01(2.70f, 2.50f, x); }
static float dig(v3 p) { return (0.14f + 0.36f * gone_(p.x + 0.05f * gn(V(p.y * 4.0f, 0.5f, 0.5f), 9821)) * step01(-0.74f, -0.56f, p.y)) * step01(0.46f, 0.74f, p.x) * step01(3.58f, 3.34f, p.x) * step01(-0.84f, -0.72f, p.y); }
static float cut(v3) { return 9.0f; }
#define CARVE(p, d) let_in(p, d)
static float let_in(v3 p, float d);                                                                                                  // 石板两头凿的浅口，木板搁进去跟路面一样平
static float extra(v3 p, int* k) { int w; const float d = beams(p, &w); *k = 20 + std::max(w, 0); return d; }
#define BOTTOM(p) ((p).x < 0.60f || (p).x > 3.40f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.62f - 0.060f * ((p).z + 1.1f))
#define PLUG 0.06f
#define GULLY 0.5f
static const inkline INK[] = {{1, 1.20f, 0.024f, 0.00f, -0.15f, 1}, {1, 2.66f, 0.024f, 0.00f, -0.15f, 2}};
#include "way.hpp"
static float let_in(v3 p, float d) { int w; const float b = beams(p, &w); if (w < 0 || w > 3 || b > 0.05f) return d; if (b < 0.001f) return d; const float slot = std::fmax(b - 0.012f, -0.075f - p.y); return p.y > -0.085f ? std::fmin(std::fmax(d, -slot), std::fmax(b, -0.5f)) : d; }
static float soil_near(v3 p) { return earth(p); }
static float trodden(v3 p) { return step01(-0.02f, 0.0f, p.y) * bell(p.z - 0.60f, 0.40f); }
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int k) { return beam_skin(p, d, k - 20, G.up(p, 0.010f)); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) { return beam_paint(p, n, flow, cave, edge, k - 20); }
#include "pave.hpp"
