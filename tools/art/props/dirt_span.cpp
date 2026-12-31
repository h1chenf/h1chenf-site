// 泥路拾玖：路塌断过一回，断口有一人多宽。来往的人砍了五根木头顺着路搭过去，上头铺树枝、铺土，踩实了接着走。底下还是空的，黑的。
// 谁做的：走路的人，木头是断口边上现砍的，粗细都有。怎么坏的：当中外头那根断了，往下弯着，它上头那一块土漏下去了，露出来里头一根；断口两边的土还在往下掉。
// 影子：路沿底下空着一大块歪的黑，顶上几根木头一根比一根低，当中那根折了，茬子往下指。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define ROUND
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.8f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.14f, 1.78f}};
static const int VAR = 82;
static inline float over(float x) { return step01(1.02f, 1.26f, x) * step01(3.00f, 2.76f, x); }                                               // 悬在空处上头的那一段
static inline float leak(float x, float z) { return std::hypot((x - 2.080f - 0.10f * (z - 0.7f)) / 0.300f, (z - 0.840f) / 0.240f) + 0.22f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 8901); }          // 漏掉的那一块
#define MUD_RUT(x) (1.0f - 0.45f * over(x))
#define MUD_LOW(x) (0.012f * over(x))
#define MUD_MORE(x, z, y) ((y) + 0.014f * over(x) * gn(V((x) * 2.2f, 0.5f, (z) * 5.0f), 8902) - 0.30f * step01(1.05f, 0.80f, leak(x, z)) * over(x))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.26f, -0.022f, -0.02f, 0.150f}, {0.60f, 0.026f, 0.02f, 0.085f}, {0.92f, 0.060f, 0.03f, 0.060f}, {1.16f, 0.010f, 0.05f, 0.040f}, {1.62f, -0.008f, 0.06f, 0.040f}, {2.42f, 0.012f, 0.05f, 0.045f}, {2.90f, 0.064f, 0.03f, 0.060f}, {3.18f, 0.018f, 0.02f, 0.090f}, {3.46f, -0.026f, -0.02f, 0.155f}, {3.80f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x) * (1.0f - 0.8f * over((p).x)))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(0.960f, -0.360f, 0.900f), V(0.150f, 0.080f, 0.140f),  0.150f, 0.060f,  0.040f, 8911, 0.80f, 2, 0, 0.66f, 0, 0, 0.014f, 0},              // 垫木头头子的
	{V(3.060f, -0.350f, 0.900f), V(0.170f, 0.076f, 0.140f), -0.120f, 0.050f, -0.060f, 8912, 0.80f, 2, 0, 0.68f, 0, 0, 0.014f, 0},
	{V(1.500f, -0.640f, 1.180f), V(0.170f, 0.090f, 0.130f),  0.400f, 0.120f,  0.160f, 8913, 0.78f, 3, 0, 0.64f, 0, 0, 0.014f, 0},              // 塌在底下的
	{V(2.560f, -0.660f, 1.260f), V(0.130f, 0.070f, 0.100f), -0.500f, 0.120f, -0.120f, 8914, 0.82f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(2.050f, -0.690f, 1.400f), V(0.080f, 0.046f, 0.060f),  0.200f, 0.080f,  0.080f, 8915, 0.86f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(1.900f, -0.560f, 0.500f), V(0.200f, 0.110f, 0.160f), -0.200f, 0.080f, -0.100f, 8916, 0.84f, 2, 0, 0.44f, 0, 0, 0.016f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static const float RINGW = 0.017f, RELIEF = 0.0050f;
static const knot KNOT[] = {{0.66f, 60.0f, 0.032f}, {1.42f, 110.0f, 0.028f}, {10.30f, 80.0f, 0.030f}, {20.30f, 50.0f, 0.028f}, {30.80f, 70.0f, 0.034f}, {31.70f, 100.0f, 0.026f}, {41.10f, 60.0f, 0.030f}};
static const split SPLIT[] = {{80.0f, 0.20f, 1.20f, 0.0085f, 0.045f, 1}, {60.0f, 10.05f, 10.60f, 0.0080f, 0.042f, 2}, {100.0f, 20.10f, 20.70f, 0.0080f, 0.042f, 3}, {85.0f, 30.20f, 31.50f, 0.0090f, 0.050f, 4}, {110.0f, 40.30f, 41.60f, 0.0080f, 0.045f, 5}};
#include "beams.hpp"
const beam BEAM[] = {
	{V(0.780f, -0.236f, 0.660f), V(3.240f, -0.222f, 0.640f), 0.084f, 0.078f,  0.100f, 8921, 1.00f, 0.016f, 1, 2, 0.05f, 0.050f, 0.60f, 0.34f},          // 里头一根，漏了土才看得见
	{V(0.700f, -0.190f, 0.900f), V(1.860f, -0.236f, 0.930f), 0.074f, 0.070f,  0.400f, 8922, 1.00f, 0.000f, 1, 3, 0.06f, 0.060f, 0.70f, 0.30f},          // 外头那根，断成两截：左半截
	{V(2.010f, -0.420f, 1.010f), V(3.270f, -0.196f, 0.910f), 0.072f, 0.068f, -0.300f, 8923, 1.00f, 0.000f, 3, 1, 0.065f, 0.060f, 0.66f, 0.36f},         // 右半截，耷拉下去
	{V(0.740f, -0.206f, 0.300f), V(3.300f, -0.216f, 0.360f), 0.092f, 0.086f,  0.700f, 8924, 1.00f, 0.018f, 1, 1, 0.05f, 0.050f, 0.56f, 0.30f},
	{V(0.820f, -0.200f, -0.300f), V(3.200f, -0.200f, -0.260f), 0.080f, 0.076f, 0.200f, 8925, 1.00f, 0.010f, 1, 1, 0.05f, 0.050f, 0.56f, 0.30f},
};
const int NBM = 5;
const slot SLOT[] = {{-1, 0, 0, 0, 0, 0, 0}};
const int NSL = 1;
static const bool SET = pose();
static float dig(v3) { return 0.0f; }
// 断口：两边的土坡一直一斜，底下留着塌下来的土；里头一直空到路底下
static float cut(v3 p) {
	if (p.x < 0.85f || p.x > 3.25f || p.z < -0.10f || p.y > -0.05f) return 9.0f;
	const float n = 0.050f * gn(p * V(3.0f, 3.0f, 3.0f), 8931) + 0.020f * facets(p, 0.11f, 8932), t = -0.128f - 0.022f * gn(V(p.x * 3.0f, 0.5f, p.z * 4.0f), 8933), low = -0.585f + 0.10f * bell(p.x - 1.36f, 0.24f) + 0.07f * bell(p.x - 2.62f, 0.22f) - 0.10f * step01(0.7f, 1.4f, p.z);
	const float side = std::fmax(1.080f - 0.30f * (p.y + 0.15f) - p.x, p.x - 2.940f - 0.52f * (p.y + 0.15f)) + n;
	return smax(smax(side, smax(p.y - t, low + 0.6f * n - p.y, 0.03f), 0.04f), 0.02f + 0.5f * n - p.z, 0.05f);
}
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	int w; float d = beams(p, &w); *k = 20 + std::max(w, 0);
	if (p.y < -0.32f && p.z > 0.8f && (p.x < 1.0f || p.x > 2.9f)) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
static float soil_near(v3 p);
static float trodden(v3) { return 0.0f; }
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int k);
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k);
#include "mudroad.hpp"
static float soil_near(v3 p) { return earth(p); }
static float extra_skin(v3 p, float d, int k) { return beam_skin(p, d, k - 20, G.up(p, 0.010f)); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) { LEANING = 0.30f * step01(0.60f, 0.95f, n.y); return beam_paint(p, n, flow, cave, edge, k - 20); }
