// 千层石：山里天生的薄石层，几十张摞在一起，像一叠没理齐的旧账本；一张比一张退进去一点，人就踩着边上去。没有人修过，只在当中踩光了一溜。四米上去一米。
// 谁做的：天生的。怎么坏的：雨水把层跟层的缝掏空了，靠右有一摞从当中断下来，斜在坎底下；边上一片一片地掉。
// 影子：一条缓缓的斜坡，全是细细的横坎，有宽有窄；朝镜头那面是一道一道的横缝，黑白相间，当中缺一口。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define HUSH_ROCK 1
#define PLUG 0.24f
#define GULLY 0.5f
#define NICKS 0
static const float LEN = 4.0f, RISE = 1.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 1.12f, 1.74f}};
static const int VAR = 62;
static const float CELL = 0.0058f;
static const slab S[] = {
	{0.02f, 0.40f, -0.12f, 0.99f, 0.150f,  0.003f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.72f, 3.99f, -0.14f, 1.01f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.34f, 0.50f, -1.02f, -0.16f, 0.150f, -0.005f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// ---- 一层一层的石头：每层多厚，从下往上摞。层面微微往左低 ----
static const int NL = 40;
static float TOP[NL + 1], HARD[NL];
static bool stack() {
	float y = -1.02f; TOP[0] = y;
	for (int i = 0; i < NL; i++) { const float r = rnd1(i, 6801); y += 0.028f + 0.040f * r * r + (rnd1(i, 6802) < 0.16f ? 0.050f : 0.0f); TOP[i + 1] = y; HARD[i] = rnd1(i, 6803); }
	return true;
}
static const bool STACKED = stack();
static inline float bedding(v3 p) { return p.y - 0.020f * (p.x - 2.0f) + 0.034f * gn(V(p.x * 0.50f, 0.5f, p.z * 0.40f), 6804) + 0.010f * gn(V(p.x * 2.1f, 0.5f, p.z * 1.7f), 6805) + 0.0035f * gn(V(p.x * 8.0f, 0.5f, p.z * 7.0f), 6806); }
static inline float slope_x(float y) { const float t = clampf(y, -0.1f, 1.02f); return 0.36f + 3.32f * t + 0.16f * std::sin(5.5f * t + 0.6f) * step01(0.05f, 0.25f, t) * step01(1.0f, 0.80f, t); }          // 这么高的那一层，左边沿到哪儿：有的地方一口气退好几层，有的地方留一条宽边
static float leaf(int i, v3 p, float y, float* up) {                                       // 第 i 层
	const float hi = TOP[i + 1], lo = TOP[i], h = hi - lo, k = i * 2.7f;
	*up = y - hi;
	// 左边沿：前后弯来弯去，掉了些小片
	const float edge = slope_x(hi) + 0.090f * (rnd1(i, 6811) - 0.5f) + 0.070f * gn(V(p.z * 1.6f, k, 0.5f), 6812) + 0.026f * gn(V(p.z * 6.0f, k, 0.5f), 6813) + 0.020f * chips(V(p.x, k, p.z), 0.17f, 6814 + i % 7) + 0.10f * std::fmax(gn(V(p.z * 2.6f, k, 3.5f), 6815) - 0.22f, 0.0f);
	// 前沿：硬的探出来，软的缩进去；靠右一摞断掉了
	const float brk = 0.215f * step01(2.52f, 2.66f, p.x + 0.05f * gn(V(k, 0.5f, 0.5f), 6816) + 0.02f * gn(p * 9.0f, 6817)) * step01(3.30f, 3.16f, p.x + 0.09f * (rnd1(i, 6818) - 0.5f)) * step01(0.02f, 0.10f, hi) * step01(0.80f, 0.70f, hi);
	const float front = 0.955f + 0.085f * (HARD[i] - 0.45f) + 0.070f * gn(V(p.x * 0.9f, k * 0.35f, 0.5f), 6819) + 0.030f * gn(V(p.x * 3.1f, k, 0.5f), 6820) - 0.052f * std::fmax(chips(V(p.x, k * 1.3f, p.z * 0.7f), 0.24f, 6821), 0.0f) - 0.014f * std::fmax(chips(V(p.x, k, p.z), 0.07f, 6822), 0.0f) + 0.08f * step01(-0.05f, -0.65f, hi) - brk;
	const float seam_ = 0.0022f + 0.0050f * step01(0.55f, 0.95f, HARD[i]);                                             // 层缝
	float d = std::fmax(y - hi + seam_, lo + 0.001f - y);
	const float round_ = 0.30f * std::fmin(h, 0.05f);
	d = smax(d, (edge - p.x) * 0.92f, round_); d = smax(d, (p.z - front) * 0.90f, round_);
	return d;
}
static float leaves(v3 p, float* up) {
	const float y = bedding(p); int c = 0; while (c < NL - 1 && y > TOP[c + 1]) c++;
	float d = 9.0f; *up = -0.5f;
	for (int i = std::max(c - 2, 0); i <= std::min(c + 2, NL - 1); i++) { if (TOP[i + 1] > 1.045f) break; float o; const float v = leaf(i, p, y, &o); if (v < d) { d = v; *up = o; } }
	// 里头是实的，只留层缝在边上
	const float x = slope_x(y) + 0.16f, core = std::fmax(std::fmax(x - p.x, p.z - 0.72f + 0.215f * step01(2.45f, 2.60f, p.x) * step01(3.40f, 3.20f, p.x)), y - std::fmin((p.x - 0.52f) / 3.32f, 1.0f) + 0.055f);
	d = std::fmin(d, core);
	const float low = step01(0.01f, -0.07f, p.y);                                                                        // 左头：底下的层长一层短一层，往里收着，别齐刷刷切一刀
	d = smax(d, 0.40f + 0.05f * gn(p * 3.0f, 6823) + low * (0.17f * rnd1(c, 6825) - 0.02f + 0.10f * step01(-0.20f, -0.55f, p.y) + 0.05f * gn(V(c * 0.23f, p.z * 2.0f, 0.5f), 6826)) - p.x, 0.012f);
	return smax(d, p.x - 3.76f - 0.04f * gn(p * 3.0f, 6824), 0.02f);
}
static std::vector<block> make() {
	std::vector<block> q; int id = 6830;
	// 断下来的那一摞，斜着靠在坎脚；几片薄的散在边上
	for (int k = 0; k < 5; k++) q.push_back({V(2.860f + 0.030f * k, 0.075f + 0.044f * k, 1.130f + 0.016f * k), V(0.250f - 0.020f * k, 0.0205f + 0.004f * rnd1(k, 6831), 0.150f - 0.010f * k), 0.22f + 0.10f * (rnd1(k, 6832) - 0.5f), 0.26f, 0.44f + 0.05f * (rnd1(k, 6833) - 0.5f), id++, 0.70f, 3, 0, 0.60f + 0.16f * rnd1(k, 6834), 0, 0, 0.006f, 0});
	static const float F[][7] = {{2.360f, -0.010f, 1.150f, 0.130f, 0.018f, 0.090f, 0.50f}, {2.180f, -0.150f, 1.300f, 0.085f, 0.015f, 0.060f, -0.40f}, {1.500f, -0.330f, 1.200f, 0.110f, 0.018f, 0.075f, 1.10f}, {1.300f, -0.460f, 1.340f, 0.060f, 0.014f, 0.045f, 0.30f}, {3.260f, 0.170f, 1.260f, 0.080f, 0.016f, 0.060f, 0.80f}, {1.900f, -0.260f, 1.420f, 0.050f, 0.013f, 0.040f, -0.90f}};
	for (int k = 0; k < 6; k++) q.push_back({V(F[k][0], F[k][1], F[k][2]), V(F[k][3], F[k][4], F[k][5]), F[k][6], 0.30f + 0.20f * (rnd1(k, 6841) - 0.3f), 0.40f * (rnd1(k, 6842) - 0.3f), id++, 0.76f, 3, 0, 0.58f + 0.2f * rnd1(k, 6843), 0, 0, 0.004f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.10f + 0.12f * step01(-0.62f, -0.30f, y) + 0.05f * gn(p * 2.2f, 6851); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; float up; return leaves(p, &up); }
#define OWN_PREPARE
#include "way.hpp"
extern "C" void prepare() {
	if (form_only(base)) return;
	auto mid = [](v3 p) { return step01(0.40f, 0.60f, p.x) * step01(3.66f, 3.50f, p.x); };
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 2.6f);
	std::vector<float> was = G.a;
	knock(G, 420, 0.012f, 0.050f, 681, [&](v3 p, v3 n) { return mid(p) * (n.y > -0.5f ? 1.0f : 0.3f) * step01(0.30f, 0.80f, p.z); });
	soften(G, 2, 0.40f, [&](v3 p) { return mid(p) * bell(p.z - 0.05f, 0.36f); });                                                   // 当中踩光的一溜
	erode(G, 90000, 200, 0.00008f, 0.0150f, 0.26f, 0.45f, 682, [&](v3 p, v3 n) { return mid(p) * step01(0.55f, 0.80f, p.z) * step01(-0.4f, 0.0f, n.y); });
	redistance(G, 4);
	#pragma omp parallel for schedule(static)
	for (int k = 0; k < G.nz; k++) for (int j = 0; j < G.ny; j++) for (int i = 0; i < G.nx; i++) {                                         // 两头挨着石板路的地方原样放回去
		const float x = G.o.x + i * G.h, w = step01(0.10f, 0.40f, x) * step01(3.92f, 3.66f, x);
		float& a = G.a[((size_t)k * G.ny + j) * G.nx + i];
		if (w < 1.0f) a = mix(was[((size_t)k * G.ny + j) * G.nx + i], a, w);
	}
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.34f); }
static float FRESH(v3 p) { return 0.45f * step01(2.50f, 2.62f, p.x) * step01(3.30f, 3.20f, p.x) * step01(0.60f, 0.68f, p.z) * step01(0.86f, 0.80f, p.z) * step01(0.04f, 0.10f, p.y) * step01(0.84f, 0.76f, p.y); }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.18f, 0.040f, 0.20f, -0.20f, 1}, {1, 2.10f, 0.050f, 0.48f, -0.10f, 2}, {1, 3.44f, 0.034f, 0.90f, 0.50f, 3}};
#define ROCK_BED(p) bedding(p)
#define ROCK_LIP(p) (-walk(p))
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) {
	if (AT.kind == 3) return -0.5f;
	if (AT.kind != 4) return p.y - ramp(p.x);
	float o; leaves(p, &o); return p.z > 0.93f ? std::fmin(o, -0.08f) : o;
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.36f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
