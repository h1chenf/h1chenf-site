// 泥路贰肆：路面掺了石灰和碎渣，拿大石头夯过，干了像一层硬壳，一拃来厚，车压不出辙。壳底下的土是软的，让雨掏走了，壳悬在外头，承不住，一大块一大块地折下去：左边一块断成两半，大的那半还搭着，小的掉下去了；右边一块整个掉在坎脚，摔成两半，一片压着一片。
// 谁做的：有钱的时候修过一回，后来就没人管了。怎么坏的：壳不坏，是底下的土没了。
// 影子：路沿是一条又硬又薄的边，断口有棱有角；当中缺一大块，缺口左边斜挂着一片；底下全黑。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.6f
#define NICKS 60
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.14f, 1.86f}};
static const int VAR = 98;
static inline float hard_(float x, float z) { const float w = 0.10f * gn(V(z * 1.6f, 0.5f, 0.5f), 9801) + 0.04f * gn(V(z * 5.0f, 0.5f, 0.5f), 9802); return step01(0.40f, 0.66f, x + w) * step01(3.66f, 3.40f, x + w); }          // 有硬壳的那一段
#define MUD_RUT(x) (1.0f - 0.85f * step01(0.50f, 0.95f, x) * step01(3.55f, 3.10f, x))
#define MUD_MORE(x, z, y) mix(y, (y) - 0.070f, hard_(x, z))
#define MUD_BITE(p, y) (step01(0.52f, 0.86f, (p).x) * step01(3.52f, 3.20f, (p).x) * (0.20f + 0.13f * bell((p).x - 2.20f, 0.70f) + 0.05f * gn(V((p).x * 2.4f, (y) * 3.0f, 0.5f), 9803)) * step01(-0.70f, -0.50f, y))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.26f, -0.020f, -0.01f, 0.130f}, {0.52f, 0.024f, 0.02f, 0.090f}, {0.80f, 0.000f, 0.02f, 0.060f}, {3.20f, 0.010f, 0.02f, 0.070f}, {3.44f, -0.022f, -0.02f, 0.140f}, {3.72f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x) * (1.0f - hard_((p).x, (p).z)))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(2.900f, -0.670f, 1.380f), V(0.072f, 0.044f, 0.058f),  0.400f, 0.100f,  0.100f, 9811, 0.84f, 2, 0, 0.70f, 0, 0, 0, 0},
	{V(1.700f, -0.690f, 1.460f), V(0.054f, 0.034f, 0.044f), -0.600f, 0.080f, -0.080f, 9812, 0.86f, 1, 0, 0.66f, 0, 0, 0, 0},
};
static const int NB = 2;
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
// 硬壳：先当它是一整块，算上下两面和里头掺的石子层；再拿几条裂缝把它切开，切下来的各自放到各自的地方去
static inline float edge_(float x) { return 1.015f + 0.030f * gn(V(x * 1.7f, 0.5f, 0.5f), 9821) - 0.045f * std::fmax(chips(V(x, 0.5f, 0.5f), 0.300f, 9822), 0.0f) - 0.018f * std::fmax(chips(V(x, 1.5f, 0.5f), 0.110f, 9823), 0.0f); }
static float plate_(v3 q, float in_front) {                                    // q 在路面的坐标里；in_front = 前沿在哪
	const float top = q.y + 0.034f * q.z + 0.020f - 0.012f * bell(q.z - 0.04f, 0.26f) - 0.008f * gn(V(q.x * 1.2f, 0.5f, q.z * 1.2f), 9824) - 0.0035f * gn(V(q.x * 6.0f, 0.5f, q.z * 6.0f), 9825);
	const float low = -(top) - 0.146f - 0.026f * gn(V(q.x * 1.9f, 0.5f, q.z * 1.9f), 9826) - 0.016f * chips(V(q.x, 0.4f * q.y, q.z), 0.085f, 9827);
	const float front = (q.z - in_front) + 0.020f * std::fmax(chips(V(q.x, 1.3f * q.y, 0.4f * q.z), 0.090f, 9828), 0.0f) - 0.028f * step01(-0.052f, -0.066f, top + 0.010f * gn(V(q.x * 3.0f, 0.5f, 0.5f), 9829)) * step01(-0.140f, -0.112f, top);          // 夯了两回：当中一层掺的碎石多，更硬，探出来
	return smax(smax(top, low, 0.010f), front, 0.010f);
}
// 三条断口：a 左边那片跟路断开，b 当中那片跟左边那片断开，c 当中那片跟右边断开
static inline float ln_(float x, float y, float z, float x0, float z0, float nx, float nz, int s) { const float n = 1.0f / std::hypot(nx, nz); return ((x - x0) * nx + (z - z0) * nz) * n + 0.006f * gn(V(x * 3.0f, 0.5f, z * 3.0f), s) + 0.062f * chips(V(x, 0.45f * y, z), 0.270f, s + 1) + 0.024f * chips(V(x, 1.2f * y, z), 0.090f, s + 2) + 0.008f * chips(V(x, 1.2f * y, z), 0.036f, s + 3); }          // 硬东西断开是直的、带角的，不打弯
static inline float seam_(float x, float y, float z) { return ln_(x, y, z, 1.62f, 0.80f, 1.0f, 0.22f, 9835); }          // 两片中间那条，两边用同一条，不然中间剩一条立着的薄片
static inline float left_(float x, float y, float z) { return std::fmax(std::fmax(ln_(x, y, z, 1.18f, 0.62f, -0.28f, -1.0f, 9831), ln_(x, y, z, 0.92f, 0.85f, -1.0f, 0.18f, 9833)), seam_(x, y, z)); }          // 负的在里头
static inline float mid_(float x, float y, float z) { return std::fmax(std::fmax(ln_(x, y, z, 2.10f, 0.52f, 0.16f, -1.0f, 9837), -seam_(x, y, z)), ln_(x, y, z, 2.66f, 0.80f, 1.0f, -0.35f, 9839)); }
static inline float crk1_(float x, float y, float z) { return ln_(x, y, z, 1.40f, 0.84f, 1.0f, 0.30f, 9861); }           // 左边那片又断成两半
static inline float crk2_(float x, float y, float z) { return ln_(x, y, z, 2.22f, 0.80f, 1.0f, -0.50f, 9863); }          // 当中那片摔成两半
struct gone { v3 c, to; float yaw, pitch, roll; int half; };
static const gone GONE[] = {
	{V(1.160f, -0.070f, 0.640f), V(1.158f, -0.108f, 0.652f),  0.03f, 0.44f, -0.08f, 0},          // 里沿还搭在断口上，外沿耷拉下去
	{V(1.500f, -0.070f, 0.780f), V(1.455f, -0.585f, 1.330f),  0.52f, 0.08f, -0.24f, 1},          // 掉下去的一小块，压在底下
	{V(1.920f, -0.070f, 0.780f), V(2.030f, -0.565f, 1.360f),  0.24f, 0.20f,  0.33f, 2},          // 掉到坎脚摔成两半，一半仰着，搭在别人身上
	{V(2.420f, -0.070f, 0.800f), V(2.660f, -0.590f, 1.470f), -0.40f, 0.10f, -0.19f, 3},          // 一半趴在泥里
};
static float slabs_(v3 p) {
	float d = 9.0f;
	if (p.y > -0.24f && p.z < 1.12f && p.z > -1.16f) {                         // 还在路上的
		const float keep = -std::fmin(left_(p.x, p.y, p.z), mid_(p.x, p.y, p.z)), side = 0.30f * (0.5f - hard_(p.x, p.z));
		d = smax(smax(smax(plate_(p, edge_(p.x)), keep + 0.006f, 0.010f), side, 0.02f), -0.98f - p.z, 0.02f);
	}
	for (int i = 0; i < 4; i++) {
		const gone& g = GONE[i]; const v3 w = p - g.to; if (len(w) > 0.62f) { d = std::fmin(d, len(w) - 0.56f); continue; }
		const v3 q = into(w, g.yaw, g.pitch, g.roll) + g.c;
		const float in = i == 0 ? std::fmax(left_(q.x, q.y, q.z), crk1_(q.x, q.y, q.z)) : i == 1 ? std::fmax(left_(q.x, q.y, q.z), -crk1_(q.x, q.y, q.z)) : i == 2 ? std::fmax(mid_(q.x, q.y, q.z), crk2_(q.x, q.y, q.z)) : std::fmax(mid_(q.x, q.y, q.z), -crk2_(q.x, q.y, q.z));
		d = std::fmin(d, smax(plate_(q, edge_(q.x)), in + 0.006f, 0.010f));
	}
	return d;
}
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) { *k = 34; float d = slabs_(p); if (p.y < -0.32f && p.z > 0.8f && (p.x < 0.9f || p.x > 3.2f)) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } } return d; }
#define OTHER_WALK(p) ((p).y > -0.10f && (p).z < 0.95f ? (p).y + 0.034f * (p).z + 0.020f : -0.5f)
#define BOTTOM(p) ((p).x < 0.60f || (p).x > 3.45f ? -0.26f - 0.160f * ((p).z + 1.1f) : -0.40f - 0.135f * ((p).z + 1.1f))
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int);
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int);
#include "mudroad.hpp"
// 掺了石灰和碎渣的硬土：断面上看得见一粒一粒带棱的小石子，面上让脚和雨磨得发亮，细细地裂着几道
static inline cell bits(v3 p, float k) { return worley((p + V(gn(p * 50.0f, 9841), gn(p * 50.0f, 9842), gn(p * 50.0f, 9843)) * 0.006f) * k, 9844); }
static float extra_skin(v3 p, float d, int) {
	const cell a = bits(p, 34.0f), b = bits(p, 62.0f); const float up = step01(-0.05f, -0.03f, p.y + 0.034f * p.z), face = 1.0f - 0.75f * up;
	d -= face * (0.0050f * (rnd(a.id) < 0.34f ? step01(0.40f, 0.20f, a.f1) : 0.0f) + 0.0028f * (rnd(b.id) < 0.40f ? step01(0.42f, 0.20f, b.f1) : 0.0f));
	const float line = std::fabs(gn(V(p.x * 3.2f, 0.5f, p.z * 3.2f) + V(gn(p * 9.0f, 9845), 0, gn(p * 9.0f, 9846)) * 0.3f, 9847));
	return d + 0.0022f * fbm(p * 18.0f, 3, 9848) + 0.0045f * up * step01(0.030f, 0.0f, line) * step01(-0.05f, 0.20f, gn(p * 1.7f, 9849));
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	const cell a = bits(p, 34.0f), b = bits(p, 62.0f); const float up = step01(0.70f, 0.92f, n.y), bit = std::fmax(rnd(a.id) < 0.34f ? step01(0.42f, 0.28f, a.f1) : 0.0f, rnd(b.id) < 0.40f ? step01(0.42f, 0.28f, b.f1) : 0.0f);
	const float t = 0.135f * (1.0f + 0.28f * fbm(p * 6.0f, 3, 9851) + 0.20f * gn(p * 40.0f, 9852) + 0.40f * edge) * mix(1.0f, 0.42f, cave), wet = step01(-0.25f, 0.25f, gn(p * V(2.2f, 1.0f, 2.2f), 9853) + 0.3f * sat(flow));
	Paint c{mix(V(1.0f, 0.96f, 0.88f) * t, V(0.200f, 0.196f, 0.186f) * (0.55f + 0.7f * rnd(mixh(a.id + 3))), 0.65f * bit * (1.0f - 0.7f * up)), mix(0.86f, 0.62f, wet), 0.30f + 0.35f * wet};
	c.alb = c.alb * mix(1.0f, 0.62f, step01(-0.10f, -0.40f, p.y)); return c;
}
