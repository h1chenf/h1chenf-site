// 塌土压住里头半边的石阶：后坡塌下来一摊土，把石阶靠里的那半边整个埋了，只剩外头半边还走得人。土脚上一坨一坨的泥块、几块带下来的石头；当中有一股冲得远，横过了两级，从路沿上翻了下去，过路的又在上头踩出一道印子。四米升两米，十一级。
// 谁做的：石阶是早先的人一条整石一级铺的，土是后来哪一年雨季的。怎么坏的：土不光埋，还往外推：当中四级让它顶出去一截，歪着探在路沿外头。
// 影子：前头一溜齐齐的齿，齿后头压着一道起起伏伏的土脊，两头低，当中高出大半个人的腿。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) (step01(0.37f, 0.47f, x) * step01(3.74f, 3.66f, x))
#define PLUG 0.0f
#define GULLY 0.7f
#define NICKS 90
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.62f, 1.84f}};
static const int VAR = 155;
static const float CELL = 0.0066f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.50f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11;
static inline float nose(int i) { return 0.402f + 0.2985f * i + 0.022f * (rnd1(i, 15501) - 0.5f); }
static inline float high(int i) { return 0.1818f * (i + 1) + (i < NS - 1 ? 0.014f * (rnd1(i, 15502) - 0.5f) : 0.0f); }
static inline float shoved(int i) { static const float A[NS] = {0.0f, 0.0f, 0.02f, 0.0f, 0.05f, 0.14f, 0.20f, 0.11f, 0.03f, 0.0f, 0.0f}; return A[i]; }          // 让土往外顶出去多少
static std::vector<block> make() {
	std::vector<block> q; int id = 15500;
	for (int i = 0; i < NS; i++) {
		// 一级一条整石，两米来长，搁在当中的那半边早埋住了
		const float w = 0.400f + 0.05f * rnd1(i, 15504), h = 0.088f + 0.012f * rnd1(i, 15505), z1 = 0.985f + 0.05f * (rnd1(i, 15507) - 0.5f) + shoved(i), z0 = -0.78f + 0.30f * rnd1(i, 15508) + shoved(i), yaw = 0.020f * (rnd1(i, 15509) - 0.5f) + (i == 5 ? 0.060f : i == 6 ? 0.140f : i == 7 ? -0.075f : 0.0f), roll = 0.016f * (rnd1(i, 15510) - 0.5f) + (i == 6 ? -0.050f : i == 7 ? 0.040f : 0.0f);
		q.push_back({V(nose(i) + 0.5f * w, high(i) - h, 0.5f * (z0 + z1)), V(0.5f * w, h, 0.5f * (z1 - z0)), yaw, 0.016f * rnd1(i, 15511) + (i == 6 ? 0.050f : 0.0f), roll, id++, 0.34f + 0.16f * rnd1(i, 15512), 1 + (i * 2) % 3, 0, 0.92f + 0.18f * rnd1(i, 15513), 0.024f, i == 4 || i == 9 ? 0.035f : 0.0f, 0.012f, i == 1 ? 0.34f : i == 7 ? -0.22f : 0.0f});
	}
	// 石阶底下的砌石，顶出去的那几级底下松开了、掉了几块
	for (int row = 0; row < 4; row++) {
		float x = 0.60f + 0.42f * row + 0.12f * rnd1(row, 15521);
		for (int k = 0; k < 10; k++) {
			const int h = row * 16 + k; const float w = 0.26f + 0.34f * rnd1(h, 15522), cx = x + 0.5f * w; x += w + 0.010f; if (cx > 3.80f) break;
			int s = 0; while (s + 1 < NS && nose(s + 1) < x - w + 0.03f) s++;
			const float top = high(s) - 0.198f - 0.172f * row, hh = 0.080f, loose_ = bell(cx - 2.45f, 0.42f); if (top - hh < (cx - R0) / (R1 - R0) * RISE - 0.76f || (loose_ > 0.5f && row > 1 && rnd1(h, 15530) < 0.6f)) continue;
			q.push_back({V(cx, top - hh, 0.780f + 0.04f * (rnd1(h, 15523) - 0.5f) + 0.11f * loose_ * rnd1(h, 15529)), V(0.5f * w - 0.004f, hh, 0.180f), (0.036f + 0.22f * loose_) * (rnd1(h, 15524) - 0.5f), 0.014f * (rnd1(h, 15525) - 0.5f), (0.018f + 0.12f * loose_) * (rnd1(h, 15526) - 0.5f), id++, 0.50f + 0.26f * rnd1(h, 15527), 1, 0, 0.52f + 0.22f * rnd1(h, 15528), 0, 0, 0.010f, 0});
		}
	}
	// 土里带下来的石头：两块大的埋着半截，几块小的滚到了台阶上
	static const float F[10][8] = {{1.420f, 1.130f, -0.780f, 0.230f, 0.150f, 0.190f, 0.4f, 0.30f}, {2.920f, 2.010f, -0.620f, 0.170f, 0.120f, 0.150f, -0.5f, -0.22f}, {2.050f, 1.350f, -0.300f, 0.110f, 0.075f, 0.090f, 0.8f, 0.20f}, {1.060f, 0.520f, -0.080f, 0.085f, 0.060f, 0.070f, 0.2f, 0.10f}, {2.300f, 1.270f, 0.560f, 0.074f, 0.055f, 0.066f, -0.6f, 0.05f},
		{1.600f, 0.790f, 0.340f, 0.050f, 0.036f, 0.044f, 0.9f, 0.12f}, {2.720f, 0.760f, 1.260f, 0.120f, 0.080f, 0.095f, 0.3f, 0.34f}, {2.360f, 0.480f, 1.340f, 0.080f, 0.055f, 0.065f, -0.4f, 0.10f}, {3.260f, 1.900f, -0.240f, 0.080f, 0.055f, 0.070f, 0.6f, 0.0f}, {3.020f, 0.900f, 1.300f, 0.100f, 0.066f, 0.080f, 1.1f, -0.2f}};
	for (int i = 0; i < 10; i++) q.push_back({V(F[i][0], F[i][1], F[i][2]), V(F[i][3], F[i][4], F[i][5]), F[i][6], 0.3f * (rnd1(i, 15531) - 0.3f), F[i][7], id++, 0.80f, 2 + i % 3, 0, 0.66f + 0.2f * rnd1(i, 15533), 0, i < 2 ? 0.05f : 0.0f, 0.012f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float clods(v3 p);
static float extra(v3 p, int* k) { *k = 2; return clods(p); }
#include "way.hpp"
static inline float slope(float x) { return clampf((x - R0) / (R1 - R0), 0.0f, 1.0f) * RISE; }
// 土盖过台阶多高。土脚的边弯弯曲曲，有两股冲得远；从土脚往里先是一道圆鼓鼓的边，再慢慢高上去
static float slid(float x, float z) {
	const float toe = -0.060f + 0.110f * gn(V(x * 1.7f, 0.5f, 2.5f), 15541) + 0.050f * gn(V(x * 5.0f, 0.5f, 2.5f), 15542) + 0.340f * bell(x - 1.240f, 0.20f) + 1.200f * bell(x - 2.560f - 0.10f * z, 0.215f);
	const float env = step01(0.44f, 0.98f, x + 0.10f * gn(V(x, 0.5f, z * 1.5f), 15543)) * step01(3.58f, 2.98f, x + 0.12f * gn(V(x, 0.5f, z * 1.5f), 15544)), d = toe - z + 0.030f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 15545);
	if (d <= 0.0f || env <= 0.0f) return 0.0f;
	float h = 0.125f * step01(0.0f, 0.120f, d) + 0.560f * std::pow(step01(0.04f, 1.05f, d - 0.46f * bell(x - 2.560f, 0.24f) * step01(-0.35f, 0.10f, z)), 1.15f);
	h *= 1.0f + 0.34f * gn(V(x * 1.5f, 0.5f, z * 1.7f), 15546);
	h -= 0.075f * bell(z - 0.36f - 0.10f * std::sin(5.0f * x), 0.150f) * bell(x - 2.58f, 0.34f) * step01(0.0f, 0.1f, h);          // 踩出来的印子
	h += 0.050f * step01(0.02f, 0.14f, h) * gn(V(x * 5.0f, 0.5f, z * 5.0f), 15547) + 0.022f * step01(0.02f, 0.10f, h) * gn(V(x * 12.0f, 0.5f, z * 12.0f), 15548);
	return std::fmax(h, 0.0f) * env;
}
static float under(float x) { int s = 0; while (s + 1 < NS && nose(s + 1) + 0.02f < x) s++; return x < nose(0) ? -0.02f : high(s) - 0.055f; }          // 没有塌土的地方，泥面藏在石阶底下
static float mud_top(v3 p) {
	const float h = slid(p.x, p.z), low = under(p.x);
	return mix(low, std::fmax(low, slope(p.x) + 0.070f + h), step01(0.004f, 0.030f, h)) - ramp(p.x) - 0.10f * step01(0.86f, 1.06f, p.z + 0.09f * gn(V(p.x * 2.6f, 0.5f, 0.5f), 15549)) * (1.0f - bell(p.x - 2.60f, 0.26f));
}
static float mud_lean(v3 p, float y) {
	const float spill = bell(p.x - 2.660f - 0.05f * gn(V(p.y * 2.0f, 0.5f, 0.5f), 15561), 0.24f + 0.16f * step01(-0.1f, -0.7f, y));
	const float mine = 0.800f + 0.11f * step01(0.02f, -0.20f, y) + 0.09f * step01(-0.15f, -0.40f, y) + 0.34f * sqr(step01(-0.26f, -0.78f, y)) + spill * (0.27f + 0.16f * step01(0.15f, -0.5f, y)) + 0.070f * gn(V(p.x * 2.0f + 0.8f * p.y, p.y * 1.1f, 0.5f), 15562) + 0.034f * gn(V(p.x * 6.0f, p.y * 6.0f, 0.5f), 15563);
	const float road = 0.50f + 0.17f * step01(-0.17f, -0.34f, y) + 0.60f * sqr(step01(-0.32f, -0.72f, y));
	return mix(road, mine, step01(0.40f, 0.90f, p.x) * step01(3.72f, 3.24f, p.x));
}
static float crumbs(v3) { return 9.0f; }
// 泥块：土脚上多、大，坡面上零星；几块滚到了台阶上。方的、扁的、崩了角的，不许是圆球
static float clods(v3 p) {
	if (p.x < 0.40f || p.x > 3.66f || p.z > 1.62f) return 9.0f;
	float d = 9.0f; static const float C = 0.150f; const int cx = (int)std::floor(p.x / C), cz = (int)std::floor(p.z / C);
	for (int i = -1; i <= 1; i++) for (int k = -1; k <= 1; k++) {
		const int h = (cx + i) * 131 + (cz + k) * 7; const float x = (cx + i + 0.15f + 0.70f * rnd1(h, 15571)) * C, z = (cz + k + 0.15f + 0.70f * rnd1(h, 15572)) * C;
		const float s = slid(x, z), near_ = slid(x, z - 0.16f), toe = step01(0.24f, 0.05f, s) * step01(0.0f, 0.02f, s), odds = z > 1.0f ? 0.50f * bell(x - 2.66f, 0.34f) : s > 0.0f ? 0.20f + 0.62f * toe : near_ > 0.0f ? 0.34f : 0.035f; if (rnd1(h, 15573) > odds) continue;
		const float r = (0.018f + 0.052f * std::pow(rnd1(h, 15574), 1.8f)) * (s > 0.0f ? 1.0f + 0.35f * toe : 0.62f), y = z > 1.0f ? slope(x) - 0.62f * sqr(step01(1.0f, 1.5f, z)) - 0.10f - 0.55f * (z - 1.0f) : (s > 0.004f ? slope(x) + 0.070f + s : under(x) + 0.055f);
		const float a = 6.283f * rnd1(h, 15575), c = std::cos(a), sn = std::sin(a), t = 0.6f * (rnd1(h, 15576) - 0.5f); const v3 q = p - V(x, y + 0.30f * r, z); const v3 e = V(c * q.x + sn * q.z, q.y + t * q.x, -sn * q.x + c * q.z);
		const float bx = std::fabs(e.x) / (1.25f + 0.3f * rnd1(h, 15577)), by = std::fabs(e.y) / (0.62f + 0.3f * rnd1(h, 15578)), bz = std::fabs(e.z);
		d = std::fmin(d, (0.55f * std::sqrt(bx * bx + by * by + bz * bz) + 0.45f * std::fmax(bx, std::fmax(by, bz)) * 1.15f - r) * 0.75f + 0.20f * r * gn(p * 24.0f, h + 15579) + 0.10f * r * gn(p * 60.0f, h + 15580));
	}
	return d;
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.42f, 0.30f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.86f, 0.028f, 0.26f, -0.20f, 1}, {1, 3.36f, 0.026f, 1.76f, 1.36f, 2}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < NS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
