// 草坎：没有人修过的陡坡，人和牛羊年年斜着上，把草皮踩成一级一级的窄台子。每一级的沿上是草根网着的厚皮，往外耷拉着，底下的黄土叫雨掏进去了，沿口就悬着。四米升两米，九级。
// 谁做的：脚，和草。怎么坏的：草皮兜得住就是一级，兜不住就整坨往下掉：第三级当中掉了一块，第六级的沿整条往下坐，挂在半道上。
// 影子：九个往外探头的厚沿，高矮不一，沿底下一道黑；朝镜头那面挂着几缕断了的草根。
#define TAME
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.8f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.76f, -1.16f}, {4.04f, 2.16f, 1.78f}};
static const int VAR = 154;
static const float CELL = 0.0066f;
static const int NT = 9;
static inline float foot_of(int i, float z) {                                    // 第 i 级的沿在哪儿：路心踩得多，往里凹
	const float mid = i == 0 || i == NT - 1 ? 0.35f : 1.0f;
	return 0.440f + 0.3560f * i + 0.130f * (rnd1(i, 15401) - 0.5f) * mid + 0.090f * (bell(z + 0.02f - 0.24f * (rnd1(i, 15402) - 0.5f), 0.44f) - 0.35f) * mid + 0.036f * gn(V(z * 2.6f, i * 3.7f, 0.5f), 15403) + 0.010f * gn(V(z * 8.0f, i * 3.7f, 0.5f), 15404) + 0.11f * (rnd1(i, 15405) - 0.5f) * z * mid;
}
static inline float level(int i) { return 0.2222f * (i + 1) + (i < NT - 1 ? 0.050f * (rnd1(i, 15406) - 0.5f) : 0.0f) - (i == 5 ? 0.030f : 0.0f); }
static inline float torn_(int i, float z) { return i == 2 ? step01(0.17f, 0.10f, std::fabs(z - 0.14f + 0.05f * gn(V(z * 9.0f, 0.5f, 0.5f), 15407))) : i == 7 ? step01(0.12f, 0.06f, std::fabs(z - 0.70f)) : 0.0f; }          // 掉了一坨的地方
static float treads(float x, float z) {
	const float xx = x + 0.016f * gn(V(x * 4.0f, 0.5f, z * 4.0f), 15408);
	int i = -1; while (i < NT - 1 && xx > foot_of(i + 1, z) + 0.10f * torn_(i + 1, z)) i++;
	if (i < 0) return 0.0f;
	const float a = foot_of(i, z) + 0.10f * torn_(i, z), b = i < NT - 1 ? foot_of(i + 1, z) : a + 0.45f, u = xx - a, l = b - a, before = i ? level(i - 1) : 0.0f;
	const float y = level(i) + (0.026f + 0.012f * gn(V(z * 3.0f, i * 4.1f, 0.5f), 15409)) * bell(u - 0.06f, 0.075f) * (1.0f - torn_(i, z)) - (i < NT - 1 ? 0.036f * (0.5f + rnd1(i, 15410)) * bell(u - 0.62f * l, 0.28f * l) : 0.0f) + 0.050f * step01(0.30f, 0.62f, std::fabs(z)) * step01(0.0f, 0.4f, gn(V(x * 1.6f, 0.5f, z * 1.6f), 15411));
	return mix(before, y, step01(0.004f, 0.070f + 0.050f * gn(V(z * 3.2f, i * 2.3f, 0.5f), 15412) + 0.10f * torn_(i, z), u));
}
static inline float lumps(v3 p) { return 0.036f * gn(p * V(3.5f, 8.0f, 4.5f), 15421) + 0.022f * gn(p * V(9.0f, 19.0f, 8.0f), 15422) + 0.030f * chips(p * V(1.0f, 1.7f, 0.9f), 0.110f, 15423) + 0.012f * chips(p, 0.045f, 15424); }
#define MUD_RUT(x) (1.0f - step01(0.08f, 0.40f, x) * step01(3.92f, 3.60f, x))
#define MUD_MORE(x, z, y) (mix((y), 0.30f * (y) - 0.020f, step01(0.18f, 0.46f, x) * step01(3.88f, 3.62f, x)) + treads((x) + lumps(p), z) - ramp(x) + 0.012f * loose(x) * gn(V((x) * 6.0f, 0.5f, (z) * 6.0f), 15425) + 0.006f * loose(x) * gn(V((x) * 17.0f, 0.5f, (z) * 17.0f), 15426))
#define MUD_BITE(p, y) (0.090f * bell((p).x - 1.30f, 0.20f) * step01(-0.10f, -0.30f, y) + 0.070f * bell((p).x - 2.62f, 0.30f) * bell((y) + 0.30f, 0.16f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.42f, -0.018f, -0.03f, 0.160f}, {0.78f, 0.026f, 0.02f, 0.090f}, {1.14f, 0.052f, 0.05f, 0.060f}, {1.52f, -0.022f, -0.03f, 0.170f}, {1.86f, 0.012f, 0.01f, 0.110f}, {2.24f, -0.014f, -0.02f, 0.150f}, {2.60f, 0.044f, 0.04f, 0.070f}, {2.98f, -0.020f, -0.03f, 0.160f}, {3.34f, 0.018f, 0.02f, 0.090f}, {3.64f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x) * step01(-0.52f, -0.26f, (p).y - ramp((p).x)))      // 只冲上头那两拃：再往下冲出来一道一道竖槽，像梳子齿
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.360f,  0.290f, 1.000f), V(0.150f, 0.080f, 0.090f),  0.250f,  0.060f,  0.200f, 15431, 0.84f, 3, 0, 0.62f, 0, 0, 0.012f, 0},          // 土坎里露出来的
	{V(2.560f,  0.960f, 0.990f), V(0.120f, 0.066f, 0.080f), -0.300f,  0.040f,  0.140f, 15432, 0.86f, 2, 0, 0.60f, 0, 0, 0.010f, 0},
	{V(3.160f,  1.280f, 1.010f), V(0.090f, 0.050f, 0.060f),  0.500f,  0.080f, -0.080f, 15433, 0.88f, 2, 0, 0.58f, 0, 0, 0, 0},
	{V(0.900f, -0.040f, 1.030f), V(0.080f, 0.048f, 0.060f), -0.200f,  0.100f,  0.060f, 15434, 0.88f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(1.960f,  0.330f, 1.260f), V(0.110f, 0.060f, 0.080f),  0.700f,  0.120f,  0.300f, 15435, 0.86f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(2.260f,  1.130f, -0.480f), V(0.130f, 0.075f, 0.110f), 0.300f,  0.050f,  0.220f, 15436, 0.84f, 3, 0, 0.72f, 0, 0, 0.012f, 0},          // 路里头露着头的一块
	{V(1.120f,  0.360f, -0.700f), V(0.090f, 0.060f, 0.080f), -0.500f, 0.050f,  0.150f, 15437, 0.86f, 2, 0, 0.70f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
// 从沿口底下耷拉出来的断草根
#define HANG_(n, x, y, z, a, b) static const v3 n[] = {V(x, y, (z) - 0.10f), V((x) - 0.020f, (y) - 0.015f, z), V((x) - 0.030f + (a), (y) - 0.075f, (z) + 0.030f), V((x) - 0.020f + (b), (y) - 0.165f, (z) + 0.020f)}
HANG_(H0, 0.800f, 0.340f, 0.960f, -0.030f, 0.010f); HANG_(H1, 1.170f, 0.560f, 0.980f, 0.020f, 0.050f); HANG_(H2, 1.560f, 0.770f, 0.960f, -0.020f, -0.040f); HANG_(H3, 1.900f, 0.990f, 0.985f, 0.030f, 0.020f); HANG_(H4, 2.300f, 1.210f, 0.960f, -0.030f, -0.010f); HANG_(H5, 2.980f, 1.650f, 0.970f, 0.010f, 0.050f); HANG_(H6, 1.480f, 0.780f, 0.700f, -0.040f, -0.060f); HANG_(H7, 2.640f, 1.440f, 0.640f, 0.010f, -0.030f);
static const strand STRAND[] = {{H0, 4, 0.0110f, 0.0060f, 10, 15441}, {H1, 4, 0.0085f, 0.0060f, 10, 15442}, {H2, 4, 0.0120f, 0.0060f, 10, 15443}, {H3, 4, 0.0080f, 0.0060f, 10, 15444}, {H4, 4, 0.0100f, 0.0060f, 10, 15445}, {H5, 4, 0.0090f, 0.0060f, 10, 15446}, {H6, 4, 0.0080f, 0.0060f, 10, 15447}, {H7, 4, 0.0085f, 0.0060f, 10, 15448}};
static const bool STRUNG = (string_up(STRAND, 8, 0.40f), true);
// 草皮：一掌来厚的一张垫子，搭在每一级的沿上往外探一点，底下让雨掏空了；探多探少、厚薄、断口都不一样，不许是一根一根的圆条
static float mat(v3 p) {
	float d = 0.3f;
	for (int i = 0; i < NT - 1; i++) {
		const float a = foot_of(i, p.z), y0 = level(i); if (std::fabs(p.x - a - 0.05f) > 0.30f || std::fabs(p.y - y0 + 0.04f) > 0.24f) continue;
		const float on = 1.0f - torn_(i, p.z), out = 0.030f + 0.050f * gn(V(p.z * 1.9f, i * 5.3f, 0.5f), 15451) + 0.024f * gn(V(p.z * 6.0f, i * 5.3f, 0.5f), 15452) + (i == 5 ? 0.045f * step01(-0.1f, 0.5f, p.z) : 0.0f), thick = 0.040f + 0.013f * gn(V(p.z * 2.4f, i * 7.1f, 0.5f), 15453);
		const float u = p.x - a, front = -(u + out) , fr = step01(0.11f, -0.03f, u + out), droop = fr * (0.012f + 0.045f * std::fmax(gn(V(p.z * 7.0f, i * 3.3f, 0.5f), 15454), 0.0f) + (i == 5 ? 0.055f : 0.0f));          // 沿口往下耷拉一点，一缕长一缕短
		const float v = p.y - (y0 - 0.030f) + 0.6f * droop, hh = thick + 0.5f * droop, e = smax(smax(front, u - 0.17f, 0.02f), std::fabs(v) - hh, 0.026f);
		const float end = std::fabs(p.z + 0.03f) - 1.005f - 0.045f * gn(V(p.x * 6.0f, p.y * 6.0f, i * 2.1f), 15458);
		float t = std::fmax(smax(e, end, 0.020f), 0.05f - on); if (t < 0.05f) t += 0.010f * gn(p * V(16.0f, 26.0f, 16.0f), 15455) + 0.010f * facets(p, 0.060f, 15456) + 0.006f * gn(p * V(42.0f, 30.0f, 42.0f), 15457);
		d = std::fmin(d, t);
	}
	return d;
}
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	const on_cord o = cords(p); *k = 10; float d = o.d; const float b = mat(p); if (b < d) { d = b; *k = 2; }
	if (p.y - 0.606f * (p.x - 0.35f) < -0.32f && p.z > 0.8f) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int);
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int);
#define WORN(p) bell((p).z + 0.02f, 0.36f)
#define LAST_COAT(p, n, c) c.alb = c.alb * mix(1.0f, 0.40f, step01(-0.32f, -0.74f, (p).y - ramp((p).x)))                                       // 越往下越黑，底边别露成一条亮带子
#define BOTTOM(p) (-0.50f - 0.170f * ((p).z + 1.1f))
#include "mudroad.hpp"
static float extra_skin(v3 p, float d, int) { const on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { const on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
