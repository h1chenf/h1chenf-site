// 柱子：两米四高的老方柱，人盖过东西、后来塌了剩下的一根。顶上斜着折断，带长刺；一米八高有个穿透的卯眼，看得见后头的天；
// 一米二高有一圈绳子勒出来的浅槽；脚下烂掉一圈，发黑往上洇。
#include "core.hpp"
static const box BOX = {{-0.26f, -0.12f, -0.24f}, {0.30f, 2.62f, 0.24f}};
#include "erode.hpp"

static const float PITH[2] = {0.035f, -0.050f};
static const float RINGW = 0.0175f, RELIEF = 0.0052f;
static tim frame(v3 p);
static float damp_at(v3 p, const tim& q);
static const knot KNOT[] = {{0.86f, 118.0f, 0.021f}, {1.46f, 62.0f, 0.015f}, {2.02f, 200.0f, 0.020f}, {0.55f, -20.0f, 0.017f}};
static const split SPLIT[] = {
	{ 78.0f, 0.46f, 1.74f, 0.0085f, 0.070f, 1},
	{102.0f, 1.80f, 2.50f, 0.0075f, 0.060f, 2},
	{ 20.0f, 0.90f, 2.30f, 0.0080f, 0.065f, 3},
	{-95.0f, 0.30f, 1.60f, 0.0100f, 0.080f, 4},
	{190.0f, 1.00f, 2.45f, 0.0070f, 0.060f, 5},
};
#include "timber.hpp"

static tim frame(v3 p) {
	// 有点弯，有点拧
	float t = p.y, bx = 0.020f * std::sin(t * 1.5f + 0.4f) + 0.012f * t, bz = 0.012f * std::sin(t * 1.1f + 2.0f);
	v3 q = roty(V(p.x - bx, 0, p.z - bz), 0.10f - 0.07f * t);
	return {t, q.x, q.z};
}
static float base(v3 p) {
	tim q = frame(p);
	float th = std::atan2(q.b, q.a);
	// 斧子砍出来的方料：四面不全平，棱磨圆了
	float w = 0.104f + 0.0035f * gn(V(q.a * 3.0f, q.t * 5.5f, q.b * 3.0f), 1) - 0.004f * q.t;
	float rot = step01(0.42f, 0.03f, q.t + 0.10f * gn(V(std::cos(th) * 1.6f, q.t * 1.5f, std::sin(th) * 1.6f), 2));
	w *= 1.0f - 0.24f * rot * (0.75f + 0.9f * gn(V(std::cos(th) * 3.0f, q.t * 1.4f, std::sin(th) * 3.0f), 3) + 0.5f * gn(V(std::cos(th) * 9.0f, q.t * 2.0f, std::sin(th) * 9.0f), 4));
	float d = smax(std::fabs(q.a) - w, std::fabs(q.b) - w * 0.94f, 0.034f);
	d = smax(d, std::sqrt(q.a * q.a + q.b * q.b) - w * 1.33f, 0.012f);
	d += 0.0032f * chips(V(q.a, q.t * 0.55f, q.b), 0.085f, 5);
	// 绳子勒出来的一圈
	d += 0.010f * bell(q.t - 1.20f - 0.012f * std::sin(th + 1.0f), 0.026f);
	// 断头：斜着折，一丛长刺
	cell c = worley(V(q.a * 34.0f, 0.5f, q.b * 34.0f) + V(gn(V(q.a * 20.0f, 0, q.b * 20.0f), 6), 0, 0) * 0.5f, 7, 0.9f);
	float top = 2.20f - 1.55f * q.a + 0.45f * q.b + 0.22f * sqr(rnd(c.id)) - 0.045f * c.f1 + 0.03f * gn(V(q.a * 15.0f, 0, q.b * 15.0f), 8);
	d = smax(d, (q.t - top) * 0.50f, 0.004f);
	// 卯眼，穿透，边上磨圆了一点
	float hole = std::fmax(std::fabs(q.a - 0.004f) - 0.029f, std::fabs(q.t - 1.785f) - 0.078f);
	d = smax(d, -hole, 0.008f);
	return cracks(d, q);
}
static float damp_at(v3 p, const tim& q) {
	(void)p;
	return std::fmax(step01(0.95f, 0.10f, q.t), 0.85f * step01(1.98f, 2.30f, q.t + 1.4f * q.a));
}

extern "C" void prepare() {
	fill(G, BOX.lo, BOX.hi, 0.0030f, [](v3 p) { return base(p); });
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
