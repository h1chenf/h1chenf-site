// 梳背石：又低又长的一道脊，从左往右矮下去。雨从脊上往两边淌，淌出一排并着的沟，沟和沟之间是尖的，像一把半埋着的梳子；当中掉了一口，掉下来的那块躺在跟前。
// 前坡朝右上，逆光斜着扫过来，一道亮一道黑。
#include "core.hpp"
static const box BOX = {{-1.42f, -0.12f, -0.86f}, {1.50f, 1.08f, 0.96f}};
#include "erode.hpp"

static const plane FRONT = side(0.30f, 1.0f, 0.68f, 0.520f), BACK = side(0.12f, 1.0f, -1.05f, 0.690f);
static const plane H[] = {
	FRONT, BACK, side(-0.42f, 1.0f, 0.06f, 0.905f), side(0.72f, 1.0f, 0.06f, 0.860f),
	face( 171, 0.10f, 1.06f), face( 132, 0.05f, 1.00f), face(  94, 0.10f, 0.60f), face(  58, 0.10f, 0.92f), face(   6, 0.22f, 1.24f),
	face( -60, 0.16f, 0.94f), face( -92, 0.12f, 0.58f), face(-140, 0.12f, 0.92f),
};
static inline v3 bend(v3 p) { return p + V(gn(p * 1.4f, 1), 0.55f * gn(p * 1.4f + V(31, 0, 0), 2), gn(p * 1.4f + V(0, 47, 0), 3)) * 0.080f; }
static float lie(v3 q) { return q.y + 0.15f * q.x - 0.05f * q.z + 0.016f * gn(q * 1.9f, 71); }

// 沟：前坡一排、后坡一排。横着走到哪儿、离脊多远，都从两片坡面算出来
static const rills FR[] = {{-0.92f, -0.34f, 5, 0.040f, 0.60f, 21}, {-0.31f, 0.25f, 5, 0.070f, 1.15f, 22}, {0.34f, 1.02f, 6, 0.058f, 0.90f, 23}};
static const rills BR[] = {{-0.95f, -0.10f, 9, 0.052f, 0.80f, 24}, {0.05f, 0.95f, 9, 0.050f, 0.70f, 25}};
static float comb(v3 q) {
	float f = dot(FRONT.n, q) - FRONT.d, b = dot(BACK.n, q) - BACK.d, r = 0;
	if (f > -0.12f && f > b) { float u = 0.911f * q.x - 0.40f * q.z; for (const rills& k : FR) r += rill_d(u, -b * 1.10f, k); }
	if (b > -0.12f && b >= f) { float u = q.x; for (const rills& k : BR) r += rill_d(u, -f * 1.10f, k); }
	return r;
}
// 掉了一口：脊上当中偏右，一个斜着的豁
static float bite(v3 q) {
	v3 g = into(q - V(0.300f, 0.760f, -0.080f), 0.30f, 0.10f, -0.22f);
	return brick(g, V(0.115f, 0.210f, 0.330f), 0.010f) + 0.026f * facets(q, 0.16f, 41) + 0.007f * facets(q, 0.06f, 42);
}
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{ 0.470f, 0.060f, 0.690f}, {0.185f, 0.088f, 0.125f}, -0.50f,  0.34f,  0.30f},          // 掉下来的那一口，面上还带着原来那几道沟
	{{ 0.690f, 0.010f, 0.790f}, {0.075f, 0.050f, 0.065f},  0.30f,  0.20f, -0.20f},
	{{-0.540f, 0.005f, 0.720f}, {0.120f, 0.070f, 0.085f},  0.20f,  0.18f,  0.20f},
	{{-1.260f, 0.010f, 0.220f}, {0.095f, 0.080f, 0.110f},  0.60f, -0.12f, -0.24f},
	{{ 0.170f, -0.005f, 0.760f}, {0.060f, 0.045f, 0.050f}, 0.80f,  0.25f,  0.10f},
};
static float base(v3 p) {
	v3 w = bend(p);
	float rim, d = hull(w, H, 12, 0.030f, &rim);
	if (d < 0.35f && d > -0.40f) {
		float y = lie(p), side_ = step01(0.80f, 0.45f, std::fmax(dot(FRONT.n, w) - FRONT.d, dot(BACK.n, w) - BACK.d) > d - 0.02f ? 1.0f : 0.0f);
		d -= side_ * (0.040f * strata(y, p, 0.17f, 31, 0.75f) + 0.012f * strata(y + 0.03f, p, 0.055f, 32, 0.40f));      // 层只在断面上看得见，坡面上全是沟
		d += 0.034f * side_ * facets(p, 0.40f, 33) + 0.012f * side_ * facets(p + V(3, 0, 0), 0.14f, 34) + (1.0f - side_) * (0.016f * gn(p * 2.6f, 36) + 0.006f * gn(p * 7.0f, 37));
		float e = blocks(V(p.x - 0.3f * p.z, y, p.z + 0.3f * p.x), V(0.40f, 0.18f, 0.34f), 35);
		d += side_ * step01(0.64f, 0.66f, e) * step01(0.30f, 0.12f, rim) * (0.04f + 0.10f * (e - 0.64f) / 0.36f);
		d += comb(w);
		d = smax(d, -bite(p), 0.008f);
	}
	for (int i = 0; i < 5; i++) {
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.010f);
		if (i == 0 && h < 0.12f) h += rill_d(g.x, g.z + L[0].r.z, {-0.17f, 0.17f, 5, 0.060f, 0.60f, 26}) * step01(0.0f, 0.05f, g.y);
		if (h < 0.12f) h += 0.24f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 65 + i) + 0.10f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i);
		d = std::fmin(d, h);
	}
	float ring = len(V(p.x * 0.70f, 0, p.z * 1.08f - 0.05f)) - 0.90f + 0.10f * gn(p * V(2.2f, 0, 2.2f), 66);
	float soil = std::fmax(ring, p.y + 0.028f - 0.030f * gn(p * 4.0f, 67) - 0.045f * step01(0.0f, -0.35f, ring));
	return smin(d, soil, 0.030f);
}
static inline float torn(v3 p) { return step01(0.030f, 0.010f, std::fabs(bite(p))) * step01(0.40f, 0.48f, p.y); }
static float gutter(v3 p) {
	v3 w = bend(p);
	return step01(-0.10f, -0.03f, std::fmax(dot(FRONT.n, w) - FRONT.d, dot(BACK.n, w) - BACK.d)) * step01(0.12f, 0.30f, p.y) * mix(0.22f, 1.0f, step01(-0.62f, -0.18f, p.x));      // 左头留一片素的
}
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.seed = 3;
	w.fin = 0.007f;                                          // 沟和沟之间的脊是尖的，圆角要小
	w.old = 200; w.old_hi = 0.060f;
	w.soft = 2;
	w.gut = 0.00016f; w.gut_wide = 0.013f;
	w.foot = 0.07f;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3 p) { return p.y > 0.05f ? torn(p) : 0.0f; }

static const crack CRACK[] = {
	{norm(V(0.94f, 0.18f, 0.28f)), -0.62f, 0.030f, 1.0f, 141},
	{norm(V(0.86f, -0.30f, 0.40f)), 0.66f, 0.026f, 0.8f, 151},
};
static const seam SEAM[] = {{0.230f, 0.014f, 0.014f, 171}};
static const float LOW = 0.15f;
static const inkline INK[] = {
	{ 1, -0.780f, 0.030f, 0.360f, 0.080f, 1},
	{ 1,  0.080f, 0.022f, 0.330f, 0.100f, 2},
	{-1, -0.300f, 0.040f, 0.420f, 0.120f, 3},
};
static float crown(v3 p) {
	v3 w = bend(p);
	float f = dot(FRONT.n, w) - FRONT.d, b = dot(BACK.n, w) - BACK.d;
	return step01(-0.20f, -0.03f, std::fmin(f, b));          // 只有脊上发黑，坡面往下淡开
}
static float sore(v3 p) { return sat(0.9f * step01(0.05f, 0.15f, lie(p)) * step01(0.26f, 0.20f, lie(p)) + 0.05f); }
static const float FILM = 0.8f;
static const float PITS = 0.60f;
#include "limestone.hpp"
#include "kernels.hpp"
