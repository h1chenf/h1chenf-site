// 折下去的路面：底下的土沉了，三米多长一整片石板路跟着塌下去一头，石板还一块挨一块连着，斜斜地搭在那儿当坡走。折口上张着一道一拃宽的楔缝；坡脚那块顶住了底下的路，自己翘了起来。四米下去一米。
// 谁做的：本来是平路。怎么坏的：路基让水泡软了，往下坐的；左边那截没塌的断面还立着，一层一层码的石头看得清清楚楚。
// 影子：平平的路走到一半折下去，一条斜线，到底下又翘一下；折口底下一个黑三角。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -1.60f
#define PLUG 0.12f
#define GULLY 0.7f
#define NICKS 110
static const float LEN = 4.0f, RISE = -1.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -1.80f, -1.16f}, {4.04f, 0.15f, 1.74f}};
static const int VAR = 59;
static const float CELL = 0.0060f;
static const slab S[] = {
	{0.02f, 0.46f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.04f},
	{3.74f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, 0.03f, 0.00f},
	{0.34f, 0.60f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 斜着的石板：上沿从哪一点到哪一点（左右、高低），前后从哪到哪，厚、往外撇多少
struct flag { float xa, ya, xb, yb, za, zb, thick, yaw, rough, split; int broken; };
static const flag FLAG[] = {
	{0.500f, -0.050f, 1.440f, -0.390f,  0.060f, 1.010f, 0.088f,  0.020f, 0.40f,  0.00f, 2},
	{1.470f, -0.360f, 2.590f, -0.745f,  0.075f, 1.060f, 0.092f, -0.028f, 0.36f, -0.28f, 1},
	{2.610f, -0.700f, 3.260f, -1.020f,  0.050f, 0.985f, 0.086f,  0.034f, 0.44f,  0.00f, 2},
	{3.280f, -1.075f, 3.735f, -0.965f,  0.040f, 1.000f, 0.084f, -0.020f, 0.46f,  0.00f, 1},                      // 坡脚翘起来的
	{0.640f, -0.060f, 1.180f, -0.285f, -1.020f, 0.040f, 0.086f, -0.012f, 0.42f,  0.00f, 1},
	{1.200f, -0.250f, 2.020f, -0.560f, -1.030f, 0.055f, 0.090f,  0.022f, 0.38f,  0.00f, 1},
	{2.040f, -0.530f, 3.020f, -0.905f, -1.025f, 0.040f, 0.088f, -0.016f, 0.40f,  0.20f, 1},
	{3.040f, -0.960f, 3.710f, -1.005f, -1.020f, 0.030f, 0.086f,  0.010f, 0.44f,  0.00f, 1},
};
static const int FLAGS = 8;
static inline float run_(float x, int side) {                                 // 石板面在这儿多高（side 0 靠外那溜，1 靠里那溜）
	const int a = side ? 4 : 0, b = side ? 8 : 4; for (int i = a; i < b; i++) if (x < FLAG[i].xb || i == b - 1) { const float t = clampf((x - FLAG[i].xa) / (FLAG[i].xb - FLAG[i].xa), -0.2f, 1.0f); return mix(FLAG[i].ya, FLAG[i].yb, t); }
	return -1.0f;
}
static std::vector<block> make() {
	std::vector<block> q; int id = 6500;
	for (int k = 0; k < FLAGS; k++) {
		const flag& f = FLAG[k]; const float a = std::atan2(f.yb - f.ya, f.xb - f.xa), l = std::hypot(f.xb - f.xa, f.yb - f.ya), cx = 0.5f * (f.xa + f.xb), cy = 0.5f * (f.ya + f.yb);
		q.push_back({V(cx + std::sin(a) * f.thick, cy - std::cos(a) * f.thick, 0.5f * (f.za + f.zb)), V(0.5f * l - 0.002f, f.thick, 0.5f * (f.zb - f.za) - 0.003f), f.yaw, 0.012f + 0.020f * rnd1(k, 6501), a, id++, f.rough, f.broken, 0, 0.92f + 0.14f * rnd1(k, 6502), 0.020f, k == 2 ? 0.05f : 0.0f, 0.008f, f.split});
	}
	// 左边没塌的断面：一层一层码的，右头参差着
	float y = -0.166f;
	for (int row = 0; row < 7; row++) {
		const float hr = 0.050f + 0.026f * rnd1(row, 6511), cy = y - hr; y -= 2.0f * hr + 0.004f; float x = 0.80f - 0.055f * row + 0.22f * (rnd1(row, 6512) - 0.5f);
		for (int k = 0; k < 4; k++) {
			const int g = row * 10 + k; const float w = 0.18f + 0.20f * rnd1(g, 6513), cx = x - 0.5f * w; x -= w + 0.006f; if (cx < 0.40f) break;
			q.push_back({V(cx, cy, 0.735f + 0.05f * (rnd1(g, 6514) - 0.5f) + 0.02f * row), V(0.5f * w - 0.002f, hr - 0.002f, 0.190f), 0.08f * (rnd1(g, 6515) - 0.5f), 0.04f * (rnd1(g, 6516) - 0.5f), 0.03f * (rnd1(g, 6517) - 0.5f), id++, 0.62f + 0.2f * rnd1(g, 6518), 2, 0, 0.62f + 0.26f * rnd1(g, 6519), 0, 0, 0.012f, 0});
		}
	}
	// 塌下去的那半：石头还在，歪七扭八地压在石板底下，越往左空得越大
	for (int k = 0; k < 26; k++) {
		const float x = 1.16f + 2.36f * (k + 0.7f * rnd1(k, 6521)) / 26.0f, r = 0.055f + 0.055f * rnd1(k, 6522), top = run_(x, 0) - 0.205f, room = 0.36f * step01(2.2f, 1.1f, x), cy = top - r * 0.55f - room - (k % 2) * 0.125f;
		q.push_back({V(x, cy, 0.700f + 0.10f * (rnd1(k, 6523) - 0.5f) + 0.07f * (k % 2)), V(r * (1.3f + 0.7f * rnd1(k, 6524)), r * 0.62f, 0.150f + 0.05f * rnd1(k, 6525)), 0.7f * (rnd1(k, 6526) - 0.5f), 0.3f * (rnd1(k, 6527) - 0.5f), -0.30f + 0.7f * (rnd1(k, 6528) - 0.5f), id++, 0.74f, 2, 0, 0.56f + 0.24f * rnd1(k, 6529), 0, 0, 0.012f, 0});
	}
	static const float F[][7] = {{1.640f, -1.120f, 1.080f, 0.130f, 0.065f, 0.110f, 0.50f}, {2.360f, -1.330f, 1.200f, 0.100f, 0.055f, 0.080f, -0.40f}, {1.360f, -1.010f, 0.960f, 0.080f, 0.050f, 0.070f, 1.10f}, {2.860f, -1.440f, 1.320f, 0.070f, 0.040f, 0.060f, 0.30f}};
	for (int k = 0; k < 4; k++) q.push_back({V(F[k][0], F[k][1], F[k][2]), V(F[k][3], F[k][4], F[k][5]), F[k][6], 0.20f * (rnd1(k, 6541) - 0.3f), 0.40f * (rnd1(k, 6542) - 0.6f), id++, 0.72f, 3, 0, 0.60f + 0.2f * rnd1(k, 6543), 0, 0, 0.010f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static inline float fall_(float x) { return -0.303f * clampf(x - 0.40f, 0.0f, 3.3f); }
static float dig(v3 p) { const float y = p.y - fall_(p.x); return 0.04f + 0.24f * step01(-0.98f, -0.52f, y) + 0.06f * gn(p * 2.2f, 6551); }
static float cut(v3 p) {
	const float n = 0.05f * gn(p * 2.6f, 6552) + 0.02f * gn(p * 8.0f, 6553);
	const float over = p.x > 0.46f && p.x < 3.76f ? std::fmax(std::fmax(std::fmin(run_(p.x, 0), run_(p.x, 1)) - 0.170f - p.y, 0.50f - p.x), p.x - 3.72f) : 9.0f;
	// 折口底下的空：土坐下去了，离开石板；往里收，越往右越矮
	const float x = p.x + n, hollow = std::fmax(std::fmax(0.84f + 0.10f * (p.y + 0.6f) - x, x - 2.30f), std::fmax(run_(p.x, 0) - 0.62f + 0.36f * step01(1.0f, 2.3f, p.x) + n - p.y, 0.18f + 0.5f * n - p.z));
	const float face = p.x > 0.50f && p.x < 3.70f ? std::fmax(std::fmax(fall_(p.x) - 0.74f + n - p.y, 0.64f - p.z), std::fmax(0.52f - p.x, p.x - 3.62f)) : 9.0f;
	return std::fmin(std::fmin(over, hollow), face);
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.06f, 0.44f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.45f, 0.036f, -0.44f, -0.62f, 1}, {1, 0.58f, 0.030f, -0.20f, -0.52f, 2}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < FLAGS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.40f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
