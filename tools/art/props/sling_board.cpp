// 修栈道的人坐的吊板：一根绳从上头垂下来，到头顶上分成两股，兜着一块坐歪了的板。家伙袋坠在低的那头，插着一把锤。人不在，风里慢慢转。
// 原点在绳子咬住的那一点，板子在底下两米多。会转，由 stage/sling.gd 转整件；上头咬着绳的铁钉另是一件（sling_pin.cpp）。
#define FLOOR_Y -9.0f
#include "core.hpp"
static const box BOX{V(-0.56f, -3.16f, -0.36f), V(0.66f, 0.06f, 0.38f)};
static const float CELL = 0.0060f, LOW = -0.001f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"

static const v3 KNOT = V(0.0f, -1.460f, 0.0f), MID = V(-0.118f, -2.440f, 0.0f);
static const float TILT = -0.255f, DIP = 0.310f, XL = -0.285f, XR = 0.205f;          // 右头低；家伙袋挂在朝人这道边上，把这道边坠下去一点，所以看得见板面；两股绳兜在哪儿，右边那股靠里，外头留一截挂袋子
static const v3 UP_ = V(-std::sin(TILT), std::cos(TILT), 0), BX = V(std::cos(TILT), std::sin(TILT), 0), BY = UP_ * std::cos(DIP) + V(0, 0, std::sin(DIP)), BZ = V(0, 0, std::cos(DIP)) - UP_ * std::sin(DIP);
static v3 on(float x, float y, float z) { return MID + BX * x + BY * y + BZ * z; }
static hit seat_(v3 p) {                                              // 板：两头各锯一对豁口卡绳子，当中坐出一个窝
	v3 e = p - MID; float x = dot(e, BX), y = dot(e, BY), z = dot(e, BZ); hit h = board(V(x, y, z), {V(0, 0, 0), V(0.330f, 0.0190f, 0.112f), 0, 0, 0, 31, true, 0.0060f}); if (h.d > 0.05f) return h;
	h.d += 0.0090f * bell(x + 0.02f, 0.120f) * step01(-0.004f, 0.012f, y); for (float s : {XL, XR}) h.d = smax(h.d, 0.0135f - std::sqrt(sqr(x - s) + sqr(std::fmax(0.112f - std::fabs(z) - 0.010f, 0.0f))), 0.004f); return h;
}
static const v3 NAIL = on(0.292f, 0.004f, 0.128f), BAG = V(NAIL.x + 0.006f, NAIL.y - 0.318f, NAIL.z - 0.006f); static const float HX = 0.054f;      // 挂袋子的钉；袋子正中；提绳缝在离正中多远
static std::vector<strand> ropes() {
	const float r = 0.0118f, w = 0.031f; std::vector<strand> k; k.push_back(lay({V(0, 0.03f, 0), V(0.004f, -0.50f, 0.003f), V(-0.003f, -1.00f, -0.002f), KNOT + V(0, 0.03f, 0)}, 0.0142f, 61, 1.15f));
	for (float s : {-1.0f, 1.0f}) {                                      // 每一股到了板头，从一边豁口兜到底下、另一边出来，再绕回自己身上
		float x = s < 0 ? XL : XR; v3 J = mix(KNOT, on(x, 0, 0), s < 0 ? 0.66f : 0.70f); int id = s < 0 ? 62 : 72;
		k.push_back(lay({KNOT + V(s * 0.010f, -0.02f, 0), mix(KNOT, J, 0.5f) + V(s * 0.004f, 0, 0), J}, r, id, 1.15f)); k.push_back(lay({J + V(0, 0.02f, 0.004f), J + V(s * 0.003f, -0.03f, 0.020f), mix(J, on(x, w, 0.118f), 0.5f) + V(0, 0, 0.010f), on(x, w, 0.118f), on(x, -w, 0.112f), on(x, -w - 0.002f, 0.0f), on(x, -w, -0.112f), on(x, w, -0.118f), mix(J, on(x, w, -0.118f), 0.5f) - V(0, 0, 0.010f), J + V(s * 0.003f, -0.03f, -0.020f), J + V(0, 0.02f, -0.004f)}, r, id + 1, 1.15f));
		k.push_back(trefoil(J, V(0, 0, 1), V(0, 1, 0), 0.023f, 0.0100f, id + 2, 1.15f, 0.8f, 0.3f * s)); k.push_back(lay({J + V(s * 0.012f, 0, 0.012f), J + V(s * 0.040f, -0.030f, 0.020f), J + V(s * 0.052f, -0.110f, 0.022f), J + V(s * 0.048f, -0.170f - 0.05f * (s < 0), 0.020f)}, 0.0100f, id + 3, 1.15f, 1.0f));
	}
	k.push_back(trefoil(KNOT, V(0, 0, 1), V(0, 1, 0), 0.030f, 0.0125f, 81, 1.15f, 0.8f, 0.2f));
	// 袋子的两根提绳：都套在板边一根敲弯了的钉子上
	for (float g : {-1.0f, 1.0f}) { v3 a = BAG + V(-HX, 0.112f, g > 0 ? 0.046f : -0.030f), b = BAG + V(HX, 0.112f, g > 0 ? 0.046f : -0.030f), t = NAIL + V(0, 0.013f, g * 0.006f); k.push_back(lay({a - V(0, 0.026f, 0), a, mix(a, t, 0.5f) + V(-0.003f, 0, g * 0.004f), t + V(-0.010f, -0.006f, 0), t, t + V(0.010f, -0.006f, 0), mix(b, t, 0.5f) + V(0.003f, 0, g * 0.004f), b, b - V(0, 0.026f, 0)}, 0.0080f, g > 0 ? 82 : 83, 1.1f)); }
	return k;
}
static const std::vector<strand> TIE = ropes();
// 家伙袋：厚油布缝的，口上一圈卷边，两边让提绳吊着，当中塌下去；从缝提绳的地方往下散出一道道褶，家伙从里头顶出几个包；锤子从右边歪着插出来
static hit bag(v3 p) {
	hit h; h.mat = CLOTH; h.id = 90; h.tone = 0.55f; v3 q = p - BAG; float far = len(q); if (far > 0.36f) { h.d = far - 0.32f; return h; } q.x += 0.05f * (q.y - 0.15f); float u = sat((q.y + 0.165f) / 0.315f), rx = mix(0.098f, 0.088f, u) + 0.027f * bell(u - 0.20f, 0.27f), rz = mix(0.060f, 0.034f, u) + 0.026f * bell(u - 0.20f, 0.27f);
	float k = 1.0f + 0.06f * gn(V(q.x * 9.0f, q.y * 9.0f, q.z * 9.0f), 967), n = std::pow(std::pow(std::fabs(q.x) / (rx * k), 2.6f) + std::pow(std::fabs(q.z) / (rz * k), 2.6f), 1.0f / 2.6f), d = (n - 1.0f) * rz; h.t = q.x; h.a = q.y; h.b = q.z;
	if (std::fabs(d) < 0.05f) {
		float fold = 0; static const float TH[] = {-0.62f, -0.24f, 0.10f, 0.46f}, AM[] = {0.8f, 1.0f, 0.55f, 0.9f};
		for (float s : {-1.0f, 1.0f}) { float dx = q.x - s * HX, dy = 0.118f - q.y, r = std::sqrt(dx * dx + dy * dy); if (dy < 0) continue; float an = std::atan2(s * dx, dy) + 0.10f * gn(V(r * 16.0f, s, q.z > 0), 981); for (int j = 0; j < 4; j++) fold += AM[j] * bell(an - TH[j] - 0.05f * s, 0.075f) * step01(0.010f, 0.045f, r) * step01(0.250f, 0.080f + 0.03f * j, r); }
		float pull = bell(q.y + 0.128f + 0.10f * sqr(q.x) / 0.1f, 0.0075f) * 0.7f + bell(q.y + 0.104f - 0.030f * q.x / 0.1f, 0.0060f) * step01(-0.02f, 0.05f, q.x);                                     // 肚子底下坠出来的两道横褶
		d -= 0.0068f * fold + 0.0042f * pull + 0.0110f * bell(std::sqrt(sqr(q.x + 0.052f) + sqr(q.y + 0.070f)), 0.024f) + 0.0085f * bell(std::fabs(q.x * 0.9f + q.y * 0.42f - 0.030f), 0.0085f) * bell(q.y + 0.055f, 0.050f);        // 楔子顶出来一个角，凿子顶出来一道棱
	}
	float mouth = 0.148f - 0.026f * bell(q.x, 0.030f) - 0.034f * step01(0.054f, 0.096f, std::fabs(q.x)) + 0.012f * step01(0.012f, -0.012f, q.z), rim = q.y - mouth;
	float solid = smax(d, -q.y - 0.165f - 0.010f * gn(V(q.x * 12.0f, 0.5f, q.z * 12.0f), 968), 0.045f), hollow = smax(d + 0.008f, -q.y - 0.02f, 0.02f); h.d = smax(smax(solid, rim, 0.004f), -hollow, 0.004f) * 0.75f; h.d = smin(h.d, (std::sqrt(sqr(d - 0.001f) + sqr(rim + 0.009f)) - 0.0080f) * 0.85f, 0.004f); return h;
}
static const v3 HA = BAG + V(0.004f, -0.070f, -0.004f), HB = BAG + V(0.146f, 0.346f, 0.020f);
static const strand SPIKE[] = {lay({BAG + V(-0.040f, 0.0f, -0.006f), BAG + V(-0.054f, 0.140f, -0.004f), BAG + V(-0.066f, 0.236f, -0.002f)}, 0.0080f, 43), lay({BAG + V(-0.020f, 0.0f, 0.006f), BAG + V(-0.026f, 0.140f, 0.008f), BAG + V(-0.024f, 0.206f, 0.010f)}, 0.0080f, 44), lay({on(0.292f, 0.0f, 0.086f), on(0.292f, 0.002f, 0.124f), on(0.292f, 0.008f, 0.142f), on(0.292f, 0.030f, 0.150f)}, 0.0062f, 45)};
static void tools(v3 p, hit& h) {
	hit g = stick(p, HA, HB, 0.0140f, 0.0125f, 41, 1.0f); g.deep = 0.4f; g.worn = 0.6f; put(h, g); v3 u = norm(HB - HA), x = norm(cross(u, V(0.25f, 0, 1))), z = cross(x, u), e = p - (HB - u * 0.012f); float a = dot(e, x), b = dot(e, u), c = dot(e, z);
	float d = brick(V(a, b, c), V(0.066f, 0.0205f - 0.006f * step01(0.0f, 0.066f, a), 0.0205f), 0.006f); put(h, iron(d * 0.9f, V(a, b, c), 42, 0.6f * step01(0.050f, 0.064f, std::fabs(a))));
	put(h, iron(rope(p, SPIKE[0]).d, p, 43, 0.2f)); put(h, iron(rope(p, SPIKE[1]).d, p, 44, 0.2f)); put(h, iron(rope(p, SPIKE[2]).d, p, 45, 0.5f));               // 两根没用上的长铁钉，一根挂袋子的弯钉
}
static void build(v3 p, hit& h) {
	if (p.y < -2.10f) { put(h, seat_(p)); put(h, bag(p)); tools(p, h); } for (const strand& k : TIE) put(h, rope(p, k));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.id == 31) {                                                        // 坐板：当中坐得又光又深，朝人那道边上一溜锯口、斧子印，还有滴下来的松脂
		v3 e = p - MID; float x = dot(e, BX), y = dot(e, BY), z = dot(e, BZ), top = step01(0.3f, 0.8f, dot(n, BY)), sit = top * step01(0.240f, 0.120f, std::fabs(x + 0.02f)) * step01(0.115f, 0.070f, std::fabs(z)); c.alb = mix(c.alb, c.alb * 0.66f, sit); c.rough = mix(c.rough, 0.36f, 0.85f * sit); (void)y;
		float cut = 0; for (int i = 0; i < 9; i++) { float a = -0.24f + 0.48f * rnd1(i, 971), t = 0.35f * (rnd1(i, 972) - 0.5f), l = 0.018f + 0.030f * rnd1(i, 973); cut = std::fmax(cut, bell((x - a) - t * (z - 0.112f), 0.0014f) * step01(0.112f - l, 0.112f - l + 0.004f, z)); } c.alb = mix(c.alb, V(0.030f, 0.028f, 0.026f), 0.75f * cut * std::fmax(top, step01(0.4f, 0.8f, dot(n, BZ))));
		cell w = worley(V(x * 26.0f, 0.5f, z * 26.0f), 974); float drip = top * step01(0.24f, 0.18f, w.f1) * (rnd(w.id) < 0.20f ? 1.0f : 0.0f); c.alb = mix(c.alb, V(0.036f, 0.030f, 0.024f), 0.85f * drip); c.rough = mix(c.rough, 0.24f, drip);
	}
	if (q.id == 90) {                                                        // 家伙袋：油布，底下三分之一潮得发黑；竖着一道缝，补过一块；口上那圈卷边是皮的
		float y = q.a, x = q.t, front = step01(0.2f, 0.6f, n.z); float wet = step01(-0.050f, -0.115f, y + 0.020f * gn(p * 14.0f, 975)); c.alb = c.alb * mix(1.0f, 0.55f, wet); c.rough = mix(c.rough, 0.58f, 0.6f * wet);
		float seam = std::fmax(bell(x + 0.002f, 0.0014f), step01(0.0045f, 0.0025f, std::fabs(x + 0.002f - 0.005f)) * step01(0.0f, 0.6f, std::sin(y * 900.0f))) * front * step01(0.10f, 0.08f, y); c.alb = mix(c.alb, c.alb * 0.45f, 0.8f * seam);
		float px = 0.990f * (x - 0.052f) + 0.139f * (y + 0.066f), py = 0.990f * (y + 0.066f) - 0.139f * (x - 0.052f), in = std::fmax(std::fabs(px) - 0.025f, std::fabs(py) - 0.031f) + 0.0014f * gn(p * 70.0f, 976); c.alb = mix(c.alb, c.alb * 1.40f, front * step01(0.001f, -0.001f, in)); float st = step01(0.0030f, 0.0016f, std::fabs(in + 0.004f)) * step01(0.1f, 0.5f, std::sin((px + py) * 780.0f)); c.alb = mix(c.alb, c.alb * 0.30f, front * std::fmax(0.7f * bell(in, 0.0012f), st));      // 补的一块，针脚一针针的
		for (float g : {-1.0f, 1.0f}) { float tx = x - g * HX, ty = y - 0.092f, in2 = std::fmax(std::fabs(tx) - 0.0165f, std::fabs(ty) - 0.024f) + 0.0010f * gn(p * 80.0f, 977), x2 = std::fmin(std::fabs(tx - ty * 0.60f), std::fabs(tx + ty * 0.60f)); c.alb = mix(c.alb, V(0.066f, 0.052f, 0.040f), 0.90f * step01(0.0008f, -0.0008f, in2)); c.rough = mix(c.rough, 0.50f, step01(0.0008f, -0.0008f, in2)); c.alb = mix(c.alb, V(0.300f, 0.280f, 0.240f), 0.75f * step01(0.0022f, 0.0012f, x2) * step01(-0.004f, -0.006f, in2) * step01(0.0f, 0.4f, std::sin(ty * 1100.0f))); }      // 缝提绳的两块皮子，打叉缝的
		float mouth = 0.148f - 0.026f * bell(x, 0.030f) - 0.034f * step01(0.054f, 0.096f, std::fabs(x)) + 0.012f * step01(0.012f, -0.012f, q.b); c.alb = mix(c.alb, V(0.120f, 0.104f, 0.086f) * (1.0f + 0.4f * gn(p * 60.0f, 977)), 0.80f * step01(-0.020f, -0.014f, y - mouth));
	}
	if (q.id == 41) { float s = step01(-0.10f, 0.05f, dot(p - mix(HA, HB, 0.5f), norm(HB - HA))); c.alb = mix(c.alb, c.alb * 0.58f, 0.6f * (1.0f - s)); c.rough = mix(c.rough, 0.40f, 0.6f); }
}
#include "goods_end.hpp"
