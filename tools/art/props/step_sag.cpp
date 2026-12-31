// 当中塌下去一掌的石阶：底下的土让水带走了一兜，石阶没断，整个往下坐，像一根绳子当中坠着。左半边的踏步往右歪，右半边的往左歪，最低的那两级挤在一起。底下一层一层的墙缝也跟着弯。四米升两米。
// 谁做的：手艺好的人。每一级的石头都咬着下一级，所以坐下去也没散。怎么坏的：水从后头渗过来，把中间的土带走了，前后坐了几十年。
// 影子：该是一条直斜线的地方，当中软下去一截，弯得很慢；墙缝是一道一道弯的。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.74f}};
static const int VAR = 47;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.58f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11;
// 坐下去多少：当中最深，两头是 0，左边缓、右边陡一点。edge 是歪了多少（弧度）
static inline float sank(float x) { const float t = x < 2.16f ? (x - 0.50f) / 1.66f : (3.50f - x) / 1.34f, u = clampf(t, 0.0f, 1.0f); return 0.245f * u * u * (3.0f - 2.0f * u); }
static inline float bent(float x) { return -(sank(x + 0.05f) - sank(x - 0.05f)) / 0.10f; }
static inline float push(float x) { return 0.24f * sank(x); }                          // 往前也鼓出来一点
static std::vector<block> make() {
	std::vector<block> q; int id = 5100;
	for (int i = 0; i < NS; i++) {
		const float x0 = 0.400f + 0.2985f * i + 0.022f * (rnd1(i, 5101) - 0.5f), w = 0.440f + 0.03f * rnd1(i, 5102), cx = x0 + 0.5f * w, y = 0.1818f * (i + 1) + (i < NS - 1 ? 0.010f * (rnd1(i, 5103) - 0.5f) : 0.0f) - sank(cx), h = 0.090f, cutz = (i % 2 ? 0.26f : -0.30f) + 0.24f * (rnd1(i, 5104) - 0.5f), z1 = 0.980f + 0.04f * (rnd1(i, 5105) - 0.5f) + push(cx), roll = 0.62f * std::atan(bent(cx)) + 0.012f * (rnd1(i, 5106) - 0.5f);
		q.push_back({V(cx, y - h, 0.5f * (cutz + z1)), V(0.5f * w, h, 0.5f * (z1 - cutz) - 0.003f), 0.020f * (rnd1(i, 5107) - 0.5f), 0.014f + 0.05f * push(cx), roll, id++, 0.32f + 0.14f * rnd1(i, 5108), 1 + (i * 2) % 3, 0, 0.94f + 0.14f * rnd1(i, 5109), 0.024f, 0, 0.012f, i == 5 ? 0.36f : 0.0f});
		q.push_back({V(cx + 0.010f * (rnd1(i, 5110) - 0.5f), y - h - 0.006f, 0.5f * (cutz - 1.03f)), V(0.5f * w, h, 0.5f * (cutz + 1.03f) - 0.003f), 0.020f * (rnd1(i, 5111) - 0.5f), 0.006f, roll * 0.8f, id++, 0.42f, 1, 0, 0.88f + 0.12f * rnd1(i, 5112), 0.018f, 0, 0.012f, 0});
	}
	// 右半边往上挑，踏步跟踏步之间张开了缝，后来的人顺着缝塞了一溜扁石头：从前到后都塞满，不透天
	for (int i = 1; i < NS; i++) {
		const block &a = q[2 * i], &b = q[2 * i - 2]; const float X = a.at.x - a.half.x + 0.075f;
		const float bot = a.at.y - a.half.y + (X - a.at.x) * std::tan(a.roll), top = b.at.y + b.half.y + (X - b.at.x) * std::tan(b.roll), gap = bot - top;
		if (gap < -0.012f) continue;
		const float t = 0.5f * gap + 0.016f; float z = -1.01f - 0.10f * rnd1(i, 5141);
		for (int k = 0; k < 10 && z < 0.72f; k++) {
			const int h = i * 16 + k; const float l = std::fmin(0.15f + 0.30f * rnd1(h, 5142), 0.90f - z), cz = z + 0.5f * l; z += l + 0.005f;
			q.push_back({V(X + 0.010f + 0.050f * rnd1(h, 5143), 0.5f * (bot + top) + 0.004f * (rnd1(h, 5144) - 0.5f), cz), V(0.085f, t, 0.5f * l), 0.10f * (rnd1(h, 5145) - 0.5f), 0.03f * (rnd1(h, 5146) - 0.5f), 0.5f * (a.roll + b.roll) + 0.03f * (rnd1(h, 5147) - 0.5f), id++, 0.60f + 0.24f * rnd1(h, 5148), 1, 0, 0.66f + 0.24f * rnd1(h, 5149), 0, 0, 0.008f, 0});
		}
	}
	// 底下的墙：一层一层通长的，厚薄差不多，跟着上头一起弯；顶上那层照着踏步的底裁
	for (int row = 0; row < 13; row++) {
		const float hr = 0.078f + 0.010f * rnd1(row, 5121), y0 = 1.760f - 0.166f * row; float x = 0.22f + 0.34f * rnd1(row, 5122);
		for (int k = 0; k < 14; k++) {
			const int h = row * 40 + k; const float w = 0.26f + 0.34f * rnd1(h, 5123), xl = x, cx = x + 0.5f * w; x += w + 0.008f;
			int s = 0; while (s + 1 < NS && 0.400f + 0.2985f * (s + 1) < xl + 0.03f) s++;
			const float sk = sank(cx), top = 0.1818f * (s + 1) - 0.184f - sk, y = y0 - sk * (1.0f - 0.32f * step01(0.3f, 0.9f, top - y0 + sk)), up = std::fmin(y + hr, top), lo = y - hr;
			if (cx > 3.80f || cx < 0.44f || up - lo < 0.06f || lo < (cx - R0) / (R1 - R0) * RISE - 0.66f) continue;
			q.push_back({V(cx, 0.5f * (up + lo), 0.775f + 0.030f * (rnd1(h, 5124) - 0.5f) + push(cx) * 1.1f), V(0.5f * w - 0.004f, 0.5f * (up - lo) - 0.003f, 0.175f), 0.030f * (rnd1(h, 5125) - 0.5f), 0.012f * (rnd1(h, 5126) - 0.5f), 0.95f * std::atan(bent(cx)) + 0.010f * (rnd1(h, 5127) - 0.5f), id++, 0.44f + 0.26f * rnd1(h, 5128), rnd1(h, 5129) < 0.4f ? 2 : 1, 0, 0.52f + 0.24f * rnd1(h, 5130), 0, 0, 0.010f, 0});
		}
	}
	// 坐下去的时候从缝里挤出来的两块
	q.push_back({V(2.080f, 0.250f, 1.200f), V(0.130f, 0.070f, 0.100f), 0.420f, 0.240f, -0.300f, id++, 0.70f, 2, 0, 0.74f, 0, 0, 0.010f, 0});
	q.push_back({V(1.640f, -0.090f, 1.310f), V(0.090f, 0.052f, 0.070f), -0.500f, 0.180f, 0.220f, id++, 0.80f, 1, 0, 0.66f, 0, 0, 0, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE + sank(p.x); return 0.05f + 0.12f * step01(-0.72f, -0.54f, y); }
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#define PLUG (0.20f + sank(p.x))
#define GULLY 0.5f
#define NICKS 130
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.46f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.92f, 0.060f, 0.66f, 0.10f, 1}, {1, 2.62f, 0.030f, 1.10f, 0.70f, 2}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 2 * NS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.32f - sank(p.x) - 0.170f * (p.z + 1.1f) - p.y);
	}
}
