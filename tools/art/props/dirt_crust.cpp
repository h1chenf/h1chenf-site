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
static inline float edge_(float x) { return 1.010f + 0.040f * gn(V(x * 1.7f, 0.5f, 0.5f), 9821) - 0.110f * std::fmax(chips(V(x, 0.5f, 0.5f), 0.340f, 9822), 0.0f) - 0.045f * std::fmax(chips(V(x, 1.5f, 0.5f), 0.130f, 9823), 0.0f) - 0.016f * std::fmax(chips(V(x, 2.5f, 0.5f), 0.050f, 9878), 0.0f); }
static inline float shed_(float x, float z) { return step01(0.09f, 0.13f, gn(V(x * 1.9f, 3.5f, z * 2.3f), 9871) + 0.34f * gn(V(x * 5.5f, 3.5f, z * 6.5f), 9872) + 0.12f * gn(V(x * 17.0f, 3.5f, z * 19.0f), 9873)); }          // 1 = 这儿掉了一层皮
static inline float ends_(float x, float z) { return std::fmin(x - 0.50f, 3.52f - x) + 0.10f * gn(V(z * 1.6f, 0.5f, x > 2.0f ? 7.5f : 0.5f), 9801) + 0.07f * chips(V(x, 0.5f, z), 0.190f, 9874) + 0.03f * chips(V(x, 0.5f, z), 0.070f, 9875); }          // 离硬壳两头的边还有多远
static float plate_(v3 q, float in_front) {                                    // q 在路面的坐标里；in_front = 前沿在哪
	const float top = q.y + 0.034f * q.z + 0.020f - 0.012f * bell(q.z - 0.04f, 0.26f) - 0.013f * gn(V(q.x * 1.2f, 0.5f, q.z * 1.2f), 9824) - 0.009f * gn(V(q.x * 3.3f, 0.5f, q.z * 3.3f), 9876) - 0.0045f * gn(V(q.x * 9.0f, 0.5f, q.z * 9.0f), 9825) + 0.017f * shed_(q.x, q.z) + 0.060f * step01(0.26f, 0.0f, ends_(q.x, q.z));
	const float low = -(q.y + 0.034f * q.z + 0.020f) - 0.146f - 0.026f * gn(V(q.x * 1.9f, 0.5f, q.z * 1.9f), 9826) - 0.022f * chips(V(q.x, 0.4f * q.y, q.z), 0.085f, 9827);
	const float lift = q.y + 0.034f * q.z + 0.020f + 0.012f * gn(V(q.x * 3.0f, 0.5f, 0.5f), 9829);
	const float front = (q.z - in_front) + 0.034f * std::fmax(chips(V(q.x, 1.3f * q.y, 0.4f * q.z), 0.120f, 9828), 0.0f) + 0.014f * std::fmax(chips(V(q.x, 1.3f * q.y, 0.4f * q.z), 0.045f, 9830), 0.0f) - 0.034f * step01(-0.052f, -0.064f, lift) * step01(-0.140f, -0.112f, lift) * step01(-0.35f, 0.15f, gn(V(q.x * 2.1f, 0.5f, 0.5f), 9877));          // 夯了两回：当中一层掺的碎石多，更硬，探出来
	return smax(smax(top, low, 0.008f), front, 0.008f);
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
// 还在路上的也裂成三块：k1 从缺口里沿一直裂到后头，k2 在右边，从前沿裂到后头；三块高低、歪法各差一点
static inline float k1_(v3 p) { return ln_(p.x, p.y, p.z, 1.78f, 0.10f, 1.0f, 0.30f, 9881); }
static inline float k2_(v3 p) { return ln_(p.x, p.y, p.z, 2.96f, 0.30f, 1.0f, -0.34f, 9885); }
struct sunk { v3 c; float up, pitch, roll; };
static const sunk SUNK[] = {{V(1.10f, 0, 0), -0.008f, 0.010f, 0.016f}, {V(2.35f, 0, 0), 0.010f, -0.018f, -0.006f}, {V(3.25f, 0, 0), -0.024f, 0.022f, -0.020f}};
static float slabs_(v3 p, v3* local) {
	float d = 9.0f; if (local) *local = p;
	if (p.y > -0.26f && p.z < 1.14f && p.z > -1.16f) {                         // 还在路上的
		const float a = k1_(p), b = k2_(p), keep = -std::fmin(left_(p.x, p.y, p.z), mid_(p.x, p.y, p.z)), side = -0.8f * ends_(p.x, p.z);
		const float in[3] = {a, std::fmax(-a, b), -b};
		for (int j = 0; j < 3; j++) {
			if (in[j] > 0.05f) { d = std::fmin(d, in[j] - 0.02f); continue; }
			const sunk& u = SUNK[j]; const v3 q = into(p - u.c, 0, u.pitch, u.roll) + u.c - V(0, u.up, 0);
			float v = smax(smax(smax(smax(plate_(q, edge_(q.x)), keep + 0.006f, 0.010f), side, 0.02f), in[j] + 0.0045f, 0.007f), -0.98f - p.z, 0.02f);
			// 夯了两回，断口边上头一层先揭掉了，露出第二层，一级浅台子
			const float peel = std::fmax(-keep - 0.24f * step01(-0.08f, 0.22f, gn(V(p.x * 1.9f, 0.5f, 0.5f), 9895)) - 0.05f * chips(p, 0.130f, 9896), -(q.y + 0.034f * q.z + 0.078f + 0.006f * gn(p * 8.0f, 9897))); v = smax(v, -peel, 0.006f);
			if (v < d) { d = v; if (local) *local = q; }
		}
	}
	for (int i = 0; i < 4; i++) {
		const gone& g = GONE[i]; const v3 w = p - g.to; if (len(w) > 0.62f) { d = std::fmin(d, len(w) - 0.56f); continue; }
		const v3 q = into(w, g.yaw, g.pitch, g.roll) + g.c;
		const float in = i == 0 ? std::fmax(left_(q.x, q.y, q.z), crk1_(q.x, q.y, q.z)) : i == 1 ? std::fmax(left_(q.x, q.y, q.z), -crk1_(q.x, q.y, q.z)) : i == 2 ? std::fmax(mid_(q.x, q.y, q.z), crk2_(q.x, q.y, q.z)) : std::fmax(mid_(q.x, q.y, q.z), -crk2_(q.x, q.y, q.z));
		const float v = smax(plate_(q, edge_(q.x)), in + 0.006f, 0.010f);
		if (v < d) { d = v; if (local) *local = q; }
	}
	return d;
}
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) { *k = 34; float d = slabs_(p, nullptr); if (p.y < -0.32f && p.z > 0.8f && (p.x < 0.9f || p.x > 3.2f)) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } } return d; }
#define OTHER_WALK(p) ((p).y > -0.10f && (p).z < 0.95f ? (p).y + 0.034f * (p).z + 0.020f : -0.5f)
#define BOTTOM(p) ((p).x < 0.60f || (p).x > 3.45f ? -0.26f - 0.160f * ((p).z + 1.1f) : -0.40f - 0.135f * ((p).z + 1.1f))
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int);
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int);
#include "mudroad.hpp"
// 掺了石灰和碎渣的硬土：断口和掉了皮的地方露着带棱的碎石子，一窝密一窝稀；没掉皮的面上让脚和雨磨平了，只细细裂着几道
static inline float grit_(v3 q, float* id) {
	const v3 e = q + V(gn(q * 26.0f, 9841), gn(q * 26.0f, 9842), gn(q * 26.0f, 9843)) * 0.014f; const cell a = worley(e * V(23.0f, 31.0f, 23.0f), 9844), b = worley(e * V(55.0f, 70.0f, 55.0f), 9845);
	const float many = step01(-0.25f, 0.35f, gn(q * 4.0f, 9891)); if (id) *id = rnd(mixh(a.id + 3));
	return std::fmax(rnd(a.id) < 0.20f + 0.35f * many ? step01(0.52f, 0.36f, a.f1 + 0.22f * chips(q, 0.022f, 9892)) : 0.0f, rnd(b.id) < 0.15f + 0.30f * many ? 0.45f * step01(0.50f, 0.34f, b.f1) : 0.0f);
}
static inline float bare_(v3 q) { return std::fmax(step01(-0.012f, -0.030f, q.y + 0.034f * q.z + 0.010f), shed_(q.x, q.z)); }          // 露着石子的：断口、底下、掉了皮的
static float extra_skin(v3 p, float d, int) {
	v3 q; slabs_(p, &q); const float raw = bare_(q);
	d -= raw * 0.0075f * grit_(q, nullptr) - raw * 0.0060f * std::fmax(chips(q, 0.050f, 9893), 0.0f);
	const float line = std::fabs(gn(V(q.x * 3.2f, 0.5f, q.z * 3.2f) + V(gn(q * 9.0f, 9845), 0, gn(q * 9.0f, 9846)) * 0.3f, 9847));
	return d + 0.0030f * fbm(q * 18.0f, 4, 9848) + 0.0060f * (1.0f - raw) * step01(0.030f, 0.0f, line) * step01(-0.05f, 0.20f, gn(q * 1.7f, 9849));
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	v3 q; slabs_(p, &q); float id; const float raw = bare_(q), bit = raw * grit_(q, &id), up = step01(0.70f, 0.92f, n.y);
	const float t = 0.128f * (1.0f + 0.42f * fbm(q * V(3.0f, 6.0f, 3.0f), 4, 9851) + 0.24f * gn(q * 40.0f, 9852) + 0.40f * edge) * mix(1.0f, 0.42f, cave) * mix(1.0f, 0.74f, raw), wet = step01(-0.25f, 0.25f, gn(q * V(2.2f, 1.0f, 2.2f), 9853) + 0.3f * sat(flow));
	Paint c{mix(V(1.0f, 0.96f, 0.88f) * t, V(0.190f, 0.186f, 0.176f) * (0.45f + 0.8f * id), 0.70f * bit * (1.0f - 0.45f * up)), mix(0.90f, 0.64f, wet * (1.0f - 0.7f * raw)), 0.30f + 0.35f * wet};
	c.alb = c.alb * mix(1.0f, 0.62f, step01(-0.10f, -0.40f, p.y)) * mix(1.0f, 0.55f, step01(0.012f, 0.0f, std::fmin(std::fabs(k1_(p)), std::fabs(k2_(p)))) * step01(-0.20f, -0.10f, p.y)); return c;
}
