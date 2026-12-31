// 溪水走出来的石阶：没有人修过。这儿原来是一道小溪，水一层一层揭掉软石头，剩下硬的，高一级矮一级，宽的一米多、窄的半米，正好当台阶。如今水改道了，只有下过雨石窝里还汪着几汪。八米长、升两米，十级。
// 怎么来的：石层是平的，一层厚一层薄；每一级的唇让水磨圆了，唇底下的软层掏进去一道黑影；水原来从哪儿翻过去，哪儿就有一个磨低了的口子。前头那面看得见一层一层是怎么叠着的，掉了一块，翻在下头。
// 影子：又长又慢的一溜台子，宽窄高低都不一样，最高的一级是最矮的两倍半；没有一条线是人弄直的。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 8.0f, RISE = 2.0f, R0 = 0.35f, R1 = 7.65f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {8.04f, 2.34f, 1.70f}};
static const int VAR = 50;
static const float CELL = 0.0078f;
#define HUSH_ROCK 1
#define GULLY 0.5f
#define PLUG 0.30f
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{7.70f, 7.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.52f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{7.72f, 8.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NL = 10;
static const float LX[NL] = {0.460f, 1.020f, 1.920f, 2.500f, 3.660f, 4.140f, 5.020f, 5.480f, 6.400f, 7.040f};
static const float LY[NL] = {0.120f, 0.360f, 0.530f, 0.800f, 0.905f, 1.160f, 1.360f, 1.490f, 1.760f, 1.995f};
static const float NOTCH[NL] = {0.30f, 0.46f, 0.22f, 0.40f, 0.56f, 0.34f, 0.18f, 0.44f, 0.28f, 0.40f};          // 水从哪儿翻过去（z）
static const block BLOCK[] = {
	{V(4.420f, 0.020f, 1.300f), V(0.330f, 0.125f, 0.190f), 0.360f, 0.300f, 0.180f, 5501, 0.56f, 3, 0, 0.92f, 0, 0, 0.022f, 0},          // 前头掉下来的那块
	{V(4.900f, -0.080f, 1.360f), V(0.120f, 0.070f, 0.100f), -0.400f, 0.160f, -0.240f, 5502, 0.80f, 2, 0, 0.76f, 0, 0, 0, 0},
	{V(2.300f, 0.556f, -0.560f), V(0.090f, 0.044f, 0.070f), 0.600f, 0.020f, 0.080f, 5503, 0.86f, 2, 0, 0.84f, 0, 0, 0, 0},               // 搁浅在台子上的几块
	{V(3.420f, 0.830f, -0.760f), V(0.130f, 0.060f, 0.095f), -0.300f, 0.040f, 0.060f, 5504, 0.82f, 2, 0, 0.88f, 0, 0, 0, 0},
	{V(5.880f, 1.520f, -0.660f), V(0.105f, 0.052f, 0.082f), 0.900f, 0.030f, -0.100f, 5505, 0.84f, 1, 0, 0.82f, 0, 0, 0, 0},
	{V(1.640f, 0.378f, 0.800f), V(0.060f, 0.034f, 0.050f), 0.200f, 0.060f, 0.120f, 5506, 0.90f, 1, 0, 0.80f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static inline float zig(float t, int s) { const int k = int(std::floor(t)); const float f = t - k, a = rnd1(k, s), b = rnd1(k + 1, s); return a + (b - a) * f - 0.5f; }
static inline float tall(int i) { return LY[i] - (i ? LY[i - 1] : 0.0f); }
// 第 i 级的立面在哪儿：上半截是硬层，断得有棱有角；下半截是软层，让水掏进去，掏得深浅不一，有的地方没掏动
static inline float lip(int i, float y, float z) {
	const float a = 0.34f + 0.30f * rnd1(i, 5510), t = clampf((LY[i] - y) / tall(i) + 0.16f * gn(V(z * 2.6f, i * 2.3f, y * 4.0f), 5516), 0.0f, 1.4f);
	const float soft = std::fmax(0.030f + 0.090f * rnd1(i, 5511) + 0.085f * gn(V(z * 1.5f, i * 2.3f, 0.5f), 5512), 0.0f);
	return LX[i] + 0.150f * gn(V(z * 0.9f, i * 3.1f, 0.5f), 5513) + 0.085f * zig(z * 2.1f + i * 1.7f, 5514) - 0.075f * chips(V(LX[i] + y * 0.25f, i * 3.1f, z), 0.30f, 5515) + 0.055f * bell(z - NOTCH[i], 0.12f)
		+ 0.110f * step01(0.70f, 1.02f, z) * std::fmax(gn(V(i * 4.1f, 0.5f, 0.5f), 5517) + 0.35f, 0.0f) + soft * step01(a, a + 0.13f, t) - (0.02f + soft * 0.8f) * step01(a + 0.20f, 1.10f, t);
}
// 石窝和浅盆：水打着旋磨出来的
static const float BOWL[8][6] = {{2.215f, 0.300f, 0.135f, 0.120f, 0.060f, 2}, {3.060f, 0.120f, 0.330f, 0.420f, 0.036f, 3}, {4.600f, -0.120f, 0.250f, 0.330f, 0.034f, 5}, {5.930f, 0.260f, 0.290f, 0.300f, 0.038f, 7}, {6.700f, -0.320f, 0.115f, 0.105f, 0.056f, 8}, {1.440f, 0.200f, 0.240f, 0.340f, 0.030f, 1}, {3.360f, -0.520f, 0.100f, 0.090f, 0.050f, 3}, {5.240f, 0.300f, 0.120f, 0.240f, 0.028f, 6}};
static inline float top_y(int i, float x, float z) {
	float y = LY[i] + 0.014f * gn(V(x * 1.1f, i * 1.7f, z * 1.3f), 5521) + 0.006f * gn(V(x * 4.6f, i * 1.7f, z * 4.6f), 5522) - 0.014f * bell(z - 0.05f, 0.44f) - 0.036f * bell(z - NOTCH[i], 0.115f) * step01(0.42f, 0.04f, x - LX[i]);
	for (int k = 0; k < 8; k++) if ((int)BOWL[k][5] == i) { const float u = std::hypot((x - BOWL[k][0]) / BOWL[k][2], (z - BOWL[k][1]) / BOWL[k][3]) + 0.16f * gn(V(x * 5.0f, k * 2.0f, z * 5.0f), 5523); y -= BOWL[k][4] * step01(1.12f, 0.46f, u); }
	return y;
}
static float ledges(v3 p, int* on, float* over) {
	float d = 9.0f;
	for (int i = 0; i < NL; i++) {
		const float rude = std::fmax(LX[i] - p.x, p.y - LY[i]); if (rude > 0.42f || rude - 0.22f > d) { d = std::fmin(d, rude - 0.20f > 0 ? rude - 0.20f : 0.05f); continue; }
		const float Y = top_y(i, p.x, p.z), v = smax(lip(i, p.y, p.z) - p.x, p.y - Y, 0.030f + 0.030f * bell(p.z - NOTCH[i], 0.18f));
		if (v < d) { d = v; if (on) *on = i; if (over) *over = p.y - Y; }
	}
	return d;
}
// 前头那面是小溪切出来的岸：硬层一层一层往外探，断成大大小小的棱面；硬层当中夹着软的，缩进去，里头是一片一片的薄皮。没有一条缝是直的
static const float BED[] = {-0.98f, -0.70f, -0.47f, -0.24f, -0.06f, 0.120f, 0.360f, 0.530f, 0.800f, 0.905f, 1.160f, 1.360f, 1.490f, 1.760f, 1.995f, 2.4f};
struct rent { float x, y0, y1, lean, wide; };
static const rent JOINT[] = {{0.930f, -0.60f, 0.10f, 0.22f, 0.020f}, {1.700f, -0.05f, 0.36f, -0.30f, 0.022f}, {2.860f, 0.10f, 0.79f, 0.16f, 0.034f}, {3.980f, 0.50f, 0.90f, -0.10f, 0.036f}, {5.260f, 0.60f, 1.35f, 0.26f, 0.022f}, {6.020f, 1.16f, 1.48f, -0.36f, 0.020f}, {6.900f, 1.00f, 1.75f, 0.12f, 0.028f}};
static inline float bedding(v3 p) { return p.y + 0.030f * gn(V(p.x * 0.55f, 0.5f, 0.5f), 5531) + 0.010f * gn(V(p.x * 2.6f, p.z * 0.8f, 0.5f), 5532) + 0.004f * gn(V(p.x * 9.0f, p.z * 2.0f, 0.5f), 5530); }
static float face(v3 p) {
	const float y = bedding(p); int k = 0; while (k < 14 && y > BED[k]) k++;
	const float lo = k ? BED[k - 1] : -1.3f, hi = BED[k], t = clampf((hi - y) / (hi - lo), 0.0f, 1.0f), under = y - clampf((p.x - R0) / (R1 - R0), 0.0f, 1.0f) * RISE;
	// 硬层占上头几成；往里往外
	const float hard = 0.50f + 0.32f * rnd1(k, 5533) + 0.12f * gn(V(p.x * 1.6f, k * 2.0f, 0.5f), 5534), soft = step01(hard - 0.03f, hard + 0.05f, t);
	const float out = 0.110f * (rnd1(k, 5537) - 0.45f) + 0.090f * gn(V(p.x * 0.75f, k * 3.3f, 0.5f), 5538);
	float z = 1.000f + out * (1.0f - soft) + soft * (0.35f * out - 0.030f - 0.075f * rnd1(k, 5539) - 0.030f * gn(V(p.x * 2.0f, k * 1.3f, 0.5f), 5540)) + 0.10f * step01(0.20f, -0.60f, under);
	if (k == 9 && p.x > 3.98f + 0.05f * gn(p * 5.0f, 5529) && p.x < 4.86f + 0.09f * gn(p * 4.0f, 5528)) z = 0.790f + 0.05f * gn(p * 4.0f, 5541);                                // 掉了的那块
	z -= 0.060f * chips(V(p.x * 0.62f, y * 1.25f + k * 0.7f, 0.3f), 0.230f, 5542) * (1.0f - 0.6f * soft) + 0.018f * chips(V(p.x, y * 1.3f, p.z * 0.6f), 0.095f, 5543);
	z += soft * 0.022f * strata(y, p, 0.030f, 5544, 0.30f, 0.10f);
	for (const rent& j : JOINT) if (p.y > j.y0 - 0.02f && p.y < j.y1 + 0.02f) {                                                                                  // 几道斜着张开的裂缝
		const float u = std::fabs(p.x - j.x - j.lean * (p.y - j.y0) - 0.020f * gn(V(p.y * 6.0f, j.x, 0.5f), 5545)), w = j.wide * step01(j.y0 - 0.02f, j.y0 + 0.12f, p.y) * step01(j.y1 + 0.02f, j.y1 - 0.06f, p.y) * (0.7f + 0.6f * gn(V(p.y * 4.0f, j.x, 1.5f), 5546));
		z -= 0.140f * step01(w + 0.006f, w * 0.45f, u) * step01(0.002f, 0.008f, w);
	}
	return (p.z - z) * 0.76f + 0.012f * facets(p, 0.120f, 5547);
}
static float creek(v3 p) {
	const v3 w = p + V(gn(p * 1.7f, 5551), gn(p * 1.7f, 5552), gn(p * 1.7f, 5553)) * 0.012f;
	float d = smax(ledges(p, nullptr, nullptr), face(w), 0.016f);
	if (d > -0.06f && d < 0.05f) d += 0.016f * std::fmax(chips(p, 0.09f, 5554), 0.0f) * (1.0f - 0.8f * bell(p.z - 0.2f, 0.5f));
	d = smax(d, dot(w - V(0.26f, -0.28f, 1.0f), V(-0.936f, 0.330f, 0.120f)) + 0.075f * facets(V(p.x, p.y * 1.4f, p.z), 0.26f, 5556), 0.02f);
	return smax(d, dot(w - V(7.60f, 1.90f, 0.96f), V(0.930f, -0.160f, 0.330f)) + 0.070f * facets(p, 0.34f, 5555), 0.02f);
}
static float dig(v3 p) { return 0.05f + 0.10f * step01(-0.30f, -0.12f, p.y - (p.x - R0) / (R1 - R0) * RISE); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return creek(p); }
#define OWN_PREPARE
#include "way.hpp"
extern "C" void prepare() {
	if (form_only(base)) return;
	auto mid = [](v3 p) { return step01(0.46f, 0.70f, p.x) * step01(7.60f, 7.40f, p.x); };
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 3.0f);
	std::vector<float> was = G.a;
	no_fins(G, 0.010f);
	knock(G, 700, 0.016f, 0.070f, 551, [&](v3 p, v3 n) { return mid(p) * (n.y > -0.5f ? 1.0f : 0.3f) * step01(0.30f, 0.80f, p.z); });
	soften(G, 5, 0.45f, [&](v3 p) { return 0.35f + 0.65f * bell(p.z - 0.25f, 0.55f); });                                                   // 水走过的当中一溜最滑
	erode(G, 160000, 240, 0.00010f, 0.0150f, 0.26f, 0.45f, 552, [&](v3 p, v3 n) { return mid(p) * step01(0.60f, 0.85f, p.z) * step01(-0.4f, 0.0f, n.y); });
	redistance(G, 5);
	knock(G, 420, 0.010f, 0.042f, 553, [&](v3 p, v3) { return mid(p) * step01(0.70f, 0.95f, p.z) * 0.6f; }, true);
	#pragma omp parallel for schedule(static)
	for (int k = 0; k < G.nz; k++) for (int j = 0; j < G.ny; j++) for (int i = 0; i < G.nx; i++) {                                         // 两头挨着石板路的地方原样放回去
		const float x = G.o.x + i * G.h, w = step01(0.10f, 0.46f, x) * step01(7.92f, 7.60f, x);
		float& a = G.a[((size_t)k * G.ny + j) * G.nx + i];
		if (w < 1.0f) a = mix(was[((size_t)k * G.ny + j) * G.nx + i], a, w);
	}
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.10f, 0.46f); }
static float FRESH(v3 p) { return 0.5f * step01(0.86f, 0.80f, p.z) * step01(0.70f, 0.74f, p.z) * step01(3.96f, 4.02f, p.x) * step01(4.88f, 4.82f, p.x) * step01(0.86f, 0.80f, p.y) * step01(0.50f, 0.56f, p.y); }
#define FOOT(p) ((p).y - ramp((p).x) + 0.76f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.30f, 0.050f, 0.32f, -0.20f, 1}, {1, 3.20f, 0.040f, 0.78f, 0.20f, 2}, {1, 5.74f, 0.060f, 1.46f, 0.80f, 3}, {1, 6.86f, 0.034f, 1.74f, 1.30f, 4}};
#define ROCK_BED(p) bedding(p)
#define ROCK_LIP(p) (-walk(p))
// 水走过的那一溜长年泡着，颜色深
#define LAST_COAT(p, n, c) if (AT.kind == 4) { const float w = step01(-0.2f, 0.3f, bell(p.z - 0.32f, 0.26f) - 0.45f + 0.35f * gn(p * 2.6f, 5561)); c.alb = c.alb * mix(1.0f, 0.66f, w * step01(0.95f, 0.70f, p.z)); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) {
	if (AT.kind == 3) return -0.5f;
	if (AT.kind != 4) return p.y - ramp(p.x);
	float o = -0.5f; int i = 0; ledges(p, &i, &o);
	return p.z < -0.95f || p.z > 0.98f ? std::fmin(o, -0.08f) : o;
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.42f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
