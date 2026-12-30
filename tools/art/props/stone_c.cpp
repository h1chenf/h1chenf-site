// 散石三块，摆成一排一起做，写文件时拆开：一截倒下来的石刃（沟是横的，一看就是从别处掉下来的）、一块方的、一片薄的。底是封上的，能翻着摆。
#include "core.hpp"
static const box BOX = {{-0.92f, -0.04f, -0.30f}, {0.80f, 0.42f, 0.30f}};
#include "erode.hpp"

static v3 in1(v3 p) { return into(p - V(-0.47f, 0.145f, 0.0f), 0.22f, 0.10f, 0.10f); }
static v3 in2(v3 p) { return into(p - V( 0.17f, 0.150f, 0.0f), -0.45f, 0.16f, -0.20f); }
static v3 in3(v3 p) { return into(p - V( 0.58f, 0.062f, 0.0f), 0.35f, -0.06f, 0.16f); }
static int who(v3 p) { return p.x < -0.09f ? 0 : (p.x < 0.40f ? 1 : 2); }
static float bed(v3 p) { int k = who(p); v3 q = k == 0 ? in1(p) : (k == 1 ? in2(p) : in3(p)); return (k == 0 ? 0.93f + q.x * 0.9f : (k == 1 ? 0.45f + q.y : 0.30f + q.y)); }

// 每块都是几个断面围出来的：断面平，棱利，只有老的那一面让雨磨过
static const plane P1[] = {
	side(0.05f, 1.0f, 0.22f, 0.112f), side(0.10f, 0.42f, 1.0f, 0.118f), side(-0.05f, -0.30f, 1.0f, 0.112f), side(0.0f, 0.75f, -0.8f, 0.112f), side(0.0f, -0.1f, -1.0f, 0.115f),
	side(0.04f, -1.0f, 0.05f, 0.105f), side(-1.0f, 0.38f, 0.22f, 0.300f), side(-1.0f, -0.42f, -0.25f, 0.305f), side(0.72f, 0.70f, 0.10f, 0.255f), side(1.0f, -0.55f, 0.35f, 0.290f), side(1.0f, 0.1f, -0.6f, 0.300f)};
static const plane P2[] = {
	side(0.12f, 0.20f, 1.0f, 0.140f), side(-0.30f, 0.10f, -1.0f, 0.140f), side(1.0f, 0.25f, 0.20f, 0.165f), side(-1.0f, -0.12f, 0.15f, 0.165f),
	side(0.62f, 0.75f, 0.45f, 0.140f), side(-0.70f, 0.85f, 0.10f, 0.150f), side(0.10f, 1.0f, -0.30f, 0.130f), side(0.05f, -1.0f, 0.10f, 0.125f), side(-0.6f, -0.7f, 0.7f, 0.165f), side(0.8f, -0.6f, -0.6f, 0.180f)};
static const plane P3[] = {
	side(0.05f, 0.25f, 1.0f, 0.105f), side(-0.15f, 0.30f, -1.0f, 0.100f), side(1.0f, 0.15f, 0.45f, 0.125f), side(-1.0f, 0.35f, 0.35f, 0.125f), side(0.8f, 0.45f, -0.7f, 0.120f), side(-0.9f, -0.1f, -0.7f, 0.120f),
	side(0.10f, 1.0f, 0.08f, 0.036f), side(-0.12f, -1.0f, 0.05f, 0.034f)};
static float base(v3 p) {
	v3 w = p + V(gn(p * 5.0f, 1), gn(p * 5.0f + V(31, 0, 0), 2), gn(p * 5.0f + V(0, 47, 0), 3)) * 0.010f;
	v3 q = in1(w);
	float a = hull(q, P1, 11, 0.006f);
	static const rills R1 = {-0.12f, 0.10f, 4, 0.014f, 0.95f, 31}, R2 = {-0.05f, 0.11f, 3, 0.012f, 0.80f, 32};
	a += rill_d(q.z, 0.34f - q.x, R1) * step01(0.02f, 0.06f, q.y) + rill_d(q.y, 0.34f - q.x, R2) * step01(0.02f, 0.06f, q.z);
	float b = hull(in2(w), P2, 10, 0.006f), c = hull(in3(w), P3, 8, 0.005f);
	return std::fmin(a, std::fmin(b, c)) + 0.007f * facets(p, 0.15f, 23);
}
static float fresh(v3 p) {
	int k = who(p);
	if (k == 0) return step01(-0.20f, -0.27f, in1(p).x + 0.05f * gn(p * 7.0f, 91));
	if (k == 1) return step01(0.095f, 0.125f, dot(in2(p), P2[4].n) + 0.03f * gn(p * 6.0f, 92));
	return step01(0.05f, 0.20f, gn(p * 5.0f, 93));
}

extern "C" void prepare() {
	WHOLE = true;
	auto any = [](v3 p, v3 n) { return (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - 0.85f * fresh(p)) * step01(0.0f, 0.05f, p.y); };
	fill(G, BOX.lo, BOX.hi, 0.006f, [](v3 p) {
		float d = base(p);
		if (std::fabs(d) > 0.06f) return d;
		float f = fresh(p);
		d -= (0.45f + 0.55f * f) * (0.014f * chips(p * V(1, 1.3f, 1), 0.095f, 95) + 0.005f * chips(p, 0.036f, 96));
		return d + 0.0014f * gn(p * 28.0f, 83);
	});
	erode(G, 26000, 200, 0.00005f, 0.016f, 0.14f, 0.45f, 2, any);
	redistance(G, 6);
	field big = G;
	fill(G, BOX.lo, BOX.hi, 0.0028f, [&](v3 p) { float d = big.at(p); return std::fabs(d) > 0.03f ? d : d + 0.0008f * gn(p * 95.0f, 84); });
	erode(G, 70000, 120, 0.00004f, 0.0075f, 0.08f, 0.40f, 3, any);
	soften(G, 2, 0.45f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }

static const crack CRACK[] = {
	{norm(V(0.93f, 0.22f, 0.24f)), -0.41f, 0.018f, 0.9f, 141},
	{norm(V(0.62f, -0.72f, 0.30f)), 0.035f, 0.020f, 0.6f, 151},
};
static const seam SEAM[] = {{0.985f, 0.014f, 0.013f, 171}, {0.480f, 0.011f, 0.011f, 177}};
static const float LOW = 0.075f;
static const inkline INK[] = {{1, -0.60f, 0.022f, 0.250f, 0.080f, 1}};         // 三块里只有倒下的那截留着一道老的
static float crown(v3 p) {                              // 只有老的那一面发黑：倒下那截的上沿、方块的左上
	int k = who(p);
	if (k == 0) return 0.75f * step01(0.02f, 0.11f, in1(p).y) * step01(-0.26f, -0.15f, in1(p).x);
	if (k == 1) return 0.70f * step01(0.10f, 0.17f, dot(in2(p), P2[5].n));
	return 0.0f;
}
static float sore(v3 p) { return who(p) == 0 ? step01(0.02f, -0.06f, in1(p).y) : 0.35f; }
static const float FILM = 0.0f;
static const float PITS = 0.35f;
#include "limestone.hpp"
#include "kernels.hpp"
