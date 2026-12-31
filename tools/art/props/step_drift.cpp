// 让泥埋了一半的石阶：坡上年年往下淌泥，没人扫。底下几级只剩一道石头边露在泥面上，越往上露得越多，到顶上三级才是完整的台阶。四米升两米，十一级。
// 谁做的：石阶是早先的人规规矩矩铺的，泥是后来的。怎么坏的：不走人了，泥就来了。水在泥面上冲出几道浅浅的小沟，顺着坡往下绕，碰上石头边就分开。
// 影子：右上头是一级一级的齿，往左下齿越来越浅，最后化成一道平平的坡。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) (step01(0.37f, 0.47f, x) * step01(3.74f, 3.66f, x))
#define PLUG 0.0f
#define GULLY 0.8f
#define NICKS 90
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.78f}};
static const int VAR = 45;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.50f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11;
static inline float nose(int i) { return 0.402f + 0.2985f * i + 0.024f * (rnd1(i, 4901) - 0.5f); }
static inline float high(int i) { return 0.1818f * (i + 1) + (i < NS - 1 ? 0.014f * (rnd1(i, 4902) - 0.5f) : 0.0f); }
static inline float full(float x) { return clampf((3.30f - x) / 2.30f, 0.0f, 1.0f) * step01(3.40f, 3.05f, x + 0.14f * gn(V(x * 1.1f, 0.5f, 4.5f), 4903)) * step01(0.44f, 0.74f, x); }          // 埋了几成
static std::vector<block> make() {
	std::vector<block> q; int id = 4900;
	for (int i = 0; i < NS; i++) {
		// 每级两块石头拼的，缝有的靠里有的靠外
		const float w = 0.425f + 0.04f * rnd1(i, 4904), h = 0.086f + 0.012f * rnd1(i, 4905), cutz = (i % 2 ? 0.34f : -0.22f) + 0.22f * (rnd1(i, 4906) - 0.5f), z1 = 0.985f + 0.06f * (rnd1(i, 4907) - 0.5f), roll = (i == 2 ? 0.075f : i == 5 ? -0.050f : 0.018f * (rnd1(i, 4908) - 0.5f));
		q.push_back({V(nose(i) + 0.5f * w, high(i) - h, 0.5f * (cutz + z1)), V(0.5f * w, h, 0.5f * (z1 - cutz) - 0.003f), 0.024f * (rnd1(i, 4909) - 0.5f), 0.016f * rnd1(i, 4910), roll, id++, 0.36f + 0.16f * rnd1(i, 4911), 1 + (i * 2) % 3, 0, 0.92f + 0.18f * rnd1(i, 4912), 0.022f, 0, 0.012f, i == 8 ? -0.30f : 0.0f});
		q.push_back({V(nose(i) + 0.5f * w + 0.010f * (rnd1(i, 4913) - 0.5f), high(i) - h - 0.005f, 0.5f * (cutz - 1.02f)), V(0.5f * w, h, 0.5f * (cutz + 1.02f) - 0.003f), 0.024f * (rnd1(i, 4914) - 0.5f), 0.010f, roll * 0.4f, id++, 0.42f, 2, 0, 0.86f + 0.14f * rnd1(i, 4915), 0.016f, 0, 0.012f, 0});
	}
	// 上头几级底下露出来的砌石；底下那些早埋在泥里了
	for (int row = 0; row < 4; row++) {
		float x = 2.02f + 0.36f * row + 0.12f * rnd1(row, 4921) - (row ? 0.30f * row - 0.24f : 0.0f);
		for (int k = 0; k < 6; k++) {
			const int h = row * 16 + k; const float w = 0.30f + 0.34f * rnd1(h, 4922), cx = x + 0.5f * w; x += w + 0.010f; if (cx > 3.80f) break;
			int s = 0; while (s + 1 < NS && nose(s + 1) < x - w + 0.03f) s++;
			const float top = high(s) - 0.198f - 0.176f * row, hh = 0.082f; if (top - hh < R0 * 0 + (cx - R0) / (R1 - R0) * RISE - 0.74f) continue;
			q.push_back({V(cx, top - hh, 0.780f + 0.04f * (rnd1(h, 4923) - 0.5f)), V(0.5f * w - 0.004f, hh, 0.180f), 0.036f * (rnd1(h, 4924) - 0.5f), 0.014f * (rnd1(h, 4925) - 0.5f), 0.018f * (rnd1(h, 4926) - 0.5f), id++, 0.50f + 0.26f * rnd1(h, 4927), 1, 0, 0.52f + 0.22f * rnd1(h, 4928), 0, 0, 0.010f, 0});
		}
	}
	// 泥里带下来的石头，搁浅在半道上
	static const float F[7][7] = {{1.52f, 0.700f, 0.640f, 0.085f, 0.050f, 0.070f, 0.5f}, {1.06f, 0.150f, 1.160f, 0.120f, 0.066f, 0.090f, -0.4f}, {1.90f, 0.640f, 1.120f, 0.090f, 0.056f, 0.074f, 0.8f}, {0.78f, 0.300f, -0.600f, 0.090f, 0.050f, 0.080f, 0.2f}, {2.28f, 1.200f, -0.720f, 0.100f, 0.056f, 0.090f, -0.6f}, {1.30f, -0.050f, 1.300f, 0.062f, 0.040f, 0.054f, 0.3f}, {0.72f, -0.200f, 1.180f, 0.076f, 0.046f, 0.064f, 0.9f}};
	for (int i = 0; i < 7; i++) q.push_back({V(F[i][0], F[i][1], F[i][2]), V(F[i][3], F[i][4], F[i][5]), F[i][6], 0.2f * (rnd1(i, 4931) - 0.3f), 0.5f * (rnd1(i, 4932) - 0.4f), id++, 0.84f, 1 + i % 3, 0, 0.66f + 0.2f * rnd1(i, 4933), 0, 0, 0, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// 水在泥面上冲出来的小沟：顺着坡弯弯绕绕，三道大的，几道细的
static float rills(float x, float z) {
	static const float R[6][4] = {{0.46f, 0.045f, 0.030f, 0.0f}, {-0.14f, 0.060f, 0.034f, 3.0f}, {-0.66f, 0.040f, 0.022f, 6.0f}, {0.78f, 0.026f, 0.016f, 9.0f}, {0.18f, 0.022f, 0.013f, 12.0f}, {-0.42f, 0.024f, 0.014f, 15.0f}};
	float r = 0.0f;
	for (int i = 0; i < 6; i++) { const float c = z - R[i][0] - 0.17f * gn(V(x * 1.25f, R[i][3], 0.5f), 4941) - 0.05f * gn(V(x * 4.2f, R[i][3], 0.5f), 4942), on = step01(-0.30f, 0.15f, gn(V(x * 1.1f, R[i][3], 7.5f), 4943)); r = std::fmax(r, R[i][2] * on * bell(c, R[i][1])); }
	return r;
}
// 泥面：底下几级从这道石头边平平地接到下一道石头边，越往上越薄
static float silt_y(float x, float z) {
	int s = 0; while (s + 1 < NS && nose(s + 1) + 0.02f < x) s++;
	const float a = nose(s) + 0.05f, b = s + 1 < NS ? nose(s + 1) + 0.02f : 3.80f, t = sat((x - a) / (b - a)), F = full(x + 0.18f * gn(V(x * 0.5f, 0.5f, z * 1.6f), 4944)), up = s + 1 < NS ? high(s + 1) - high(s) : 0.0f;
	const float over = mix(-0.060f, 0.010f + (up - mix(0.150f, 0.062f, F)) * std::pow(t, mix(2.4f, 1.05f, F)), step01(0.0f, 0.30f, F)) - 0.014f * bell(t, 0.16f);          // 石头边露出来多少：底下两指，越往上越多
	return high(s) + over - 0.020f * F * bell(z - 0.10f, 0.40f) - rills(x, z) * F;
}
static float mud_top(v3 p) { return silt_y(p.x, p.z) - ramp(p.x) + 0.008f * gn(V(p.x * 3.4f, 0.5f, p.z * 3.0f), 4945) + 0.004f * gn(V(p.x * 11.0f, 0.5f, p.z * 11.0f), 4946) - 0.10f * step01(0.80f, 1.02f, p.z + 0.09f * gn(V(p.x * 2.6f, 0.5f, 0.5f), 4947)); }
static float mud_lean(v3 p, float y) {
	const float F = full(p.x);
	const float mine = mix(0.800f, 0.880f, F) + 0.170f * step01(1.42f, 0.86f, p.x + 0.10f * gn(V(p.y * 3.0f, 0.5f, 2.5f), 4953)) + 0.11f * step01(0.02f, -0.20f, y) + 0.09f * step01(-0.15f, -0.40f, y) + 0.36f * sqr(step01(-0.26f, -0.78f, y)) + 0.075f * gn(V(p.x * 2.0f + 0.8f * p.y, p.y * 1.1f, 0.5f), 4951) + 0.034f * gn(V(p.x * 6.0f, p.y * 6.0f, 0.5f), 4952);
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
static const inkline INK[] = {{1, 2.44f, 0.030f, 1.30f, 0.86f, 1}, {1, 3.30f, 0.026f, 1.74f, 1.36f, 2}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 2 * NS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
