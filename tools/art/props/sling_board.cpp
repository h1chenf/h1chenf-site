// 修栈道的人坐的吊板：一根绳从上头垂下来，到头顶上分成两股，兜着一块坐歪了的板。家伙袋坠在低的那头，插着一把锤。人不在，风里慢慢转。
// 原点在绳子咬住的那一点，板子在底下两米多。会转，由 stage/sling.gd 转整件；上头咬着绳的铁钉另是一件（sling_pin.cpp）。
#define FLOOR_Y -9.0f
#include "core.hpp"
static const box BOX{V(-0.56f, -3.16f, -0.36f), V(0.66f, 0.06f, 0.38f)};
static const float CELL = 0.0060f, LOW = -0.001f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"

static const v3 KNOT = V(0.0f, -1.460f, 0.0f), MID = V(-0.045f, -2.440f, 0.0f);
static const float TILT = -0.235f;                                    // 右头低
static const v3 BX = V(std::cos(TILT), std::sin(TILT), 0), BY = V(-std::sin(TILT), std::cos(TILT), 0), BZ = V(0, 0, 1);
static v3 on(float x, float y, float z) { return MID + BX * x + BY * y + BZ * z; }
static hit seat_(v3 p) {                                              // 板：两头各锯一对豁口卡绳子，当中坐出一个窝
	hit h = board(p, {MID, V(0.330f, 0.0190f, 0.112f), 0.0f, 0.0f, TILT, 31, true, 0.0060f}); if (h.d > 0.05f) return h; v3 e = p - MID; float x = dot(e, BX), y = dot(e, BY), z = e.z;
	h.d += 0.0090f * bell(x + 0.02f, 0.120f) * step01(-0.004f, 0.012f, y); for (float s : {-1.0f, 1.0f}) h.d = smax(h.d, 0.0135f - std::sqrt(sqr(x - s * 0.285f) + sqr(std::fmax(0.112f - std::fabs(z) - 0.010f, 0.0f))), 0.004f); return h;
}
static std::vector<strand> ropes() {
	const float r = 0.0118f, w = 0.031f; std::vector<strand> k; k.push_back(lay({V(0, 0.03f, 0), V(0.004f, -0.50f, 0.003f), V(-0.003f, -1.00f, -0.002f), KNOT + V(0, 0.03f, 0)}, 0.0142f, 61, 1.15f));
	for (float s : {-1.0f, 1.0f}) {                                      // 每一股到了板头，从一边豁口兜到底下、另一边出来，再绕回自己身上
		float x = s * 0.285f; v3 J = mix(KNOT, on(x, 0, 0), s < 0 ? 0.66f : 0.70f); int id = s < 0 ? 62 : 72;
		k.push_back(lay({KNOT + V(s * 0.010f, -0.02f, 0), mix(KNOT, J, 0.5f) + V(s * 0.004f, 0, 0), J}, r, id, 1.15f)); k.push_back(lay({J + V(0, 0.02f, 0.004f), J + V(s * 0.006f, -0.03f, 0.020f), on(x, 0.12f, 0.098f), on(x, w, 0.118f), on(x, -w, 0.112f), on(x, -w - 0.002f, 0.0f), on(x, -w, -0.112f), on(x, w, -0.118f), on(x, 0.12f, -0.098f), J + V(s * 0.006f, -0.03f, -0.020f), J + V(0, 0.02f, -0.004f)}, r, id + 1, 1.15f));
		k.push_back(trefoil(J, V(0, 0, 1), V(0, 1, 0), 0.023f, 0.0100f, id + 2, 1.15f, 0.8f, 0.3f * s)); k.push_back(lay({J + V(s * 0.012f, 0, 0.012f), J + V(s * 0.040f, -0.030f, 0.020f), J + V(s * 0.052f, -0.110f, 0.022f), J + V(s * 0.048f, -0.170f - 0.05f * (s < 0), 0.020f)}, 0.0100f, id + 3, 1.15f, 1.0f));
	}
	k.push_back(trefoil(KNOT, V(0, 0, 1), V(0, 1, 0), 0.030f, 0.0125f, 81, 1.15f, 0.8f, 0.2f));
	// 袋子的提绳：搭在低的那头，绕过板子
	k.push_back(lay({V(0.236f, -2.640f, 0.050f), on(0.225f, 0.024f, 0.118f), on(0.225f, 0.030f, 0.060f), on(0.230f, 0.028f, -0.070f), on(0.232f, -0.010f, -0.122f), V(0.240f, -2.650f, -0.052f)}, 0.0092f, 82, 1.1f)); k.push_back(lay({V(0.330f, -2.650f, 0.046f), on(0.318f, 0.024f, 0.116f), on(0.318f, 0.030f, 0.050f), on(0.316f, 0.028f, -0.070f), on(0.318f, -0.010f, -0.122f), V(0.336f, -2.655f, -0.046f)}, 0.0092f, 83, 1.1f));
	return k;
}
static const std::vector<strand> TIE = ropes();
// 家伙袋：厚油布缝的，口上一圈卷边，底下坠得鼓；锤子从右边歪着插出来
static const v3 BAG = V(0.284f, -2.800f, 0.0f);
static hit bag(v3 p) {
	hit h; h.mat = CLOTH; h.id = 90; h.tone = 0.55f; v3 q = p - BAG; float far = len(q); if (far > 0.34f) { h.d = far - 0.30f; return h; } q.x -= 0.10f * q.y; float u = sat((q.y + 0.165f) / 0.320f), rx = mix(0.108f, 0.098f, u) + 0.022f * bell(u - 0.20f, 0.30f), rz = mix(0.074f, 0.050f, u) + 0.018f * bell(u - 0.18f, 0.30f);
	float k = 1.0f + 0.07f * gn(V(q.x * 9.0f, q.y * 9.0f, q.z * 9.0f), 967), n = std::pow(std::pow(std::fabs(q.x) / (rx * k), 2.6f) + std::pow(std::fabs(q.z) / (rz * k), 2.6f), 1.0f / 2.6f), d = (n - 1.0f) * rz; h.t = q.x; h.a = q.y; h.b = q.z;
	float solid = smax(d, -q.y - 0.165f - 0.010f * gn(V(q.x * 12.0f, 0.5f, q.z * 12.0f), 968), 0.045f), rim = q.y - 0.150f + 0.020f * std::cos(q.x * 14.0f), hollow = smax(d + 0.008f, -q.y - 0.02f, 0.02f); h.d = smax(smax(solid, rim, 0.004f), -hollow, 0.004f) * 0.8f; h.d = smin(h.d, std::sqrt(sqr(d - 0.001f) + sqr(rim + 0.010f)) - 0.0085f, 0.004f); return h;
}
static const v3 HA = V(0.300f, -2.860f, 0.010f), HB = V(0.424f, -2.486f, 0.030f);
static const strand SPIKE[] = {lay({V(0.236f, -2.800f, -0.014f), V(0.226f, -2.660f, -0.012f), V(0.216f, -2.572f, -0.010f)}, 0.0080f, 43), lay({V(0.262f, -2.800f, 0.006f), V(0.258f, -2.660f, 0.010f), V(0.262f, -2.596f, 0.012f)}, 0.0080f, 44)};
static void tools(v3 p, hit& h) {
	hit g = stick(p, HA, HB, 0.0140f, 0.0125f, 41, 1.0f); g.deep = 0.4f; g.worn = 0.6f; put(h, g); v3 u = norm(HB - HA), x = norm(cross(u, V(0.25f, 0, 1))), z = cross(x, u), e = p - (HB - u * 0.012f); float a = dot(e, x), b = dot(e, u), c = dot(e, z);
	float d = brick(V(a, b, c), V(0.066f, 0.0205f - 0.006f * step01(0.0f, 0.066f, a), 0.0205f), 0.006f); put(h, iron(d * 0.9f, V(a, b, c), 42, 0.6f * step01(0.050f, 0.064f, std::fabs(a))));
	put(h, iron(rope(p, SPIKE[0]).d, p, 43, 0.2f)); put(h, iron(rope(p, SPIKE[1]).d, p, 44, 0.2f));                                                                                // 两根没用上的长铁钉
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
		v3 e = p - MID; float x = dot(e, BX), y = dot(e, BY), z = e.z, top = step01(0.3f, 0.8f, dot(n, BY)), sit = top * step01(0.240f, 0.120f, std::fabs(x + 0.02f)) * step01(0.115f, 0.070f, std::fabs(z)); c.alb = mix(c.alb, c.alb * 0.66f, sit); c.rough = mix(c.rough, 0.36f, 0.85f * sit); (void)y;
		float cut = 0; for (int i = 0; i < 9; i++) { float a = -0.24f + 0.48f * rnd1(i, 971), t = 0.35f * (rnd1(i, 972) - 0.5f), l = 0.018f + 0.030f * rnd1(i, 973); cut = std::fmax(cut, bell((x - a) - t * (z - 0.112f), 0.0014f) * step01(0.112f - l, 0.112f - l + 0.004f, z)); } c.alb = mix(c.alb, V(0.030f, 0.028f, 0.026f), 0.75f * cut * std::fmax(top, step01(0.4f, 0.8f, n.z)));
		cell w = worley(V(x * 26.0f, 0.5f, z * 26.0f), 974); float drip = top * step01(0.24f, 0.18f, w.f1) * (rnd(w.id) < 0.20f ? 1.0f : 0.0f); c.alb = mix(c.alb, V(0.036f, 0.030f, 0.024f), 0.85f * drip); c.rough = mix(c.rough, 0.24f, drip);
	}
	if (q.id == 90) {                                                        // 家伙袋：油布，底下三分之一潮得发黑；竖着一道缝，补过一块；口上那圈卷边是皮的
		float y = q.a, x = q.t, front = step01(0.2f, 0.6f, n.z); float wet = step01(-0.040f, -0.110f, y + 0.020f * gn(p * 14.0f, 975)); c.alb = c.alb * mix(1.0f, 0.50f, wet); c.rough = mix(c.rough, 0.58f, 0.6f * wet);
		float seam = std::fmax(bell(x + 0.052f, 0.0016f), step01(0.0045f, 0.0025f, std::fabs(x + 0.052f - 0.004f)) * step01(0.0f, 0.6f, std::sin(y * 900.0f))) * front; c.alb = mix(c.alb, c.alb * 0.40f, 0.8f * seam);
		float in = std::fmax(std::fabs(x - 0.030f) - 0.030f, std::fabs(y + 0.030f) - 0.036f) + 0.0016f * gn(p * 70.0f, 976); c.alb = mix(c.alb, c.alb * 1.45f, front * step01(0.001f, -0.001f, in)); c.alb = mix(c.alb, c.alb * 0.35f, front * bell(in, 0.0014f)); float rim = step01(0.118f, 0.132f, y + 0.020f * std::cos(x * 14.0f)); c.alb = mix(c.alb, V(0.070f, 0.062f, 0.052f) * (1.0f + 0.4f * gn(p * 60.0f, 977)), 0.85f * rim); c.rough = mix(c.rough, 0.50f, rim);
	}
	if (q.id == 41) { float s = step01(-0.10f, 0.05f, dot(p - mix(HA, HB, 0.5f), norm(HB - HA))); c.alb = mix(c.alb, c.alb * 0.58f, 0.6f * (1.0f - s)); c.rough = mix(c.rough, 0.40f, 0.6f); }
}
#include "goods_end.hpp"
