// 柱子：两米四高的老方柱，从上头那个卯眼处折断的（柱子最先断的就是开了眼的地方）：左边一片高高剩着，中间是卯眼平平的底，右边连皮带肉撕下去一截。
// 一米一高的右边还插着半截断了的枋头，木钉从正面看得见。脚下贴着地的一圈烂细了，发黑往上洇；卯眼底存水，往下挂一道黑。
#include "core.hpp"
static const box BOX = {{-0.30f, -0.12f, -0.26f}, {0.42f, 2.58f, 0.26f}};
#include "erode.hpp"

static const float PITH[2] = {0.030f, -0.055f};
static const float RINGW = 0.021f, RELIEF = 0.0062f;
static tim frame(v3 p);
static tim grain(v3 p);
static float damp_at(v3 p, const tim& q);
static const knot KNOT[] = {{0.80f, 122.0f, 0.024f}, {1.52f, 60.0f, 0.017f}, {2.12f, 160.0f, 0.018f}, {0.42f, 30.0f, 0.019f}};
static const split SPLIT[] = {
	{ 97.0f, 0.36f, 1.84f, 0.0095f, 0.085f, 1},                 // 正面一道长的，从卯眼底一直裂下去
	{128.0f, 1.55f, 2.44f, 0.0065f, 0.050f, 2},
	{ 62.0f, 0.10f, 0.98f, 0.0080f, 0.070f, 3},
	{ 12.0f, 0.95f, 1.62f, 0.0070f, 0.060f, 6},
	{-95.0f, 0.30f, 1.60f, 0.0100f, 0.080f, 4},
	{190.0f, 0.70f, 2.30f, 0.0080f, 0.060f, 5},
};
#include "timber.hpp"

static tim frame(v3 p) {
	// 往左歪三度，有点弯，有点拧
	float t = p.y, bx = -0.050f * t + 0.026f * std::sin(t * 1.55f + 0.2f), bz = 0.014f * std::sin(t * 1.1f + 2.0f);
	v3 q = roty(V(p.x - bx, 0, p.z - bz), 0.10f - 0.06f * t);
	return {t, q.x, q.z};
}
static const float EYE0 = -0.040f, EYE1 = 0.036f, EYE = 1.850f;                    // 上头那个卯眼：左右、底多高
static const float RAIL = 1.080f;                                                  // 枋头多高
static float rail(v3 p, const tim& q) {                                            // 断在里头的半截枋子，往下耷拉一点
	v3 e = V(q.a - 0.10f, q.t - RAIL, q.b - 0.006f);
	e = V(e.x, e.y + 0.10f * e.x, e.z);
	float d = smax(smax(std::fabs(e.y) - 0.066f, std::fabs(e.z) - 0.034f, 0.010f), -e.x - 0.12f, 0.01f);
	float end = 0.165f + spikes(e.y, e.z, 0.027f, 0.085f, 63) + 0.75f * e.y;
	(void)p;
	return smax(d, (e.x - end) * 0.42f, 0.003f);
}
static tim grain(v3 p) {                                                           // 枋头的纹理是横的
	tim q = frame(p);
	if (q.a > 0.116f && std::fabs(q.t - RAIL) < 0.095f) return {q.a + 3.0f, q.t - RAIL + 0.10f * (q.a - 0.10f), q.b + 0.05f};
	return q;
}
static float base(v3 p) {
	tim q = frame(p);
	float th = std::atan2(q.b, q.a), cs = std::cos(th), sn = std::sin(th);
	// 斧子砍出来的方料：四面不全平，棱磨圆了，留着一点树皮底下的圆边
	float w = 0.124f + 0.0040f * gn(V(q.a * 3.0f, q.t * 4.5f, q.b * 3.0f), 1) - 0.0045f * q.t;
	float rot = bell(q.t - 0.07f - 0.05f * gn(V(cs * 1.6f, 0.5f, sn * 1.6f), 2), 0.24f);               // 贴着地的那一圈烂得最细
	w *= 1.0f - 0.27f * rot * (0.85f + 0.55f * gn(V(cs * 3.0f, q.t * 1.4f, sn * 3.0f), 3) + 0.35f * gn(V(cs * 9.0f, q.t * 2.0f, sn * 9.0f), 4));
	float d = smax(std::fabs(q.a) - w, std::fabs(q.b) - w * 0.95f, 0.030f);
	d = smax(d, std::sqrt(q.a * q.a + q.b * q.b) - w * 1.31f, 0.012f);
	d += 0.0045f * chips(V(q.a, q.t * 0.55f, q.b), 0.095f, 5);
	d += 0.0085f * bell(q.t - 0.700f - 0.012f * std::sin(th + 1.0f), 0.030f);                          // 拴过东西，绳子勒出来的一圈
	d += 0.0100f * gullies(q);
	// 断头：左片高、卯眼底平、右边撕下去
	float left = 2.40f + 0.9f * (q.a + 0.09f) + 0.25f * q.b + spikes(q.a, q.b, 0.034f, 0.13f, 7);
	float right = 1.80f - 2.3f * (q.a - EYE1) + 0.35f * q.b + spikes(q.a, q.b, 0.036f, 0.17f, 8);
	float wob = 0.010f * gn(V(q.t * 7.0f, 0.5f, 3.5f), 9);
	float top = q.a < EYE0 + wob ? left : (q.a < EYE1 + wob ? EYE + 0.004f * gn(V(q.a * 40.0f, 0, q.b * 40.0f), 10) : right);
	d = smax(d, (q.t - top) * 0.30f, 0.003f);
	// 卯眼两壁是凿平的，左片挨着眼的那面和底都是直的
	float eye = std::fmax(std::fmax(EYE0 + 0.25f * wob - q.a, q.a - EYE1), EYE - q.t);
	d = smax(d, -eye, 0.005f);
	d = cracks(d, q);
	// 枋头和插它的眼
	float sock = std::fmax(std::fmax(std::fabs(q.t - RAIL + 0.10f * (q.a - 0.10f)) - 0.071f, std::fabs(q.b - 0.006f) - 0.038f), -q.a + 0.0f);
	d = smax(d, -sock, 0.004f);
	d = std::fmin(d, rail(p, q));
	// 木钉，正面冒出来一点
	d = std::fmin(d, std::fmax(std::sqrt(sqr(q.a - 0.066f) + sqr(q.t - RAIL + 0.004f)) - 0.0135f, std::fabs(q.b) - w * 0.95f - 0.012f));
	return d;
}
static float damp_at(v3 p, const tim& q) {
	(void)p;
	float foot = step01(0.85f, 0.10f, q.t), top = 0.80f * step01(0.10f, -0.02f, 2.36f - q.t) * (q.a < EYE0 ? 1.0f : 0.0f), rip = 0.75f * step01(0.16f, 0.0f, 1.78f - 2.3f * (q.a - EYE1) - q.t) * (q.a > EYE1 ? 1.0f : 0.0f);
	float run = 0.95f * bell(q.a + 0.010f + 0.012f * gn(V(q.t * 3.0f, 0.5f, 0.5f), 71), 0.030f) * step01(EYE + 0.02f, EYE - 0.03f, q.t) * step01(1.22f, 1.72f, q.t) * (q.b > 0 ? 1.0f : 0.5f);
	return std::fmax(std::fmax(foot, run), std::fmax(top, rip));
}

extern "C" void prepare() {
	fill(G, BOX.lo, BOX.hi, 0.0030f, [](v3 p) { return base(p); }, 2.0f);
	soften(G, 1, 0.4f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	return wood_skin(p, d);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { (void)ao; return wood_paint(p, n, flow, cave, edge); }
#include "kernels.hpp"
