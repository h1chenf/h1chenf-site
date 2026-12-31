// 外头半边塌了的石阶：雨水钻到底下，靠外那半边连着土一块儿滑下去了，只剩靠里半边还能走人。断口参差不齐，露出当年填在肚子里的碎石头；塌下去的几块踏步横七竖八摊在坡脚。四米下去两米。
// 谁做的：修城的石匠，两层皮、当中填碎石的做法。怎么坏的：一场大雨塌的，没人来修，走的人都贴着里头走，靠里那一溜磨得更凹。
// 影子：台阶还是一级一级的；朝镜头那面当中缺了一大口，黑的，口子底下一片乱石斜着摊到右边路脚。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -2.60f
#define PLUG 0.12f
#define GULLY 0.7f
#define NICKS 130
static const float LEN = 4.0f, RISE = -2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -2.82f, -1.16f}, {4.04f, 0.15f, 1.80f}};
static const int VAR = 53;
static const float CELL = 0.0066f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.04f},
	{3.72f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, 0.03f, 0.00f},
	{0.34f, 0.52f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.66f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11;
static inline float edge(int i) { return 0.405f + 0.2985f * i + (i > 0 && i < NS ? 0.024f * (rnd1(i, 5801) - 0.5f) : 0.0f); }
static inline float high(int i) { return -0.1818f * (i + 1) + (i < NS - 1 ? 0.012f * (rnd1(i, 5802) - 0.5f) : 0.0f); }
static inline float line_(float x) { int i = 0; while (i < NS - 1 && x > edge(i + 1)) i++; return x < edge(0) ? 0.0f : high(i); }
static const float ZB[NS] = {0.985f, 0.930f, 0.540f, 0.400f, 0.325f, 0.375f, 0.300f, 0.440f, 0.350f, 0.620f, 0.980f};          // 每级断在哪儿
static inline float gone(float x) { return step01(0.86f, 1.10f, x) * step01(3.34f, 3.02f, x); }                             // 塌掉的那一段
static std::vector<block> make() {
	std::vector<block> q; int id = 5800;
	for (int i = 0; i < NS; i++) {
		const float x0 = edge(i) - 0.120f, x1 = (i < NS - 1 ? edge(i + 1) : 3.735f) + 0.010f, h = 0.096f + 0.004f * rnd1(i, 5803), cutz = -0.42f + 0.36f * rnd1(i, 5804), cx = 0.5f * (x0 + x1), hw = 0.5f * (x1 - x0), z1 = ZB[i]; const bool whole = i < 2 || i == NS - 1;
		q.push_back({V(cx, high(i) - h, 0.5f * (cutz + z1)), V(hw, h, 0.5f * (z1 - cutz) - 0.003f), 0.026f * (rnd1(i, 5805) - 0.5f), whole ? 0.012f : 0.030f + 0.030f * rnd1(i, 5806), 0.016f * (rnd1(i, 5807) - 0.5f), id++, 0.40f + 0.14f * rnd1(i, 5808), whole ? 1 : 3, 0, 0.92f + 0.14f * rnd1(i, 5809), 0.024f, whole ? 0.0f : 0.070f + 0.05f * rnd1(i, 5810), 0.010f, i == 4 ? 0.24f : 0.0f});
		q.push_back({V(cx + 0.010f * (rnd1(i, 5811) - 0.5f), high(i) - h - 0.004f, 0.5f * (cutz - 1.03f)), V(hw, h, 0.5f * (cutz + 1.03f) - 0.003f), 0.024f * (rnd1(i, 5812) - 0.5f), 0.006f, 0.014f * (rnd1(i, 5813) - 0.5f), id++, 0.42f, 1, 0, 0.88f + 0.14f * rnd1(i, 5814), 0.026f, 0, 0.010f, 0});
	}
	// 断口里头：当年填肚子的碎石头，大大小小，没有一块是平的，漏掉的地方黑着
	for (int row = 0; row < 15; row++) for (int k = 0; k < 18; k++) {
		const int g = row * 40 + k; const float w = 0.13f + 0.16f * rnd1(g, 5821), hr = 0.050f + 0.030f * rnd1(g, 5822), cx = 0.80f + 0.160f * (k + 0.5f * (row % 2)) + 0.05f * (rnd1(g, 5823) - 0.5f), up = line_(cx - 0.5f * w) - 0.205f, cy = line_(cx) - 0.205f - hr - 0.118f * row * (0.9f + 0.2f * rnd1(g, 5824));
		if (row > 4 || cx > 3.42f || cy + hr > up || rnd1(g, 5825) < 0.13f || gone(cx) < 0.3f) continue;
		q.push_back({V(cx, cy, 0.170f + 0.070f * row + 0.110f * (rnd1(g, 5826) - 0.5f)), V(0.5f * w, hr, 0.110f + 0.06f * rnd1(g, 5827)), 0.70f * (rnd1(g, 5828) - 0.5f), 0.40f * (rnd1(g, 5829) - 0.5f), 0.34f * (rnd1(g, 5830) - 0.5f), id++, 0.78f + 0.18f * rnd1(g, 5831), 2, 0, 0.50f + 0.30f * rnd1(g, 5832), 0, 0, 0.004f, 0});
	}
	// 两头还没塌的地方，外层的墙石
	for (int row = 0; row < 4; row++) for (int k = 0; k < 3; k++) {
		const int g = row * 8 + k; const bool right = k == 2; const float cx = right ? 3.530f : 0.560f + 0.300f * k + 0.03f * (rnd1(g, 5841) - 0.5f), w = right ? 0.30f : 0.27f + 0.05f * rnd1(g, 5842), top = line_(cx - 0.5f * w + 0.02f) - 0.205f, cy = top - 0.082f - 0.168f * row; if (row > (right ? 1 : 2) || (k == 1 && row > 0)) continue;
		q.push_back({V(cx, cy, 0.775f + 0.04f * (rnd1(g, 5843) - 0.5f) - (k == 1 ? 0.12f : 0.0f)), V(0.5f * w, 0.078f, 0.185f), 0.04f * (rnd1(g, 5844) - 0.5f) + (k == 1 ? -0.20f : 0.0f), 0.02f * (rnd1(g, 5845) - 0.5f), 0.03f * (rnd1(g, 5846) - 0.5f), id++, 0.50f + 0.24f * rnd1(g, 5847), 2, 0, 0.62f + 0.24f * rnd1(g, 5848), 0, 0, 0.010f, 0});
	}
	// 塌下去的踏步：一块压一块往右下摊，断茬朝哪边的都有
	static const float F[][10] = {{1.480f, -1.820f, 1.120f, 0.210f, 0.094f, 0.300f, 0.520f, 0.200f, -0.360f, 0.30f}, {1.960f, -2.080f, 1.260f, 0.190f, 0.092f, 0.250f, -0.380f, 0.260f, -0.240f, 0.0f}, {2.330f, -1.980f, 0.920f, 0.200f, 0.095f, 0.330f, 0.900f, 0.180f, -0.520f, 0.0f}, {2.700f, -2.280f, 1.280f, 0.205f, 0.090f, 0.260f, 0.260f, 0.160f, -0.200f, -0.2f}, {3.060f, -2.300f, 0.980f, 0.180f, 0.088f, 0.240f, -0.620f, 0.140f, 0.160f, 0.0f}, {3.240f, -2.470f, 1.440f, 0.150f, 0.080f, 0.180f, 0.140f, 0.120f, -0.120f, 0.0f}};
	for (int k = 0; k < 6; k++) q.push_back({V(F[k][0], F[k][1], F[k][2]), V(F[k][3], F[k][4], F[k][5]), F[k][6], F[k][7], F[k][8], id++, 0.46f, 3, 0, 0.74f + 0.16f * rnd1(k, 5851), 0, k % 2 ? 0.050f : 0.0f, 0.010f, F[k][9]});
	for (int k = 0; k < 16; k++) {                                                 // 跟着滚下去的碎块
		const float t = rnd1(k, 5861), x = 1.25f + 2.15f * t, y = -1.72f - 0.42f * (x - 1.25f) + 0.16f * (rnd1(k, 5862) - 0.5f), s = 0.045f + 0.055f * rnd1(k, 5863);
		q.push_back({V(x, y, 1.02f + 0.46f * rnd1(k, 5864)), V(s * 1.3f, s * 0.8f, s), 3.0f * rnd1(k, 5865), 0.5f * (rnd1(k, 5866) - 0.5f), 0.7f * (rnd1(k, 5867) - 0.5f), id++, 0.85f, 2, 0, 0.56f + 0.24f * rnd1(k, 5868), 0, 0, 0, 0});
	}
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static inline float fall_(float x) { return -0.606f * clampf(x - 0.40f, 0.0f, 3.3f); }
static float scar(v3 p) {                                                      // 塌掉的地方，土顺着斜下去，底下接着那堆滑下来的
	const float n = 0.05f * gn(p * 2.4f, 5871) + 0.020f * gn(p * 7.0f, 5872);
	return smax(fall_(p.x) - 0.46f - 0.90f * std::fmax(p.z - 0.20f, 0.0f) + n, -1.70f - 0.42f * (p.x - 1.25f) - 0.25f * (p.z - 1.0f) + n, 0.12f);
}
static float dig(v3 p) { const float y = p.y - fall_(p.x), g = gone(p.x); return 0.06f + g * 0.30f * step01(-1.20f, -0.50f, y) + 0.12f * (1.0f - g) * step01(-0.70f, -0.36f, y) + 0.05f * gn(p * 2.4f, 5871); }
static float cut(v3 p) {
	const float under = p.x > 0.40f && p.x < 3.74f ? std::fmax(std::fmax(line_(p.x) - 0.170f - p.y, 0.44f - p.x), p.x - 3.72f) : 9.0f;
	const float side = std::fmax(0.92f + 0.10f * gn(V(0.5f, p.y * 3.0f, p.z * 2.0f), 5873) + 0.62f * std::fmax(fall_(1.0f) - 0.3f - p.y, 0.0f) - p.x, p.x - 3.20f);          // 两头斜着收，不立墙
	return std::fmin(under, std::fmax(std::fmax(scar(p) - p.y, side), 0.14f - p.z));
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z + 0.16f, 0.34f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.74f, 0.030f, -0.40f, -0.80f, 1}, {1, 2.62f, 0.030f, -1.60f, -1.90f, 2}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (BLOCK[AT.id].dish > 0.0f ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), line_(p.x)) - 0.42f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
