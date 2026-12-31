// 石沿土心的石阶：只有每级的边上竖着埋一排石头挡土，踏的地方是夯过的土。脚把土踩凹了，一级一个小水窝；石沿让土顶得往外歪，一块歪得多一块歪得少。四米升两米，九级，步子比别的大。
// 谁做的：翻山种地的人，石头少，只够镶边。怎么坏的：土年年往下坐，石沿往外倒；第五级最外头那块倒下去了，土从豁口淌出来，淌成一道浅沟，那块石头还躺在坡脚。
// 影子：一溜小鼓包，鼓包的左边都立着一块石头，像一排牙床；第五级缺一颗。朝镜头那面是黑土，土里斜着露出一排石头的头。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) (step01(0.37f, 0.45f, x) * step01(3.74f, 3.66f, x))
#define PLUG 0.0f
#define GULLY 0.9f
#define NICKS 90
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.78f}};
static const int VAR = 44;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.40f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.34f, 0.44f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 9, GONE = 4;
static inline float nose(int i) { return 0.405f + 0.3585f * i + (i ? 0.036f * (rnd1(i, 4801) - 0.5f) : 0.0f); }
static inline float high(int i) { return i == NS - 1 ? RISE - 0.004f : 0.2222f * (i + 1) + 0.022f * (rnd1(i, 4802) - 0.5f); }
static int KERBS = 0;
static std::vector<block> make() {
	std::vector<block> q; int id = 4800;
	static const float LEAN[NS] = {0.05f, 0.13f, 0.03f, 0.19f, 0.10f, 0.15f, 0.04f, 0.09f, 0.02f};
	for (int i = 0; i < NS; i++) {
		float z = -1.04f; const float end = 1.02f + 0.13f * (rnd1(i, 4803) - 0.4f);
		for (int k = 0; k < 5 && z < end - 0.10f; k++) {
			const int h = i * 8 + k; float l = 0.40f + 0.46f * rnd1(h, 4804); if (end - z - l < 0.30f) l = end - z;
			const float cz = z + 0.5f * l; z += l + 0.006f;
			if (i == GONE && cz > 0.45f) continue;
			const float hx = 0.082f + 0.036f * rnd1(h, 4805) + 0.012f * step01(0.4f, 1.0f, cz), hy = 0.140f + 0.026f * rnd1(h, 4806), lean = LEAN[i] + 0.09f * (rnd1(h, 4807) - 0.5f) + 0.05f * step01(0.4f, 1.0f, cz), top = high(i) - 0.026f * rnd1(h, 4808);
			q.push_back({V(nose(i) + hx - 0.4f * hy * std::sin(lean) + 0.012f * (rnd1(h, 4809) - 0.5f), top - hy * std::cos(lean) - 0.4f * hx * std::sin(lean), cz), V(hx, hy, 0.5f * l), 0.050f * (rnd1(h, 4810) - 0.5f), 0.030f * (rnd1(h, 4811) - 0.5f), lean, id++, 0.56f + 0.30f * rnd1(h, 4812), 1 + (int)(2.6f * rnd1(h, 4813)), 0, 0.84f + 0.26f * rnd1(h, 4814), 0.0f, 0, i % 3 == 1 ? 0.012f : 0.0f, 0});
		}
	}
	KERBS = (int)q.size();
	q.push_back({V(nose(GONE) - 0.330f, high(GONE) - 0.700f, 1.300f), V(0.082f, 0.176f, 0.290f), 0.620f, 0.340f, 1.150f, id++, 0.62f, 2, 0, 0.92f, 0, 0, 0, 0});          // 倒下去的那块，躺在坡脚
	// 踩进土里的扁石头，垫脚的
	static const float P[11][5] = {{0.64f, 0.30f, 0.092f, 0.120f, 0.4f}, {0.66f, -0.34f, 0.080f, 0.100f, -0.3f}, {1.00f, 0.02f, 0.098f, 0.130f, 0.2f}, {1.36f, 0.46f, 0.076f, 0.092f, 0.9f}, {1.38f, -0.18f, 0.088f, 0.110f, -0.5f}, {1.73f, 0.16f, 0.094f, 0.128f, 0.1f}, {2.08f, -0.10f, 0.090f, 0.122f, 0.6f}, {2.43f, 0.34f, 0.084f, 0.104f, -0.2f}, {2.80f, 0.06f, 0.098f, 0.126f, 0.3f}, {3.14f, 0.42f, 0.078f, 0.096f, -0.7f}, {3.16f, -0.26f, 0.086f, 0.112f, 0.5f}};
	for (int i = 0; i < 11; i++) { int s = 0; while (s + 1 < NS && nose(s + 1) < P[i][0]) s++;
		q.push_back({V(P[i][0], high(s) - 0.052f, P[i][1]), V(P[i][2], 0.045f, P[i][3]), P[i][4], 0.03f * (rnd1(i, 4821) - 0.5f), 0.05f * (rnd1(i, 4822) - 0.3f), id++, 0.80f, 2, 0, 0.90f, 0, 0, 0, 0}); }
	// 坡面上半埋着的石头
	static const float F[8][7] = {{0.92f, -0.16f, 1.02f, 0.110f, 0.070f, 0.100f, 0.4f}, {1.34f, 0.18f, 1.00f, 0.085f, 0.060f, 0.080f, -0.5f}, {1.74f, 0.33f, 1.04f, 0.140f, 0.080f, 0.110f, 0.2f}, {2.56f, 0.80f, 1.01f, 0.100f, 0.066f, 0.090f, 0.8f}, {2.94f, 1.02f, 1.04f, 0.130f, 0.076f, 0.100f, -0.3f}, {3.38f, 1.30f, 1.00f, 0.090f, 0.060f, 0.080f, 0.5f}, {1.42f, -0.22f, 1.26f, 0.070f, 0.044f, 0.060f, 0.9f}, {2.20f, 0.36f, 1.22f, 0.060f, 0.040f, 0.052f, -0.9f}};
	for (int i = 0; i < 8; i++) q.push_back({V(F[i][0], F[i][1], F[i][2]), V(F[i][3], F[i][4], F[i][5]), F[i][6], 0.2f * (rnd1(i, 4831) - 0.3f), 0.4f * (rnd1(i, 4832) - 0.5f), id++, 0.84f, 1 + i % 3, 0, 0.62f + 0.2f * rnd1(i, 4833), 0, 0, 0, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// 土面：石沿后头踩凹下去，往里又慢慢高起来，抵着上一级石沿的脚
static float gone(float x, float z) { return bell(x - nose(GONE) - 0.06f - 0.10f * (z - 0.6f), 0.115f) * step01(0.20f, 0.52f, z + 0.05f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 4841)); }
static float tread_y(float x, float z) {
	int s = 0; while (s + 1 < NS && nose(s + 1) + 0.05f < x) s++;
	const float a = nose(s) + 0.17f, b = s + 1 < NS ? nose(s + 1) + 0.05f : 3.78f, t = sat((x - a) / (b - a)), foot = bell(z - 0.10f, 0.44f);
	const float hollow = (0.014f + 0.030f * foot) * std::pow(std::sin(3.14159265f * std::pow(sat(t * 0.92f + 0.06f), 0.72f)), 1.2f) * (s == NS - 1 ? 0.3f : 1.0f);
	return high(s) - 0.014f - hollow + 0.030f * t * t * (s + 1 < NS ? 1.0f : 0.0f) - 0.150f * gone(x, z);
}
static float mud_top(v3 p) { return tread_y(p.x, p.z) - ramp(p.x) + 0.012f * gn(V(p.x * 3.4f, 0.5f, p.z * 3.0f), 4842) + 0.007f * gn(V(p.x * 11.0f, 0.5f, p.z * 11.0f), 4843) - 0.05f * step01(0.78f, 1.00f, p.z + 0.08f * gn(V(p.x * 4.0f, 0.5f, 0.5f), 4844)); }
static float mud_lean(v3 p, float y) {
	const float g = bell(p.x - nose(GONE) - 0.02f + 0.55f * (y + 0.1f), 0.12f + 0.10f * step01(-0.1f, -0.6f, y));          // 豁口底下冲出来的那道浅沟，往左下淌
	const float mine = 0.915f + 0.150f * step01(0.12f, -0.05f, y) + 0.12f * step01(-0.05f, -0.40f, y) + 0.40f * sqr(step01(-0.26f, -0.78f, y)) + 0.075f * gn(V(p.x * 2.4f, p.y * 2.4f, 0.5f), 4851) + 0.034f * gn(V(p.x * 7.0f, p.y * 7.0f, 0.5f), 4852) - 0.090f * g * step01(0.10f, -0.05f, y) * step01(-0.75f, -0.55f, y) + 0.09f * bell(y + 0.70f, 0.14f) * bell(p.x - nose(GONE) + 0.33f, 0.30f);
	const float road = 0.50f + 0.17f * step01(-0.17f, -0.34f, y) + 0.60f * sqr(step01(-0.32f, -0.72f, y));          // 两头慢慢收到石板路那个断面上，别竖着一道坎
	return mix(road, mine, step01(0.40f, 0.90f, p.x) * step01(3.72f, 3.24f, p.x));
}
static float crumbs(v3) { return 9.0f; }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.46f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.16f, 0.022f, 0.62f, 0.34f, 1}, {1, 2.60f, 0.020f, 1.50f, 1.20f, 2}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < KERBS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
