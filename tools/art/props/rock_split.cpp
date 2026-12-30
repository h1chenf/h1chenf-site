// 裂开的大石：两米三宽、一人不到高的一整块岩石，当中劈开一道口子，右半边往外歪了几度、沉下去半尺。
// 口子顺着镜头的方向走，看得见后头的雾；左半边的断面朝右，逆光斜着扫进来。口子里卡着一块掉下来的石头。
#include "core.hpp"
static const box BOX = {{-1.36f, -0.12f, -0.90f}, {1.62f, 1.68f, 1.00f}};
#include "erode.hpp"

// 没裂开以前的整块。每个面：朝哪边（0 右，90 镜头）、往上仰多少、离轴心多远
static const plane H[] = {
	face( 170, 0.16f, 1.10f), face( 131, 0.02f, 0.92f), face(  97, 0.12f, 0.64f), face(  36, 0.46f, 1.00f), face(   4, 0.42f, 1.26f),
	face( -40, 0.26f, 1.00f), face( -86, 0.16f, 0.66f), face(-138, 0.20f, 0.94f),
	side(-0.24f, 1.0f, 0.12f, 1.40f), side(0.46f, 1.0f, 0.10f, 1.47f), side(-0.95f, 1.0f, 0.28f, 1.34f), side(0.02f, 1.0f, 1.10f, 1.24f),
};
static inline v3 bend(v3 p) { return p + V(gn(p * 1.3f, 1), 0.4f * gn(p * 1.3f + V(31, 0, 0), 2), gn(p * 1.3f + V(0, 47, 0), 3)) * 0.075f; }
static inline float lie(v3 q) { return q.y + 0.19f * q.x - 0.07f * q.z + 0.020f * gn(q * 1.9f, 71); }       // 岩层往右边沉下去十来度
// 裂口：0 就在断面上，负的归左半，正的归右半
static inline float cut0(v3 q) { return 0.978f * q.x + 0.17f * q.z + 0.115f * q.y - 0.075f; }
static float cut(v3 q) { return cut0(q) + 0.040f * gn(q * 1.7f, 11) + 0.026f * facets(q, 0.34f, 12) + 0.016f * strata(lie(q), q, 0.17f, 13, 0.6f) + 0.007f * facets(q, 0.11f, 14); }
static inline v3 right_half(v3 p) { return into(p - V(0.050f, -0.070f, 0.03f), 0.035f, -0.02f, -0.090f); }

static float whole(v3 q) {
	v3 w = bend(q);
	float rim, d = hull(w, H, 12, 0.075f, &rim);
	if (d > 0.35f || d < -0.40f) return d;
	float y = lie(q);
	v3 r = V(q.x + 0.25f * q.z, y, q.z - 0.25f * q.x);
	d -= 0.046f * strata(y, q, 0.27f, 21, 0.80f) + 0.014f * strata(y + 0.03f, q, 0.075f, 22, 0.45f);        // 一级一级的岩层
	d += 0.030f * facets(q, 0.42f, 23) + 0.012f * facets(q + V(3, 0, 0), 0.15f, 24);
	// 顺着节理掉了几块：只掉靠边的，掉的地方退进去一级
	float e = blocks(r, V(0.40f, 0.26f, 0.36f), 25), g = step01(0.62f, 0.64f, e) * step01(0.34f, 0.16f, rim);
	d += g * (0.050f + 0.12f * (e - 0.62f) / 0.38f);
	// 老水位咬进去的一道槽，左头深、右头浅
	d += 0.085f * bell(y - 0.30f, 0.045f) * step01(0.45f, -0.50f, q.x) * step01(-0.25f, 0.20f, gn(q * 1.6f, 26));
	return d;
}

// 掉下来的：口子里卡着一块，脚下几块大小不一的，半埋着
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{ 0.165f, 0.640f, 0.300f}, {0.150f, 0.105f, 0.150f},  0.60f,  0.35f,  0.42f},
	{{ 0.045f, 0.060f, 0.690f}, {0.200f, 0.120f, 0.130f},  0.35f, -0.15f, -0.22f},
	{{ 0.395f, 0.015f, 0.780f}, {0.120f, 0.080f, 0.095f}, -0.50f,  0.20f,  0.25f},
	{{-0.255f, 0.000f, 0.770f}, {0.085f, 0.060f, 0.070f},  0.90f,  0.10f, -0.30f},
	{{ 1.290f, 0.010f, 0.300f}, {0.130f, 0.095f, 0.150f},  0.20f,  0.25f, -0.28f},
	{{ 0.590f, -0.005f, 0.860f}, {0.055f, 0.045f, 0.050f}, 0.30f,  0.40f,  0.10f},
	{{-1.130f, 0.000f, 0.360f}, {0.110f, 0.075f, 0.120f}, -0.35f, -0.15f,  0.22f},
};
static float base(v3 p) {
	v3 q = right_half(p);
	float a = whole(p), b = whole(q);
	float d = std::fmin(smax(a, cut(p) + 0.006f, 0.010f), smax(b, 0.006f - cut(q), 0.010f));
	d = smax(d, -(brick(into(p - V(0.040f, 1.215f, 0.475f), 0.20f, 0.10f, -0.30f), V(0.085f, 0.135f, 0.125f), 0.010f) + 0.010f * facets(p, 0.08f, 15)), 0.008f);      // 口子边上剩的一根薄片，留不住，掉了
	for (int i = 0; i < 7; i++) {
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.010f);
		if (h < 0.12f) h += 0.30f * L[i].r.y * facets(g + V(i * 2.3f, 0, 0), L[i].r.x * 1.1f, 65 + i) + 0.10f * L[i].r.y * facets(g, L[i].r.x * 0.4f, 85 + i);
		d = std::fmin(d, h);
	}
	// 脚下一圈泥，把碎块连在一起
	float ring = len(V(p.x * 0.74f, 0, p.z * 1.06f - 0.05f)) - 0.93f + 0.10f * gn(p * V(2.2f, 0, 2.2f), 66);
	float soil = std::fmax(ring, p.y + 0.030f - 0.030f * gn(p * 4.0f, 67) - 0.050f * step01(0.0f, -0.35f, ring));
	return smin(d, soil, 0.030f);
}
static inline float torn(v3 p) {                        // 离断面多近：1 就在断面上
	return std::fmax(step01(0.030f, 0.012f, std::fabs(cut(p))) * step01(0.06f, 0.00f, cut0(p)), step01(0.030f, 0.012f, std::fabs(cut(right_half(p)))) * step01(-0.06f, 0.00f, cut0(right_half(p))));
}

// 雨冲出沟来的只有两处：右半块的右上沿、左半块的左肩。别处的层和平面留着
static float gutter(v3 p) {
	float r = step01(0.42f, 0.62f, p.x) * step01(1.15f, 0.95f, p.x) + 0.8f * step01(-0.40f, -0.55f, p.x) * step01(-0.95f, -0.80f, p.x);
	return sat(r) * step01(0.30f, 0.62f, p.y) * step01(-0.05f, 0.25f, gn(p * V(1.7f, 0.4f, 1.7f), 89) + 0.12f);
}
extern "C" void prepare() {
	if (form_only(base)) return;
	weather(base, lie, torn, gutter, wear());
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static inline bool is_right(v3 p) { return cut0(p) + cut0(right_half(p)) > 0; }
static float bed(v3 p) { return lie(is_right(p) ? right_half(p) : p); }
static float fresh(v3 p) { return p.y > 0.05f ? torn(p) : 0.0f; }

static const crack CRACK[] = {
	{norm(V(0.90f, 0.10f, 0.42f)), -0.52f, 0.034f, 1.0f, 141},
	{norm(V(0.95f, -0.28f, 0.10f)), 0.74f, 0.028f, 0.9f, 151},
	{norm(V(0.55f, 0.82f, 0.15f)), 0.92f, 0.030f, 0.8f, 161},
};
static const seam SEAM[] = {{0.845f, 0.018f, 0.016f, 171}, {0.480f, 0.016f, 0.015f, 177}};
static const float LOW = 0.20f;
static const inkline INK[] = {
	{ 1, -0.420f, 0.060f, 1.180f, 0.300f, 1},
	{ 1, -0.640f, 0.018f, 1.080f, 0.560f, 2},
	{ 1,  0.560f, 0.024f, 1.020f, 0.380f, 3},
	{-1, -0.300f, 0.050f, 1.200f, 0.300f, 4},
	{-1,  0.420f, 0.020f, 1.050f, 0.420f, 5},
};
static float crown(v3 p) {
	v3 q = is_right(p) ? right_half(p) : p;
	float d = -1e9f;
	for (int i = 8; i < 12; i++) d = std::fmax(d, dot(H[i].n, q) - H[i].d);
	return step01(-0.24f, -0.03f, d);
}
static float sore(v3 p) {
	float y = bed(p);
	return sat(1.1f * step01(0.10f, 0.22f, y) * step01(0.36f, 0.30f, y) + 0.8f * step01(0.60f, 0.72f, y) * step01(0.83f, 0.78f, y) + 0.6f * step01(-0.70f, -0.95f, p.x) + 0.05f);
}
static const float FILM = 0.9f;
static const float PITS = 0.90f;
#include "limestone.hpp"
#include "kernels.hpp"
