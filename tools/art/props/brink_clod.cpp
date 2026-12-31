// 路沿底下水边上，拾玖：路根的土坎让水掏了脚，一块一块往外掰。贴着路根那条还站着；外头一排三块已经跟它分了家，缝里灌着水，一块比一块往外歪；再外头两块整个翻下去了，只剩一个角在水上。
// 谁做的：水。底下是硬黄土，上头一层是草根织的皮，皮比土结实，所以掰下来的每块都戴着一顶毛帽子。
// 影子：平平一条的外头，三块往外栽的方土，黑缝一道一道往下劈；越往左前头越矮、越歪。
#define VERGE_TOP 0.05f
#define VERGE_LEN 5.0f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.35f}}
static const int VAR = 144;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static float LAND(float x, float z, float y) {
	const float a = std::hypot((x - 2.60f) / 2.10f, (z - 0.92f) / 1.15f) + 0.14f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 14401);
	return std::fmax(y, mix(-0.400f, -0.64f, step01(0.35f, 1.15f, a))) + 0.020f * gn(V(x * 2.7f, 0.5f, z * 2.7f), 14402) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 14403);
}
// 一块土：脚在哪儿、半宽半高半厚、左右转、往外栽、左右歪、皮有多厚
struct lump { v3 at, half; float yaw, pitch, roll, sod; int seed; };
static const lump C[] = {
	{V(2.750f, -0.330f, 1.060f), V(1.750f, 0.235f, 0.230f),  0.03f, 0.020f,  0.012f, 0.060f, 1},
	{V(3.860f, -0.348f, 1.600f), V(0.400f, 0.225f, 0.200f),  0.10f, 0.130f, -0.070f, 0.050f, 2}, {V(2.830f, -0.378f, 1.680f), V(0.360f, 0.228f, 0.225f), -0.10f, 0.250f,  0.060f, 0.052f, 3}, {V(1.800f, -0.412f, 1.730f), V(0.420f, 0.215f, 0.215f),  0.14f, 0.330f, -0.060f, 0.050f, 4},
	{V(2.420f, -0.500f, 2.320f), V(0.380f, 0.190f, 0.220f), -0.24f, 0.520f,  0.120f, 0.050f, 5}, {V(1.080f, -0.505f, 2.360f), V(0.320f, 0.180f, 0.210f),  0.42f, 0.700f,  0.230f, 0.050f, 6}, {V(0.780f, -0.450f, 1.420f), V(0.260f, 0.170f, 0.190f), -0.32f, 0.260f,  0.200f, 0.048f, 7},
};
static thread_local int WHO = 0; static thread_local float CAP = 0;          // 哪一块；离草皮的底边多高（正的 = 在皮里）
static float lumps(v3 p) {
	float d = 9.0f;
	for (const lump& c : C) {
		const v3 g = p - c.at; const float far = len(g) - len(c.half) - 0.12f; if (far > 0.10f && far > d) continue;
		v3 q = into(g, c.yaw, c.pitch, c.roll); const v3 o = V(c.seed * 1.9f, c.seed * 0.7f, 0.3f);
		q.x += 0.040f * gn(V(q.y * 2.2f, q.z * 2.2f, 0.5f) + o, 14411) + 0.020f * gn(q * 6.5f + o, 14412); q.z += 0.060f * gn(V(q.x * 1.9f, q.y * 2.4f, 0.5f) + o, 14413) + 0.022f * gn(q * 6.0f + o, 14414);
		const float cap = q.y - (c.half.y - c.sod), hair = step01(-0.012f, 0.012f, cap), top = c.half.y + (0.050f * gn(V(q.x * 2.6f, 0.5f, q.z * 2.6f) + o, 14415) + 0.030f * std::fmax(gn(V(q.x * 7.0f, 0.5f, q.z * 7.0f) + o, 14416), 0.0f));
		// 土的断面：一片一片掰开的平茬；皮往外探出来一点，边上毛毛的
		const float rough = 0.030f * chips(q + o, 0.17f, 14417) + 0.012f * chips(q + o, 0.060f, 14418), brow = 0.030f * hair * (1.0f + 1.4f * gn(V(q.x * 9.0f, q.y * 6.0f, q.z * 9.0f) + o, 14419)), foot = 0.040f * step01(0.02f, -c.half.y, q.y);
		const float sx = std::fabs(q.x) - c.half.x - brow + foot + rough, sz = std::fabs(q.z) - c.half.z - brow + foot + rough, e = smax(smax(sx, sz, 0.026f), smax(q.y - top, -q.y - c.half.y, 0.02f), 0.018f);
		if (e < d) { d = e; WHO = c.seed; CAP = cap; }
	}
	return smax(d, 0.90f - p.z, 0.01f);
}
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return 0.80f * step01(0.46f, 0.18f, std::fabs((z - 1.62f) + 0.10f * (x - 2.6f))) * step01(1.12f, 1.35f, z); }
static float SPARED(float, float) { return 0.5f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; m.sod = 0.50f; m.grit = -0.20f; m.litter = 0.10f; (void)x; (void)z; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(3.460f, -0.440f, 2.180f), V(0.130f, 0.090f, 0.100f), 0.45f, 0.10f, 0.12f, 14430, 0.82f, 3, 0, 0.78f, 0, 0, 0.012f, 0.0f});
	q.push_back({V(4.360f, -0.410f, 1.520f), V(0.150f, 0.105f, 0.110f), -0.50f, 0.08f, -0.14f, 14431, 0.82f, 2, 0, 0.82f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 26, 14440, 0.6f, 4.5f, 1.05f, 2.7f, 0.016f, 0.042f, [](float x, float z) { return set_on(x, z) > -0.52f ? 1.0f : 0.0f; });
}
static float extra(v3 p, int* k) { *k = 21; return lumps(p); }
static float ground_skin(v3 p, float d); static Paint ground_coat(v3 p, v3 n, float flow, float cave, float edge);
static float extra_skin(v3 p, float d, int) {
	lumps(p); if (CAP > -0.01f) return ground_skin(p, d);
	return d + 0.0030f * gn(V(p.x * 16.0f, p.y * 34.0f, p.z * 16.0f), 14450) - 0.0060f * step01(0.30f, 0.12f, worley(p * 21.0f, 14451).f1) * (rnd(worley(p * 21.0f, 14451).id) < 0.25f ? 1.0f : 0.0f) + 0.0030f * step01(0.05f, 0.0f, std::fabs(gn(V(p.x * 26.0f, p.y * 5.0f, p.z * 26.0f), 14452)));          // 断面：夹着石子、断根
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	lumps(p); const float in = step01(-0.025f, 0.010f, CAP + 0.018f * gn(p * 15.0f, 14453)); Paint a = ground_coat(p, n, flow, cave, edge);
	const float wet = step01(0.14f, 0.0f, p.y - SEA + 0.03f * gn(p * 6.0f, 14454)), t = 0.082f * (1.0f + 0.30f * fbm(p * V(5.0f, 11.0f, 5.0f), 3, 14455) + 0.45f * edge) * mix(1.0f, 0.42f, cave) * mix(1.0f, 0.62f, wet); cell g = worley(p * 21.0f, 14451); const bool bit = g.f1 < 0.28f && rnd(g.id) < 0.25f;
	Paint b{V(1.10f, 1.0f, 0.84f) * (bit ? 1.7f * t : t), mix(0.90f, 0.62f, wet), 0.25f + 0.4f * wet}; Paint c; c.alb = mix(b.alb, a.alb, in); c.rough = mix(b.rough, a.rough, in); c.damp = mix(b.damp, a.damp, in);
	LEANING = 0.35f * in * step01(0.5f, 0.95f, n.y); return c;
}
#include "verge_skin.hpp"
