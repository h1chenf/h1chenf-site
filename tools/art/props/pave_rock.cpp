// 平路甲：石板底下是天生的石层。修路的人在这儿没垫土，山石一层一层本来就平，凿掉高的，石板直接搁上去；当中有一块天生的石头顶上正好跟路一样高，石板都省了。
// 朝镜头那面是三层往外探的石台子，一层一层有进有出，软的那层掏成一道黑缝。最宽那一台在右边，朝着天，亮一条。怎么坏的：雨水顺着层缝掏，中间那层断下来一块，掉在脚下。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.78f, -1.16f}, {4.04f, 0.15f, 1.72f}};
static const int VAR = 21;
static const slab S[] = {
	{0.02f, 0.66f, -0.11f, 1.00f, 0.160f,  0.003f, 0.012f, -0.006f,  0.00f, -0.03f},
	{0.71f, 1.50f, -0.08f, 0.93f, 0.130f, -0.006f, -0.010f, 0.012f, -0.03f,  0.06f},
	{2.62f, 3.42f, -0.12f, 0.96f, 0.140f,  0.004f, 0.010f,  0.010f,  0.09f, -0.02f},
	{3.47f, 3.99f, -0.14f, 1.02f, 0.150f,  0.001f, 0.010f,  0.006f, -0.02f,  0.00f},
	{0.36f, 1.24f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, -0.006f, 0.03f,  0.05f},
	{1.29f, 1.86f, -0.95f, -0.14f, 0.150f, 0.006f, 0.012f, 0.004f, 0.05f, -0.04f},
	{2.52f, 3.50f, -1.03f, -0.18f, 0.150f, -0.004f, -0.008f, 0.006f, -0.03f, 0.02f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 8, FRONT = 4;
static const block BLOCK[] = {
	{V(1.310f, -0.560f, 1.400f), V(0.230f, 0.062f, 0.140f), 0.220f, 0.160f, -0.200f, 2101, 0.55f, 2, 0, 0.92f, 0, 0, 0.022f, 0},             // 中间那层断下来的一块，翻在脚下
	{V(1.680f, -0.615f, 1.500f), V(0.090f, 0.046f, 0.070f), -0.500f, 0.100f, 0.150f, 2102, 0.80f, 2, 0, 0.86f, 0, 0, 0, 0},
	{V(0.980f, -0.635f, 1.460f), V(0.060f, 0.036f, 0.052f), 0.800f, 0.0f, 0.080f, 2103, 0.85f, 1, 0, 0.78f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
// 石层：往右下斜一点点；三层硬的当中夹着两道软的。每一层的前脸沿着竖节理一段一段错开
static inline float lie(v3 p) { return p.y + 0.052f * (p.x - 2.0f) + 0.030f * p.z + 0.014f * gn(p * 1.3f, 2110) + 0.005f * gn(p * 5.0f, 2111); }
struct shelf { float top, bot, out; int seed; };
static const shelf SHELF[] = {{0.020f, -0.170f, 0.88f, 1}, {-0.205f, -0.330f, 1.06f, 2}, {-0.372f, -0.500f, 1.17f, 3}, {-0.535f, -0.800f, 1.36f, 4}};
static float face(float x, float y, const shelf& s) {                                                                 // 这一层的前脸探到哪儿：一段一段，段和段之间是一道竖茬
	const float w = 0.56f + 0.16f * rnd1(s.seed, 2120), q = x / w + s.seed * 0.37f + 0.10f * gn(V(0.3f, y * 6.0f, s.seed * 1.7f), 2121); const int i = (int)std::floor(q); const float g = q - i;
	const float a = rnd1(i * 7 + s.seed * 31, 2122) - 0.5f, b = rnd1((i + 1) * 7 + s.seed * 31, 2122) - 0.5f;
	return s.out + 0.20f * mix(a, b, step01(0.955f, 0.985f, g)) + 0.05f * (g - 0.5f) * (rnd1(i + s.seed * 13, 2123) - 0.5f) + 0.10f * step01(2.2f, 3.0f, x) * (s.seed == 2 ? 1.0f : 0.3f);
}
static float rock(v3 p) {
	const float side = std::fmax(0.42f + 0.10f * gn(V(0.4f, p.y * 4.0f, p.z * 2.0f), 2130) - p.x, p.x - 3.58f - 0.10f * gn(V(0.8f, p.y * 4.0f, p.z * 2.0f), 2131)), l = lie(p);
	if (side > 0.25f) return side;
	const v3 w = p + V(gn(p * 2.3f, 2132), gn(p * 2.3f, 2133), gn(p * 2.3f, 2134)) * 0.018f;
	const float chip = 0.030f * facets(p * V(1.0f, 1.6f, 1.0f), 0.20f, 2135) + 0.010f * facets(p, 0.075f, 2136);
	float d = 9.0f;
	for (const shelf& s : SHELF) {
		const float drop = s.seed == 2 ? 0.16f * step01(1.02f, 1.10f, p.x) * step01(1.66f, 1.58f, p.x) : 0.0f;                 // 断下去的那一块
		const float z = w.z - face(w.x, p.y, s) + drop + chip, y = std::fmax(l - s.top + 0.010f * gn(p * V(4.0f, 0, 4.0f), 2137), s.bot - l + 0.012f * gn(p * V(5.0f, 0, 5.0f), 2138));
		d = std::fmin(d, smax(z * 0.9f, y, 0.014f + 0.012f * sat(gn(p * 3.0f, 2139))));
	}
	d = std::fmin(d, smax((w.z - 0.80f - 0.10f * step01(-0.2f, -0.6f, p.y) + chip) * 0.9f, l - 0.020f, 0.03f));                    // 软的那几道凹在里头
	float top = p.y - 0.004f - 0.007f * gn(p * V(2.1f, 0, 2.1f), 2140) + 0.013f * bell(p.z - 0.12f, 0.50f) * bell(p.x - 2.05f, 0.5f);
	const float bare = step01(1.42f, 1.62f, p.x) * step01(2.72f, 2.52f, p.x);                                               // 当中这一段露在外头当路面，别处压在石板底下
	top += mix(0.170f, 0.0f, bare);
	return smax(smax(d, top, 0.022f), side, 0.05f);
}
static float dig(v3 p) { return 0.40f * step01(0.42f, 0.80f, p.x) * step01(3.58f, 3.20f, p.x); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return rock(p); }
#define ROCK_BED(p) lie(p)
#define ROCK_LIP(p) (-0.02f - (p).y)
#define ROUGH_PITS 0.30f
#define NEW(p) (0.6f * step01(1.00f, 1.08f, (p).x) * step01(1.68f, 1.60f, (p).x) * step01(-0.18f, -0.22f, (p).y) * step01(-0.36f, -0.32f, (p).y) * step01(0.78f, 0.86f, (p).z))
#define GULLY 0.55f
static const inkline INK[] = {{1, 0.78f, 0.022f, 0.02f, -0.14f, 1}, {1, 2.96f, 0.028f, 0.01f, -0.15f, 2}};
#include "pave.hpp"
