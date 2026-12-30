// 错开的石阶：整整齐齐砌过的一段，底下的土走了，下半截连着底下几层方石整个往后坐、往下沉，六级踏步全仰着；上半截没动。
// 谁做的：修城的石匠，方石一层一层压着缝砌的，这段路当年最讲究。怎么坏的：山水把路基泡软了，下半截整块滑下去半尺，当中裂开一道斜口子，后来的人往里填了碎石。
// 看点：两截石头的横缝对不上，左边那片全歪着，右边那片还是平的，一道黑口子从踏面一直裂到脚下。
#define TAME
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.74f}};
static const int VAR = 32;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.58f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 下半截怎么动的：绕着左下角往后仰 7 度，再沉下去一点
static const float LEAN_BACK = 0.118f; static const v3 HEEL = {0.62f, -0.30f, 0.0f}; static const v3 SLID = {-0.085f, -0.050f, 0.0f};
static inline v3 moved(v3 p) { const float c = std::cos(LEAN_BACK), s = std::sin(LEAN_BACK), x = p.x - HEEL.x, y = p.y - HEEL.y; return V(HEEL.x + c * x + s * y, HEEL.y - s * x + c * y, p.z) + SLID; }          // 右头沉、左头翘
static const int LOWER = 6, UPPER = 5;
static std::vector<block> make() {
	std::vector<block> q; int id = 100;
	// 踏步：一级一块长条石。没动以前每级升 0.182，进 0.300
	for (int i = 0; i < LOWER + UPPER; i++) {
		const bool low = i < LOWER; const float x0 = 0.400f + 0.300f * i, y = 0.186f + 0.1815f * i, w = i == LOWER - 1 ? 0.235f : 0.440f + 0.02f * (rnd1(i, 1501) - 0.5f);      // 裂口上那一级断了半块
		v3 at = V(x0 + w * 0.5f, y - 0.092f, 0.012f + 0.03f * (rnd1(i, 1502) - 0.5f)), half = V(w * 0.5f, 0.092f, 0.985f + 0.035f * (rnd1(i, 1503) - 0.5f));
		float roll = 0.010f * (rnd1(i, 1504) - 0.5f);
		if (low) { at = moved(at); roll -= LEAN_BACK; }
		q.push_back({at, half, 0.012f * (rnd1(i, 1505) - 0.5f), 0.030f, roll, id++, 0.26f + 0.10f * rnd1(i, 1506), i % 3 == 1 ? 2 : 1, 0, 0.92f + 0.18f * rnd1(i, 1507), 0.024f, 0.05f, 0.012f, i == 3 ? 0.36f : 0.0f});
	}
	// 裂口上落差四十公分，后来的人搬了几块石头垫成半级，不然上不去
	q.push_back({V(2.085f, 0.985f, 0.560f), V(0.108f, 0.098f, 0.285f), 0.060f, 0.040f, -0.050f, id++, 0.62f, 2, 0, 0.84f, 0, 0.03f, 0.012f, 0});
	q.push_back({V(2.095f, 0.975f, -0.030f), V(0.100f, 0.092f, 0.250f), -0.090f, 0.030f, 0.040f, id++, 0.68f, 2, 0, 0.74f, 0, 0.03f, 0.012f, 0});
	q.push_back({V(2.090f, 0.950f, -0.500f), V(0.092f, 0.074f, 0.170f), 0.200f, 0.050f, -0.120f, id++, 0.80f, 1, 0, 0.66f, 0, 0, 0.012f, 0});
	// 底下压着缝砌的方石：每一级底下往下三层，朝镜头那一面比踏步缩进去两指
	for (int half = 0; half < 2; half++) for (int row = 0; row < 12; row++) {
		const float y = 1.980f - 0.175f * row - 0.270f;                          // 这一层正中的高低
		// 两截当中张着一道口子：上头窄底下宽。右边那截的砌石一层长一层短地露着茬
		const float till = 2.060f - 0.050f * rnd1(row, 1531);
		float x = half ? 2.205f + 0.105f * (row & 1) + 0.03f * rnd1(row, 1510) : 0.10f + 0.30f * rnd1(row, 1511);
		for (int k = 0; k < 12; k++) {
			const int h = half * 1000 + row * 40 + k; float w = 0.30f + 0.34f * rnd1(h, 1512); if (!half && x + w > till - 0.10f) w = till - x; if (w < 0.10f) break;
			const float cx = x + w * 0.5f; x += w + 0.008f;
			const float top = 0.186f + 0.1815f * std::floor((cx - 0.400f) / 0.300f) - 0.184f, deep = top - y;
			if (half ? cx > 3.90f : cx < 0.42f) continue;
			if (deep < 0.02f || deep > 0.74f) continue;
			if (rnd1(h, 1513) < 0.07f && deep > 0.2f) continue;                  // 掉了的
			v3 at = V(cx, y, 0.790f + 0.030f * (rnd1(h, 1514) - 0.5f)); float roll = 0.014f * (rnd1(h, 1515) - 0.5f);
			if (!half) { at = moved(at); roll -= LEAN_BACK; }
			q.push_back({at, V(w * 0.5f - 0.004f, 0.0835f, 0.175f), 0.020f * (rnd1(h, 1516) - 0.5f), 0.0f, roll, id++, 0.40f + 0.25f * rnd1(h, 1517), rnd1(h, 1518) < 0.35f ? 1 : 0, 0, 0.52f + 0.22f * rnd1(h, 1519), 0, 0, 0.010f, 0});
		}
	}
	// 口子里后来填的碎石，和滚到坡脚的
	const float F[10][7] = {{2.150f, 0.560f, 0.800f, 0.070f, 0.075f, 0.080f, 0.5f}, {2.165f, 0.700f, 0.700f, 0.060f, 0.055f, 0.090f, -0.4f}, {2.140f, 0.430f, 0.860f, 0.085f, 0.060f, 0.080f, 0.9f}, {2.175f, 0.860f, 0.820f, 0.050f, 0.048f, 0.070f, 0.2f}, {2.200f, 0.330f, 1.000f, 0.060f, 0.050f, 0.070f, 0.3f},
		{2.050f, 0.400f, 1.180f, 0.170f, 0.100f, 0.130f, 0.4f}, {1.560f, 0.130f, 1.300f, 0.100f, 0.065f, 0.085f, -0.7f}, {2.420f, 0.690f, 1.240f, 0.085f, 0.055f, 0.070f, 1.0f}, {0.900f, -0.270f, 1.360f, 0.120f, 0.070f, 0.095f, 0.2f}, {2.230f, 0.500f, 1.310f, 0.060f, 0.040f, 0.055f, -0.9f}};
	for (int i = 0; i < 10; i++) q.push_back({V(F[i][0], F[i][1], F[i][2]), V(F[i][3], F[i][4], F[i][5]), F[i][6], 0.2f * (rnd1(i, 1521) - 0.3f), 0.5f * (rnd1(i, 1522) - 0.5f), id++, 0.85f, 2, 0, 0.62f + 0.2f * rnd1(i, 1523), 0, 0, 0.010f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static inline float crackline(v3 p) { return 2.150f + (p.y - 0.9f) * 0.07f + 0.045f * gn(V(0.3f, p.y * 2.6f, p.z * 2.0f), 1525) + 0.014f * gn(V(0.3f, p.y * 9.0f, p.z * 8.0f), 1526); }
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.10f * step01(-0.62f, -0.46f, y) + 0.55f * bell(p.x - crackline(p), 0.16f) * step01(-0.66f, -0.50f, y); }
static float cut(v3 p) { const float deep = p.y - clampf((p.x - R0) / (R1 - R0), 0.0f, 1.0f) * RISE; return std::fabs(p.x - crackline(p)) - 0.070f * step01(-0.98f, -0.55f, deep) + 0.004f + 0.02f * gn(p * 5.0f, 1524) + 9.0f * step01(0.30f, 0.10f, p.z) + 9.0f * step01(0.98f, 1.08f, p.y); }          // 口子里没有土，只有碎石；越往下越窄，收没了
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#define PLUG 0.20f
#define GULLY 0.7f
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.50f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.36f, 0.026f, 0.70f, 0.20f, 1}, {1, 2.24f, 0.040f, 1.20f, 0.60f, 2}, {1, 3.04f, 0.022f, 1.74f, 1.22f, 3}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < LOWER + UPPER + 2 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.30f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
