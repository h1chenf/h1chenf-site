// 三脚凳：一块厚墩子当面，三条腿撇着。右边那条腿早断了，换了一截带丫杈的树枝，绳子缠死在旧榫头上。凳面中间磨下去一个窝，边上烫了一个圈。
#include "core.hpp"
static const box BOX{V(-0.34f, -0.03f, -0.32f), V(0.36f, 0.52f, 0.34f)};
static const float CELL = 0.0034f, LOW = 0.09f;
#include "goods.hpp"
#include "rods.hpp"

static const float TOPY = 0.430f, TH = 0.058f;                       // 面多高，板多厚
static inline v3 tilt(v3 p) { return into(p - V(0, TOPY, 0), 0.35f, 0.030f, -0.055f); }
// 面：整块圆墩子锯的，不圆，缺一块边，一道裂从边上走到窝里
static hit seat(v3 p) {
	v3 q = tilt(p); hit h; h.mat = WOOD; h.id = 1; h.t = q.x; h.a = q.z; h.b = q.y; h.L = 0.19f; h.W = 0.17f; h.deep = 0.8f; h.tone = 1.0f;
	float th = std::atan2(q.z, q.x), rho = std::sqrt(q.x * q.x + q.z * q.z);
	float R = 0.176f + 0.010f * std::cos(2 * th + 0.8f) + 0.0060f * gn(V(std::cos(th) * 2.0f, 0.5f, std::sin(th) * 2.0f), 731) + 0.0025f * gn(V(std::cos(th) * 7.0f, 3.5f, std::sin(th) * 7.0f), 732);
	float bowl = 0.0170f * bell(std::sqrt(sqr(q.x + 0.018f) + sqr((q.z - 0.022f) * 1.15f)), 0.105f), top = q.y + bowl - 0.0012f * gn(V(q.x * 20.0f, 0.5f, q.z * 20.0f), 733);
	float rim = 0.013f + 0.006f * gn(V(std::cos(th) * 3.0f, 5.5f, std::sin(th) * 3.0f), 734);
	h.d = smax(rho - R - 0.010f * step01(0.0f, -TH, q.y), top, rim);
	h.d = smax(h.d, -q.y - TH + 0.010f * step01(0.10f, 0.18f, rho), 0.012f);
	// 缺的那块边，朝右前；劈下去的，断面顺着纹
	float cut_ = q.x * 0.62f + q.z * 0.785f - 0.150f + 0.006f * gn(V(q.x * 30.0f, q.y * 60.0f, q.z * 8.0f), 735) + 0.25f * (q.y + 0.03f);
	h.d = smax(h.d, cut_, 0.0020f);
	float cr = std::fabs(q.z + 0.034f - 0.05f * q.x + 0.006f * gn(V(q.x * 12.0f, 0.5f, 0), 736)), open = 0.0040f * step01(-0.02f, -0.18f, q.x);
	if (open > 0) h.d = smax(h.d, open - cr, 0.0012f);
	h.worn = 0.85f * bell(std::sqrt(sqr(q.x + 0.018f) + sqr(q.z - 0.022f)), 0.130f) * step01(-0.030f, -0.012f, q.y);
	return h;
}
static v3 up_at(float x, float z) { return V(x, TOPY - 0.030f, z); }
static const limb BR = grow({V(0.262f, 0.002f, 0.070f), V(0.236f, 0.070f, 0.066f), V(0.190f, 0.150f, 0.052f), V(0.166f, 0.235f, 0.046f), V(0.134f, 0.320f, 0.036f), V(0.118f, 0.392f, 0.030f)}, {0.0175f, 0.0180f, 0.0195f, 0.0185f, 0.0175f, 0.0160f}, 13, 0.70f);          // 换上去的树枝
static const limb BR2 = grow({V(0.176f, 0.190f, 0.050f), V(0.206f, 0.250f, 0.072f), V(0.244f, 0.292f, 0.088f)}, {0.0130f, 0.0115f, 0.0095f}, 14, 0.70f);           // 枝上没砍干净的丫杈
static strand tie() {
	std::vector<v3> c; v3 a = V(0.158f, 0.262f, 0.044f), b = V(0.124f, 0.372f, 0.034f), d = norm(b - a), x = norm(cross(d, V(0, 0, 1))), y = cross(d, x);
	for (int i = 0; i <= 84; i++) { float t = i / 84.0f, an = 1.2f + i * 6.2831853f / 12, lay_ = 0.5f + 0.5f * std::sin(t * 9.4f); c.push_back(a + (b - a) * (0.06f + 0.88f * (i < 60 ? i / 60.0f : 1.0f - (i - 60) / 30.0f)) + (x * std::cos(an) + y * std::sin(an)) * (0.0330f + 0.0035f * lay_ + (i > 60 ? 0.012f : 0.0f) + 0.002f * gn(V(an, 0.5f, 0), 737))); }
	return lay(c, 0.0072f, 41, 1.05f, 0.0f, false, 3);
}
static const strand TIE = tie();
static const v3 KN = V(0.138f, 0.318f, 0.090f);
static const strand KT = trefoil(KN, V(0.1f, 0.2f, 1), V(0.3f, 1, 0), 0.0200f, 0.0072f, 42, 1.05f, 0.6f, 0.9f), E1 = lay({KN + V(0.006f, -0.006f, 0.012f), KN + V(0.020f, -0.024f, 0.020f), KN + V(0.026f, -0.066f, 0.018f)}, 0.0066f, 43, 1.05f, 1.1f);

static void build(v3 p, hit& h) {
	put(h, seat(p));
	put(h, stick(p, V(-0.205f, 0.000f, 0.150f), up_at(-0.105f, 0.075f), 0.0205f, 0.0185f, 11, 0.95f));
	put(h, stick(p, V(-0.030f, 0.000f, -0.232f), up_at(-0.010f, -0.115f), 0.0200f, 0.0185f, 12, 0.85f));
	put(h, stick(p, V(0.150f, 0.262f, 0.018f), up_at(0.108f, 0.012f), 0.0200f, 0.0185f, 15, 0.95f, 0.030f, 0.0f));            // 老腿的断茬还留着
	put(h, branch(p, BR)); put(h, branch(p, BR2));
	for (const strand* k : {&TIE, &KT, &E1}) put(h, rope(p, *k));
	if (p.y < 0.05f) for (v3 f : {V(-0.205f, 0, 0.150f), V(-0.030f, 0, -0.232f), V(0.262f, 0, 0.070f)}) { float o = std::sqrt(sqr(p.x - f.x) + sqr(p.z - f.z)); if (o < 0.10f) put(h, silt(p, o - 0.018f, 0.018f, 0.036f, 95)); }
}
extern "C" void prepare() { cast(1.5f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return step01(0.10f, 0.02f, p.y + 0.04f * gn(p * V(9, 2, 9), 761)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat != WOOD) return;
	if (q.id == 1) {
		v3 l = tilt(p);
		float r = std::sqrt(sqr(l.x - 0.052f) + sqr(l.z + 0.062f)), ring = bell(r - 0.043f, 0.0042f) * (0.7f + 0.5f * gn(V(l.x * 40.0f, 0.5f, l.z * 40.0f), 762)) * step01(0.5f, 0.85f, n.y);        // 热壶底烫的圈
		c.alb = c.alb * mix(1.0f, 0.40f, sat(ring));
	}
	if (q.id == 13 || q.id == 14) { float bark = step01(-0.30f, 0.05f, gn(V(q.a * 45.0f, q.t * 7.0f, q.b * 45.0f), 763)); c.alb = mix(c.alb, V(0.098f, 0.092f, 0.084f) * (1.0f + 0.6f * gn(p * V(140, 60, 140), 764)), 0.80f * bark); }
}
#include "goods_end.hpp"
