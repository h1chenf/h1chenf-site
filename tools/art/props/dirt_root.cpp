// 泥路拾贰：两条老树根横过路面，车轮碾了几十年，把根顶上碾得又平又亮；翻过路沿以后一条直着扎下去，一条拐了弯，贴着土坎往右爬出去一人长。根和根当中的土叫雨掏走了，黑的。
// 谁做的：树先长在这儿，路后来的。怎么坏的：根年年往上拱，土年年往下走，路沿在两条根中间塌下去一截；断了的细根还垂在那儿。
// 影子：平平的路沿上两个矮矮的鼓包，鼓包底下各拖下来一条粗的，左边那条往左下，右边那条往右横着走，当中一片黑。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 1.0f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.76f, -1.16f}, {4.04f, 0.14f, 1.72f}};
static const int VAR = 78;
static inline float at1(float z) { return 1.300f - 0.120f * (z + 1.24f) / 2.0f + 0.040f * std::sin(2.3f * z + 0.6f); }          // 两条根在路面上走到哪儿
static inline float at2(float z) { return 2.920f - 0.250f * (z + 1.24f) / 2.0f + 0.050f * std::sin(1.9f * z + 2.2f); }
#define MUD_RUT(x) (1.0f - 0.55f * std::fmax(bell((x) - 1.23f, 0.12f), bell((x) - 2.76f, 0.11f)))
// 根跟前的泥：迎着车来的那边叫轮子颠出一个洼，背后那边堆着一点
#define MUD_MORE(x, z, y) ((y) - 0.030f * loose(x) * (bell((x) - at1(z) + 0.190f, 0.085f) + 0.85f * bell((x) - at2(z) + 0.170f, 0.080f)) + 0.016f * loose(x) * (bell((x) - at1(z) - 0.120f, 0.060f) + bell((x) - at2(z) - 0.110f, 0.055f)))
#define MUD_BITE(p, y) (0.115f * bell((p).x - 1.50f, 0.17f) * bell((y) + 0.33f, 0.15f) + 0.130f * bell((p).x - 2.18f, 0.30f) * bell((y) + 0.34f, 0.14f) + 0.070f * bell((p).x - 3.20f, 0.22f) * bell((y) + 0.24f, 0.09f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.26f, -0.024f, -0.02f, 0.150f}, {0.55f, 0.026f, 0.02f, 0.085f}, {0.86f, -0.012f, 0.00f, 0.140f}, {1.08f, -0.020f, -0.01f, 0.120f}, {1.42f, 0.030f, 0.05f, 0.060f}, {1.72f, 0.070f, 0.03f, 0.055f}, {2.06f, 0.022f, 0.02f, 0.100f}, {2.52f, -0.020f, -0.02f, 0.130f}, {2.94f, 0.034f, 0.03f, 0.075f}, {3.28f, -0.028f, -0.03f, 0.165f}, {3.60f, 0.024f, 0.02f, 0.085f}, {3.82f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(2.180f, -0.570f, 1.130f), V(0.180f, 0.105f, 0.130f),  0.300f, 0.080f, -0.160f, 8501, 0.72f, 2, 0, 0.80f, 0, 0, 0.018f, 0},              // 右边那条根的岔压着的
	{V(1.640f, -0.300f, 0.900f), V(0.070f, 0.045f, 0.058f), -0.300f, 0.080f,  0.100f, 8502, 0.88f, 1, 0, 0.66f, 0, 0, 0, 0},
	{V(1.820f, -0.660f, 1.420f), V(0.095f, 0.054f, 0.072f),  0.500f, 0.120f,  0.140f, 8503, 0.86f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(3.360f, -0.660f, 1.340f), V(0.080f, 0.046f, 0.060f), -0.400f, 0.100f, -0.100f, 8504, 0.88f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(0.420f, -0.330f, 0.940f), V(0.070f, 0.042f, 0.056f),  0.200f, 0.050f,  0.060f, 8505, 0.88f, 2, 0, 0.60f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
#include "roots.hpp"
static const v3 A1[] = {V(1.330f, -0.085f, -1.240f), V(1.280f, -0.080f, -0.700f), V(1.200f, -0.082f, -0.200f), V(1.190f, -0.092f, 0.300f), V(1.230f, -0.104f, 0.720f), V(1.215f, -0.190f, 0.990f), V(1.120f, -0.350f, 1.110f), V(1.040f, -0.520f, 1.200f), V(0.900f, -0.670f, 1.330f), V(0.820f, -0.820f, 1.480f)};
static const v3 A2[] = {V(2.930f, -0.070f, -1.240f), V(2.830f, -0.066f, -0.700f), V(2.810f, -0.070f, -0.150f), V(2.760f, -0.082f, 0.350f), V(2.700f, -0.096f, 0.760f), V(2.760f, -0.180f, 1.010f), V(2.960f, -0.320f, 1.110f), V(3.240f, -0.390f, 1.140f), V(3.500f, -0.430f, 1.140f), V(3.680f, -0.560f, 1.200f), V(3.740f, -0.740f, 1.340f)};
static const v3 A3[] = {V(1.110f, -0.365f, 1.115f), V(1.260f, -0.440f, 1.140f), V(1.500f, -0.465f, 1.165f), V(1.800f, -0.500f, 1.190f), V(2.080f, -0.570f, 1.240f), V(2.330f, -0.690f, 1.360f), V(2.420f, -0.810f, 1.470f)};
static const v3 A4[] = {V(3.060f, -0.350f, 1.120f), V(2.930f, -0.450f, 1.180f), V(2.700f, -0.490f, 1.205f), V(2.420f, -0.455f, 1.240f), V(2.130f, -0.415f, 1.255f), V(1.850f, -0.445f, 1.260f), V(1.620f, -0.560f, 1.280f), V(1.500f, -0.690f, 1.360f), V(1.520f, -0.820f, 1.480f)};
static const v3 A5[] = {V(3.400f, -0.415f, 1.135f), V(3.300f, -0.520f, 1.190f), V(3.340f, -0.640f, 1.290f), V(3.300f, -0.780f, 1.440f)};
static const v3 C1[] = {V(1.240f, -0.060f, -0.520f), V(1.420f, -0.046f, -0.420f), V(1.640f, -0.054f, -0.440f), V(1.860f, -0.080f, -0.340f)};             // 路面上半埋着的细根
static const v3 C2[] = {V(2.780f, -0.066f, 0.180f), V(2.600f, -0.052f, 0.260f), V(2.400f, -0.062f, 0.220f), V(2.220f, -0.090f, 0.320f)};
static const v3 H1[] = {V(1.560f, -0.130f, 0.900f), V(1.552f, -0.230f, 1.000f), V(1.580f, -0.340f, 1.010f), V(1.560f, -0.440f, 1.040f)};
static const v3 H2[] = {V(1.660f, -0.140f, 0.900f), V(1.672f, -0.220f, 0.980f), V(1.655f, -0.300f, 0.985f)};
static const v3 H3[] = {V(2.360f, -0.130f, 0.920f), V(2.350f, -0.210f, 1.010f), V(2.372f, -0.290f, 1.015f)};
static const root ROOT[] = {
	{A1, 10, 0.084f, 0.020f, 1, 61}, {A2, 11, 0.066f, 0.016f, 1, 62}, {A3, 7, 0.034f, 0.012f, 1, 63}, {A4, 9, 0.042f, 0.012f, 1, 64}, {A5, 4, 0.026f, 0.010f, 1, 65}, {C1, 4, 0.022f, 0.012f, 0, 66}, {C2, 4, 0.020f, 0.012f, 0, 67},
	{H1, 4, 0.0105f, 0.0068f, 0, 71}, {H2, 3, 0.0095f, 0.0066f, 0, 72}, {H3, 3, 0.0095f, 0.0066f, 0, 73},
};
static const int NRT = sizeof(ROOT) / sizeof(ROOT[0]);
static const bool GROWN = grow(ROOT, NRT);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	on_root o; float d = roots(p, &o); *k = 20;
	if (o.which >= 0 && o.which < 2 && d < 0.05f && p.z < 0.78f) d = smax(d, p.y - o.mid.y - 0.72f * o.r, 0.45f * o.r);          // 路面上那一段，顶上碾平了
	if (p.y < -0.32f && p.z > 0.8f) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
static float soil_near(v3 p);
static float trodden(v3 p) { return p.z < 0.85f ? std::fmax(bell(p.z - 0.05f, 0.30f), std::fmax(bell(p.z - 0.50f, 0.13f), bell(p.z + 0.43f, 0.13f))) : 0.0f; }
static float peeled(v3 p, const on_root& o) {
	const float v = 0.55f * gn(V(o.along * 1.9f, o.which * 2.3f, o.ca * 1.1f), 8511) + 0.25f * gn(V(o.along * 6.0f, o.which * 2.3f, o.ca * 2.6f), 8512) + 0.10f * gn(p * 24.0f, 8513);
	return step01(-0.04f, 0.05f, v + 0.34f * o.sa - 0.12f + 0.8f * trodden(p) * step01(0.0f, 0.6f, o.sa) - 0.35f * step01(0.09f, 0.0f, soil_near(p)));
}
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int) { on_root o; roots(p, &o); if (o.which < 0) return d; RT = o; return root_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { on_root o; roots(p, &o); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; RT = o; LEANING = 0.35f * step01(0.60f, 0.95f, n.y); return root_paint(p, n, flow, cave, edge); }
#include "mudroad.hpp"
static float soil_near(v3 p) { return earth(p); }
