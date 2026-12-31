// 带垂带的石阶：讲究人家的做法，踏步两边各压一条斜着的长石板，把碎的都盖住，从前面看只有干干净净一道斜边。如今朝镜头这条从当中断了，下半截往下溜了一大截，斜插在坡脚，露出里头毛糙的石芯子。四米升两米。
// 谁做的：早年从塔底下领工钱的石匠。怎么坏的：坡脚的土走了，垂带没了顶头的，自己的分量把自己拽断。
// 看点：一长一短两道斜的亮边，错开着；当中一个豁口，里头踏步的头、碎石头都露出来。
#define TAME
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.80f}};
static const int VAR = 39;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.58f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int STEPS = 11; enum { HIGH = 11, SLID = 12 };
static const float TILT = 0.5440f;                                        // 垂带多斜，跟踏步的坡一样
static inline float top_at(int i) { return 0.186f + 0.1815f * i; }
static inline float inner(float x) { return 0.186f + (x - 0.70f) * 0.605f; }  // 踏步里角连起来的那条线
static std::vector<block> make() {
	std::vector<block> q; int id = 900;
	for (int i = 0; i < STEPS; i++) {
		const float x0 = 0.400f + 0.300f * i, w = 0.440f + 0.030f * (rnd1(i, 2101) - 0.5f), y = top_at(i), h = 0.092f, z1 = 0.760f + 0.050f * rnd1(i, 2102);
		q.push_back({V(x0 + w * 0.5f, y - h, (z1 - 0.975f) * 0.5f), V(w * 0.5f, h, (z1 + 0.975f) * 0.5f), 0.010f * (rnd1(i, 2103) - 0.5f), 0.022f, 0.010f * (rnd1(i, 2104) - 0.5f), id++, 0.34f + 0.12f * rnd1(i, 2105), i % 3 == 1 ? 3 : 2, 0, 0.92f + 0.16f * rnd1(i, 2106), 0.030f, 0, 0.008f, i == 4 ? -0.40f : 0.0f});      // 倒数第三个是断茬，这儿别给：踏步窄，茬子深过了头会在正面上切出一圈一圈的印子
	}
	// 垂带：上半截还在原处；下半截溜下去，头扎在土里，往外翻着一点
	{ const float x = 2.830f; q.push_back({V(x + 0.044f, inner(x) + 0.070f - 0.073f, 0.862f), V(0.900f, 0.086f, 0.134f), 0.004f, 0.012f, TILT, id++, 0.20f, 0, 0, 1.04f, 0, 0, 0, 0}); }
	q.push_back({V(1.115f, 0.075f, 0.985f), V(0.860f, 0.086f, 0.134f), -0.070f, 0.120f, 0.448f, id++, 0.22f, 1, 0, 0.98f, 0, 0, 0, 0});
	// 坡脚原来顶着垂带的那块石头，歪了
	q.push_back({V(0.330f, -0.345f, 1.200f), V(0.170f, 0.095f, 0.190f), 0.260f, 0.160f, 0.200f, id++, 0.34f, 2, 0, 0.84f, 0, 0, 0, 0});
	// 上半截垂带底下：大块的方石贴着缝拼，还是齐的，最左边一块往外歪了
	const float P[5][3] = {{2.250f, 0.200f, 0.0f}, {2.660f, 0.200f, 0.0f}, {3.080f, 0.210f, 0.0f}, {3.440f, 0.140f, 0.0f}, {2.050f, 0.0f, 0.0f}};
	for (int i = 0; i < 4; i++) for (int row = 0; row < 2; row++) {
		const float cx = P[i][0] + (row ? 0.07f : 0.0f), y = inner(cx) - 0.165f - 0.125f - 0.262f * row;
		if (row && i == 0) continue;
		q.push_back({V(cx, y, 0.800f + 0.012f * (rnd1(i * 3 + row, 2111) - 0.5f)), V(P[i][1] - 0.005f, 0.127f, 0.150f), 0.014f * (rnd1(i * 3 + row, 2112) - 0.5f) - (i == 0 ? 0.10f : 0.0f), i == 0 ? 0.05f : 0.0f, 0.010f * (rnd1(i * 3 + row, 2113) - 0.5f), id++, 0.30f + 0.12f * rnd1(i * 3 + row, 2114), 1, 0, 0.62f + 0.18f * rnd1(i * 3 + row, 2115), 0, 0, 0.006f, 0});
	}
	// 豁口里头的石芯子：没有人看的地方随便填的毛石
	for (int row = 0; row < 14; row++) {
		const float hr = 0.050f + 0.016f * rnd1(row, 2121), cy = -0.480f + row * 0.118f; float x = 0.44f + 0.20f * rnd1(row, 2122);
		for (int k = 0; k < 12; k++) {
			const int s = row * 40 + k; const float w = 0.11f + 0.20f * rnd1(s, 2123), cx = x + w * 0.5f; x += w + 0.010f; if (cx > 2.16f + 0.10f * (rnd1(row, 2124) - 0.5f)) break;
			const float deep = 0.186f + 0.1815f * (cx - 0.40f) / 0.300f - 0.190f - cy; if (deep < 0.02f || deep > 0.80f || rnd1(s, 2125) < 0.10f) continue;
			q.push_back({V(cx, cy, 0.660f + 0.09f * sqr(sat((deep - 0.2f) / 0.6f)) + 0.09f * (rnd1(s, 2126) - 0.5f)), V(w * 0.5f, hr, 0.13f + 0.04f * rnd1(s, 2127)), 0.30f * (rnd1(s, 2128) - 0.5f), 0.16f * (rnd1(s, 2129) - 0.5f), 0.18f * (rnd1(s, 2130) - 0.5f), id++, 0.90f, rnd1(s, 2131) < 0.5f ? 2 : 1, 0, 0.46f + 0.26f * rnd1(s, 2132), 0, 0, 0.012f, 0});
		}
	}
	// 断口上掉下来的
	const float F[8][7] = {{1.960f, 0.160f, 1.120f, 0.120f, 0.060f, 0.090f, 0.4f}, {2.180f, 0.180f, 1.220f, 0.070f, 0.046f, 0.060f, -0.8f}, {1.780f, -0.110f, 1.330f, 0.085f, 0.055f, 0.070f, 1.1f}, {2.420f, 0.240f, 1.260f, 0.050f, 0.034f, 0.045f, 0.2f}, {1.480f, -0.330f, 1.420f, 0.100f, 0.060f, 0.080f, -0.4f}, {0.760f, -0.430f, 1.480f, 0.060f, 0.040f, 0.050f, 0.7f}, {2.040f, 0.020f, 1.300f, 0.045f, 0.030f, 0.040f, 1.6f}, {2.700f, 0.340f, 1.300f, 0.060f, 0.040f, 0.050f, -1.2f}};
	for (int i = 0; i < 8; i++) q.push_back({V(F[i][0], F[i][1], F[i][2]), V(F[i][3], F[i][4], F[i][5]), F[i][6], 0.40f * (rnd1(i, 2141) - 0.2f), 0.6f * (rnd1(i, 2142) - 0.5f), id++, 0.72f, 2, 0, 0.72f + 0.24f * rnd1(i, 2143), 0, 0, 0.0f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static inline v3 in_block(v3 p, int i) { return to_block(p, BLOCK[i], LAID[i]); }
// 垂带的断头：斜着崩开的，一片一片，不是锯齐的
static float torn_end(v3 p, int i, float side) {
	const v3 e = in_block(p, i), r = BLOCK[i].half; if (std::fabs(e.y) > r.y + 0.03f || std::fabs(e.z) > r.z + 0.03f || side * e.x < r.x - 0.42f) return -9.0f;
	return side * e.x - r.x + 0.110f + 0.75f * side * e.y * (side > 0 ? 1.0f : 1.0f) + 0.25f * e.z + 0.075f * facets(e, 0.13f, 2151) + 0.035f * facets(e, 0.050f, 2152) + 0.05f * gn(e * 6.0f, 2153);
}
static float cut(v3) { return 9.0f; }
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.20f * step01(0.60f, 0.90f, p.x) * step01(2.30f, 2.05f, p.x) * step01(-0.95f, -0.70f, y) + 0.24f * step01(1.95f, 2.25f, p.x) * step01(3.60f, 3.40f, p.x) * step01(-1.02f, -0.86f, y) * step01(-0.30f, -0.45f, y); }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
// 只咬垂带自己，别咬到断口外头的踏步（以前这儿没拦住，踏步的头让断口的延长线整个切平了，正面上留下一圈一圈的方框）
static float others(v3 p) {
	const int x = std::max(0, std::min(BIN_N[0] - 1, (int)std::floor((p.x - BIN_O.x) / BIN_H))), y = std::max(0, std::min(BIN_N[1] - 1, (int)std::floor((p.y - BIN_O.y) / BIN_H))), z = std::max(0, std::min(BIN_N[2] - 1, (int)std::floor((p.z - BIN_O.z) / BIN_H)));
	float d = NEAR;
	for (uint16_t i : BIN[((size_t)z * BIN_N[1] + y) * BIN_N[0] + x]) if (i != HIGH && i != SLID) d = std::fmin(d, block_d(in_block(p, i), BLOCK[i], LAID[i]));
	return d;
}
static float earth(v3 p);
static float torn(v3 p, float d) {
	const float a = torn_end(p, HIGH, -1.0f), b = torn_end(p, SLID, 1.0f), t = std::fmax(a, b); if (t < -0.02f) return d;
	const int i = a > b ? HIGH : SLID; const float s = block_d(in_block(p, i), BLOCK[i], LAID[i]);
	if (s > d + 0.0005f) return d;
	return smin(std::fmin(others(p), smax(s, t, 0.006f)), earth(p), 0.016f);
}
#define CARVE(p, d) torn(p, d)
#define PLUG 0.20f
#define GULLY 0.6f
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z + 0.02f, 0.50f); }
static float FRESH(v3 p) { return 0.45f * std::fmax(step01(-0.030f, -0.006f, torn_end(p, HIGH, -1.0f)), step01(-0.030f, -0.006f, torn_end(p, SLID, 1.0f))); }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 2.47f, 0.020f, 1.20f, 0.70f, 1}, {1, 3.27f, 0.030f, 1.66f, 1.10f, 2}, {1, 1.30f, 0.018f, 0.24f, 0.02f, 3}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < STEPS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.30f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
