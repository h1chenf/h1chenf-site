// 踩出水窝的石阶：五块又宽又厚的整石板，一块比一块低一拃；不知道多少辈人走的，每块当中都踩成一个浅窝，下完雨一窝一窝汪着水，照得见天。四米下去一米。
// 谁做的：铺大路的石匠，一级就是一整块。怎么坏的：没坏，就是磨的；水从窝沿上漫出来，把下头那块冲出一道黑。第四块当中裂了，水漏干了，是空的。
// 影子：五大步，宽宽的，稳稳的；朝镜头是五条粗粗的石头头子，底下垫着碎石，有几处空着。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -1.60f
#define PLUG 0.10f
#define GULLY 0.6f
#define NICKS 100
static const float LEN = 4.0f, RISE = -1.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -1.80f, -1.16f}, {4.04f, 0.15f, 1.72f}};
static const int VAR = 58;
static const float CELL = 0.0060f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.04f},
	{3.72f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, 0.03f, 0.00f},
	{0.34f, 0.52f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.66f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 5;
static const float EDGE[NS + 1] = {0.405f, 1.030f, 1.740f, 2.360f, 3.080f, 3.730f}, HIGH[NS] = {-0.190f, -0.400f, -0.590f, -0.810f, -1.000f};          // 有宽有窄，有高有矮
static inline float line_(float x) { int i = 0; while (i < NS - 1 && x > EDGE[i + 1]) i++; return x < EDGE[0] ? 0.0f : HIGH[i]; }
static std::vector<block> make() {
	std::vector<block> q; int id = 6400;
	for (int i = 0; i < NS; i++) {
		const float x0 = EDGE[i] - 0.150f, x1 = EDGE[i + 1] + 0.012f, h = 0.112f + 0.010f * rnd1(i, 6401), z0 = -1.030f, z1 = 0.985f + 0.070f * (rnd1(i, 6402) - 0.4f);
		q.push_back({V(0.5f * (x0 + x1), HIGH[i] + 0.004f - h, 0.5f * (z0 + z1)), V(0.5f * (x1 - x0) - 0.002f, h, 0.5f * (z1 - z0)), 0.016f * (rnd1(i, 6403) - 0.5f), 0.004f, 0.006f * (rnd1(i, 6404) - 0.5f), id++, 0.34f + 0.12f * rnd1(i, 6405), i == 1 ? 2 : 1, 0, 0.94f + 0.12f * rnd1(i, 6406), i == 3 ? 0.040f : 0.062f + 0.012f * rnd1(i, 6407), 0, 0.012f, i == 3 ? 0.10f : 0.0f});
	}
	// 垫在底下的：大大小小的扁石头，右头越来越少，漏着黑
	for (int i = 0; i < NS; i++) {
		float y = HIGH[i] - 0.236f;
		for (int row = 0; row < 3; row++) {
			const int r = i * 10 + row; const float hr = 0.046f + 0.030f * rnd1(r, 6411), cy = y - hr; y -= 2.0f * hr + 0.004f; float x = EDGE[i] - 0.10f + 0.08f * rnd1(r, 6412);
			for (int k = 0; k < 5; k++) {
				const int g = r * 10 + k; const float w = 0.15f + 0.26f * std::pow(rnd1(g, 6413), 1.3f), cx = x + 0.5f * w; x += w + 0.010f + 0.05f * sqr(rnd1(g, 6414)); if (cx + 0.3f * w > EDGE[i + 1] - 0.03f || cx < 0.44f || cx > 3.66f) continue;
				if (rnd1(g, 6415) < 0.18f + 0.16f * row || (i == 2 && row < 2 && k == 1)) continue;
				q.push_back({V(cx, cy, 0.700f + 0.060f * (rnd1(g, 6416) - 0.5f) + 0.05f * row), V(0.5f * w - 0.002f, hr - 0.002f, 0.180f), 0.12f * (rnd1(g, 6417) - 0.5f), 0.05f * (rnd1(g, 6418) - 0.5f), 0.05f * (rnd1(g, 6419) - 0.5f), id++, 0.66f + 0.2f * rnd1(g, 6420), 2, 0, 0.58f + 0.26f * rnd1(g, 6421), 0, 0, 0.012f, 0});
			}
		}
	}
	static const float F[][7] = {{1.980f, -1.170f, 1.150f, 0.120f, 0.065f, 0.100f, 0.50f}, {2.900f, -1.420f, 1.260f, 0.100f, 0.055f, 0.080f, -0.40f}, {1.700f, -1.050f, 1.080f, 0.065f, 0.040f, 0.060f, 1.10f}, {3.200f, -1.500f, 1.360f, 0.070f, 0.040f, 0.060f, 0.30f}};
	for (int k = 0; k < 4; k++) q.push_back({V(F[k][0], F[k][1], F[k][2]), V(F[k][3], F[k][4], F[k][5]), F[k][6], 0.20f * (rnd1(k, 6431) - 0.3f), 0.40f * (rnd1(k, 6432) - 0.6f), id++, 0.72f, 3, 0, 0.60f + 0.2f * rnd1(k, 6433), 0, 0, 0.010f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static inline float fall_(float x) { return -0.303f * clampf(x - 0.40f, 0.0f, 3.3f); }
static float dig(v3 p) { const float y = p.y - fall_(p.x); return 0.04f + 0.24f * step01(-0.98f, -0.52f, y) + 0.06f * gn(p * 2.2f, 6441); }
static float cut(v3 p) {
	const float over = p.x > 0.40f && p.x < 3.74f ? std::fmax(std::fmax(line_(p.x) - 0.190f - p.y, 0.44f - p.x), p.x - 3.72f) : 9.0f;
	const float face = p.x > 0.40f && p.x < 3.74f ? std::fmax(std::fmax(fall_(p.x) - 0.66f + 0.06f * gn(V(p.x * 2.0f, 0.5f, 0.5f), 6442) - p.y, 0.62f - p.z), std::fmax(0.50f - p.x, p.x - 3.66f)) : 9.0f;
	return std::fmin(over, face);
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.10f, 0.52f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.86f, 0.050f, -0.20f, -0.46f, 1}, {1, 1.56f, 0.044f, -0.41f, -0.70f, 2}, {1, 2.24f, 0.050f, -0.60f, -0.90f, 3}, {1, 3.52f, 0.040f, -1.01f, -1.26f, 4}};          // 水漫下来的黑道子
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < NS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), line_(p.x)) - 0.36f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
