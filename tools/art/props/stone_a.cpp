// 立石：一人高的石灰岩，几片石刃挤成一簇，脚下是塌下来的碎块。
// 先是敲开的平断面，刃口上开几簇沟，再真的淋三遍雨（粗、中、细）：沟自己往下冲，脊自己变尖。
#include "core.hpp"
static const box BOX = {{-0.94f, -0.10f, -0.62f}, {0.98f, 1.80f, 0.66f}};
#include "erode.hpp"

static const blade B[] = {
	//  x      z      转   半宽   半厚   高     歪x     歪z    斜口  最高处偏
	{-0.13f, -0.02f,  6, 0.270f, 0.170f, 1.68f, -0.050f,  0.02f,  57, -0.42f},
	{ 0.26f,  0.05f, -9, 0.215f, 0.150f, 1.22f, -0.020f,  0.03f,  50, -0.35f},
	{ 0.05f, -0.24f, 14, 0.260f, 0.120f, 1.36f,  0.030f, -0.05f, -54,  0.30f},
	{-0.47f,  0.06f, 22, 0.170f, 0.150f, 0.86f,  0.060f,  0.02f, -48,  0.45f},
	{ 0.56f, -0.05f,-20, 0.170f, 0.140f, 0.70f, -0.070f, -0.02f,  44, -0.30f},
};
// 沟：哪一片、哪一面（1 朝镜头，-1 朝后）、横着从哪儿到哪儿、几道、多深、冲多远
struct cut { int b; float side; rills r; };
static const cut CUT[] = {
	{0,  1, { 0.000f, 0.250f, 4, 0.021f, 0.95f, 11}},
	{0, -1, {-0.150f, 0.200f, 5, 0.022f, 0.80f, 12}},
	{1,  1, {-0.120f, 0.100f, 4, 0.017f, 0.55f, 13}},
	{1, -1, {-0.050f, 0.190f, 4, 0.019f, 0.60f, 14}},
	{2,  1, {-0.180f, 0.120f, 5, 0.018f, 0.70f, 15}},
	{2, -1, {-0.220f, 0.050f, 4, 0.022f, 0.85f, 16}},
	{3,  1, {-0.080f, 0.110f, 3, 0.016f, 0.34f, 17}},
	{4,  1, {-0.100f, 0.090f, 3, 0.015f, 0.30f, 18}},
};
// 塌在脚下的：三块大的，半埋着
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{-0.56f, 0.030f,  0.25f}, {0.250f, 0.150f, 0.170f},  0.42f,  0.16f, -0.20f},
	{{ 0.56f, 0.000f,  0.22f}, {0.270f, 0.170f, 0.170f}, -0.25f,  0.22f,  0.17f},
	{{-0.12f, 0.010f, -0.42f}, {0.300f, 0.170f, 0.130f}, -0.20f, -0.12f,  0.10f},
};

static float bed(v3 p) { return p.y + 0.13f * p.x - 0.09f * p.z + 0.02f * gn(p * 2.6f, 71); }     // 岩层是斜的

static inline v3 bend(v3 p) { return p + V(gn(p * 1.6f, 1), 0.3f * gn(p * 1.6f + V(31, 0, 0), 2), gn(p * 1.6f + V(0, 47, 0), 3)) * 0.050f; }
static float base(v3 p) {
	v3 w = bend(p);
	float d = 1e9f;
	for (int i = 0; i < 5; i++) {
		v3 q; float s;
		float e = blade_d(w, B[i], &q, &s);
		// 高的那片尖断掉了，留一个巴掌宽的斜茬
		if (i == 0) e = smax(e, dot(norm(V(-0.42f, 1.0f, 0.16f)), w) - 1.560f + 0.020f * facets(p, 0.055f, 25), 0.006f);
		// 每片自己的断面：大面平，靠边碎
		e += 0.018f * facets(p + V(i * 3.1f, 0, 0), 0.34f, 21 + i) + 0.010f * facets(p + V(0, i * 1.7f, 0), 0.13f, 41 + i);
		if (e < 0.12f) for (const cut& c : CUT) if (c.b == i) e += rill_d(q.x, s, c.r) * step01(0.0f, 0.03f, c.side * q.z);
		d = i ? smin(d, e, 0.016f) : e;
	}
	float foot = std::fmax(len(V(w.x * 0.90f - 0.02f, 0, w.z * 1.45f)) - 0.46f + 0.60f * w.y, w.y - 0.10f - 0.08f * gn(p * 2.6f, 61));
	d = smin(d, foot + 0.026f * facets(p, 0.22f, 63), 0.05f);
	for (int i = 0; i < 3; i++) {
		v3 q = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float e = brick(q, L[i].r, 0.014f);
		if (e < 0.12f) e += 0.036f * facets(q + V(i * 2.3f, 0, 0), 0.22f, 65 + i) + 0.009f * facets(q, 0.07f, 85 + i);
		d = smin(d, e, 0.012f);
	}
	// 横着的层：只断断续续咬进去两道，各在一边
	float y = bed(p);
	d += 0.050f * bell(y - 0.98f, 0.016f) * step01(-0.05f, 0.30f, gn(p * 2.0f + V(3, 0, 0), 73));
	d += 0.060f * bell(y - 0.47f, 0.020f) * step01(-0.10f, 0.25f, gn(p * 1.8f + V(0, 0, 8), 75));
	return d;
}
// 新崩开没多久的地方：棱还利着，颜色浅，雨还没来得及磨
static float fresh(v3 p) { return step01(0.16f, 0.30f, gn(p * 1.7f + V(0, 9, 4), 91)) * step01(0.15f, 0.35f, p.y); }

extern "C" void prepare() {
	auto any = [](v3 p, v3 n) { return step01(0.16f, 0.46f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - 0.75f * fresh(p)); };
	fill(G, BOX.lo, BOX.hi, 0.012f, [](v3 p) { return base(p) + 0.005f * gn(p * 16.0f, 81); });
	erode(G, 60000, 260, 0.00040f, 0.034f, 0.34f, 0.55f, 1, any);
	redistance(G, 6);
	field big = G;
	fill(G, BOX.lo, BOX.hi, 0.006f, [&](v3 p) {
		float d = big.at(p);
		if (std::fabs(d) > 0.06f) return d;
		// 崩口：一片一片薄薄地掀掉，边是利的
		float f = fresh(p), y = bed(p);
		d += f * (0.012f * facets(p * V(1, 1.5f, 1), 0.085f, 95) + 0.004f * facets(p, 0.036f, 96));
		d += 0.0045f * (1 - f) * facets(p * V(1.6f, 0.8f, 1.6f), 0.060f, 97) * step01(-0.1f, 0.25f, gn(p * 3.0f, 98));
		(void)y;
		return d + 0.0020f * gn(p * 42.0f, 83);
	});
	erode(G, 110000, 320, 0.00030f, 0.016f, 0.20f, 0.45f, 2, any);
	redistance(G, 6);
	big = G;
	fill(G, BOX.lo, BOX.hi, 0.0035f, [&](v3 p) { float d = big.at(p); return std::fabs(d) > 0.03f ? d : d + 0.0009f * gn(p * 95.0f, 84); });
	erode(G, 260000, 170, 0.00021f, 0.0085f, 0.11f, 0.40f, 3, any);
	soften(G, 2, 0.45f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }

static const crack CRACK[] = {
	{norm(V(0.86f, -0.32f,  0.30f)), -0.19f, 0.030f, 1.0f, 141},
	{norm(V(0.62f,  0.66f, -0.20f)),  0.92f, 0.026f, 0.8f, 151},
	{norm(V(0.90f,  0.25f, -0.35f)),  0.40f, 0.030f, 0.9f, 161},
};
static const seam SEAM[] = {{0.905f, 0.020f, 0.017f, 171}, {0.565f, 0.014f, 0.013f, 177}};
static const float LOW = 0.26f;
static const inkline INK[] = {
	{ 1, -0.135f, 0.052f, 1.360f, 0.420f, 1},          // 一道宽的，从主片右边那条沟口下来
	{ 1, -0.310f, 0.017f, 1.400f, 0.900f, 2},
	{ 1,  0.315f, 0.024f, 1.000f, 0.300f, 3},
	{ 1,  0.185f, 0.014f, 1.020f, 0.640f, 4},
	{-1,  0.070f, 0.055f, 1.200f, 0.350f, 5},
	{-1, -0.160f, 0.018f, 1.350f, 0.800f, 6},
	{-1,  0.330f, 0.020f, 0.900f, 0.480f, 7},
};
static float crown(v3 p) {                              // 露在外头的是哪一片，就算离那一片的顶多近
	v3 w = bend(p), q;
	float most = 1e9f, below = 9.0f;
	for (int i = 0; i < 5; i++) {
		if (i == 3 && p.x > -0.42f) continue;                // 左边那片小的，插在主片肚子里的一截不算
		float s, d = blade_d(w, B[i], &q, &s);
		if (i == 0) s = std::fmin(s, 1.560f - dot(norm(V(-0.42f, 1.0f, 0.16f)), w));
		if (d < most) { most = d; below = s; }
	}
	return step01(0.25f, 0.03f, below) * step01(0.40f, 0.70f, p.y);
}
static float sore(v3 p) {                               // 两道岩层底下、左边背风的那条边
	float y = bed(p);
	float under = std::fmax(step01(0.74f, 0.90f, y) * step01(1.00f, 0.96f, y), step01(0.26f, 0.40f, y) * step01(0.49f, 0.46f, y));
	return sat(1.15f * under + 0.8f * step01(-0.28f, -0.40f, p.x) + 0.10f);
}
static const float FILM = 1.0f;
static const float PITS = 1.00f;
#include "limestone.hpp"
#include "kernels.hpp"
