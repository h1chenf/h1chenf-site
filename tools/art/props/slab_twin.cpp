// 两道长石板的桥，八米的沟：四条长石板两两并排，搭在溪当中一块搬不动的大石头上。左边两条好好的；右边朝镜头那条叫发大水的木头撞下去了，一头还搁在大石头肩上，一头斜插进水里，人就走里头剩的那条。
// 谁做的：采石头的人顺着石缝打一排楔子，把整条石板撑下来，抬到这儿一搭，没垒桥墩；大石头顶上凿平一块，垫了两片薄石头找平。怎么坏的：发大水冲的，木头还卡在大石头后头。
// 影子：一道长而平的黑边，当中一块圆背的石头顶着，底下两个亮洞；右边那个洞里斜着插下去一长条，正冲着光。大石头是山溪里的，左边缓、右边断。
#define TAME
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
static const box BOX = {{-4.02f, -1.66f, -1.46f}, {4.02f, 0.74f, 1.72f}};
#define FLOOR_Y -1.62f
#include "erode.hpp"
static const float WATER = -0.90f;
static const block BLOCK[] = {
	{V(-1.720f, -0.148f, -0.330f), V(2.290f, 0.148f, 0.690f),  0.006f,  0.004f, -0.004f, 5101, 0.36f, 1, 0, 1.00f, 0.020f, 0.05f, 0.014f, 0},          // 左边里头那条，人走的
	{V(-1.850f, -0.156f, 0.700f), V(2.120f, 0.142f, 0.290f),  -0.010f, 0.030f, -0.006f, 5102, 0.40f, 2, 0, 0.96f, 0.008f, 0.04f, 0.018f, 0},           // 左边朝镜头那条，窄些；底下一溜楔眼
	{V(2.330f, -0.140f, -0.320f), V(1.700f, 0.136f, 0.680f),  -0.008f, -0.006f, 0.004f, 5103, 0.38f, 2, 0, 1.04f, 0.022f, 0.06f, 0.012f, 0.0f},         // 右边里头那条
	{V(2.200f, -0.800f, 0.930f), V(1.500f, 0.138f, 0.300f),    0.110f, 0.090f, -0.372f, 5104, 0.42f, 2, 0, 1.02f, 0.006f, 0.05f, 0.018f, 0},             // 撞下去的那条，斜插在水里
	// 大石头顶上垫的薄片
	{V(0.300f, -0.330f, 0.640f), V(0.130f, 0.036f, 0.120f),    0.300f, 0.050f, 0.060f, 5111, 0.80f, 1, 0, 0.90f, 0, 0, 0, 0},
	{V(0.960f, -0.316f, 0.180f), V(0.150f, 0.040f, 0.130f),   -0.200f, 0.040f, -0.080f, 5112, 0.80f, 2, 0, 0.84f, 0, 0, 0, 0},
	// 右岸：毛石干垒的，冲掉了一块
	{V(3.640f, -0.410f, -0.300f), V(0.360f, 0.130f, 0.700f),   0.030f, 0.010f, -0.020f, 5121, 0.62f, 1, 0, 0.80f, 0, 0.05f, 0.020f, 0},
	{V(3.560f, -0.392f, 0.720f), V(0.400f, 0.120f, 0.330f),   -0.070f, 0.040f, 0.030f, 5122, 0.66f, 2, 0, 0.76f, 0, 0.05f, 0.020f, 0},
	{V(3.720f, -0.660f, 0.520f), V(0.290f, 0.126f, 0.560f),    0.060f, 0.030f, -0.030f, 5123, 0.74f, 1, 0, 0.66f, 0, 0.05f, 0.022f, 0},
	{V(3.600f, -0.670f, -0.500f), V(0.400f, 0.130f, 0.520f),  -0.030f, 0.000f, 0.020f, 5124, 0.78f, 1, 0, 0.56f, 0, 0, 0.018f, 0},
	{V(3.560f, -0.930f, 0.560f), V(0.440f, 0.138f, 0.640f),   -0.040f, 0.030f, 0.030f, 5125, 0.78f, 2, 0, 0.56f, 0, 0.06f, 0.020f, 0},
	{V(3.660f, -1.220f, 0.440f), V(0.350f, 0.150f, 0.780f),    0.050f, 0.030f, -0.030f, 5126, 0.84f, 1, 0, 0.48f, 0, 0.05f, 0.020f, 0},
	{V(3.560f, -1.500f, 0.480f), V(0.440f, 0.150f, 0.800f),   -0.050f, 0.020f, 0.020f, 5127, 0.88f, 1, 0, 0.44f, 0, 0, 0, 0},
	{V(2.980f, -1.420f, 0.420f), V(0.230f, 0.130f, 0.200f),    0.700f, 0.150f, 0.250f, 5128, 0.85f, 2, 0, 0.60f, 0, 0, 0.018f, 0},          // 冲下来的那块
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static const bool AWAKE = (lay(BLOCK, NB, BOX), true);
// 卡在大石头后头的木头：一截发大水冲来的树，根朝左，枝子断得只剩几根茬
static const v3 T0[] = {V(0.80f, -1.16f, -1.14f), V(1.26f, -0.78f, -1.20f), V(1.66f, -0.44f, -1.27f), V(2.02f, -0.06f, -1.22f), V(2.34f, 0.20f, -1.28f), V(2.56f, 0.56f, -1.24f)};
static const v3 T1[] = {V(1.92f, -0.17f, -1.23f), V(2.24f, 0.02f, -1.11f), V(2.60f, 0.10f, -1.15f), V(2.92f, 0.10f, -1.20f), V(3.20f, 0.24f, -1.16f)};      // 右边一根长的，先平着出去再翘起来
static const v3 T2[] = {V(2.36f, 0.24f, -1.27f), V(2.30f, 0.38f, -1.22f), V(2.18f, 0.47f, -1.24f)};                                                         // 左边只剩一截短茬
static const v3 T7[] = {V(2.66f, 0.10f, -1.16f), V(2.84f, 0.00f, -1.08f), V(3.04f, 0.01f, -1.12f)};
static const v3 T3[] = {V(0.90f, -1.08f, -1.14f), V(0.72f, -0.78f, -1.06f), V(0.40f, -0.72f, -1.20f)};
// 前头那条石板跟大石头当中也卡着几根
static const v3 T4[] = {V(1.06f, -0.98f, 1.24f), V(1.30f, -0.62f, 1.10f), V(1.44f, -0.44f, 0.82f), V(1.36f, -0.26f, 0.52f)};
static const v3 T5[] = {V(1.62f, -0.92f, 0.62f), V(1.40f, -0.66f, 0.84f), V(1.12f, -0.52f, 1.12f), V(0.92f, -0.60f, 1.30f)};
static const v3 T6[] = {V(1.30f, -0.62f, 1.10f), V(1.50f, -0.52f, 1.26f), V(1.70f, -0.62f, 1.34f)};
static const strand STRAND[] = {{T0, 6, 0.112f, 0.052f, 11, 5151}, {T1, 5, 0.044f, 0.011f, 11, 5152}, {T2, 3, 0.030f, 0.021f, 11, 5153}, {T7, 3, 0.015f, 0.007f, 11, 5158}, {T3, 3, 0.052f, 0.018f, 11, 5154}, {T4, 4, 0.024f, 0.010f, 11, 5155}, {T5, 4, 0.019f, 0.008f, 11, 5156}, {T6, 3, 0.012f, 0.007f, 11, 5157}};
static const bool STRUNG = (string_up(STRAND, 8, 0.30f), true);
// 断头：撕出来的长茬，不是锯平的
static on_cord limbs(v3 p, float far = 0.12f) {
	on_cord o = cords(p, far);
	if (o.which == 0 || o.which == 2) {
		const float left = CORDS[o.which].s.back() - o.along, k = o.which ? 0.45f : 1.0f, c = std::cos(o.around), e = std::sin(o.around);
		o.d = std::fmax(o.d, (k * (0.085f + 0.10f * gn(V(c * 1.6f, 0.5f, e * 1.6f), 5159 + o.which) + 0.07f * gn(V(c * 5.0f, 0.5f, e * 5.0f), 5169)) - left) * 0.55f);
	}
	return o;
}

// ---------------- 山溪里原来就在的石头 ----------------
static inline v3 warp(v3 p, float a) { return p + V(gn(p * 1.5f, 5161), 0.5f * gn(p * 1.5f, 5162), gn(p * 1.5f, 5163)) * a + V(gn(p * 5.0f, 5164), 0.5f * gn(p * 5.0f, 5165), gn(p * 5.0f, 5166)) * (0.18f * a); }
// 当中那块：圆背，左边缓，右边顺着节理断下去；水线上叫石子磨进去一道槽
static const v3 CM = {0.300f, -1.050f, 0.050f};
static const plane HM[] = {face(-8, 0.35f, 1.02f), face(40, 0.45f, 1.18f), face(80, 0.50f, 1.34f), face(120, 0.55f, 1.32f), face(160, 0.75f, 1.32f), face(196, 0.85f, 1.34f), face(232, 0.6f, 1.30f), face(275, 0.45f, 1.34f), face(320, 0.45f, 1.14f),
	side(-0.10f, 1.0f, 0.10f, 0.715f), side(-0.62f, 1.0f, 0.30f, 0.900f), side(0.10f, 1.0f, 0.62f, 1.000f), side(0.80f, 1.0f, 0.15f, 1.040f)};
static inline float lieM(v3 e) { return e.y + 0.30f * e.x - 0.10f * e.z + 0.014f * gn(e * 2.2f, 5171); }
static float sM(v3 p) {
	v3 e = p - CM, w = warp(e, 0.090f);
	float rim, d = hull(w, HM, 13, 0.110f, &rim);
	if (d > 0.30f || d < -0.30f) return d;
	const float y = lieM(e);
	d -= 0.030f * strata(y, e, 0.230f, 5172, 0.8f) * step01(-0.35f, 0.25f, gn(e * 1.6f, 5173));
	d += 0.050f * bell(p.y - WATER + 0.030f + 0.030f * gn(V(e.x * 2.0f, 0.5f, e.z * 2.0f), 5174), 0.095f) * step01(-0.30f, 0.20f, gn(e * V(1.8f, 0.4f, 1.8f), 5175) + 0.25f);      // 水线上磨进去的一道
	d += 0.10f * std::fmax(chips(e * V(0.6f, 1.0f, 0.6f), 0.34f, 5176) - 0.12f, 0.0f) * step01(0.30f, 0.08f, rim);
	d = smax(d, std::fmin(p.y + 0.352f + 0.006f * gn(e * 9.0f, 5177), 0.62f - std::fabs(e.x - 0.10f + 0.06f * gn(e * 3.0f, 5178))), 0.010f);        // 顶上凿平了一块，坐石板
	return d + 0.016f * facets(e, 0.30f, 5179) + 0.006f * facets(e, 0.11f, 5180);
}
// 左岸：山溪边上本来就有的石棚子，石板直接搁上去
static const v3 CL = {-3.620f, -0.980f, 0.040f};
static const plane HL[] = {face(-10, 0.30f, 0.62f), face(30, 0.36f, 0.92f), face(82, 0.22f, 1.20f), face(120, 0.3f, 1.22f), face(180, 0.0f, 0.60f), face(262, 0.3f, 1.16f), face(318, 0.4f, 1.02f), side(0.05f, 1.0f, 0.06f, 0.664f), side(0.80f, 1.0f, 0.46f, 0.905f)};
static inline float lieL(v3 e) { return e.y - 0.16f * e.x + 0.07f * e.z + 0.012f * gn(e * 2.4f, 5181); }
static float sL(v3 p) {
	v3 e = p - CL, w = warp(e, 0.070f);
	float rim, d = hull(w, HL, 9, 0.030f, &rim);
	if (d > 0.30f || d < -0.30f) return d;
	const float y = lieL(e);
	d -= 0.075f * strata(y, e, 0.190f, 5182, 0.8f) + 0.014f * strata(y + 0.02f, e, 0.052f, 5183, 0.35f);
	d += 0.12f * std::fmax(chips(e * V(0.7f, 1.4f, 0.7f), 0.28f, 5184) - 0.10f, 0.0f) * step01(0.24f, 0.08f, rim);
	return d + 0.020f * facets(e, 0.26f, 5185) + 0.007f * facets(e, 0.09f, 5186);
}
static const int BIG = 2;
static float boulder(int i, v3 p) { return i ? sL(p) : sM(p); }
static float bed_of_creek(v3 p, int* who) {
	float d = 0.35f; *who = -1; const float a = std::fabs(p.x - CM.x) - 1.80f, b = p.x + 2.62f;
	if (a < d) { const float v = a > 0.15f ? a : sM(p); if (v < d) { d = v; *who = 0; } }
	if (b < d) { const float v = b > 0.15f ? b : sL(p); if (v < d) { d = v; *who = 1; } }
	return d;
}
// 楔眼：采石头的人顺着石缝打的一排方孔，石头一裂两半，边上就留下半个半个的。第几块、哪条棱（y、z 的正负）、从哪儿到哪儿、多密
struct wedge { int b; float ys, zs, x0, x1, gap; int seed; };
static const wedge WEDGE[] = {{1, -1, 1, -1.86f, 0.42f, 0.205f, 5191}, {3, 1, 1, -1.10f, 1.30f, 0.190f, 5192}};
static float wedges(v3 p) {
	float d = 9.0f;
	for (const wedge& w : WEDGE) {
		const block& b = BLOCK[w.b]; const v3 e = to_block(p, b, LAID[w.b]);
		if (std::fabs(e.z - w.zs * b.half.z) > 0.16f || std::fabs(e.y - w.ys * b.half.y) > 0.22f || e.x < w.x0 - 0.1f || e.x > w.x1 + 0.1f) continue;
		const int i = (int)std::floor((e.x - w.x0) / w.gap); if (i < 0) continue;
		const float r = rnd1(i, w.seed), c = w.x0 + (i + 0.5f + 0.22f * (r - 0.5f)) * w.gap; if (c > w.x1 || rnd1(i, w.seed + 1) < 0.14f) continue;
		const float deep = 0.075f + 0.045f * rnd1(i, w.seed + 2), wide = 0.030f + 0.010f * rnd1(i, w.seed + 3), in = 0.026f + 0.012f * rnd1(i, w.seed + 4), lean = 0.18f * (rnd1(i, w.seed + 5) - 0.5f);
		const float u = (b.half.y - w.ys * e.y) / deep, q = std::fmax(std::fmax(std::fabs(e.x - c - lean * u * deep) - wide * (1.0f - 0.35f * u), u - 1.0f > 0 ? (u - 1.0f) * deep : -0.05f), b.half.z - in * (1.0f - 0.4f * u) - w.zs * e.z);
		d = std::fmin(d, q + 0.0025f * gn(e * 40.0f, 5193));
	}
	return d;
}
// 石板朝下那一面没人剁，厚一段薄一段
static inline v3 hewn(v3 p) { const float k = step01(-0.05f, -0.22f, p.y) * step01(-0.46f, -0.34f, p.y); return k > 0 ? p + V(0, k * (0.055f * gn(V(p.x * 0.9f, 0.5f, p.z * 0.8f), 5195) + 0.022f * gn(V(p.x * 2.9f, 1.5f, p.z * 2.2f), 5196)), 0) : p; }
static float stones(v3 p, int* w, v3* e) { const float d = blocks(BLOCK, hewn(p), w, e); return d < 0.05f ? smax(d, -wedges(p), 0.006f) : d; }
struct hit { float d; int kind, id; v3 e; float over; };
static hit nearest(v3 p) {
	hit h{9, 4, 0, p, 9};
	int w; v3 e = p;
	float m = bed_of_creek(p, &w); if (w >= 0) h = {m, 4, w, p, 9};
	float b = stones(p, &w, &e); if (b < h.d && w >= 0) h = {b, 3, w, e, 9};
	on_cord o = limbs(p, 0.05f); if (o.which >= 0 && o.d < h.d) h = {o.d, 10, o.which, p, 9};
	return h;
}
static float base(v3 p) { int w; return std::fmin(std::fmin(bed_of_creek(p, &w), stones(p, nullptr, nullptr)), limbs(p, 0.10f).d); }
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0072f, base, 3.0f);
	auto dry = [](v3 p, v3 n) { return limbs(p, 0.03f).which >= 0 ? 0.0f : step01(-1.05f, -0.80f, p.y) * (n.y > 0.93f && std::fabs(p.z + 0.02f) < 0.30f ? 0.1f : 1.0f); };
	knock(G, 620, 0.012f, 0.060f, 5201, dry);
	soften(G, 5, 0.50f, [](v3 p) { return limbs(p, 0.03f).which >= 0 ? 0.0f : step01(-0.78f, -0.94f, p.y + 0.05f * gn(p * 3.0f, 5202)); });      // 水底下磨得圆，水面上还有棱
	soften(G, 1, 0.40f, [](v3) { return 1.0f; });
	erode(G, 90000, 200, 0.00010f, 0.0150f, 0.25f, 0.45f, 5203, [](v3 p, v3 n) { return limbs(p, 0.03f).which >= 0 ? 0.0f : step01(-1.20f, -0.92f, p.y) * step01(-0.3f, 0.0f, n.y) * step01(0.97f, 0.75f, n.y); });
	knock(G, 320, 0.010f, 0.034f, 5204, dry, true);
	keep_big(G, 0.002f, 3000);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float earth(v3) { return 9.0f; }
static float pebbles(v3) { return 9.0f; }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z + 0.02f, 0.30f) * step01(-0.30f, -0.10f, p.y); }
static float FRESH(v3 p) { const float w = wedges(p); return 0.45f * step01(0.02f, 0.0f, w); }
#define FOOT(p) ((p).y + 1.62f)
static const float LOW = 0.10f;
static const inkline INK[] = {{1, -3.20f, 0.030f, -0.30f, -0.80f, 1}, {1, -2.86f, 0.018f, -0.28f, -0.66f, 2}, {1, 0.02f, 0.026f, -0.34f, -0.84f, 3}, {1, 0.78f, 0.020f, -0.34f, -0.80f, 4}, {1, -1.30f, 0.016f, -0.02f, -0.28f, 5}, {1, 3.30f, 0.022f, -0.28f, -0.70f, 6}};
static float lie(v3 p);
#define ROCK_BED(p) lie(p)
#define ROCK_LIP(p) (-walk(p))
// 水线上下：一湿一干的那一圈发黑，长着滑腻的绿苔，上沿一缕一缕；再高一点是溅湿的
static inline float tide(v3 p) { return step01(-0.055f, -0.175f, p.y - WATER - 0.16f + 0.030f * gn(V(p.x * 3.0f, 0.5f, p.z * 3.0f), 5211) + 0.022f * gn(V(p.x * 17.0f, p.y * 3.0f, p.z * 17.0f), 5212)); }
#define LAST_COAT(p, n, c) { const float t = tide(p), sp = step01(0.02f, -0.10f, (p).y - WATER - 0.26f + 0.03f * gn((p) * 9.0f, 5213)), g = step01(-0.10f, 0.30f, gn((p) * V(5.0f, 2.0f, 5.0f), 5214)); \
	c.alb = mix(c.alb * mix(1.0f, 0.80f, sp), mix(c.alb * 0.36f, V(0.060f, 0.074f, 0.040f) * (1.0f + 0.7f * edge) * mix(1.0f, 0.4f, cave), 0.30f + 0.45f * g), t); \
	c.rough = mix(mix(c.rough, 0.62f, 0.5f * sp), mix(0.46f, 0.62f, g), t); c.damp = std::fmax(c.damp, std::fmax(0.55f * sp, 0.95f * t)); \
	if (AT.kind == 3 && AT.id == 3) { c.rough = std::fmax(c.rough, 0.70f); c.damp *= 0.7f; c.alb = c.alb * 0.86f; } }                       // 斜插下去的那条正冲着光，再滑就反成一块白板了
static float extra_skin(v3 p, float d, int) { on_cord o = limbs(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = limbs(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "stonework.hpp"
static float lie(v3 p) { return AT.id ? lieL(p - CL) + 3.0f : lieM(p - CM) + 0.8f; }
static float walk(v3 p) {
	if (AT.kind == 3) return AT.id < 4 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f;
	if (AT.kind == 4) return std::fmin(p.y + 0.36f, 0.02f) - 0.06f;
	return -0.5f;
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) out[((size_t)k * ny + j) * nx + i] = filled(V(ox + i * h, oy + j * h, oz + k * h));
}
