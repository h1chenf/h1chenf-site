// 水线：水涨上来过一回，涨到第六级，待了很多年，又退了。线底下的石头让浪磨圆了，缝里的土掏空了，黑的；线往上有棱有角，跟当年砌的一样。四米升两米，十一级。
// 谁做的：修城的石匠，方石一层一层砌的。怎么坏的：只坏了泡在水里的那一半。水是一截一截退下去的，每停一回就在石头上留一道细线。
// 影子：上半截的台阶是方的，下半截一级一级都是圆的；朝镜头那面横着一道平平的线，线底下缝宽、黑，越往下越空。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.74f}};
static const int VAR = 51;
static const float CELL = 0.0064f;
static const float YL = 1.075f;                                              // 水线多高
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.58f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11;
static inline float nose(int i) { return 0.394f + 0.2985f * i + 0.024f * (rnd1(i, 5601) - 0.5f); }
static inline float high(int i) { return 0.1818f * (i + 1) + (i < NS - 1 ? 0.010f * (rnd1(i, 5602) - 0.5f) : 0.0f); }
static inline float under(float y) { return step01(YL + 0.03f, YL - 0.07f, y); }            // 泡过几成
static std::vector<block> make() {
	std::vector<block> q; int id = 5600;
	for (int i = 0; i < NS; i++) {
		const bool wet = high(i) < YL + 0.02f; const float x = nose(i), w = 0.420f + 0.04f * rnd1(i, 5603), h = 0.0935f, gap = wet ? 0.014f : 0.003f;
		// 泡过的一级两块大的；没泡过的一级三块，挤得紧
		float z = -1.035f - 0.03f * rnd1(i, 5604); const int M = wet ? 2 : 3; const float end = 0.985f + 0.05f * (rnd1(i, 5605) - 0.5f), all = end - z;
		for (int k = 0; k < M; k++) {
			const int g = i * 8 + k; const float part = M == 2 ? (k ? 1.0f : 0.44f + 0.20f * (rnd1(i, 5606) - 0.5f)) : (k == 2 ? 1.0f : 0.333f * (k + 1) + 0.13f * (rnd1(g, 5607) - 0.5f)), z1 = -1.035f - 0.03f * rnd1(i, 5604) + all * part, cz = 0.5f * (z + z1), l = 0.5f * (z1 - z); z = z1;
			q.push_back({V(x + 0.5f * w + (wet ? 0.024f : 0.008f) * (rnd1(g, 5608) - 0.5f), high(i) - h - (k == M - 1 ? 0.0f : 0.004f * rnd1(g, 5609)), cz), V(0.5f * w, h, l - gap), 0.018f * (rnd1(g, 5610) - 0.5f), 0.006f + 0.010f * rnd1(g, 5611), 0.012f * (rnd1(g, 5612) - 0.5f), id++, wet ? 0.46f : 0.22f + 0.10f * rnd1(g, 5613), wet ? 3 : 1, 0, 0.90f + 0.16f * rnd1(g, 5614), wet ? 0.030f : 0.018f, 0, wet ? 0.020f : 0.0f, 0});
		}
	}
	// 踏步底下的墙：线底下的土让水掏走了，露出来的石头多，缝宽；线上头只露一两层
	for (int row = 0; row < 13; row++) {
		const float hr = 0.080f + 0.008f * rnd1(row, 5621), y = 1.740f - 0.1818f * row; float x = 0.20f + 0.36f * rnd1(row, 5622); const float wet = under(y), gap = mix(0.003f, 0.013f, wet);
		for (int k = 0; k < 14; k++) {
			const int h = row * 40 + k; const float w = mix(0.30f, 0.36f, wet) + 0.26f * rnd1(h, 5623), xl = x, cx = x + 0.5f * w; x += w;
			int s = 0; while (s + 1 < NS && nose(s + 1) < xl + 0.02f) s++;
			const float top = high(s) - 0.190f, up = std::fmin(y + hr, top), lo = y - hr, deep = (cx - R0) / (R1 - R0) * RISE - lo;
			if (cx > 3.80f || cx < 0.46f || up - lo < 0.06f || deep > mix(0.62f, 1.16f, wet)) continue;
			if (wet > 0.5f && rnd1(h, 5624) < 0.10f) continue;                       // 冲走了几块，留着黑窝
			q.push_back({V(cx, 0.5f * (up + lo), 0.770f + mix(0.024f, 0.060f, wet) * (rnd1(h, 5625) - 0.5f) + 0.05f * step01(0.5f, 1.0f, deep)), V(0.5f * w - gap, 0.5f * (up - lo) - gap, 0.185f), mix(0.012f, 0.050f, wet) * (rnd1(h, 5626) - 0.5f), 0.010f * (rnd1(h, 5627) - 0.5f), mix(0.008f, 0.034f, wet) * (rnd1(h, 5628) - 0.5f), id++, mix(0.26f, 0.56f, wet) + 0.12f * rnd1(h, 5629), wet > 0.5f ? 3 : 1, 0, 0.66f + 0.26f * rnd1(h, 5630), 0, 0, mix(0.0f, 0.016f, wet), 0});
		}
	}
	// 从墙里冲出来、滚圆了的几块，搁在坡脚
	q.push_back({V(1.060f, -0.420f, 1.300f), V(0.125f, 0.080f, 0.100f), 0.360f, 0.140f, -0.220f, id++, 0.70f, 3, 0, 0.62f, 0, 0, 0, 0});
	q.push_back({V(1.370f, -0.360f, 1.380f), V(0.075f, 0.050f, 0.066f), -0.500f, 0.120f, 0.260f, id++, 0.80f, 2, 0, 0.58f, 0, 0, 0, 0});
	q.push_back({V(0.760f, -0.500f, 1.340f), V(0.062f, 0.042f, 0.056f), 0.900f, 0.100f, 0.120f, id++, 0.80f, 2, 0, 0.60f, 0, 0, 0, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE, w = under(p.y); return 0.05f + mix(0.10f * step01(-0.62f, -0.46f, y), 0.26f * step01(-1.12f, -0.86f, y), w); }
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#define PLUG 0.20f
#define GULLY 0.6f
#define OWN_PREPARE
#include "way.hpp"
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 2.6f);
	std::vector<float> was = G.a;
	auto where = [](v3 p, v3 n) { return step01(0.03f, -0.05f, p.y - ramp(p.x)) * step01(-0.3f, 0.0f, n.y) * step01(0.95f, 0.6f, n.y) * step01(0.5f, 0.7f, p.z); };
	erode(G, 110000, 220, 0.00010f * GULLY, 0.016f, 0.32f, 0.45f, 2 + VAR, where);
	knock(G, 420, 0.016f, 0.060f, 561, [](v3 p, v3) { return inner(p) * under(p.y); });
	redistance(G, 4);
	soften(G, 34, 0.45f, [](v3 p) { return inner(p) * under(p.y - 0.02f) * (0.65f + 0.35f * step01(-0.2f, 0.3f, gn(p * 1.8f, 5641))); });          // 浪把棱磨圆了
	soften(G, 2, 0.35f, [](v3) { return 1.0f; });
	redistance(G, 4);
	knock(G, 150, 0.010f, 0.044f, 500 + VAR, [](v3 p, v3) { return inner(p) * step01(-0.45f, -0.25f, p.y - ramp(p.x)) * (1.0f - under(p.y)); }, true);
	#pragma omp parallel for schedule(static)
	for (int k = 0; k < G.nz; k++) for (int j = 0; j < G.ny; j++) for (int i = 0; i < G.nx; i++) {                                         // 两头挨着石板路的地方原样放回去
		const float x = G.o.x + i * G.h, w = step01(0.06f, 0.40f, x) * step01(3.94f, 3.60f, x); float& a = G.a[((size_t)k * G.ny + j) * G.nx + i];
		if (w < 1.0f) a = mix(was[((size_t)k * G.ny + j) * G.nx + i], a, w);
	}
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.46f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 2.52f, 0.040f, 1.24f, 0.70f, 1}, {1, 3.20f, 0.026f, 1.60f, 1.20f, 2}};
// 水线和退水时停过的几道：平平的，一两公分宽；线底下整片发黑
static const float STOP[4] = {0.0f, 0.170f, 0.395f, 0.720f};
#define LAST_COAT(p, n, c) if (AT.kind >= 1) { \
	const float y = p.y + 0.010f * gn(V(p.x * 1.4f, 0.5f, p.z * 1.4f), 5651) + 0.004f * gn(p * 9.0f, 5652), w = step01(YL + 0.008f, YL - 0.030f, y) * step01(0.30f, 0.55f, p.x + 9.0f * step01(-0.05f, -0.2f, p.y)); \
	c.alb = c.alb * mix(1.0f, 0.50f + 0.10f * gn(p * 3.0f, 5653), w); c.rough = mix(c.rough, std::fmax(c.rough, 0.62f), w); \
	const float wall = step01(0.75f, 0.45f, n.y); float scum = 0; for (int i = 0; i < 4; i++) scum = std::fmax(scum, (i ? 0.55f : 1.0f) * bell(y - YL + STOP[i] - (i ? 0 : 0.010f), i ? 0.007f : 0.011f) * step01(-0.25f, 0.15f, gn(V(p.x * 3.0f, i * 2.0f, p.z * 3.0f), 5654))); \
	c.alb = c.alb * (1.0f + 0.75f * scum * wall * step01(0.45f, 0.60f, p.x)); c.rough = mix(c.rough, 0.9f, scum * wall); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (BLOCK[AT.id].dish > 0.0f ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.36f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
