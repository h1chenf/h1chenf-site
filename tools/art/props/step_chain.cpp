// 往外歪的石阶，里头拉了条铁链：外头底下的土沉了，一级一级全朝外歪着，下雨天站不住。后来的人在里头那边立了几根石桩，凿了眼，穿一条铁链给人拽着。如今链子也断了一截，搭在踏步上。四米升两米。
// 谁做的：石阶是早先铺路的，桩跟链子是后来的人凑钱添的，桩子的石头跟石阶不是一处来的。怎么坏的：第三根桩让人拽歪了，链子从那儿断开，断了的那头拖在台阶上生锈。
// 影子：石阶背后四根高低不齐的短桩，桩跟桩当中垂着两道弧，第三道断了，耷拉下来。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define PLUG 0.24f
#define GULLY 0.5f
#define NICKS 120
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.94f, 1.76f}};
static const int VAR = 67;
static const float CELL = 0.0070f;
static const slab S[] = {
	{0.02f, 0.41f, -0.13f, 0.99f, 0.150f,  0.003f, 0.018f, -0.006f,  0.02f, 0.00f},
	{3.71f, 3.99f, -0.14f, 1.01f, 0.160f, RISE + 0.002f, 0.020f, 0.006f, 0.00f, 0.02f},
	{0.36f, 0.56f, -1.02f, -0.17f, 0.150f, -0.004f, -0.006f, 0.004f, 0.02f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2, NS = 11;
static inline float nose(int i) { return 0.402f + 0.2985f * i + (i && i < NS - 1 ? 0.030f * (rnd1(i, 7401) - 0.5f) : 0.0f); }
static inline float over(int i) { return std::fmin(1.0f, std::fmin((i + 0.3f) / 2.2f, (NS - 0.7f - i) / 2.2f)); }                  // 往外歪几成：两头是平的，好接上
static inline float high(int i) { return 0.1818f * (i + 1) + (i < NS - 1 ? 0.012f * (rnd1(i, 7402) - 0.5f) : 0.0f); }
// 石桩：左右、桩顶比脚下踏面高多少、左右歪、前后歪
struct post { float x, tall, roll, pitch; };
static const int NP = 4;
static const post P[NP] = {{0.640f, 0.830f, -0.050f, 0.020f}, {1.560f, 0.760f, 0.045f, -0.030f}, {2.470f, 0.880f, -0.190f, 0.070f}, {3.390f, 0.700f, 0.035f, 0.015f}};
static const float PZ = -0.915f;
static inline float base_of(int k) { int i = 0; while (i < NS - 1 && P[k].x > nose(i + 1)) i++; return high(i); }
static inline v3 on_post(int k, float up) { return V(P[k].x, base_of(k), PZ) + out_of(V(0, up, 0), 0.0f, P[k].pitch, P[k].roll); }          // 桩上离脚下多高的那一点
static inline v3 eye(int k) { return on_post(k, P[k].tall - 0.190f); }                                                                     // 穿链子的眼
static std::vector<block> make() {
	std::vector<block> q; int id = 7400;
	for (int i = 0; i < NS; i++) {
		const float x0 = nose(i), x1 = (i < NS - 1 ? nose(i + 1) : 3.730f) + 0.120f, cx = 0.5f * (x0 + x1), hw = 0.5f * (x1 - x0), h = 0.098f, cutz = (i % 2 ? 0.16f : -0.28f) + 0.22f * (rnd1(i, 7403) - 0.5f), z1 = i == 0 || i == NS - 1 ? 0.985f : 1.010f + 0.085f * (rnd1(i, 7404) - 0.4f);
		const float po = (0.092f + 0.040f * (rnd1(i, 7405) - 0.5f)) * over(i), pi = 0.040f * over(i), zo = 0.5f * (cutz + z1), zi = 0.5f * (cutz - 1.03f);
		q.push_back({V(cx + 0.010f * (rnd1(i, 7406) - 0.5f), high(i) - h - po * zo, zo), V(hw, h, 0.5f * (z1 - cutz) - 0.003f), 0.050f * (rnd1(i, 7407) - 0.5f), po, 0.020f * (rnd1(i, 7408) - 0.5f), id++, 0.40f + 0.18f * rnd1(i, 7409), 1 + (i * 5) % 3, 0, 0.90f + 0.16f * rnd1(i, 7410), 0.020f, 0, 0.012f, i == 4 ? -0.30f : i == 8 ? 0.40f : 0.0f});
		q.push_back({V(cx, high(i) - h - pi * zi, zi), V(hw, h, 0.5f * (cutz + 1.03f) - 0.003f), 0.025f * (rnd1(i, 7411) - 0.5f), pi, 0.014f * (rnd1(i, 7412) - 0.5f), id++, 0.46f, 1, 0, 0.86f + 0.12f * rnd1(i, 7413), 0.014f, 0, 0.010f, 0});
	}
	// 石桩：四面粗粗打过，顶上磕秃了；埋在踏步里头
	for (int k = 0; k < NP; k++) { const float up = P[k].tall, dn = 0.24f, hh = 0.5f * (up + dn); q.push_back({on_post(k, up - hh), V(0.074f + 0.012f * rnd1(k, 7421), hh, 0.070f + 0.012f * rnd1(k, 7422)), 0.0f, P[k].pitch, P[k].roll, id++, 0.58f + 0.12f * rnd1(k, 7423), k == 3 ? 3 : 2, -0.10f, 0.74f + 0.14f * rnd1(k, 7424), 0, 0, 0.006f, 0}); }
	// 桩脚塞的石片
	static const float W[][8] = {{0.735f, 0.215f, -0.840f, 0.045f, 0.035f, 0.060f, 0.3f, 0.10f}, {1.655f, 0.765f, -0.830f, 0.050f, 0.032f, 0.050f, -0.4f, -0.12f}, {2.370f, 1.300f, -0.835f, 0.060f, 0.040f, 0.055f, 0.2f, 0.18f}, {2.580f, 1.480f, -0.830f, 0.042f, 0.030f, 0.060f, 0.5f, -0.10f}, {3.480f, 1.845f, -0.835f, 0.046f, 0.032f, 0.050f, -0.2f, 0.08f}};
	for (const auto& w : W) q.push_back({V(w[0], w[1], w[2]), V(w[3], w[4], w[5]), w[6], 0.05f, w[7], id++, 0.84f, 2, 0, 0.62f, 0, 0, 0, 0});
	// 外头底下垫的几块大石头：大小差得多，当中空着的地方是黑的
	static const float B[][8] = {
		{0.780f, 0.020f, 0.840f, 0.190f, 0.110f, 0.140f, 0.12f, 0.05f}, {1.130f, 0.120f, 0.880f, 0.120f, 0.085f, 0.130f, -0.20f, -0.10f}, {1.480f, 0.360f, 0.820f, 0.230f, 0.130f, 0.150f, 0.08f, 0.10f}, {1.400f, 0.100f, 0.930f, 0.150f, 0.090f, 0.120f, 0.30f, -0.06f},
		{2.080f, 0.640f, 0.850f, 0.170f, 0.150f, 0.140f, -0.10f, 0.14f}, {2.420f, 0.820f, 0.880f, 0.140f, 0.095f, 0.130f, 0.22f, -0.05f}, {2.330f, 0.590f, 0.960f, 0.110f, 0.080f, 0.110f, -0.30f, 0.10f}, {2.920f, 1.180f, 0.830f, 0.250f, 0.120f, 0.150f, 0.05f, 0.08f},
		{3.260f, 1.330f, 0.900f, 0.130f, 0.100f, 0.120f, -0.15f, -0.10f}, {3.420f, 1.560f, 0.850f, 0.150f, 0.090f, 0.130f, 0.18f, 0.05f}, {0.560f, -0.180f, 0.920f, 0.130f, 0.090f, 0.120f, -0.10f, 0.08f}, {1.760f, 0.300f, 0.990f, 0.095f, 0.065f, 0.090f, 0.40f, 0.20f},
		{2.660f, 0.940f, 0.980f, 0.085f, 0.060f, 0.080f, -0.35f, 0.15f}, {1.980f, 0.160f, 1.240f, 0.120f, 0.075f, 0.095f, 0.55f, -0.18f}, {1.260f, -0.200f, 1.260f, 0.080f, 0.050f, 0.066f, -0.60f, 0.12f},
	};
	for (const auto& b : B) { const int g = id; q.push_back({V(b[0], b[1], b[2]), V(b[3], b[4], b[5]), b[6], 0.05f + 0.05f * rnd1(g, 7431), b[7], id++, 0.70f + 0.22f * rnd1(g, 7432), 2, 0, 0.56f + 0.24f * rnd1(g, 7433), 0, 0, g % 3 == 0 ? 0.010f : 0.0f, 0}); }
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static const int POST0 = 2 * NS;
// ---- 铁链：一环套一环。环是老铁匠打的，粗细不匀 ----
static const float RING = 0.0240f, HALF = 0.0300f, BAR = 0.0108f, PITCH = 2.0f * (HALF + RING - BAR) - 0.0015f;
struct ring { v3 c, t, w, n; float r; };
struct bunch { int a, b; v3 lo, hi; };
static std::vector<ring> RINGS;
static std::vector<bunch> BUNCH;
static void lay_chain(const std::vector<v3>& at, float turn, int seed) {
	std::vector<v3> p; std::vector<float> s;
	for (size_t i = 0; i + 1 < at.size(); i++) for (int j = 0; j < 12 + (i + 2 == at.size()); j++) {
		const v3 a = at[i ? i - 1 : 0], b = at[i], c = at[i + 1], d = at[std::min(i + 2, at.size() - 1)]; const float t = j / 12.0f, t2 = t * t, t3 = t2 * t;
		const v3 q = (b * 2.0f + (c - a) * t + (a * 2.0f - b * 5.0f + c * 4.0f - d) * t2 + (b * 3.0f - a - c * 3.0f + d) * t3) * 0.5f;
		s.push_back(p.empty() ? 0.0f : s.back() + len(q - p.back())); p.push_back(q);
	}
	auto pos = [&](float u) { size_t i = 0; while (i + 2 < s.size() && s[i + 1] < u) i++; const float t = (u - s[i]) / std::fmax(s[i + 1] - s[i], 1e-5f); return mix(p[i], p[i + 1], t); };
	const int n = std::max(1, (int)std::floor(s.back() / PITCH)); const float step = PITCH; v3 w = V(0, 0, 0);
	const int first = (int)RINGS.size();
	for (int i = 0; i < n; i++) {
		const v3 a = pos(i * step), b = pos((i + 1) * step), t = norm(b - a);
		if (i == 0) { const v3 u = norm(cross(t, std::fabs(t.y) < 0.9f ? V(0, 1, 0) : V(1, 0, 0))), v = cross(u, t); w = u * std::cos(turn) + v * std::sin(turn); }
		else w = cross(t, w);                                                                         // 一环横一环竖
		w = norm(w - t * dot(w, t)); const float j = 0.34f * (rnd1(i, seed) - 0.5f); const v3 n_ = cross(t, w); w = w * std::cos(j) + n_ * std::sin(j);
		RINGS.push_back({(a + b) * 0.5f, t, w, cross(t, w), BAR * (0.92f + 0.16f * rnd1(i, seed + 1))});
	}
	for (int a = first; a < (int)RINGS.size(); a += 5) {
		bunch g{a, std::min(a + 5, (int)RINGS.size()), V(9, 9, 9), V(-9, -9, -9)}; const float m = RING + HALF + BAR;
		for (int i = g.a; i < g.b; i++) { const v3 c = RINGS[i].c; g.lo = V(std::fmin(g.lo.x, c.x - m), std::fmin(g.lo.y, c.y - m), std::fmin(g.lo.z, c.z - m)); g.hi = V(std::fmax(g.hi.x, c.x + m), std::fmax(g.hi.y, c.y + m), std::fmax(g.hi.z, c.z + m)); }
		BUNCH.push_back(g);
	}
}
static std::vector<v3> droop(v3 a, v3 b, float sag) { std::vector<v3> q; for (int i = 0; i <= 6; i++) { const float t = i / 6.0f; q.push_back(mix(a, b, t) - V(0, 4.0f * sag * t * (1.0f - t), 0)); } return q; }
static const bool CHAINED = [] {
	const v3 low = V(0, -0.020f, 0);
	lay_chain(droop(eye(0) + low - V(0.115f, 0.030f, -0.01f), eye(1) + low, 0.170f), 0.7f, 7441);
	lay_chain(droop(eye(1) + low, eye(2) + low, 0.120f), 0.9f, 7443);
	// 断了的那头：从第三根桩的眼里出来，直挺挺垂到踏面，往外拖过两级
	const v3 e = eye(2) + low; const float a = high(7) + 0.012f, b = high(6) + 0.012f;
	lay_chain({e, e + V(0.070f, -0.045f, 0.015f), e + V(0.110f, -0.200f, 0.030f), V(e.x + 0.125f, 0.5f * (e.y + a), -0.870f), V(e.x + 0.130f, a + 0.075f, -0.845f), V(e.x + 0.115f, a, -0.740f), V(e.x + 0.060f, a, -0.600f), V(nose(7) - 0.005f, a + 0.012f, -0.500f), V(nose(7) - 0.075f, b + 0.050f, -0.440f), V(nose(7) - 0.130f, b, -0.350f), V(nose(7) - 0.110f, b, -0.220f)}, 0.8f, 7445);
	const v3 f = eye(3) + low; lay_chain({f + V(0.10f, -0.030f, 0.0f), f, f + V(-0.075f, -0.050f, 0.012f), f + V(-0.105f, -0.180f, 0.020f), f + V(-0.108f, -0.330f, 0.020f)}, 0.6f, 7447);
	return true;
}();
static float chain(v3 p) {
	float d = 0.10f;
	for (const bunch& g : BUNCH) {
		const v3 q = V(std::fmax(std::fmax(g.lo.x - p.x, p.x - g.hi.x), 0.0f), std::fmax(std::fmax(g.lo.y - p.y, p.y - g.hi.y), 0.0f), std::fmax(std::fmax(g.lo.z - p.z, p.z - g.hi.z), 0.0f));
		if (len(q) >= d) continue;
		for (int i = g.a; i < g.b; i++) { const ring& r = RINGS[i]; const v3 e = p - r.c; const float a = std::fmax(std::fabs(dot(e, r.t)) - HALF, 0.0f), b = dot(e, r.w), c = dot(e, r.n), k = std::sqrt(a * a + b * b) - RING; d = std::fmin(d, std::sqrt(k * k + c * c) - r.r); }
	}
	return d;
}
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE + 0.05f * gn(p * 2.0f, 7451); return 0.06f + 0.20f * step01(-0.86f, -0.60f, y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 12; return chain(p); }
// 桩上的眼：从左凿到右，进口大一点
static inline float eyes(v3 p, float d) { for (int k = 0; k < NP; k++) { const v3 e = p - eye(k); if (std::fabs(e.x) > 0.16f || std::fabs(e.y) > 0.10f || std::fabs(e.z) > 0.10f) continue; d = smax(d, 0.038f + 0.10f * std::fmax(std::fabs(e.x) - 0.045f, 0.0f) + 0.005f * gn(p * 22.0f, 7452) - std::sqrt(e.y * e.y * 0.85f + e.z * e.z), 0.006f); } return d; }
#define CARVE(p, d) std::fmin(eyes(p, d), chain(p))
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); const float g = w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); return p.z < -0.10f ? std::fmin(g, chain(p)) : g; }          // 链子细，淋雨那遍揉过会变瘦，用原样的
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z + 0.10f, 0.50f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.24f, 0.040f, 0.50f, 0.05f, 1}, {1, 2.22f, 0.050f, 1.10f, 0.60f, 2}, {1, 3.08f, 0.030f, 1.55f, 1.10f, 3}};
static float extra_skin(v3 p, float d, int) { return d + 0.0012f * gn(p * 90.0f, 7461) + 0.0010f * gn(p * 220.0f, 7462); }          // 锈起了皮
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { const float g = gn(p * 40.0f, 7463); return {V(1.10f, 1.0f, 0.88f) * (0.070f * (1.0f + 0.5f * g + 0.6f * edge) * mix(1.0f, 0.5f, cave)), 0.58f + 0.14f * g, 0.55f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 2 * NS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : AT.kind == 12 ? -0.5f : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.34f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
