// 塌墙底下的空壳：坐着缝影子的人，抽到最后一缕，人成了一副空壳，手还停在往外抽线的那一下。壳一块块裂开，后背、后脑勺都空了，亮从里头透过来。
// 只出了形，拿去问主美归谁做、是不是这个样子。
#include "core.hpp"
static const box BOX{V(-0.60f, -0.06f, -0.56f), V(0.92f, 1.30f, 0.70f)};
static const float CELL = 0.0058f, LOW = 0.16f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
static float ball(v3 p, v3 c, v3 r) { v3 q = p - c; q = V(q.x / r.x, q.y / r.y, q.z / r.z); return (len(q) - 1.0f) * std::fmin(r.x, std::fmin(r.y, r.z)); }
static float figure(v3 p) {
	v3 h = into(p - V(-0.145f, 1.005f, 0.0f), 0.0f, 0.0f, 0.62f); float head = smin(ball(h, V(0, 0.012f, 0), V(0.096f, 0.112f, 0.080f)), ball(h, V(-0.040f, -0.060f, 0), V(0.052f, 0.062f, 0.056f)), 0.03f);
	float d = seg(p, V(0.085f, 0.36f, 0), V(0.035f, 0.70f, 0), 0.150f, 0.135f); d = smin(d, seg(p, V(0.020f, 0.79f, 0.110f), V(0.020f, 0.79f, -0.110f), 0.070f, 0.070f), 0.08f); d = smin(d, seg(p, V(0.000f, 0.84f, 0), V(-0.090f, 0.945f, 0), 0.052f, 0.044f), 0.035f); d = smin(d, head, 0.018f);
	for (float g : {1.0f, -1.0f}) { float l = seg(p, V(0.070f, 0.345f, g * 0.080f), V(-0.330f, 0.425f, g * 0.120f), 0.108f, 0.076f); l = smin(l, seg(p, V(-0.330f, 0.420f, g * 0.120f), V(-0.300f, 0.09f, g * 0.125f), 0.074f, 0.062f), 0.03f); d = smin(d, l, 0.07f); d = smin(d, seg(p, V(-0.290f, 0.035f, g * 0.125f), V(-0.430f, 0.022f, g * 0.140f), 0.044f, 0.032f), 0.02f); }
	d = smin(d, smax(seg(p, V(0.030f, 0.40f, 0), V(-0.020f, 0.04f, 0), 0.200f, 0.300f), p.y - 0.42f, 0.06f), 0.05f);          // 长衣拖到地上
	float a = seg(p, V(0.010f, 0.795f, 0.165f), V(0.030f, 0.545f, 0.245f), 0.062f, 0.050f); a = smin(a, seg(p, V(0.030f, 0.545f, 0.245f), V(-0.215f, 0.520f, 0.110f), 0.052f, 0.036f), 0.03f); a = smin(a, seg(p, V(-0.235f, 0.520f, 0.100f), V(-0.300f, 0.528f, 0.060f), 0.030f, 0.020f), 0.02f); d = smin(d, a, 0.022f);
	float b = seg(p, V(0.010f, 0.795f, -0.165f), V(0.050f, 0.560f, -0.285f), 0.062f, 0.050f); b = smin(b, seg(p, V(0.050f, 0.560f, -0.285f), V(-0.205f, 0.470f, -0.120f), 0.052f, 0.036f), 0.03f); b = smin(b, seg(p, V(-0.225f, 0.470f, -0.110f), V(-0.290f, 0.478f, -0.050f), 0.030f, 0.020f), 0.02f); return smin(d, b, 0.022f);
}
// 裂成一块一块：离最近的缝多远；哪几块掉了
static float plates(v3 p, int* who, v3* where) {
	const float S = 0.125f; v3 g = p * (1.0f / S) + V(3.3f, 1.7f, 5.1f); int bx = (int)std::floor(g.x), by = (int)std::floor(g.y), bz = (int)std::floor(g.z); float f1 = 9, f2 = 9; v3 c1{}, c2{};
	for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) for (int k = -1; k <= 1; k++) { int X = bx + i, Y = by + j, Z = bz + k, n = X * 73 + Y * 179 + Z * 283; v3 c = V(X + 0.1f + 0.8f * rnd1(n, 841), Y + 0.1f + 0.8f * rnd1(n, 842), Z + 0.1f + 0.8f * rnd1(n, 843)); float d = len(g - c); if (d < f1) { f2 = f1; c2 = c1; f1 = d; c1 = c; *who = n; } else if (d < f2) { f2 = d; c2 = c; } }
	*where = (c1 - V(3.3f, 1.7f, 5.1f)) * S; return dot(g - (c1 + c2) * 0.5f, norm(c1 - c2)) * S;
}
struct lost_ { v3 c; float r; }; static const lost_ GONE[] = {{V(-0.110f, 0.655f, 0.020f), 0.085f}, {V(0.185f, 0.650f, 0.010f), 0.105f}, {V(-0.080f, 0.560f, 0.050f), 0.060f}, {V(0.170f, 0.560f, 0.040f), 0.080f}, {V(-0.090f, 1.120f, -0.075f), 0.050f}, {V(-0.270f, 0.200f, 0.050f), 0.080f}};
static const rock_ FALL[] = {{V(0.250f, 0.150f, 0.420f), V(0.210f, 0.200f, 0.190f), 0.3f, 0.35f, 81}, {V(0.700f, 0.090f, 0.120f), V(0.190f, 0.160f, 0.170f), 1.2f, -0.1f, 82}, {V(0.300f, 0.040f, 0.330f), V(0.140f, 0.100f, 0.110f), 2.0f, 0.1f, 83}, {V(-0.060f, 0.015f, 0.420f), V(0.075f, 0.050f, 0.060f), 0.7f, 0.0f, 84}, {V(0.560f, 0.060f, -0.330f), V(0.160f, 0.120f, 0.130f), 0.3f, 0.0f, 85}, {V(0.160f, 0.420f, 0.400f), V(0.150f, 0.120f, 0.130f), 0.9f, 0.55f, 86}};
static void build(v3 p, hit& h) {
	{ int n = 0; v3 c; float e = plates(p, &n, &c), B = figure(p); float lost = 9; for (const lost_& g : GONE) lost = std::fmin(lost, len(c - g.c) - g.r); float open = step01(0.18f, 0.0f, lost), gap = 0.0016f + 0.0085f * open; hit k; k.mat = CLAY; k.id = 1; k.t = p.x; k.a = p.y; k.b = p.z; k.tone = 1.6f; k.L = 0.5f;
		float puff = 0.010f * open * (rnd1(n, 844) - 0.3f); k.d = smax(std::fabs(B - puff) - 0.0085f, gap - e, 0.0012f); if (lost < 0.0f) k.d = std::fmax(k.d, 0.004f + e); k.d *= 0.8f; put(h, k); }
	for (const rock_& k : FALL) put(h, stone(p, k));
	if (p.y < 0.16f) { float o = std::sqrt(sqr(std::fmax(std::fabs(p.x - 0.18f) - 0.36f, 0.0f)) + sqr(std::fmax(std::fabs(p.z) - 0.16f, 0.0f))) - 0.02f; put(h, silt(p, o, 0.060f, 0.20f, 91)); }
}
extern "C" void prepare() { cast(1.6f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
