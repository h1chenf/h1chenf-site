// 倒树凿的梯：一棵大树放倒了斜搭在土坎上，拿斧子一口一口砍出脚窝来，八级。底下的坎叫雨水啃掉一大块，树干悬着小半截，底下塞了两块石头。四米升两米。
// 谁做的：开这条路的人，手边只有斧子。怎么坏的：头两级踩得最多，窝沿都磨圆了；第五级的窝底朽了，陷下去一块；树皮早掉光了，朝天的那一面顺着纹裂开一道长口子。
// 影子：一根斜着的粗木头，背上八个三角口子，深浅、长短、歪法都不一样；底下一道黑。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) (step01(0.37f, 0.47f, x) * step01(3.74f, 3.66f, x))
#define PLUG 0.0f
#define GULLY 0.9f
#define NICKS 70
#define SOIL_STONES 0.4f
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.30f, 1.78f}};
static const int VAR = 153;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.50f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static inline float slope(float x) { return clampf((x - R0) / (R1 - R0), 0.0f, 1.0f) * RISE; }
// 树干：左头粗，砍断的那一面朝左下；右头细，顶在上头那块石板跟前
static const v3 FOOT_ = {0.440f, -0.140f, 0.215f}, HEAD_ = {3.655f, 1.690f, 0.040f};
static const float SLANT = (1.690f + 0.140f) / (3.655f - 0.440f);
static std::vector<block> make() {
	std::vector<block> q; int id = 15300;
	static const float W[][8] = {          // 塞在树干底下的、嵌在土坎里的、滚下来的：正中，半宽半高半厚，转，左右歪
		{1.300f, 0.030f, 0.420f, 0.150f, 0.095f, 0.170f, 0.30f, 0.32f}, {1.220f, -0.110f, 0.560f, 0.120f, 0.070f, 0.140f, -0.40f, 0.10f},
		{2.620f, 0.790f, 0.360f, 0.130f, 0.100f, 0.150f, -0.24f, 0.44f}, {2.700f, 0.640f, 0.520f, 0.160f, 0.080f, 0.130f, 0.36f, 0.24f},
		{3.480f, 1.460f, 0.560f, 0.160f, 0.110f, 0.200f, 0.10f, 0.08f}, {3.420f, 1.270f, 0.640f, 0.180f, 0.090f, 0.180f, -0.16f, 0.12f}, {3.560f, 1.260f, -0.500f, 0.120f, 0.120f, 0.240f, 0.0f, 0.0f},
		{0.620f, -0.260f, 0.720f, 0.170f, 0.090f, 0.150f, 0.20f, 0.10f}, {0.920f, -0.330f, 1.020f, 0.110f, 0.062f, 0.090f, -0.50f, 0.20f}, {1.960f, 0.260f, 1.060f, 0.140f, 0.076f, 0.100f, 0.44f, 0.30f}, {2.980f, 0.900f, 1.020f, 0.110f, 0.066f, 0.080f, -0.30f, 0.26f},
		{1.660f, 0.560f, -0.560f, 0.120f, 0.070f, 0.110f, 0.50f, 0.30f}, {2.320f, 0.990f, -0.720f, 0.150f, 0.080f, 0.120f, -0.30f, 0.34f}, {0.980f, 0.210f, -0.660f, 0.110f, 0.066f, 0.100f, 0.20f, 0.20f}};
	for (int i = 0; i < 14; i++) q.push_back({V(W[i][0], W[i][1], W[i][2]), V(W[i][3], W[i][4], W[i][5]), W[i][6], 0.12f * (rnd1(i, 15301) - 0.4f), W[i][7], id++, i < 7 ? 0.70f : 0.86f, 1 + i % 3, 0, (i < 7 ? 0.70f : 0.66f) + 0.2f * rnd1(i, 15302), 0, i == 5 ? 0.030f : 0.0f, i % 3 == 0 ? 0.012f : 0.0f, 0});
	for (int i = 0; i < 30; i++) { const float x = 0.50f + 3.1f * rnd1(i, 15311), r = 0.020f + 0.046f * std::pow(rnd1(i, 15312), 1.8f), z = 0.55f + 0.80f * rnd1(i, 15313); q.push_back({V(x, slope(x) - 0.47f - 0.42f * std::fmax(z - 0.95f, 0.0f), z), V(r * (1.1f + 0.5f * rnd1(i, 15314)), r * (0.55f + 0.3f * rnd1(i, 15315)), r), 3.0f * rnd1(i, 15316), 0.4f * (rnd1(i, 15317) - 0.5f), 0.6f * rnd1(i, 15318), id++, 0.88f, 1, 0, 0.60f + 0.22f * rnd1(i, 15319), 0, 0, 0, 0}); }
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static const float RINGW = 0.023f, RELIEF = 0.0060f;
static const knot KNOT[] = {{0.95f, 210.0f, 0.040f}, {1.82f, 168.0f, 0.046f}, {2.55f, 200.0f, 0.036f}, {3.10f, 158.0f, 0.034f}, {1.30f, 20.0f, 0.040f}};
static const split SPLIT[] = {{186.0f, 0.70f, 2.60f, 0.0130f, 0.110f, 1}, {204.0f, 2.30f, 3.55f, 0.0100f, 0.080f, 2}, {170.0f, 0.05f, 1.10f, 0.0090f, 0.070f, 3}, {92.0f, 1.90f, 3.40f, 0.0120f, 0.090f, 4}};
#define GIRTH(i, u, q) (1.08f - 0.20f * (u) + 0.10f * bell((u) - 0.02f, 0.10f) + 0.035f * gn(V((u) * 7.0f, 0.5f, 0.5f), 15321))
#define GIRTH_MOST 1.25f
#include "beams.hpp"
const beam BEAM[] = {{FOOT_, HEAD_, 0.292f, 0.292f, 0.0f, 153, 1.0f, 0.035f, 1, 1, 0.090f, 0.070f, 0.92f, 0.10f}};
const int NBM = 1;
const slot SLOT[] = {{-1, 0, 0, 0, 0, 0, 0}};
const int NSL = 1;
static const bool SET = pose();
// 脚窝：从哪儿起、多长、窝底比那儿的树皮低多少、窝底往里歪多少、里外歪多少
struct bite { float x, len, down, back, side; };
static const bite BITE[] = {{0.545f, 0.300f, 0.020f, 0.030f, 0.10f}, {0.945f, 0.265f, 0.012f, -0.060f, -0.12f}, {1.330f, 0.330f, 0.024f, 0.050f, 0.06f}, {1.760f, 0.250f, 0.008f, -0.100f, 0.16f}, {2.130f, 0.310f, 0.040f, 0.020f, -0.08f}, {2.545f, 0.280f, 0.014f, 0.070f, 0.12f}, {2.920f, 0.255f, 0.010f, -0.050f, -0.05f}, {3.270f, 0.300f, 0.022f, 0.030f, 0.08f}};
static const int NBT = 8;
static inline float back_y(float x) { return FOOT_.y + (x - FOOT_.x) * SLANT - 0.035f * 4.0f * sat((x - 0.44f) / 3.215f) * (1.0f - sat((x - 0.44f) / 3.215f)) + (0.292f * (1.08f - 0.20f * (x - 0.44f) / 3.215f)) * 1.152f; }          // 树背有多高
static float bites(v3 p, float* on) {                                      // 离最近的窝多远，里头是负的；on = 窝底那一面上（1）还是立着的那一面（0）
	float best = 9.0f; if (on) *on = 0.0f;
	for (int i = 0; i < NBT; i++) {
		const bite& b = BITE[i]; if (p.x < b.x - 0.25f || p.x > b.x + b.len + 0.25f) continue;
		const float z = p.z - 0.15f + 0.05f * p.x, x = p.x + 0.050f * (rnd1(i, 15331) - 0.5f) * z * 4.0f, worn = 0.016f * (1.25f - 0.12f * i) * bell(z, 0.11f) + (i == 4 ? 0.030f * bell(std::hypot(p.x - 2.27f, z + 0.03f), 0.080f) : 0.0f);
		const float floor_ = back_y(b.x) - b.down + b.back * (x - b.x) + b.side * z - worn + 0.008f * chips(p, 0.085f, 15332) + 0.004f * chips(p, 0.030f, 15333), wall = b.x + b.len + 0.10f * (p.y - floor_) + 0.012f * chips(p, 0.075f, 15334) + 0.005f * gn(p * 13.0f, 15335);
		const float under = floor_ - p.y, right = x - wall, d = std::fmax(std::fmax(under, right), (b.x - 0.06f) - x);
		if (d < best) { best = d; if (on) *on = step01(-0.012f, 0.012f, under - right); }
	}
	return best;
}
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { int w; float d = beams(p, &w); *k = 20; if (d < 0.20f) d = smax(d, -bites(p, nullptr), 0.010f); return d; }
#include "way.hpp"
// 土坎：里头那半边是老坡，一坨一坨的；树干底下掏空了，外头那半边让雨水啃下去四十公分
static float mud_top(v3 p) {
	const float z = p.z + 0.10f * gn(V(p.x * 1.5f, 0.5f, p.z * 1.0f), 15341), out = step01(-0.10f, 0.36f, z), t = p.x * 1.0f;
	float y = mix(-0.085f + 0.060f * step01(-0.45f, -0.95f, z), -0.460f + 0.10f * step01(0.75f, 0.40f, z), out);
	y += 0.055f * gn(V(t * 1.6f, 0.5f, p.z * 1.4f), 15342) + 0.030f * gn(V(t * 3.8f, 0.5f, p.z * 3.4f), 15343) + 0.013f * gn(V(t * 9.0f, 0.5f, p.z * 9.0f), 15344) + 0.030f * std::fmax(chips(V(p.x, 0.5f, p.z), 0.230f, 15345), 0.0f) * (1.0f - out);
	y += 0.080f * bell(p.x - 1.25f, 0.24f) * bell(p.z - 0.36f, 0.20f) + 0.080f * bell(p.x - 2.66f, 0.24f) * bell(p.z - 0.36f, 0.20f);          // 垫石头的两处土高些
	return mix(-0.02f, y, step01(0.40f, 0.62f, p.x) * step01(3.72f, 3.52f, p.x));
}
static float mud_lean(v3 p, float y) {
	const float mine = 0.950f + 0.10f * step01(-0.42f, -0.56f, y) + 0.24f * sqr(step01(-0.46f, -0.80f, y)) + 0.090f * gn(V(p.x * 1.7f + 0.8f * p.y, p.y * 1.1f, 0.5f), 15346) + 0.034f * gn(V(p.x * 6.0f, p.y * 6.0f, 0.5f), 15347);
	const float road = 0.50f + 0.17f * step01(-0.17f, -0.34f, y) + 0.60f * sqr(step01(-0.32f, -0.72f, y));
	return mix(road, mine, step01(0.40f, 0.86f, p.x) * step01(3.72f, 3.28f, p.x));
}
static float crumbs(v3) { return 9.0f; }
static float soil_near(v3 p) { return earth(p); }
static float trodden(v3 p) { float on; const float b = bites(p, &on); return b < 0.05f ? 0.95f * on * bell(p.z - 0.15f + 0.05f * p.x, 0.15f) : 0.0f; }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.46f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3 p, float d, int k) { return beam_skin(p, d, k - 20, G.up(p, 0.010f)); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) {
	Paint c = beam_paint(p, n, flow, cave, edge, k - 20); float on; const float b = bites(p, &on), in = step01(0.018f, 0.004f, std::fabs(b)) * step01(-0.02f, 0.02f, back_y(p.x) + 0.02f - p.y);
	c.alb = c.alb * mix(1.0f, mix(0.66f, 1.10f, on), in); c.damp = mix(c.damp, 0.45f, 0.6f * in * on);          // 立着的那一面是断茬，吃水，深；窝底脚磨过，浅
	return c;
}
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 || AT.kind >= 20 ? -0.5f : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.42f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
