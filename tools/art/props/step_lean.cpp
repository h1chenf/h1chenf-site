// 斜搭着的大石板：上头那段路底下的土早没了，一整块四米多长的山石滑下来，正好一头搭在上头的路沿、一头插在坡脚，成了一座斜桥；后来的人嫌滑，在上面凿了一溜脚窝，一步一个。底下是空的，透着天。四米下去两米。
// 谁做的：石头自己滑下来的，脚窝是走山路的人一个一个凿的。怎么坏的：板子当中压出一道斜裂，缝里塞着碎石头；下头那角磕掉了。
// 影子：就一条粗粗的斜线，从左上搭到右下，上沿一小步一小步的缺口；底下一个三角的亮洞。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define FLOOR_Y -2.60f
#define PLUG 0.10f
#define GULLY 0.7f
#define NICKS 90
static const float LEN = 4.0f, RISE = -2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -2.82f, -1.16f}, {4.04f, 0.15f, 1.78f}};
static const int VAR = 55;
static const float CELL = 0.0066f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.04f},
	{3.72f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, 0.03f, 0.00f},
	{0.34f, 0.52f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.66f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// ---- 大石板：顺着坡的坐标，s 从上头那端量起，t 是往上量离板面多高 ----
static const float SX = 0.400f, SY = -0.030f, TILT = -0.5382f, LONG = 3.840f;                       // 起头在哪儿、斜多少、多长
static const int HOLDS = 11;
static inline v3 lay(v3 p) { const float c = std::cos(TILT), s = std::sin(TILT), x = p.x - SX, y = p.y - SY; return V(c * x + s * y, -s * x + c * y, p.z); }      // x 顺坡、y 离板面、z 不变
static inline float hold_at(int i) { return 0.230f + 0.3260f * i + 0.040f * (rnd1(i, 6001) - 0.5f); }
static float split_(v3 q) { return q.x - 2.060f - 0.34f * (q.z - 0.2f) - 0.30f * q.y + 0.070f * gn(q * 3.0f, 6011) + 0.022f * gn(q * 11.0f, 6012) + 0.008f * gn(q * 34.0f, 6013); }          // 当中那道斜裂
static float plank(v3 p) {
	v3 q = lay(p); const float half = q.x > 2.06f ? 1.0f : 0.0f;
	q.y += half * (0.026f + 0.020f * (q.x - 2.06f)); q.z += half * 0.030f;                          // 下半截往下错了一指
	const float warp = 0.030f * gn(V(q.x * 0.8f, 0.5f, q.z * 0.9f), 6021);
	const float thick = 0.385f + 0.060f * bell(q.x - 1.10f, 0.70f) - 0.105f * step01(2.2f, 3.7f, q.x) + 0.050f * gn(V(q.x * 1.3f, 0.5f, q.z * 1.3f), 6022);
	// 前沿是一层一层的山石：层有厚有薄，走着走着就没了，探出来的多、缩进去的少
	const float by = q.y + 0.040f * q.z + 0.034f * gn(V(q.x * 0.9f, q.y * 2.0f, q.z * 1.1f), 6023) + 0.010f * gn(q * 6.0f, 6041), tt = by / 0.094f + 0.95f * gn(V(0.3f, by * 6.5f, 0.7f), 6042); const int ln = (int)std::floor(tt); const float lf = tt - ln;
	auto deep = [&](int k) { const float a = rnd1(k + 40, 6026); return a * a * step01(-0.34f, 0.24f, gn(V(q.x * 1.05f, k * 3.7f, 0.5f), 6027) + 0.22f * gn(V(q.x * 5.0f, k * 3.7f, 0.5f), 6043)); };
	const float in_ = 0.120f * mix(deep(ln), deep(ln + 1), step01(0.87f, 1.0f, lf)) * step01(-0.015f, -0.060f, q.y);
	const float bite = 0.150f * bell(q.x - 1.310f, 0.16f) * step01(-0.02f, 0.18f, gn(V(q.x * 4.0f, q.y * 5.0f, 0.5f), 6044) + 0.25f);                                       // 崩掉的一口
	const float front = 0.965f + 0.060f * gn(V(q.x * 1.1f, 0.5f, 0.5f), 6024) - 0.070f * std::fmax(chips(V(q.x, q.y * 1.3f, 0.3f), 0.42f, 6025) + 0.15f, 0.0f) - 0.022f * std::fmax(chips(V(q.x, q.y, 0.9f), 0.13f, 6045), 0.0f) - in_ - bite;
	const float low = -thick + 0.085f * std::fmax(chips(V(q.x, 0.4f, q.z), 0.46f, 6028) + 0.1f, 0.0f) + 0.030f * std::fmax(chips(V(q.x, 0.7f, q.z), 0.15f, 6029), 0.0f);
	const float foot = LONG + 0.05f * gn(V(0.5f, q.y * 4.0f, q.z * 2.2f), 6030) - 0.42f * std::fmax(0.86f * (q.z - 0.52f) + 0.30f * gn(V(q.z * 2.0f, q.y * 2.0f, 0.5f), 6031), 0.0f) - 0.5f * (q.y + 0.2f);
	const float head = 0.03f + 0.04f * gn(V(0.5f, q.y * 4.0f, q.z * 2.2f), 6032) - 0.35f * (q.y + 0.1f);
	// 脚窝：踏的那面凿平，后头留一道坎；当中踩得更光更深
	float top = q.y - warp * step01(0.75f, 0.95f, std::fabs(q.z)) - 0.010f * gn(V(q.x * 3.0f, 0.5f, q.z * 3.0f), 6033);
	for (int i = 0; i < HOLDS; i++) {
		const float u = q.x - hold_at(i) + 0.022f * gn(V(q.z * 5.0f, i * 1.7f, 0.5f), 6034); if (u < -0.06f || u > 0.36f) continue;
		const float deep = 0.128f + 0.026f * (rnd1(i, 6002) - 0.5f), za = -0.74f + 0.16f * (rnd1(i, 6003) - 0.5f), zb = i == 3 || i == 8 ? 0.70f : 1.30f;                       // 两个没凿通到前沿，前头留一道坎
		const float floor_ = -(q.y + std::fmax(deep - 0.597f * u, -0.03f) + 0.014f * bell(q.z + 0.02f, 0.24f) + 0.006f * gn(V(q.x * 9.0f, i * 2.0f, q.z * 9.0f), 6035)), wide = std::fmax(za - q.z, q.z - zb) + 0.03f * gn(V(q.x * 9.0f, i * 1.0f, 0.5f), 6040);
		top = smax(top, -smax(smax(-u - 0.12f * q.y, floor_, 0.012f), wide, 0.04f), 0.014f);
	}
	float d = smax(top, low - q.y, 0.05f);
	d = smax(d, std::fmax((q.z - front) * 0.94f, -1.03f - 0.03f * gn(V(q.x * 2.0f, 0.5f, 0.5f), 6036) - q.z), 0.024f);
	d = smax(d, std::fmax(head - q.x, q.x - foot), 0.035f);
	const float sp = split_(q); d = smax(d, 0.0085f + 0.016f * step01(-0.05f, -0.36f, q.y) - std::fabs(sp), 0.010f);
	return d + 0.012f * std::fmax(chips(p, 0.075f, 6037), 0.0f) + 0.004f * gn(p * 16.0f, 6038);
}
static std::vector<block> make() {
	std::vector<block> q; int id = 6100;
	// 上头：路沿底下那几层石头，托着板子的上端；下头：坡脚顶着板子的一堆
	static const float B[][10] = {
		{0.560f, -0.560f, 0.760f, 0.170f, 0.080f, 0.200f, 0.10f, 0.02f, 0.68f}, {0.440f, -0.720f, 0.800f, 0.150f, 0.075f, 0.180f, -0.06f, -0.03f, 0.62f}, {0.720f, -0.735f, 0.740f, 0.120f, 0.070f, 0.180f, 0.18f, 0.04f, 0.72f}, {0.540f, -0.885f, 0.840f, 0.190f, 0.080f, 0.180f, 0.05f, 0.03f, 0.58f}, {0.420f, -1.050f, 0.900f, 0.140f, 0.080f, 0.160f, -0.12f, 0.02f, 0.60f}, {0.700f, -1.060f, 0.860f, 0.130f, 0.085f, 0.170f, 0.22f, -0.05f, 0.66f},
		{3.360f, -2.330f, 0.960f, 0.190f, 0.110f, 0.220f, 0.30f, 0.10f, 0.66f}, {3.060f, -2.440f, 1.120f, 0.160f, 0.105f, 0.170f, -0.40f, -0.14f, 0.60f}, {2.780f, -2.500f, 0.900f, 0.130f, 0.090f, 0.150f, 0.55f, 0.18f, 0.62f}, {3.620f, -2.360f, 1.180f, 0.130f, 0.085f, 0.140f, 0.60f, -0.10f, 0.64f}, {2.520f, -2.545f, 1.240f, 0.110f, 0.070f, 0.120f, -0.70f, 0.06f, 0.58f}, {3.320f, -2.520f, 1.340f, 0.110f, 0.075f, 0.110f, 0.20f, 0.16f, 0.60f},
	};
	for (int k = 0; k < 12; k++) q.push_back({V(B[k][0], B[k][1], B[k][2]), V(B[k][3], B[k][4], B[k][5]), B[k][6], 0.04f * (rnd1(k, 6111) - 0.5f), B[k][7], id++, 0.66f + 0.2f * rnd1(k, 6112), 2, 0, B[k][8], 0, 0, 0.012f, 0});
	// 洞里头的地上散着的
	for (int k = 0; k < 11; k++) {
		const float r = 0.040f + 0.080f * sqr(rnd1(k, 6121)), x = 1.25f + 1.55f * rnd1(k, 6122), z = -0.80f + 2.00f * rnd1(k, 6123);
		q.push_back({V(x, -2.475f + r * 0.3f, z), V(r * 1.4f, r * 0.75f, r), 6.28f * rnd1(k, 6124), 0.4f * (rnd1(k, 6125) - 0.5f), 0.4f * (rnd1(k, 6126) - 0.5f), id++, 0.82f, 2, 0, 0.56f + 0.2f * rnd1(k, 6127), 0, 0, 0.012f, 0});
	}
	// 塞在裂口底下的一块，和卡在板子下头的
	q.push_back({V(1.930f, -1.330f, 0.700f), V(0.085f, 0.050f, 0.090f), 0.40f, 0.20f, -0.50f, id++, 0.85f, 2, 0, 0.60f, 0, 0, 0.012f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static const v3 K0[] = {V(0.90f, -0.62f, 0.66f), V(1.06f, -0.80f, 0.76f), V(1.10f, -1.06f, 0.74f), V(1.04f, -1.34f, 0.78f)};
static const v3 K1[] = {V(0.86f, -0.92f, 0.70f), V(0.98f, -1.10f, 0.78f), V(0.96f, -1.36f, 0.80f), V(1.02f, -1.62f, 0.78f), V(0.98f, -1.84f, 0.82f)};
static const v3 K2[] = {V(1.08f, -1.00f, 0.75f), V(1.18f, -1.14f, 0.78f), V(1.17f, -1.30f, 0.80f)};
static const strand STRAND[] = {{K0, 4, 0.020f, 0.009f, 10, 6131}, {K1, 5, 0.016f, 0.008f, 10, 6132}, {K2, 3, 0.012f, 0.008f, 10, 6133}};
static const bool STRUNG = (string_up(STRAND, 3, 0.40f), true);
static inline float wall_l(float y) { return 1.02f - 0.10f * bell(y + 1.05f, 0.30f) + 0.42f * sqr(step01(-1.70f, -2.50f, y)); }
static float cut(v3 p) {                                                        // 板子底下全掏空了，左边一面坎、右边收到坡脚
	const float x = p.x + 0.060f * gn(V(p.y * 2.2f, 0.5f, p.z * 1.8f), 6141) + 0.022f * gn(V(p.y * 7.0f, 0.5f, p.z * 6.0f), 6142), y = p.y + 0.05f * gn(V(p.x * 2.0f, 0.5f, p.z * 1.6f), 6143) + 0.02f * gn(V(p.x * 6.0f, 0.5f, p.z * 5.0f), 6144);
	const float hole = std::fmax(wall_l(p.y) - x, -2.500f + 0.16f * sqr(step01(2.60f, 3.40f, p.x)) - y);
	const float above = p.x > 0.36f && p.x < 3.76f ? std::fmax(-0.10f - lay(p).y, 0.36f - p.x) : 9.0f;               // 板面往上没有土
	return std::fmin(std::fmax(hole, p.x - 3.72f), std::fmax(above, p.x - 3.72f));
}
static float dig(v3) { return 0.0f; }
static float extra(v3 p, int* k) { const on_cord o = cords(p); float d = o.d; *k = 10; const float m = plank(p); if (m < d) { d = m; *k = 4; } return d; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z + 0.02f, 0.30f); }
static float FRESH(v3 p) { return 0.45f * step01(0.05f, 0.015f, std::fabs(split_(lay(p)))) * step01(-0.44f, -0.36f, lay(p).y); }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define HUSH_ROCK 1
#define ROCK_BED(p) (lay(p).y + 0.022f * gn(p * 1.8f, 6151))
#define ROCK_LIP(p) (-lay(p).y)
static float extra_skin(v3 p, float d, int) { const on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { const on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 4 ? lay(p).y + 0.10f : AT.kind == 3 ? -0.5f : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -2.665f - p.y);
	}
}
