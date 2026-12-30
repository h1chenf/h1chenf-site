// 磨刀凳：半根圆木，平面朝上，骑着坐。一头架着磨刀石，磨了不知多少把，当中凹下去一道弯；拿一块横木顶住，另一头打个木楔子挤紧。
// 靠石头那截木头棱上密密一排口子，磨好一把就在这儿试一刀。右头钉子上挂着一只舀水的铁罐，磨下来的黑浆顺着木头往下淌。
#include "core.hpp"
static const box BOX{V(-0.66f, -0.03f, -0.29f), V(0.74f, 0.60f, 0.30f)};
static const float CELL = 0.0040f, LOW = 0.13f;
#define OWNED
#include "goods.hpp"
#include "thin.hpp"

static const float TOP = 0.440f, X0 = -0.555f, X1 = 0.560f;              // 平面多高，两头到哪儿
static inline float RAD(float x) { return 0.124f + 0.010f * x / 0.55f + 0.006f * gn(V(x * 3.1f, 0.5f, 0), 731); }
static inline float zmid(float x) { return 0.010f * std::sin(2.6f * x + 0.4f); }       // 木头本来就有点弯
static const float PITH = (rnd1(5, 903) < 0.5f ? -1.0f : 1.0f) * (0.040f + 0.080f * rnd1(5, 902));          // 让年轮的圆心落在木头当中
static float cuts(v3 p, float top, float zf) {                         // 试刀的口子：离口子边多远（负的在口子里）
	float e = ((p.y - top) + (p.z - zf)) * 0.7071f, m = 9.0f; if (p.x < -0.10f || p.x > 0.20f || e < -0.02f) return m;
	for (int i = 0; i < 38; i++) { float at = -0.070f + 0.235f * std::pow((i + 0.8f * rnd1(i, 741)) / 38.0f, 0.75f), deep = 0.0055f + 0.0125f * sqr(rnd1(i, 742)), lean = 0.55f * (rnd1(i, 743) - 0.5f), u = std::fabs((p.x - at) + lean * (p.y - top)); m = std::fmin(m, std::fmax(u - 0.0007f - 0.19f * std::fmax(e + deep, 0.0f), -(e + deep))); }
	return m;
}
static hit log_(v3 p) {
	hit h; h.id = 5; h.L = 0.555f; h.W = 0.110f; h.tone = 0.98f; h.deep = 1.05f; float x = p.x, R = RAD(x), z = p.z - zmid(x), cy = TOP + 0.018f, y = p.y - cy;
	h.t = x; h.a = z; h.b = y * 0.9f + PITH;
	float far = std::fmax(std::sqrt(y * y + z * z) - R - 0.01f, std::fabs(x) - 0.57f); if (far > 0.06f) { h.d = far - 0.01f; return h; }
	float seat = std::exp(-sqr((x + 0.330f) / 0.150f)), th = std::atan2(z, -y);                                                                               // 骑着坐的那截：面塌一点，两边让大腿磨圆
	float top = TOP + 0.003f * gn(V(x * 3.0f, 0.5f, z * 6.0f), 732) - seat * (0.009f + 0.55f * z * z * 6.0f); h.worn = sat(1.25f * seat) * step01(-0.045f, -0.010f, p.y - TOP);
	float plates = 0.0f; if (std::fabs(th) < 1.25f) { cell w = worley(V(x * 9.0f, th * 6.5f, 0.5f), 733); plates = step01(0.03f, 0.16f, w.f2 - w.f1) * step01(1.25f, 1.05f, std::fabs(th)) * step01(-0.10f, 0.18f, gn(V(x * 4.0f, th * 1.5f, 2.5f), 734)); }          // 底下还挂着几片树皮
	float d = std::sqrt(y * y + z * z) - R - 0.0080f * plates + 0.0030f * gn(V(x * 5.0f, th * 2.0f, 6.5f), 735); h.a = z; if (plates > 0.4f) h.worn = 0;
	d = smax(d, p.y - top, mix(0.0070f, 0.0200f, sat(seat * 1.3f)));
	d = smax(d, std::fmax(x - X1 + 0.05f * z + 0.004f * gn(V(z * 14.0f, y * 14.0f, 1.5f), 736), X0 - x + 0.10f * z + 0.005f * gn(V(z * 14.0f, y * 14.0f, 4.5f), 737)), 0.0060f);
	float zf = std::sqrt(std::fmax(R * R - sqr(top - cy), 0.0f)) + zmid(x); d = smax(d, -cuts(p, top, zf), 0.0004f);
	h.d = d * 0.88f; return h;
}
struct post { v3 a, b; float ra, rb; int id, n; };
static const post LEG[] = {{V(0.325f, TOP - 0.02f, 0.044f), V(0.425f, -0.06f, 0.200f), 0.0300f, 0.0255f, 21, 6}, {V(0.310f, TOP - 0.02f, -0.046f), V(0.385f, -0.06f, -0.205f), 0.0310f, 0.0250f, 22, 5}, {V(-0.360f, TOP - 0.02f, 0.004f), V(-0.505f, -0.06f, 0.030f), 0.0330f, 0.0265f, 23, 6}};
static hit leg_(v3 p, const post& k) {                                  // 斧子劈出来的：五六个面，越往下越细
	hit h; h.id = k.id; h.deep = 0.9f; h.tone = 0.86f; v3 ax = k.b - k.a; float L = len(ax); ax = ax * (1.0f / L); v3 e = p - k.a; float t = dot(e, ax); v3 x = norm(cross(ax, V(0, 0, 1))), z = cross(ax, x); float a = dot(e, x), b = dot(e, z), r = mix(k.ra, k.rb, sat(t / L)), d = -9.0f;
	h.t = t - L * 0.5f; h.a = a; h.b = b; h.L = L * 0.5f; h.W = r;
	for (int i = 0; i < k.n; i++) { float g = i * 6.2831853f / k.n + 0.35f * (rnd1(k.id * 9 + i, 744) - 0.5f) + k.id; d = std::fmax(d, a * std::cos(g) + b * std::sin(g) - r * (0.90f + 0.12f * rnd1(k.id * 9 + i, 745) + 0.07f * gn(V(t * 7.0f, i * 3.0f, k.id), 746))); }
	h.d = std::fmax(d, std::fmax(-t, t - L)) * 0.92f; return h;
}
// 磨刀石：一长条砂石，当中磨凹了，两头还是原来那么厚
static const v3 SC = V(0.330f, TOP + 0.0405f, 0.004f); static const float SR = 0.045f;      // 往外头斜一点，水往外流
static const v3 SH = V(0.178f, 0.0420f, 0.0470f);
static float dish(float x) { float u = (x + 0.012f) / 0.150f; return 0.0345f * std::exp(-std::pow(std::fabs(u), 2.6f)); }
static hit stone_(v3 p) {
	hit h; h.mat = OWN; h.id = 1; v3 q = into(p - SC, 0.030f, 0.0f, -SR); h.t = q.x; h.a = q.z; h.b = q.y; float far = brick(q, SH, 0.0f); if (far > 0.05f) { h.d = far - 0.01f; return h; }
	float top = SH.y - dish(q.x) * (1.0f - 0.10f * sqr(q.z / SH.z)) - 0.10f * std::fabs(q.z) * dish(q.x) / 0.030f * 0.35f, d = smax(brick(q, SH, 0.0055f), q.y - top, 0.0030f);
	h.b = q.y - top; h.L = dish(q.x) / 0.0345f; d = smax(d, -(len(V((q.x - 0.186f), (q.y - 0.046f), (q.z - 0.050f) * 0.8f)) - 0.030f + 0.004f * gn(q * 90.0f, 747)), 0.0015f); d += 0.0016f * step01(0.02f, 0.0f, h.L) * chips(q, 0.05f, 748); h.d = d * 0.92f; return h;
}
static const plank CLEAT[] = {{V(0.527f, TOP + 0.0150f, 0.006f), V(0.080f, 0.0170f, 0.0150f), 1.5707963f, 0, 0, 31, true, 0.004f}, {V(0.080f, TOP + 0.0140f, 0.004f), V(0.084f, 0.0160f, 0.0165f), 1.5707963f + 0.04f, 0, 0, 32, true, 0.004f}};
static hit wedge_(v3 p) {                                               // 木楔子：从侧面敲进去的，露在外头的那头敲毛了
	hit h; h.id = 33; h.tone = 1.25f; h.deep = 0.6f; v3 q = into(p - V(0.1250f, TOP + 0.0230f, 0.020f), 1.5707963f - 0.05f, 0.0f, 0.0f); h.t = q.x; h.a = q.y; h.b = q.z; h.L = 0.10f; h.W = 0.4f;
	float w = mix(0.0250f, 0.0090f, sat((q.x + 0.105f) / 0.21f)); h.d = smax(smax(std::fabs(q.z) - w, std::fabs(q.y) - 0.0200f, 0.002f), std::fabs(q.x) - 0.105f + 0.0040f * gn(V(q.y * 130.0f, q.z * 130.0f, 0.5f), 749), 0.002f) * 0.9f; return h;
}
// 铁罐：口沿卷过一圈，瘪了一块，铁丝提把，绳挂在钉子上
static const v3 CAN = V(0.640f, 0.196f, 0.052f);
static hit can_(v3 p) {
	v3 q = into(p - CAN, 0.4f, 0.10f, 0.13f); float y = q.y, r = std::sqrt(q.x * q.x + q.z * q.z), R = 0.0530f + 0.0035f * y / 0.06f - 0.0130f * std::exp(-sqr((std::atan2(q.z, q.x) - 1.2f) / 0.55f) - sqr((y + 0.010f) / 0.035f));
	float wall = std::fmax(std::fabs(r - R) - 0.0022f, std::fabs(y) - 0.0560f), rim = std::sqrt(sqr(r - R) + sqr(y - 0.0560f)) - 0.0042f, foot = std::sqrt(sqr(r - R) + sqr(y + 0.0545f)) - 0.0036f, base_ = std::fmax(r - R, std::fabs(y + 0.0140f) - 0.0420f), band = std::sqrt(sqr(r - R - 0.0006f) + sqr(y - 0.0230f)) - 0.0026f;
	return iron(std::fmin(std::fmin(std::fmin(wall, rim), std::fmin(foot, base_)), band) * 0.9f, q, 41, 0.1f);
}
static v3 from_can(v3 q) { float c = std::cos(0.13f), n = std::sin(0.13f); v3 a = V(c * q.x - n * q.y, n * q.x + c * q.y, q.z); c = std::cos(0.10f); n = std::sin(0.10f); a = V(a.x, c * a.y - n * a.z, n * a.y + c * a.z); return roty(a, -0.4f) + CAN; }
static const strand WIRE = lay({from_can(V(-0.060f, 0.036f, 0)), from_can(V(-0.0620f, 0.056f, 0)), from_can(V(-0.050f, 0.090f, 0)), from_can(V(-0.018f, 0.116f, 0)), from_can(V(0.010f, 0.118f, 0)), from_can(V(0.046f, 0.094f, 0)), from_can(V(0.0620f, 0.058f, 0)), from_can(V(0.060f, 0.036f, 0))}, 0.0028f, 42);
static const v3 HOOK = V(0.610f, 0.392f, 0.034f), GRAB = from_can(V(-0.004f, 0.1185f, 0));
static const strand SLING = lay({HOOK + V(-0.004f, 0.0050f, -0.007f), HOOK + V(-0.006f, 0.0085f, 0.001f), HOOK + V(-0.003f, 0.0040f, 0.009f), mix(HOOK, GRAB, 0.35f) + V(0.004f, 0, 0.007f), mix(HOOK, GRAB, 0.8f) + V(0.002f, 0, 0.004f), GRAB + V(0.0f, -0.0060f, 0.005f), GRAB + V(0.0f, -0.0075f, -0.004f), mix(HOOK, GRAB, 0.75f) + V(-0.003f, 0, -0.005f), mix(HOOK, GRAB, 0.3f) + V(-0.004f, 0, -0.007f)}, 0.0042f, 43, 0.9f, 0, true);
static const strand KNOT = trefoil(mix(HOOK, GRAB, 0.60f) + V(0.004f, 0, 0.008f), V(0.3f, 0, 1), V(0, 1, 0), 0.0110f, 0.0042f, 44, 0.9f);
static const bool SWEPT = (THIN.push_back(thread(WIRE, 0.0018f)), THIN.push_back(thread(SLING, 0.0020f)), true);
static void build(v3 p, hit& h) {
	put(h, log_(p)); put(h, stone_(p));
	for (const post& k : LEG) { hit t = leg_(p, k); put(h, t); }
	for (const plank& k : CLEAT) put(h, board(p, k)); put(h, wedge_(p));
	for (float z : {-0.045f, 0.052f}) { put(h, nail(p, V(0.527f, TOP + 0.0335f, z), V(0, 1, 0), 0.0065f, 51)); put(h, nail(p, V(0.080f, TOP + 0.0315f, z), V(0, 1, 0), 0.0065f, 52)); }
	{ float s, d = seg(p, V(0.545f, 0.398f, 0.030f), V(0.618f, 0.391f, 0.034f), 0.0052f, 0.0048f, &s); d = std::fmin(d, seg(p, V(0.618f, 0.391f, 0.034f), V(0.622f, 0.405f, 0.034f), 0.0048f, 0.0046f)); put(h, iron(d, p, 45, 0.5f)); }                // 大钉子，头上敲弯了一点
	put(h, can_(p)); if (!NO_THIN) { hit t = rope(p, WIRE); hit w = iron(t.d, p, 42, 0.4f); put(h, w); put(h, rope(p, SLING)); } put(h, rope(p, KNOT));
	{ v3 q = p - V(-0.360f, TOP, 0.004f); float r = std::sqrt(sqr(q.x) + sqr(q.z)); hit t; t.id = 24; t.t = q.x; t.a = q.z; t.b = q.y; t.W = 0.5f; t.deep = 0.6f; t.tone = 0.7f; t.d = smax(smax(r - 0.0215f, std::fabs(q.y + 0.0110f) - 0.0040f, 0.0015f), 0.0011f - std::fabs(q.x + 0.15f * q.z), 0.0008f); put(h, t); }      // 腿上的榫头从面上透出来，当中劈开打了楔
	if (p.y < 0.10f) for (const post& k : LEG) { v3 f = mix(k.a, k.b, 0.90f); float o = std::sqrt(sqr(p.x - f.x) + sqr(p.z - f.z)) - 0.026f; if (o < 0.12f) put(h, silt(p, std::fmax(o, -0.02f), 0.020f, 0.055f, 95 + k.id - 21)); }
	{ v3 f = mix(LEG[0].a, LEG[0].b, 0.80f), ax = norm(LEG[0].b - LEG[0].a), e = p - f; float t = dot(e, ax), r = len(e - ax * t); if (std::fabs(t) < 0.05f && r < 0.07f) put(h, iron(smax(std::fabs(r - 0.0275f) - 0.0032f, std::fabs(t + 0.02f * (dot(e, V(1, 0, 0)))) - 0.0110f, 0.0012f), V(t, r, 0), 46, 0.15f)); }                     // 前腿箍过一道铁
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float own_in(v3 p, const hit& q) {                              // 砂石：磨过的地方滑，两头还留着凿印
	float raw = 1.0f - sat(q.L * 1.6f) * step01(-0.012f, -0.003f, q.b); return raw * (0.0012f * std::fabs(gn(V(q.t * 60.0f, q.a * 30.0f, q.b * 60.0f), 751)) + 0.0008f * gn(p * 150.0f, 752)) + 0.00025f * gn(p * 420.0f, 753) + (1.0f - raw) * 0.0004f * step01(0.35f, 0.6f, gn(V(q.t * 9.0f, q.a * 260.0f, 0.5f), 754));
}
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	float used = sat(q.L * 1.6f) * step01(-0.014f, -0.004f, q.b), mudded = step01(-0.05f, 0.30f, gn(V(q.t * 22.0f, q.a * 40.0f, 0.5f), 755) + 0.35f * used - 0.10f); a = V(1.0f, 0.99f, 0.95f) * (0.30f * (1.0f + 0.14f * fbm(p * 30.0f, 3, 756) + 0.10f * gn(p * 260.0f, 757)) * (1.0f + 0.4f * edge) * mix(1.0f, 0.4f, cave));
	a = mix(a, V(0.085f, 0.086f, 0.086f) * (1.0f + 0.3f * gn(p * 60.0f, 758)), 0.78f * mudded * mix(0.45f, 1.0f, used)); rough = mix(0.80f, mix(0.42f, 0.24f, mudded), used); damp = mix(0.25f, 0.85f, used);
}
static float slurry(v3 p) {                                             // 黑浆往下淌：石头底下、右头断面、棱上
	float run = 0; for (int i = 0; i < 9; i++) { float at = 0.17f + 0.045f * i + 0.02f * (rnd1(i, 761) - 0.5f), low = TOP - 0.03f - 0.16f * rnd1(i, 762), w = 0.0055f + 0.009f * rnd1(i, 763); run = std::fmax(run, bell(p.x - at - 0.008f * gn(V(p.y * 14.0f, i, 0), 764), w) * step01(low - 0.02f, low + 0.03f, p.y)); }
	return sat(std::fmax(run * step01(0.0f, 0.05f, p.z), step01(0.545f, 0.556f, p.x) * step01(-0.15f, 0.35f, gn(V(p.z * 26.0f, p.y * 5.0f, 0.5f), 765) + 0.3f)) + 0.9f * step01(0.05f, 0.0f, std::fabs(p.y - TOP)) * step01(0.13f, 0.18f, p.x + 0.02f * gn(p * 30.0f, 766)));
}
static float soak(v3 p) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat == WOOD && q.id == 5) {
		float s = slurry(p); c.alb = mix(c.alb, V(0.060f, 0.060f, 0.060f) * (1.0f + 0.5f * gn(p * 80.0f, 767)), 0.80f * s); c.rough = mix(c.rough, 0.45f, 0.6f * s); c.damp = std::fmax(c.damp, 0.5f * s);
		float cy = TOP + 0.018f, z = p.z - zmid(p.x), y = p.y - cy, out = std::sqrt(y * y + z * z) - RAD(p.x); if (y < -0.03f) { float bark = step01(0.0020f, 0.0060f, out + 0.002f); c.alb = mix(c.alb, V(0.085f, 0.078f, 0.068f) * (1.0f + 0.5f * gn(p * V(20, 60, 60), 768)), 0.85f * bark); c.rough = mix(c.rough, 0.93f, bark); }
		if (p.x > -0.09f && p.x < 0.18f && p.z > 0.09f && p.y > TOP - 0.02f) c.alb = c.alb * mix(1.0f, 1.35f, step01(0.004f, 0.0f, std::fabs(cuts(p, TOP, std::sqrt(sqr(RAD(p.x)) - sqr(0.018f)) + zmid(p.x)))));      // 口子两边翻出来的新茬
	}
	if (q.mat == IRON && q.id == 41) { float in = step01(0.0f, -0.003f, std::sqrt(q.t * q.t + q.b * q.b) - 0.050f) * step01(0.020f, 0.032f, q.a); c.alb = c.alb * mix(1.0f, 0.12f, in); c.rough = mix(c.rough, 0.25f, in); }
}
#include "goods_end.hpp"
