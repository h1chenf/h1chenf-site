// 搭着的石板：一整层厚石板从原来的台子上滑下来，一头还架在断茬上翘着，一头砸到地上，砸断了一截。
// 影子是一头高一头低的长楔子，底下空着一个黑三角。板面朝右上，逆光里湿亮一大片，踩得上去。
#include "core.hpp"
static const box BOX = {{-1.62f, -0.12f, -0.92f}, {1.66f, 1.46f, 0.98f}};
#include "erode.hpp"

// 台子：石板原来躺着的地方。是从地里长出来的一截岩层，左边一级一级往下塌进土里，右边是断茬
static const v3 LEDGE = {-0.90f, 0.0f, -0.05f};
static const plane E[] = {
	face( 174, 0.62f, 0.80f), face( 126, 0.30f, 0.74f), face(  96, 0.20f, 0.62f), face(  52, 0.16f, 0.72f), face(   6, 0.10f, 0.68f),
	face( -58, 0.20f, 0.70f), face( -92, 0.16f, 0.62f), face(-140, 0.40f, 0.76f), side(-0.10f, 1.0f, 0.12f, 0.640f), side(-0.85f, 1.0f, 0.42f, 0.80f),
};
// 石板，在它自己的坐标里：长的一头朝左上
static const plane T[] = {
	side(0.02f, 1.0f, 0.0f, 0.145f), side(0.0f, -1.0f, 0.03f, 0.155f), side(-1.0f, -0.35f, 0.22f, 1.08f), side(-0.72f, 0.05f, 0.75f, 1.10f),
	side(0.05f, -0.12f, 1.0f, 0.60f), side(0.60f, 0.0f, 0.80f, 1.10f), side(1.0f, 0.20f, -0.12f, 1.29f), side(0.62f, 0.0f, -0.80f, 1.16f),
	side(-0.06f, 0.0f, -1.0f, 0.62f), side(-0.80f, 0.10f, -0.60f, 1.12f),
};
static inline v3 upper(v3 p) { return into(p - V(0.130f, 0.600f, 0.020f), 0.060f, 0.150f, -0.390f); }                          // 架着的那一大截
static inline v3 lower(v3 p) { return into(p - V(1.060f, 0.180f, 0.075f), -0.050f, 0.110f, -0.215f) + V(0.92f, 0, 0); }        // 砸断了、掉低半尺的那一截
static inline float snap0(v3 q) { return 0.985f * q.x + 0.16f * q.z - 0.10f * q.y - 0.555f; }
static float snap(v3 q) { return snap0(q) + 0.035f * gn(q * 2.3f, 11) + 0.030f * facets(q, 0.22f, 12) + 0.022f * strata(q.y, q, 0.085f, 13, 0.5f) + 0.007f * facets(q, 0.08f, 14); }

static float slab_d(v3 q) {
	v3 w = q + V(gn(q * 1.5f, 1), 0.20f * gn(q * 1.5f + V(31, 0, 0), 2), gn(q * 1.5f + V(0, 47, 0), 3)) * 0.080f;
	float rim, d = hull(w, T, 10, 0.022f, &rim);
	if (d > 0.35f || d < -0.30f) return d;
	float side_ = step01(0.95f, 0.60f, std::fabs(d > -0.03f ? (w.y > 0.12f || w.y < -0.13f ? 1.0f : 0.0f) : 0.0f));
	d -= 0.030f * side_ * strata(q.y + 0.01f, q, 0.095f, 21, 0.55f, 0.10f);                    // 侧面看得出三四层
	d += 0.022f * facets(q, 0.36f, 23) + 0.008f * facets(q + V(3, 0, 0), 0.13f, 24);
	// 边上掉了几口：顺着节理一截一截地掉
	float e = blocks(V(q.x + 0.2f * q.z, q.y, q.z - 0.2f * q.x), V(0.34f, 0.15f, 0.30f), 25);
	d += step01(0.60f, 0.62f, e) * step01(0.26f, 0.12f, rim) * (0.040f + 0.10f * (e - 0.60f) / 0.40f) * side_ * step01(0.12f, 0.24f, std::fabs(snap0(q)));      // 挨着断口的不掉，不然剩一根怪刺
	// 板面上剥掉一片薄层，留一道斜着的坎
	float peel = q.x * 0.8f + q.z * 0.9f + 0.10f + 0.10f * gn(q * 3.0f, 26);
	d += 0.024f * step01(-0.004f, 0.004f, peel) * step01(0.10f, 0.125f, q.y) * step01(0.75f, 0.70f, q.x + 0.1f * gn(q * 5.0f, 27));
	return d;
}
static inline float lie0(v3 p) { return p.y + 0.05f * p.x - 0.05f * p.z + 0.014f * gn(p * 1.9f, 71); }
static float ledge_d(v3 p) {
	v3 q = p - LEDGE, w = q + V(gn(q * 1.4f, 5), 0.3f * gn(q * 1.4f + V(31, 0, 0), 6), gn(q * 1.4f + V(0, 47, 0), 7)) * 0.070f;
	float rim, d = hull(w, E, 10, 0.045f, &rim);
	if (d > 0.35f || d < -0.40f) return d;
	float y = lie0(p);
	d -= 0.050f * strata(y, p, 0.21f, 31, 0.85f, 0.16f) + 0.012f * strata(y + 0.02f, p, 0.06f, 32, 0.40f);
	d += 0.042f * facets(p, 0.44f, 33) + 0.014f * facets(p + V(3, 0, 0), 0.16f, 34);
	// 只掉两三处角，别掉成一块块砖
	float e = blocks(V(p.x - 0.5f * p.z, y, p.z + 0.5f * p.x), V(0.52f, 0.23f, 0.46f), 35);
	d += step01(0.74f, 0.76f, e) * step01(0.26f, 0.10f, rim) * (0.06f + 0.10f * (e - 0.74f) / 0.26f);
	return d;
}

struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{ 0.560f, 0.090f, 0.240f}, {0.150f, 0.115f, 0.140f},  0.40f,  0.12f, -0.20f},          // 断口底下垫着的
	{{-0.800f, 0.730f, 0.230f}, {0.085f, 0.055f, 0.070f},  0.70f,  0.10f, -0.12f},          // 夹在台子和石板中间的
	{{ 0.130f, 0.035f, 0.420f}, {0.105f, 0.075f, 0.090f}, -0.35f,  0.22f,  0.24f},
	{{ 0.060f, 0.080f,-0.430f}, {0.220f, 0.180f, 0.150f},  0.20f, -0.10f,  0.10f},          // 后头挡着一块，只漏一线光
	{{ 0.420f, 0.000f, 0.700f}, {0.085f, 0.050f, 0.065f},  0.60f,  0.10f, -0.25f},
	{{-0.330f, 0.000f, 0.690f}, {0.130f, 0.075f, 0.090f},  0.25f, -0.20f,  0.18f},
	{{ 1.490f,-0.010f,-0.190f}, {0.095f, 0.065f, 0.085f}, -0.50f,  0.20f, -0.15f},
	{{-1.430f,-0.005f, 0.330f}, {0.095f, 0.070f, 0.110f},  0.85f,  0.15f,  0.12f},
};
static float base(v3 p) {
	v3 q = upper(p), r = lower(p);
	float d = std::fmin(smax(slab_d(q), snap(q) + 0.004f, 0.008f), smax(slab_d(r), 0.004f - snap(r), 0.008f));
	d = std::fmin(d, ledge_d(p));
	for (int i = 0; i < 8; i++) {
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.010f);
		if (h < 0.12f) h += 0.30f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 65 + i) + 0.10f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i);
		d = std::fmin(d, h);
	}
	float ring = len(V(p.x * 0.60f, 0, p.z * 1.02f - 0.03f)) - 0.88f + 0.09f * gn(p * V(2.2f, 0, 2.2f), 66);
	float soil = std::fmax(ring, p.y + 0.028f - 0.028f * gn(p * 4.0f, 67) - 0.045f * step01(0.0f, -0.35f, ring));
	return smin(d, soil, 0.028f);
}
// 这一点归谁：0 台子，1 架着的石板，2 掉低的那一截
static inline int whose(v3 p) {
	v3 r = lower(p), q = upper(p);
	if (snap0(r) > -0.05f && std::fabs(r.y) < 0.22f && r.x < 1.45f) return 2;
	return snap0(q) < 0.08f && std::fabs(q.y) < 0.21f && q.x > -1.45f ? 1 : 0;
}
static float lie(v3 p) { int k = whose(p); return k == 0 ? lie0(p) : (k == 1 ? upper(p).y + 1.0f : lower(p).y + 1.0f); }
static inline float torn(v3 p) {
	v3 q = upper(p), r = lower(p);
	return std::fmax(step01(0.030f, 0.012f, std::fabs(snap(q))) * step01(0.05f, 0.0f, snap0(q)) * step01(0.24f, 0.18f, std::fabs(q.y)), step01(0.030f, 0.012f, std::fabs(snap(r))) * step01(-0.05f, 0.0f, snap0(r)) * step01(0.24f, 0.18f, std::fabs(r.y)));
}
// 沟只在石板前沿：板面上的水都往那儿淌
static float gutter(v3 p) {
	v3 q = upper(p);
	return step01(0.20f, 0.42f, q.z) * step01(0.26f, 0.16f, std::fabs(q.y)) * step01(-0.10f, 0.22f, gn(V(q.x * 2.6f, 0.5f, 3.5f), 89)) * step01(0.60f, 0.50f, q.x);
}
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.seed = 2;
	w.gut = 0.00026f; w.gut_wide = 0.017f;
	w.fin = 0.011f;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3 p) { return p.y > 0.04f ? torn(p) : 0.0f; }

static const crack CRACK[] = {
	{norm(V(0.80f, 0.10f, 0.58f)), 0.02f, 0.030f, 1.0f, 141},
	{norm(V(0.92f, 0.30f, -0.22f)), -1.02f, 0.028f, 0.9f, 151},
	{norm(V(0.86f, 0.42f, 0.26f)), 0.98f, 0.024f, 0.7f, 161},
};
static const seam SEAM[] = {{0.985f, 0.012f, 0.014f, 171}, {0.400f, 0.016f, 0.015f, 177}};
static const float LOW = 0.17f;
static const inkline INK[] = {
	{ 1, -1.080f, 0.050f, 0.640f, 0.160f, 1},
	{ 1, -0.560f, 0.022f, 0.900f, 0.520f, 2},
	{ 1,  0.020f, 0.034f, 0.760f, 0.420f, 3},
	{-1, -0.800f, 0.045f, 0.660f, 0.160f, 4},
};
static float crown(v3 p) {
	int k = whose(p);
	if (k) return step01(0.02f, 0.13f, (k == 1 ? upper(p) : lower(p)).y);
	return step01(-0.20f, -0.02f, std::fmax(dot(E[8].n, p - LEDGE) - E[8].d, dot(E[9].n, p - LEDGE) - E[9].d));
}
static float sore(v3 p) {
	float y = lie0(p);
	return whose(p) ? 0.12f : sat(1.1f * step01(0.14f, 0.28f, y) * step01(0.42f, 0.36f, y) + 0.7f * step01(-1.15f, -1.40f, p.x) + 0.06f);
}
static const float FILM = 0.9f;
static const float PITS = 0.85f;
#include "limestone.hpp"
#include "kernels.hpp"
