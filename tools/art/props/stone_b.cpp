// 卧石：半人不到高、两米来宽的岩层，往右边沉下去。右头裂开一大块，滑下去半寸；上头一个水窝，窝口往外淌，淌过的地方黑一道。踩得上去。
#include "core.hpp"
static const box BOX = {{-1.20f, -0.10f, -0.66f}, {1.24f, 0.78f, 0.78f}};
#include "erode.hpp"

// 每一层：底、顶、往哪儿错开、每个方向伸多远（右、右前、前、左前、左、左后、后、右后）。厚薄差得多，薄的软，缩进去
struct layer { float lo, hi, x, z, r[8]; };
static const layer S[] = {
	{-0.30f, 0.190f,  0.00f, 0.00f, {1.00f, 0.88f, 0.46f, 0.84f, 1.02f, 0.80f, 0.46f, 0.84f}},
	{ 0.180f, 0.245f, -0.02f, -0.03f, {0.90f, 0.80f, 0.38f, 0.76f, 0.93f, 0.74f, 0.42f, 0.74f}},
	{ 0.240f, 0.520f, -0.05f, 0.03f, {0.96f, 0.78f, 0.45f, 0.72f, 0.97f, 0.76f, 0.44f, 0.76f}},
	{ 0.515f, 0.575f, -0.50f, -0.06f, {0.36f, 0.34f, 0.33f, 0.40f, 0.44f, 0.40f, 0.30f, 0.38f}},
};
static inline v3 lie(v3 p) { return into(p - V(0, 0.02f, 0), 0.10f, -0.030f, -0.070f); }
static inline v3 slid(v3 p) { return into(p - V(0.055f, -0.045f, 0.03f), 0.04f, -0.050f, -0.175f); }      // 右头滑下去的那块
static inline float split(v3 p) { return 0.95f * p.x - 0.22f * p.y + 0.22f * p.z - 0.36f + 0.030f * gn(p * 4.0f, 11) + 0.012f * gn(p * 11.0f, 12); }
static float bed(v3 p) { return (split(p) < 0 ? lie(p) : slid(p)).y + 0.012f * gn(p * 2.6f, 71); }

static float stack(v3 q, v3 p) {
	float d = 1e9f;
	for (int i = 0; i < 4; i++) {
		float o = -1e9f;
		for (int k = 0; k < 8; k++) {
			float a = (k * 45.0f + 26.0f * (rnd1(k, 31 + i % 3) - 0.5f)) * 0.01745329f;
			o = std::fmax(o, (q.x - S[i].x) * std::cos(a) + (q.z - S[i].z) * std::sin(a) - S[i].r[k] + 0.05f * (rnd1(k, 41 + i) - 0.5f));
		}
		o += 0.034f * facets(p + V(0, i * 2.0f, 0), 0.30f, 51 + i) + 0.014f * facets(p + V(i * 1.3f, 0, 0), 0.12f, 55 + i);
		float y = std::fmax(S[i].lo - q.y, q.y - S[i].hi - 0.012f * gn(p * 3.0f, 59 + i));
		d = i ? smin(d, smax(o, y, 0.016f), 0.008f) : smax(o, y, 0.016f);
	}
	return d;
}
// 掉在前头的两块，半埋着
struct lump { v3 at, r; float yaw, pitch, roll; };
static const lump L[] = {
	{{-0.60f, 0.010f, 0.56f}, {0.230f, 0.125f, 0.130f},  0.35f,  0.20f, -0.16f},
	{{ 0.64f, -0.010f, 0.58f}, {0.170f, 0.100f, 0.110f}, -0.45f,  0.15f,  0.12f},
};

static float base(v3 p) {
	v3 w = p + V(gn(p * 1.9f, 1), 0.35f * gn(p * 1.9f + V(31, 0, 0), 2), gn(p * 1.9f + V(0, 47, 0), 3)) * 0.045f;
	v3 q = lie(w), r = slid(w);
	float cut = split(w);
	float a = stack(q, p);
	// 水窝：底平、边陡，窝口开在前沿
	float e = std::sqrt(sqr((q.x + 0.02f) / 0.27f) + sqr((q.z - 0.10f) / 0.17f)) + 0.24f * gn(V(q.x * 6.0f, 0, q.z * 6.0f), 81);
	float hole = std::fmax((e - 1.0f) * 0.17f, 0.468f - q.y);
	{ float t = sat((q.z - 0.20f) / 0.42f), ly = mix(0.490f, 0.462f, t); hole = std::fmin(hole, seg(V(q.x, std::fmin(q.y, ly), q.z), V(0.02f, 0.490f, 0.20f), V(0.10f, 0.462f, 0.62f), 0.038f, 0.050f)); }
	a = smax(a, -hole, 0.016f);
	// 前沿冲出来的两簇沟
	// 上沿是一段长的平边，沟从边底下才开始；边上只有水窝口和左头一处缺口
	static const rills R1 = {-0.80f, -0.52f, 4, 0.026f, 0.34f, 21}, R3 = {0.56f, 0.82f, 3, 0.016f, 0.24f, 23};
	if (q.z > 0.05f && q.y > 0.20f) a += rill_d(q.x, 0.56f - q.y, R1) * step01(0.10f, 0.26f, q.z);
	float b = stack(r, p + V(0, 3, 0));
	if (r.z > 0.05f && r.y > 0.20f) b += rill_d(r.x, 0.46f - r.y, R3) * step01(0.10f, 0.26f, r.z) * step01(0.50f, 0.45f, r.y);
	float d = std::fmin(smax(a, cut, 0.014f), smax(b, 0.030f - cut, 0.014f));
	// 层缝：有的地方咬得深，有的地方是合着的
	float y = cut < 0 ? q.y : r.y;
	d += 0.050f * bell(y - 0.182f, 0.011f) * step01(-0.15f, 0.25f, gn(p * V(2.1f, 0, 2.1f), 61)) + 0.022f * bell(y - 0.390f, 0.008f) * step01(0.0f, 0.3f, gn(p * V(2.3f, 0, 2.3f), 63));
	for (int i = 0; i < 2; i++) {
		v3 g = into(p - L[i].at, L[i].yaw, L[i].pitch, L[i].roll);
		float h = brick(g, L[i].r, 0.012f);
		if (h < 0.10f) h += 0.030f * facets(g + V(i * 2.3f, 0, 0), 0.17f, 65 + i) + 0.008f * facets(g, 0.06f, 85 + i);
		d = smin(d, h, 0.008f);
	}
	// 碎块之间、脚下一圈垫着土石，连成一件
	return smin(d, std::fmax(len(V(p.x * 0.92f, 0, p.z * 1.36f - 0.10f)) - 1.0f, p.y + 0.022f - 0.035f * gn(p * 5.0f, 67)), 0.03f);
}
static float fresh(v3 p) { return step01(0.15f, 0.29f, gn(p * 1.8f + V(4, 2, 7), 91)) * step01(0.10f, 0.22f, p.y); }

extern "C" void prepare() {
	auto any = [](v3 p, v3 n) { return step01(0.17f, 0.30f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - 0.75f * fresh(p)) * (1.0f - 0.85f * step01(0.80f, 0.97f, n.y)) * mix(1.0f, 0.22f, step01(0.40f, 0.47f, bed(p))); };
	fill(G, BOX.lo, BOX.hi, 0.012f, [](v3 p) { return base(p) + 0.005f * gn(p * 16.0f, 81); });
	erode(G, 60000, 200, 0.00034f, 0.032f, 0.30f, 0.55f, 1, any);
	redistance(G, 6);
	field big = G;
	fill(G, BOX.lo, BOX.hi, 0.006f, [&](v3 p) {
		float d = big.at(p);
		if (std::fabs(d) > 0.06f) return d;
		float f = fresh(p);
		d += f * (0.012f * facets(p * V(1, 1.5f, 1), 0.085f, 95) + 0.004f * facets(p, 0.036f, 96));
		d += 0.0045f * (1 - f) * facets(p * V(1.4f, 1.0f, 1.4f), 0.060f, 97) * step01(-0.1f, 0.25f, gn(p * 3.0f, 98));
		return d + 0.0020f * gn(p * 42.0f, 83);
	});
	erode(G, 110000, 260, 0.00028f, 0.016f, 0.18f, 0.45f, 2, any);
	redistance(G, 6);
	big = G;
	fill(G, BOX.lo, BOX.hi, 0.0035f, [&](v3 p) { float d = big.at(p); return std::fabs(d) > 0.03f ? d : d + 0.0009f * gn(p * 95.0f, 84); });
	erode(G, 260000, 150, 0.00020f, 0.0085f, 0.10f, 0.40f, 3, any);
	soften(G, 2, 0.45f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }

static const crack CRACK[] = {
	{norm(V(0.93f, 0.12f,  0.34f)), -0.42f, 0.030f, 1.0f, 141},
	{norm(V(0.88f, -0.25f, -0.30f)), 0.18f, 0.026f, 0.9f, 151},
	{norm(V(0.95f, 0.20f, 0.10f)),   0.71f, 0.030f, 0.8f, 161},
};
static const seam SEAM[] = {{0.415f, 0.016f, 0.015f, 171}, {0.090f, 0.018f, 0.017f, 177}};
static const float LOW = 0.15f;
static const inkline INK[] = {
	{ 1,  0.105f, 0.050f, 0.455f, 0.130f, 1},          // 水窝口淌下来的，最宽
	{ 1, -0.660f, 0.018f, 0.470f, 0.250f, 2},
	{ 1,  0.690f, 0.022f, 0.400f, 0.170f, 3},
	{-1, -0.300f, 0.045f, 0.500f, 0.160f, 4},
	{-1,  0.400f, 0.018f, 0.440f, 0.260f, 5},
};
static float crown(v3 p) { return step01(0.360f, 0.520f, bed(p)); }
static float sore(v3 p) {                               // 层缝底下、裂口两边、左头背风的地方；正面当中那片留平
	float y = bed(p), c = std::fabs(split(p));
	float under = std::fmax(step01(0.05f, 0.12f, y) * step01(0.19f, 0.17f, y), step01(0.24f, 0.26f, y) * step01(0.34f, 0.28f, y));
	return sat(1.1f * under + 0.9f * step01(0.16f, 0.04f, c) + 0.9f * step01(-0.62f, -0.82f, p.x) + 0.06f);
}
static const float FILM = 0.8f;
static const float PITS = 0.85f;
#include "limestone.hpp"
#include "kernels.hpp"
