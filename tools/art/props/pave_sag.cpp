// 平路甲十一：底下原先有个放水的小口子，两边各立一块石头，顶上压一条盖板。盖板当中断了，右边立着的往里倒平了，断下来的半截一头还搁在左边，一头顶在倒了的那块上，剩一个歪歪的黑口子；上头的石板没了托，跟着沉下去两指。水照样从里头流，带出来一摊泥。
// 谁做的：跟别处那个好好的水口是一个人砌的，这一个用的石头薄。怎么坏的：盖板薄了，车过得多了，自己断的。
// 影子：路沿底下的矮墙当中塌出一个黑口子，一条斜石头从左上搭到右下；左边墙三层薄的，右边两层厚的；上头的路沿在这儿凹下去一点。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.90f, -1.16f}, {4.04f, 0.15f, 1.98f}};
static const int VAR = 99;
static const slab S[] = {
	{0.02f, 0.69f, -0.11f, 0.99f, 0.150f,  0.002f,  0.011f,  0.004f,  0.00f, -0.00f},
	{0.74f, 1.60f, -0.10f, 0.97f, 0.147f, -0.004f, -0.020f,  0.016f, -0.00f, -0.02f},                  // 往当中歪
	{1.65f, 2.37f, -0.11f, 0.97f, 0.138f, -0.026f,  0.010f,  0.020f, -0.02f,  0.05f},                  // 沉得最多
	{2.42f, 3.32f, -0.10f, 0.98f, 0.148f, -0.012f,  0.024f,  0.017f,  0.05f, -0.03f},
	{3.37f, 3.99f, -0.09f, 0.98f, 0.150f,  0.002f, -0.006f,  0.004f, -0.03f,  0.00f},
	{0.36f, 1.24f, -1.02f, -0.18f, 0.142f,  0.002f, -0.011f,  0.016f,  0.00f,  0.03f},
	{1.29f, 2.36f, -1.03f, -0.18f, 0.123f, -0.004f, -0.006f, -0.002f,  0.03f,  0.03f},
	{2.41f, 3.39f, -1.01f, -0.20f, 0.131f,  0.000f,  0.006f,  0.009f,  0.03f,  0.00f},
	{3.44f, 4.32f, -1.00f, -0.18f, 0.144f, -0.003f,  0.010f,  0.014f,  0.00f,  0.00f},
};
static const int N = 9, FRONT = 5;
static std::vector<block> make() {
	std::vector<block> q; int id = 9900;
	// 两边的矮墙：左边薄石头垒三层；右边后来补过，用的是大块的，两层就到顶。越靠近口子越往里歪
	static const float Y[2][3] = {{-0.232f, -0.386f, -0.560f}, {-0.262f, -0.500f, 0.0f}}, H[2][3] = {{0.068f, 0.078f, 0.090f}, {0.092f, 0.138f, 0.0f}}, Z[2][3] = {{0.830f, 0.890f, 0.985f}, {0.850f, 0.960f, 0.0f}};
	for (int side = 0; side < 2; side++) for (int r = 0; r < 3 - side; r++) {
		float x = side ? 2.760f + 0.06f * r : 0.560f; const float end = side ? 3.500f : 1.660f - 0.10f * r;
		for (int k = 0; k < 8 && x < end; k++) {
			const int g = side * 100 + r * 20 + k; float w = (side ? 0.30f : 0.19f) + 0.27f * std::pow(rnd1(g, 9901), 1.1f); if (end - x - w < 0.13f) w = end - x; const float cx = x + 0.5f * w; x += w + 0.006f; const float near = sat(1.0f - (side ? cx - 2.76f : 1.44f - cx) / 0.45f);
			q.push_back({V(cx, Y[side][r] - 0.016f * near + 0.008f * (rnd1(g, 9902) - 0.5f), Z[side][r] - 0.150f + 0.045f * (rnd1(g, 9903) - 0.5f)), V(0.5f * w, H[side][r] - 0.008f * rnd1(g, 9904), 0.160f), 0.12f * (rnd1(g, 9905) - 0.5f), 0.05f * rnd1(g, 9906), (side ? 0.09f : -0.10f) * near + 0.05f * (rnd1(g, 9907) - 0.5f), id++, 0.72f + 0.16f * rnd1(g, 9908), 1 + g % 3, 0, 0.58f + 0.26f * rnd1(g, 9909), 0, 0, g % 2 ? 0.014f : 0.0f, 0});
		}
	}
	q.push_back({V(1.700f, -0.705f, 1.220f), V(0.225f, 0.075f, 0.130f), -0.340f, 0.080f,  0.120f, 9981, 0.66f, 3, 0, 0.76f, 0, 0, 0.012f, 0});              // 左边原先立着的，折了，平趴在口子跟前的泥里
	q.push_back({V(2.300f, -0.560f, 0.930f), V(0.084f, 0.250f, 0.190f), -0.120f, 0.060f,  1.060f, 9982, 0.66f, 1, 0, 0.66f, 0, 0, 0.012f, 0});              // 右边立着的，整个往里倒了，差不多躺平
	q.push_back({V(1.850f, -0.262f, 0.900f), V(0.330f, 0.048f, 0.190f),  0.060f, 0.060f, -0.300f, 9983, 0.62f, 3, 0, 0.74f, 0, 0, 0.012f, 0});              // 盖板的左半截：一头还搁在上头，断的那头耷拉下来，顶在倒了的那块上
	q.push_back({V(2.560f, -0.655f, 1.180f), V(0.200f, 0.046f, 0.150f), -0.460f, 0.640f,  0.340f, 9984, 0.58f, 3, 0, 0.86f, 0, 0, 0.012f, 0});              // 右半截：滑出来，斜插在泥里
	q.push_back({V(2.520f, -0.265f, 0.830f), V(0.150f, 0.050f, 0.130f),  0.200f, 0.050f,  0.160f, 9985, 0.74f, 2, 0, 0.60f, 0, 0, 0.010f, 0});              // 右边墙头上剩的一块，悬着
	q.push_back({V(2.020f, -0.735f, 1.360f), V(0.074f, 0.042f, 0.058f),  0.700f, 0.080f,  0.100f, 9986, 0.84f, 2, 0, 0.70f, 0, 0, 0, 0});
	q.push_back({V(1.800f, -0.750f, 1.560f), V(0.048f, 0.030f, 0.040f), -0.500f, 0.060f, -0.080f, 9987, 0.86f, 1, 0, 0.66f, 0, 0, 0, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size(), PAVE = 0;
static inline float mouth_(float x, float y) { return std::fmax(std::fmax(1.640f - x, x - 2.700f), y + 0.235f + 0.16f * step01(2.05f, 2.60f, x)); }          // 塌了的水口：上头那条边从左往右斜下来
static float dig(v3 p) {                                               // 墙后头掏一点；口子里掏得深；口子外头淌出来一摊泥
	const float m = step01(0.05f, -0.03f, mouth_(p.x, p.y));
	return (0.15f + 0.42f * m) * step01(0.46f, 0.74f, p.x) * step01(3.56f, 3.32f, p.x) * step01(-0.84f, -0.72f, p.y) - 0.30f * bell(p.x - 1.98f - 0.05f * gn(V(p.y * 5.0f, 0.5f, 0.5f), 9991), 0.30f) * sqr(step01(-0.58f, -0.78f, p.y));
}
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#define BOTTOM(p) ((p).x < 0.50f || (p).x > 3.55f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.60f - 0.070f * ((p).z + 1.1f))
#define PLUG 0.07f
#define GULLY 0.6f
static const inkline INK[] = {{1, 1.63f, 0.026f, 0.00f, -0.18f, 1}, {1, 2.40f, 0.028f, 0.00f, -0.30f, 2}};
#include "pave.hpp"
