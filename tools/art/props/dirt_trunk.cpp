// 泥路拾柒：修路砍倒的一棵大树，锯不动也抬不走，就手埋在路沿里。左头一截树蔸子从土里戳出来，朝着人，砍断的那一面还看得见，砍到最后撕开一道；往右越走越往土里去，末了只剩一道背。
// 谁做的：修路的人砍的，拿它挡土。怎么坏的：树皮一条一条地掉，土叫雨掏走了，树蔸子底下空了一个黑窝。
// 影子：路沿底下斜着探出来一截粗木头，左头是一个歪的断面，底下黑着，右头没进土里。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.8f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.14f, 1.80f}};
static const int VAR = 83;
static inline float lies(float x) { return step01(0.46f, 0.80f, x) * step01(2.60f, 1.90f, x); }
#define MUD_BITE(p, y) (lies((p).x) * (0.22f * bell((y) + 0.60f, 0.13f) + 0.12f * bell((y) + 0.34f, 0.18f)))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.26f, -0.024f, -0.02f, 0.150f}, {0.58f, 0.022f, 0.02f, 0.085f}, {0.92f, -0.016f, 0.03f, 0.060f}, {1.52f, 0.034f, 0.05f, 0.045f}, {2.06f, -0.012f, 0.04f, 0.060f}, {2.58f, 0.052f, 0.05f, 0.050f}, {3.10f, 0.006f, 0.03f, 0.080f}, {3.42f, -0.028f, -0.03f, 0.160f}, {3.70f, 0.016f, 0.01f, 0.100f}, {3.84f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.020f, -0.680f, 1.240f), V(0.180f, 0.070f, 0.140f),  0.200f, 0.080f,  0.060f, 9011, 0.78f, 3, 0, 0.58f, 0, 0, 0.014f, 0},              // 垫在树蔸子底下的
	{V(2.700f, -0.620f, 1.180f), V(0.150f, 0.080f, 0.110f), -0.350f, 0.100f, -0.080f, 9012, 0.82f, 2, 0, 0.60f, 0, 0, 0.012f, 0},
	{V(2.060f, -0.700f, 1.480f), V(0.060f, 0.036f, 0.048f),  0.500f, 0.120f,  0.120f, 9013, 0.88f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(3.300f, -0.320f, 0.920f), V(0.080f, 0.050f, 0.062f), -0.600f, 0.080f, -0.060f, 9014, 0.88f, 1, 0, 0.60f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
#include "roots.hpp"
static const v3 T1[] = {V(0.420f, -0.445f, 1.560f), V(0.800f, -0.420f, 1.310f), V(1.250f, -0.375f, 1.100f), V(1.760f, -0.330f, 0.955f), V(2.300f, -0.290f, 0.850f), V(2.850f, -0.260f, 0.740f), V(3.400f, -0.240f, 0.560f)};
static const v3 L4[] = {V(1.080f, -0.560f, 1.300f), V(1.200f, -0.640f, 1.360f), V(1.340f, -0.700f, 1.390f), V(1.520f, -0.760f, 1.400f)};                      // 压在底下、贴着地的一根细枝
static const root ROOT[] = {
	{T1, 7, 0.262f, 0.150f, 1, 91}, {L4, 4, 0.034f, 0.016f, 1, 95},
};
static const int NRT = sizeof(ROOT) / sizeof(ROOT[0]);
static const bool GROWN = grow(ROOT, NRT);
// 树蔸子的断面：斧子两边砍，当中撕下来一条
static float butt(v3 p) {
	const v3 c = V(0.800f, -0.420f, 1.310f), n = norm(V(-0.700f, 0.080f, 0.710f)), g = p - c; const float s = dot(g, n); if (s < -0.25f) return s;
	const float h = g.y + 0.10f + 0.22f * (g.x + g.z) + 0.026f * gn(p * 5.0f, 9051);                                                    // 先从底下砍进去三成，再从对面锯过来，末了撕开一道
	return s + 0.040f * step01(0.010f, -0.010f, h) - 0.040f * bell(h - 0.006f, 0.012f) * (0.2f + 1.1f * std::fabs(gn(p * V(16.0f, 5.0f, 16.0f), 9052))) + 0.05f * h + 0.012f * gn(p * V(4.0f, 7.0f, 4.0f), 9055) + 0.007f * std::fabs(gn(p * V(9.0f, 4.0f, 9.0f), 9053));
}
// 断面上的木纹：一圈一圈的年轮，几道从当中往外裂的口子（越到边越宽），当中朽了一窝
struct sawface { float on, r, ring, check, rot; };
static sawface end_grain(v3 p) {
	sawface q{0, 0, 0, 0, 0}; const float b = butt(p); q.on = step01(-0.016f, -0.006f, b); if (q.on <= 0 || p.x > 1.5f) { q.on = 0; return q; }
	const v3 ax = norm(V(0.872f, 0.074f, -0.483f)), g = p - V(0.800f, -0.445f, 1.310f), e = g - ax * dot(g, ax), u = norm(cross(ax, V(0, 1, 0))), v = cross(u, ax); const float a = std::atan2(dot(e, v), dot(e, u)); q.r = len(e);
	const float bent = q.r * (1.0f + 0.16f * gn(V(std::cos(a) * 1.1f, std::sin(a) * 1.1f, 0.5f), 9061)) + 0.0045f * gn(p * 17.0f, 9062), f = bent / 0.0118f + 1.1f * gn(V(bent * 34.0f, 0.5f, 0.5f), 9063);
	const int near = (int)std::floor(f + 0.5f); const float w = 1.0f - 2.0f * std::fabs(f - near);                                       // 有的年轮深，有的几乎看不见，一圈里头也断断续续
	q.ring = step01(0.30f + 0.45f * rnd1(near, 9074), 0.95f, w) * (0.10f + 0.90f * std::pow(rnd1(near, 9075), 1.6f)) * step01(-0.42f, 0.22f, gn(V(std::cos(a) * 1.9f, std::sin(a) * 1.9f, near * 0.37f), 9076));
	q.rot = step01(0.070f, 0.020f, q.r + 0.020f * gn(p * 21.0f, 9064));
	for (int k = 0; k < 6; k++) {
		const float t = 0.55f + 1.047f * k + 0.7f * (rnd1(k, 9065) - 0.5f) + 0.12f * gn(V(q.r * 14.0f, k * 1.7f, 0.5f), 9066), side = std::cos(a - t); if (side <= 0) continue; const float reach = 0.10f + 0.17f * rnd1(k, 9067), wide = 0.0016f + 0.0105f * std::pow(sat(q.r / 0.24f), 1.4f) * (0.4f + 0.6f * rnd1(k, 9068));
		q.check = std::fmax(q.check, step01(wide, 0.35f * wide, q.r * std::fabs(std::sin(a - t))) * step01(0.012f, 0.030f, q.r) * (rnd1(k, 9069) < 0.45f ? step01(reach, reach - 0.03f, 0.26f - q.r) : step01(reach, reach - 0.03f, q.r)));
	}
	return q;
}
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	on_root o; float d = roots(p, &o); *k = 20; if (p.x < 1.5f) d = smax(d, butt(p), 0.006f);
	if (p.y < -0.32f && p.z > 0.8f && (p.x < 0.4f || p.x > 2.4f)) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
static float soil_near(v3 p);
static float trodden(v3) { return 0.0f; }
// 皮：大半还包着，一条一条地掉；断面上当然是木头
static float peeled(v3 p, const on_root& o) {
	if (o.which == 0 && p.x < 1.5f && butt(p) > -0.018f) return 1.0f;
	const float v = 0.60f * gn(V(o.along * 1.3f, o.which * 2.3f + 1.4f * o.sa, o.ca * 1.7f), 9041) + 0.30f * gn(V(o.along * 3.6f, o.which * 2.3f + 3.0f * o.sa, o.ca * 3.4f), 9042) + 0.09f * gn(p * 22.0f, 9043);
	return step01(-0.03f, 0.03f, v + 0.10f * o.sa - 0.13f - 0.30f * step01(0.08f, 0.0f, soil_near(p)));
}
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int) {
	on_root o; roots(p, &o); if (o.which < 0) return d; RT = o;
	if (o.which == 0 && p.x < 1.5f) { const sawface q = end_grain(p); if (q.on > 0.5f) return d + 0.0014f * q.ring + 0.026f * q.check + 0.010f * q.rot * (0.6f + 0.8f * std::fabs(gn(p * 60.0f, 9071))) + 0.0007f * gn(p * 90.0f, 9072); }
	const float big = step01(0.05f, 0.14f, o.r), f = furrow(o);
	return root_skin(p, d) + big * (0.011f * (1.0f - f) * (1.0f - peeled(p, o)) - 0.012f * (1.0f - peeled(p, o)));                           // 老树皮：沟更深，整片比木头高一指
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { on_root o; roots(p, &o); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; RT = o; LEANING = 0.35f * step01(0.60f, 0.95f, n.y); Paint c = root_paint(p, n, flow, cave, edge);
	if (o.which == 0 && p.x < 1.5f) { const sawface q = end_grain(p); if (q.on > 0) { const float t = 0.098f * (1.0f + 0.30f * fbm(p * 5.0f, 3, 9073) + 0.35f * edge) * (1.0f - 0.34f * q.ring) * (1.0f - 0.55f * q.rot) * (1.0f - 0.80f * q.check) * mix(1.0f, 0.40f, cave) * mix(0.55f, 1.0f, step01(-0.62f, -0.40f, p.y)); Paint e{V(1.05f, 1.0f, 0.92f) * t, 0.84f, 0.35f}; c.alb = mix(c.alb, e.alb, q.on); c.rough = mix(c.rough, e.rough, q.on); c.damp = mix(c.damp, e.damp, q.on); } }
	return c; }
#include "mudroad.hpp"
static float soil_near(v3 p) { return earth(p); }
