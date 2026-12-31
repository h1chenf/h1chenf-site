// 压着斜石条的石阶：踏步靠外那头齐齐地顶在一溜斜放的长石条后头，石条底下是一层一层码出来的三角墙。讲究的做法，早没人管了：石条断成三截，最底下那截往外滑出来一拃，墙上掉了几块石头，豁口里是黑的。四米下去两米，十一级。
// 谁做的：给有来头的人家修路的石匠，斜石条当年是磨过的。怎么坏的：坡脚沉了，斜石条顺着往下溜，把自己拽断了。
// 影子：一条干干净净的斜线从左上拉到右下，线上头露着一小排踏步尖；线在靠下三分之一的地方错开一口。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -2.60f
#define PLUG 0.10f
#define GULLY 0.7f
#define NICKS 90
static const float LEN = 4.0f, RISE = -2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -2.82f, -1.16f}, {4.04f, 0.15f, 1.78f}};
static const int VAR = 56;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.40f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.04f},
	{3.74f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, 0.03f, 0.00f},
	{0.34f, 0.52f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.66f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11;
static const float SLOPE = 0.5451f, SN = 0.5185f, CS = 0.8551f;                         // 斜石条斜多少
static inline float edge(int i) { return 0.405f + 0.2985f * i + (i > 0 && i < NS ? 0.012f * (rnd1(i, 6201) - 0.5f) : 0.0f); }
static inline float high(int i) { return -0.1818f * (i + 1) + (i < NS - 1 ? 0.008f * (rnd1(i, 6202) - 0.5f) : 0.0f); }
static inline float line_(float x) { int i = 0; while (i < NS - 1 && x > edge(i + 1)) i++; return x < edge(0) ? 0.0f : high(i); }
static inline float fall_(float x) { return -0.606f * clampf(x - 0.40f, 0.0f, 3.3f); }
static inline float band(float x) { return -0.606f * (x - 0.40f) - 0.085f; }               // 斜石条的上沿：比踏步尖低一掌，脚看得见
static std::vector<block> make() {
	std::vector<block> q; int id = 6200;
	for (int i = 0; i < NS; i++) {
		const float x0 = edge(i) - 0.120f, x1 = (i < NS - 1 ? edge(i + 1) : 3.735f) + 0.010f, h = 0.097f, cutz = (i % 2 ? 0.10f : -0.36f) + 0.12f * (rnd1(i, 6204) - 0.5f), z1 = 0.760f + 0.02f * (rnd1(i, 6205) - 0.5f), cx = 0.5f * (x0 + x1), hw = 0.5f * (x1 - x0);
		q.push_back({V(cx, high(i) - h, 0.5f * (cutz + z1)), V(hw, h, 0.5f * (z1 - cutz) - 0.0025f), 0.012f * (rnd1(i, 6206) - 0.5f), 0.008f + 0.008f * rnd1(i, 6207), 0.010f * (rnd1(i, 6208) - 0.5f), id++, 0.28f + 0.12f * rnd1(i, 6209), 1, 0, 0.92f + 0.14f * rnd1(i, 6210), 0.030f, 0, 0.008f, i == 6 ? 0.22f : 0.0f});
		q.push_back({V(cx + 0.006f * (rnd1(i, 6211) - 0.5f), high(i) - h - 0.003f, 0.5f * (cutz - 1.03f)), V(hw, h, 0.5f * (cutz + 1.03f) - 0.0025f), 0.012f * (rnd1(i, 6212) - 0.5f), 0.005f, 0.008f * (rnd1(i, 6213) - 0.5f), id++, 0.32f, 1, 0, 0.90f + 0.14f * rnd1(i, 6214), 0.026f, 0, 0.008f, 0});
	}
	// 斜石条：上头两截还咬着，底下那截溜下去、往外撇
	struct bar { float a, b, drop, out, yaw, more, split; };
	static const bar T[] = {{0.350f, 1.560f, 0.000f, 0.000f, 0.000f, 0.000f, 0.0f}, {1.580f, 2.560f, 0.012f, 0.006f, 0.012f, 0.010f, 0.30f}, {2.800f, 3.690f, 0.034f, 0.075f, -0.095f, 0.020f, 0.0f}};
	for (int k = 0; k < 3; k++) {
		const bar& t = T[k]; const float x = 0.5f * (t.a + t.b), y = band(x) - t.drop, h = 0.100f;
		q.push_back({V(x - SN * h, y - CS * h, 0.850f + t.out), V(0.5f * (t.b - t.a) / CS, h, 0.140f), t.yaw, 0.020f, -SLOPE - t.more, id++, 0.24f, 2, 0, 1.00f - 0.06f * k, 0.010f, k == 1 ? 0.050f : 0.0f, 0, t.split});
	}
	q.push_back({V(2.690f, -1.800f, 1.110f), V(0.115f, 0.085f, 0.100f), 0.50f, 0.24f, -0.72f, id++, 0.40f, 3, 0, 0.94f, 0, 0.05f, 0, 0});                       // 断下来的一小截
	// 三角墙：一层一层平着码，越往下越没进土里；右下角掉了几块
	float y = -0.300f;
	for (int row = 0; row < 18; row++) {
		const float hr = 0.058f + 0.022f * rnd1(row, 6221), cy = y - hr; y -= 2.0f * hr + 0.004f; if (cy < -2.42f) break;
		float x = 0.40f + (-0.085f - 0.245f - cy + hr * 0.6f) / 0.606f; if (x > 3.62f) x = 3.62f;                 // 这一层最右能到哪儿：顶着斜石条的底
		for (int k = 0; k < 14; k++) {
			const int g = row * 40 + k; const float w = 0.18f + 0.24f * std::pow(rnd1(g, 6222), 1.2f), cx = x - 0.5f * w; x -= w + 0.005f; if (cx < 0.44f) break;
			const float deep = band(cx) - cy; if (deep > 0.96f + 0.18f * gn(V(cx * 1.6f, 0.5f, 0.5f), 6223) || deep < 0.10f) continue;
			if ((cx > 2.52f && cx < 2.86f && deep > 0.20f && deep < 0.62f) || rnd1(g, 6224) < 0.05f) continue;
			q.push_back({V(cx, cy, 0.790f + 0.035f * (rnd1(g, 6225) - 0.5f) + 0.06f * step01(0.3f, 1.0f, deep)), V(0.5f * w - 0.003f, hr - 0.002f, 0.150f + 0.04f * rnd1(g, 6226)), 0.05f * (rnd1(g, 6227) - 0.5f), 0.03f * (rnd1(g, 6228) - 0.5f), 0.02f * (rnd1(g, 6229) - 0.5f), id++, 0.52f + 0.24f * rnd1(g, 6230), rnd1(g, 6231) < 0.3f ? 2 : 1, 0, 0.60f + 0.28f * rnd1(g, 6232), 0, 0, 0.010f, 0});
		}
	}
	static const float F[][7] = {{2.480f, -2.290f, 1.220f, 0.150f, 0.075f, 0.110f, 0.50f}, {2.900f, -2.430f, 1.330f, 0.130f, 0.065f, 0.100f, -0.40f}, {2.180f, -2.230f, 1.180f, 0.090f, 0.055f, 0.080f, 1.10f}, {3.150f, -2.350f, 1.140f, 0.100f, 0.060f, 0.090f, 0.20f}, {2.660f, -2.520f, 1.420f, 0.080f, 0.050f, 0.070f, 0.90f}};
	for (int k = 0; k < 5; k++) q.push_back({V(F[k][0], F[k][1], F[k][2]), V(F[k][3], F[k][4], F[k][5]), F[k][6], 0.20f * (rnd1(k, 6241) - 0.3f), 0.40f * (rnd1(k, 6242) - 0.6f), id++, 0.70f, 2, 0, 0.60f + 0.2f * rnd1(k, 6243), 0, 0, 0.010f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3 p) { const float y = p.y - fall_(p.x); return 0.03f + 0.26f * step01(-1.16f, -0.62f, y) + 0.06f * gn(p * 2.2f, 6251) + 0.10f * bell(p.x - 2.70f, 0.22f) * bell(y + 0.55f, 0.26f); }
static float cut(v3 p) {
	const float over = p.x > 0.40f && p.x < 3.74f ? std::fmax(std::fmax(line_(p.x) - 0.170f - p.y, 0.44f - p.x), p.x - 3.72f) : 9.0f;
	const float face = p.x > 0.40f && p.x < 3.74f ? std::fmax(std::fmax(fall_(p.x) - 0.90f - p.y, 0.74f - p.z), std::fmax(0.50f - p.x, p.x - 3.66f)) : 9.0f;          // 墙石前头没有土
	return std::fmin(over, face);
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z + 0.06f, 0.36f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.57f, 0.030f, -0.90f, -1.30f, 1}, {1, 2.62f, 0.036f, -1.50f, -1.90f, 2}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 2 * NS ? AT.e.y - BLOCK[AT.id].half.y : AT.id < 2 * NS + 3 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), line_(p.x)) - 0.42f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
