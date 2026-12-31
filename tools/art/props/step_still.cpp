// 通长条石的石阶：一级就是一整块，从里到外两米多长，朝镜头那一头没有剁齐，长一块短一块探在外头，底下是一道一道深深的影子。踏窝磨出来了，汪着雨水。四米升两米，没出过事的一样。
// 谁做的：山上采石的人给自己铺的回家的路，石头不要钱，懒得截。怎么坏的：没坏，只是磨。每一级当中让脚磨下去两指深，下一场雨就积一汪水；有一级早年裂了一道缝，没人管它。
// 影子：干干净净一溜锯齿；朝镜头那面是一排长短不齐的石头，头底下黑。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.74f}};
static const int VAR = 43;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.58f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11;
static inline float nose(int i) { return 0.388f + 0.2985f * i + 0.030f * (rnd1(i, 4701) - 0.5f); }
static inline float high(int i) { return 0.1818f * (i + 1) + (i < NS - 1 ? 0.012f * (rnd1(i, 4702) - 0.5f) : 0.0f); }
// 哪一头探出来多少（米）、厚多少：手挑的，长短要错开，别排成一把梳子
static const float OUT[NS] = {1.02f, 1.10f, 0.98f, 1.045f, 1.165f, 1.00f, 1.07f, 0.965f, 1.13f, 1.03f, 1.00f};
static const float THICK[NS] = {0.150f, 0.168f, 0.142f, 0.160f, 0.176f, 0.146f, 0.158f, 0.150f, 0.172f, 0.144f, 0.156f};
static std::vector<block> make() {
	std::vector<block> q; int id = 4700;
	for (int i = 0; i < NS; i++) {
		const float w = 0.440f + 0.050f * rnd1(i, 4703), h = 0.5f * THICK[i], z0 = -1.03f, z1 = OUT[i];
		q.push_back({V(nose(i) + 0.5f * w, high(i) - h, 0.5f * (z0 + z1)), V(0.5f * w, h, 0.5f * (z1 - z0)), 0.030f * (rnd1(i, 4704) - 0.5f), 0.005f * (rnd1(i, 4705) - 0.5f), 0.007f * (rnd1(i, 4706) - 0.5f), id++, 0.30f + 0.20f * rnd1(i, 4707), i % 4 == 2 ? 3 : 2, 0, 0.92f + 0.18f * rnd1(i, 4708), 0.034f + 0.016f * rnd1(i, 4709), 0, 0.012f, i == 6 ? 0.42f : 0.0f});
	}
	// 底下干码的大石头：退进去一拳，让石阶的头悬在外面；顶上那层顺着踏步的底，一块一块垫实
	for (int row = 0; row < 12; row++) {
		const float hr = 0.106f + 0.016f * rnd1(row, 4711), y = 1.830f - 0.214f * row - 0.13f; float x = 0.20f + 0.40f * rnd1(row, 4712);
		for (int k = 0; k < 10; k++) {
			const int h = row * 40 + k; const float w = 0.30f + 0.46f * rnd1(h, 4713), cx = x + 0.5f * w; x += w + 0.010f;
			// 顶别顶穿踏步：左头那一级的底
			int s = 0; while (s + 1 < NS && nose(s + 1) < x - w + 0.03f) s++;
			const float top = high(s) - THICK[s] - 0.006f, deep = top - y;
			if (cx > 3.80f || cx < 0.44f || deep < -0.5f * hr || deep > 0.74f) continue;
			const float up = std::fmin(y + hr, top), lo = y - hr; if (up - lo < 0.07f) continue;
			q.push_back({V(cx, 0.5f * (up + lo), 0.770f + 0.05f * (rnd1(h, 4714) - 0.5f) + 0.05f * step01(0.30f, 0.70f, deep)), V(0.5f * w - 0.004f, 0.5f * (up - lo) - 0.003f, 0.185f), 0.040f * (rnd1(h, 4715) - 0.5f), 0.016f * (rnd1(h, 4716) - 0.5f), 0.020f * (rnd1(h, 4717) - 0.5f), id++, 0.52f + 0.30f * rnd1(h, 4718), rnd1(h, 4719) < 0.45f ? 2 : 1, 0, 0.46f + 0.24f * rnd1(h, 4720), 0, 0, 0.012f, 0});
		}
	}
	// 缝里塞的小石头片：踏步底下和底下那层对不严的地方
	for (int i = 1; i < NS; i++) {
		const float x = nose(i) + 0.06f + 0.10f * rnd1(i, 4731);
		q.push_back({V(x, high(i) - THICK[i] - 0.016f, 0.915f + 0.03f * rnd1(i, 4732)), V(0.050f + 0.030f * rnd1(i, 4733), 0.016f, 0.060f), 0.5f * (rnd1(i, 4734) - 0.5f), 0, 0.05f * (rnd1(i, 4735) - 0.5f), id++, 0.80f, 1, 0, 0.56f, 0, 0, 0, 0});
	}
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.16f * step01(-0.80f, -0.60f, y) + 0.05f; }
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#define PLUG 0.20f
#define GULLY 0.5f
#define NICKS 150
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.46f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.36f, 0.040f, 0.62f, 0.10f, 1}, {1, 2.30f, 0.026f, 1.16f, 0.74f, 2}, {1, 3.22f, 0.034f, 1.70f, 1.22f, 3}};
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
