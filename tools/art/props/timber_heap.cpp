// 一堆断板条：塌下来的木头，好的让人抬走了，剩这九根没人要的，粗细长短都不一样，乱搭在一截粗料的断头上。
// 怎么压着的是真掉下来算出来的（pile.py），根根都搁在实处。影子：几条长的往左上斜着翘，一根反着搭过去，后头还戳起来一根。
#include "core.hpp"
static const box BOX = {{-1.16f, -0.10f, -0.62f}, {1.16f, 0.80f, 0.62f}};
#include "erode.hpp"
struct pose { v3 at, x, y, z; };                                                    // y 是厚的那一向
#include "timber_heap_pose.hpp"

static const float PITH[2] = {0.0f, 0.0f};
static const float RINGW = 0.015f, RELIEF = 0.0046f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);

// 一根一行。l、h、w 半长、半厚、半宽（跟 pile 里一样）；两头各是什么样：0 锯平的，1 折断的，2 烂的，3 顺着纹斜着劈下来的；
// pa、pb 树芯偏在哪儿，定纹路；thin 往右头收细几成；wane 一条边还留着树皮底下的圆棱；tear 折断的茬子撕多长
struct stick { float l, h, w; int e0, e1; float pa, pb, thin, wane, tear; };
static const stick ST[] = {
	{0.250f, 0.1050f, 0.1200f, 0, 1,  0.030f, -0.020f, 0.00f, 0.0f, 0.105f},
	{0.860f, 0.0290f, 0.0470f, 1, 2,  0.150f,  0.020f, 0.10f, 0.0f, 0.170f},
	{0.560f, 0.0170f, 0.0950f, 1, 0, -0.110f,  0.030f, 0.00f, 1.0f, 0.120f},
	{0.700f, 0.0210f, 0.0600f, 3, 0,  0.080f, -0.090f, 0.05f, 0.0f, 0.150f},
	{0.420f, 0.0380f, 0.0400f, 2, 1,  0.005f,  0.006f, 0.20f, 0.0f, 0.090f},
	{0.360f, 0.0240f, 0.1100f, 1, 1, -0.060f, -0.060f, 0.00f, 0.0f, 0.075f},
	{0.620f, 0.0150f, 0.0260f, 0, 3,  0.060f,  0.110f, 0.10f, 0.0f, 0.120f},
	{0.470f, 0.0250f, 0.0300f, 1, 2, -0.080f,  0.040f, 0.12f, 1.0f, 0.110f},
	{0.300f, 0.0170f, 0.0700f, 1, 3,  0.120f, -0.030f, 0.00f, 0.0f, 0.085f},
};
static const int NS = sizeof(ST) / sizeof(ST[0]);
// 节疤和干裂按根写：第 i 根的 t 从 4*i 数起
static const knot KNOT[] = {{0.05f, 88.0f, 0.026f}, {4.32f, 70.0f, 0.016f}, {8.15f, -84.0f, 0.021f}, {12.28f, 96.0f, 0.018f}, {20.10f, 82.0f, 0.023f}, {28.20f, -70.0f, 0.013f}};
static const split SPLIT[] = {
	{  70.0f, -0.24f,  0.22f, 0.0110f, 0.070f, 1}, {-20.0f, -0.10f, 0.28f, 0.0090f, 0.060f, 2}, {160.0f, -0.26f, 0.10f, 0.0085f, 0.055f, 9},
	{  85.0f,  3.50f,  4.70f, 0.0055f, 0.024f, 3}, {8 * 0.0f + 88.0f, 7.60f, 8.30f, 0.0060f, 0.030f, 4}, {-92.0f, 7.90f, 8.60f, 0.0055f, 0.026f, 5},
	{  92.0f, 11.60f, 12.50f, 0.0060f, 0.028f, 6}, {90.0f, 19.70f, 20.20f, 0.0070f, 0.034f, 7}, {-88.0f, 27.70f, 28.30f, 0.0050f, 0.022f, 8},
};
#include "timber.hpp"

static inline v3 own(v3 p, int i) { v3 e = p - POSE[i].at; return V(dot(e, POSE[i].x), dot(e, POSE[i].y), dot(e, POSE[i].z)); }
static float end_d(float over, float a, float b, int kind, int s, float w, float tear) {             // over：过了头多远
	if (kind == 0) return over + 0.004f * gn(V(a * 18.0f, b * 18.0f, (float)s), 21) + 0.03f * b;
	if (kind == 1) return (over + 0.33f * tear - spikes(a * 1.4f, b, 0.022f + 0.10f * w, tear, s) - 0.40f * spikes(a * 1.4f, b, 0.011f, 0.45f * tear, s + 1) + 0.35f * std::fabs(b - 0.3f * w)) * 0.34f;
	if (kind == 2) return (over + 0.030f + 0.055f * gn(V(a * 16.0f, b * 16.0f, (float)s), 22) + 0.030f * facets(V(over, a, b), 0.036f, s)) * 0.70f;
	return (over + 0.020f + 2.6f * (b + w) * 0.5f + 1.2f * a - 0.6f * spikes(a, b, 0.016f, 0.8f * tear, s)) * 0.30f;
}
static float stick_d(v3 q, int i) {
	const stick& s = ST[i];
	if (std::fabs(q.x) > s.l + 0.10f || std::fabs(q.y) > s.h + 0.10f || std::fabs(q.z) > s.w + 0.10f) return 0.06f + 0.5f * len(V(std::fmax(std::fabs(q.x) - s.l, 0), std::fmax(std::fabs(q.y) - s.h, 0), std::fmax(std::fabs(q.z) - s.w, 0)));
	float t = q.x + 4.0f * i, k = 1.0f - s.thin * sat(0.5f + 0.5f * q.x / s.l);
	float w = s.w * k * (1.0f + 0.05f * gn(V(t * 2.6f, 0.5f, 0.5f), 1)), h = s.h * k * (1.0f + 0.07f * gn(V(t * 2.9f, q.z * 5.0f, 0.5f), 2));
	float big = std::fmin(1.0f, std::fmin(s.h, s.w) / 0.045f);
	float d = smax(std::fabs(q.z) - w, std::fabs(q.y) - h, 0.0045f);
	if (s.wane > 0) d = smax(d, 0.80f * q.z + 0.60f * q.y - (0.80f * w - 0.006f + 0.010f * gn(V(t * 3.0f, 0.5f, 2.5f), 3)), 0.010f);
	d += (0.0030f + 0.0045f * big) * chips(V(t * 0.45f, q.y, q.z), 0.050f + 0.05f * big, 5) + (0.0030f + 0.0070f * big) * gullies({t, q.y, q.z});
	d = cracks(d, {t, q.y, q.z});
	d = smax(d, end_d(-q.x - s.l, q.y, q.z, s.e0, 31 + i * 7, w, s.tear), 0.003f);
	d = smax(d, end_d(q.x - s.l, q.y, q.z, s.e1, 34 + i * 7, w, s.tear), 0.003f);
	return d;
}
struct place { v3 p; tim q; int k; float d; };
static const place& where(v3 p) {
	static thread_local place o{{1e9f, 0, 0}, {0, 0, 0}, 0, 0};
	if (o.p.x == p.x && o.p.y == p.y && o.p.z == p.z) return o;
	o.p = p; o.d = 9;
	for (int i = 0; i < NS; i++) { v3 q = own(p, i); float d = stick_d(q, i); if (d < o.d) { o.d = d; o.k = i; o.q = {q.x + 4.0f * i, q.y + ST[i].pa, q.z + ST[i].pb}; } }
	return o;
}
static tim frame(v3 p) { return where(p).q; }
static float base(v3 p) { return where(p).d; }
static float damp_at(v3 p, const tim& q) {
	int i = where(p).k; float x = q.t - 4.0f * i, end = 0;
	if (ST[i].e0 == 2) end = step01(-ST[i].l + 0.13f, -ST[i].l, x);
	if (ST[i].e1 == 2) end = std::fmax(end, step01(ST[i].l - 0.13f, ST[i].l, x));
	return std::fmax(0.62f * step01(0.075f, 0.005f, p.y + 0.03f * gn(p * 5.0f, 81)), 0.66f * end);
}
static float raw(v3 p, const tim& q) {
	int i = where(p).k; float x = q.t - 4.0f * i, r = 0;
	if (ST[i].e0 == 1 || ST[i].e0 == 3) r = step01(0.10f, 0.02f, x + ST[i].l);
	if (ST[i].e1 == 1 || ST[i].e1 == 3) r = std::fmax(r, step01(0.10f, 0.02f, ST[i].l - x));
	return 0.30f * r;                                                               // 断了有些年头了，茬也灰了
}
static v3 along(v3 p) { return POSE[where(p).k].x; }
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0034f, base, 2.5f);
	knock(G, 240, 0.005f, 0.018f, 12, [](v3 p, v3 n) { return n.y > -0.4f ? 1.0f : 0.4f; }, false, 1.0f, along);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G, 0.004f);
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
