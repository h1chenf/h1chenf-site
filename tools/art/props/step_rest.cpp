// 半道上歇一口气的石阶：上五级，一块一米长的大平台，再上五级。平台底下是垒得直直的一堵挡土墙，别处都是斜的，只有这一段是立着的。四米升两米。
// 谁做的：背石头上山的人，自己给自己修的。怎么坏的：平台那块大石板让人坐、让人放担子，放了几辈子，当中凹下去一汪水；墙脚走了一块石头，上头那块悬着，没掉。
// 影子：一段斜、一段平、又一段斜，平的那段靠里边搁着一块没修过的石头，上头磨平了，是坐人的。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.74f}};
static const int VAR = 46;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.40f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.34f, 0.52f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 十一级：左五级、平台、右五级。立面在哪儿、踏面多高
static const int NS = 11, REST = 5;
static const float SX[NS] = {0.392f, 0.640f, 0.878f, 1.126f, 1.366f, 1.612f,   2.628f, 2.872f, 3.112f, 3.358f, 3.600f};
static const float SY[NS] = {0.180f, 0.366f, 0.544f, 0.730f, 0.906f, 1.092f,   1.276f, 1.452f, 1.640f, 1.816f, 2.000f};
static inline float line_(float x) { float y = 0.0f; for (int i = 0; i < NS; i++) if (x > SX[i]) y = SY[i]; return y; }
static inline float foot_(float x) {                                       // 墙脚多高：两头跟着坡走，平台底下往下多露
	const float r = clampf((x - R0) / (R1 - R0), 0.0f, 1.0f) * RISE; return r - 0.60f - 0.22f * step01(1.45f, 1.95f, x) * step01(2.95f, 2.45f, x); }
static std::vector<block> make() {
	std::vector<block> q; int id = 5000;
	for (int i = 0; i < NS; i++) {
		if (i == REST) continue;
		const float w = (i == NS - 1 ? 0.34f : 0.350f) + 0.05f * rnd1(i, 5003), h = 0.086f + 0.010f * rnd1(i, 5004), z1 = 0.985f + 0.05f * (rnd1(i, 5005) - 0.5f), cutz = (i % 3 == 0 ? -1.1f : i % 3 == 1 ? 0.30f : -0.36f) + 0.10f * rnd1(i, 5006);
		if (cutz < -0.9f) q.push_back({V(SX[i] + 0.5f * w, SY[i] - h, 0.5f * (z1 - 1.03f)), V(0.5f * w, h, 0.5f * (z1 + 1.03f)), 0.022f * (rnd1(i, 5007) - 0.5f), 0.014f * rnd1(i, 5008), 0.012f * (rnd1(i, 5009) - 0.5f), id++, 0.34f + 0.14f * rnd1(i, 5010), 2, 0, 0.94f + 0.14f * rnd1(i, 5011), 0.026f, 0, 0.012f, i == 9 ? -0.34f : 0.0f});
		else {
			q.push_back({V(SX[i] + 0.5f * w, SY[i] - h, 0.5f * (cutz + z1)), V(0.5f * w, h, 0.5f * (z1 - cutz) - 0.003f), 0.022f * (rnd1(i, 5007) - 0.5f), 0.014f * rnd1(i, 5008), 0.012f * (rnd1(i, 5009) - 0.5f), id++, 0.34f + 0.14f * rnd1(i, 5010), 1 + i % 3, 0, 0.92f + 0.16f * rnd1(i, 5011), 0.022f, 0, 0.012f, 0});
			q.push_back({V(SX[i] + 0.5f * w + 0.012f * (rnd1(i, 5012) - 0.5f), SY[i] - h - 0.004f, 0.5f * (cutz - 1.03f)), V(0.5f * w, h, 0.5f * (cutz + 1.03f) - 0.003f), 0.022f * (rnd1(i, 5013) - 0.5f), 0.008f, 0.012f * (rnd1(i, 5014) - 0.5f), id++, 0.40f, 1, 0, 0.88f + 0.12f * rnd1(i, 5015), 0.018f, 0, 0.012f, 0});
		}
	}
	const int TREADS_ = (int)q.size(); (void)TREADS_;
	// 平台：前头一整块大石板，后头两块小的
	q.push_back({V(2.148f, 1.092f - 0.086f, 0.310f), V(0.540f, 0.086f, 0.715f), 0.010f, 0.010f, 0.004f, id++, 0.34f, 2, 0, 1.02f, 0.044f, 0, 0.012f, 0});
	q.push_back({V(1.880f, 1.086f - 0.080f, -0.715f), V(0.268f, 0.080f, 0.305f), -0.014f, 0.004f, -0.006f, id++, 0.42f, 2, 0, 0.90f, 0.010f, 0, 0.010f, 0});
	q.push_back({V(2.420f, 1.080f - 0.080f, -0.715f), V(0.262f, 0.080f, 0.305f), 0.020f, 0.006f, 0.008f, id++, 0.42f, 1, 0, 0.94f, 0.010f, 0, 0.010f, 0});
	q.push_back({V(2.250f, 1.092f + 0.135f, -0.790f), V(0.400f, 0.170f, 0.185f), -0.110f, 0.040f, 0.030f, id++, 0.86f, 3, -0.10f, 0.86f, 0.0f, 0, 0.018f, 0});          // 坐人的石头：没修过，横着搁在里边
	// 平台底下的墙：大方石，三层半，直直的；左右两头是跟着台阶走的小石头
	static const float W[][6] = {{1.905f, 0.800f, 0.272f, 0.112f, 0.0f, 0.0f}, {2.440f, 0.796f, 0.246f, 0.116f, 0.0f, 0.0f}, {1.790f, 0.566f, 0.186f, 0.114f, 0.0f, 0.0f}, {2.232f, 0.560f, 0.242f, 0.118f, 0.0f, 0.0f}, {2.640f, 0.570f, 0.152f, 0.110f, 0.0f, 0.0f}, {1.930f, 0.326f, 0.236f, 0.116f, 0.0f, 0.0f}, {2.612f, 0.330f, 0.196f, 0.114f, 0.0f, 0.0f}, {1.840f, 0.090f, 0.200f, 0.112f, 0.0f, 0.0f}};
	for (int i = 0; i < 8; i++) q.push_back({V(W[i][0], W[i][1], 0.795f + 0.026f * (rnd1(i, 5021) - 0.5f)), V(W[i][2] - 0.004f, W[i][3], 0.180f), 0.022f * (rnd1(i, 5022) - 0.5f), 0.018f * (rnd1(i, 5023) - 0.4f), 0.010f * (rnd1(i, 5024) - 0.5f), id++, 0.40f + 0.20f * rnd1(i, 5025), 1 + i % 2, 0, 0.60f + 0.20f * rnd1(i, 5026), 0, 0, 0.012f, i == 3 ? 0.30f : 0.0f});
	q.push_back({V(2.250f, -0.060f, 1.310f), V(0.150f, 0.104f, 0.180f), 0.540f, 0.180f, -0.300f, id++, 0.52f, 2, 0, 0.70f, 0, 0, 0.012f, 0});          // 墙脚走掉的那块
	for (int row = 0; row < 12; row++) {
		const float hr = 0.082f + 0.012f * rnd1(row, 5031), y = 1.720f - 0.178f * row; float x = 0.24f + 0.30f * rnd1(row, 5032);
		for (int k = 0; k < 14; k++) {
			const int h = row * 40 + k; const float w = 0.22f + 0.34f * rnd1(h, 5033), x0 = x, cx = x + 0.5f * w; x += w + 0.008f;
			if (cx > 1.58f && cx < 2.78f) continue;                                     // 平台那一段另有
			if (x0 < 1.60f && x0 + w > 1.62f) continue;
			int s = 0; while (s + 1 < NS && SX[s + 1] < x0 + 0.03f) s++;
			const float top = SY[s] - 0.186f, up = std::fmin(y + hr, top), lo = y - hr; if (cx > 3.80f || cx < 0.44f || up - lo < 0.06f || lo < foot_(cx)) continue;
			q.push_back({V(cx, 0.5f * (up + lo), 0.775f + 0.036f * (rnd1(h, 5034) - 0.5f)), V(0.5f * w - 0.004f, 0.5f * (up - lo) - 0.003f, 0.175f), 0.036f * (rnd1(h, 5035) - 0.5f), 0.014f * (rnd1(h, 5036) - 0.5f), 0.020f * (rnd1(h, 5037) - 0.5f), id++, 0.52f + 0.28f * rnd1(h, 5038), rnd1(h, 5039) < 0.45f ? 2 : 1, 0, 0.50f + 0.24f * rnd1(h, 5040), 0, 0, 0.010f, 0});
		}
	}
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3 p) { const float y = p.y - foot_(p.x); return 0.05f + 0.14f * step01(-0.16f, 0.02f, y) + 0.12f * bell(p.x - 2.26f, 0.26f) * bell(p.y - 0.30f, 0.20f); }
// 墙是立着的，墙前头没有土，一直清到墙脚；墙脚底下还是原来的坡，出来一道窄窄的土台。右边那道坡的土顺着墙往下淌，越往下淌得越靠左，别留一道竖着的坎
static float cut(v3 p) {
	if (p.x < 1.30f || p.x > 3.00f) return 9.0f;
	const float right = 2.780f - 0.640f * clampf(1.120f - p.y, 0.0f, 1.3f) + 0.050f * gn(p * 3.2f, 5053) + 0.020f * gn(p * 9.0f, 5054);
	const float lo = 0.390f - 0.45f * std::fmax(p.z - 0.92f, 0.0f) + 0.05f * gn(p * 2.6f, 5051) + 0.02f * gn(p * 8.0f, 5052) + 0.10f * step01(1.9f, 1.5f, p.x);
	return smax(smax(std::fmax(1.500f + 0.10f * clampf(0.9f - p.y, 0.0f, 1.0f) - p.x, p.x - right), 0.640f - p.z, 0.05f), (lo - p.y) * 0.9f, 0.06f);
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#define PLUG 0.20f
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
static const inkline INK[] = {{1, 2.06f, 0.040f, 0.96f, 0.20f, 1}, {1, 1.24f, 0.024f, 0.66f, 0.30f, 2}, {1, 3.24f, 0.030f, 1.60f, 1.20f, 3}};
static float extra_skin(v3 p, float d, int) { return d + 0.0062f * fbm(p * 15.0f, 4, 5061, 0.60f) + 0.0040f * std::fmax(-chips(p, 0.032f, 5062), 0.0f); }
static Paint extra_paint(v3 p, v3 n, float, float cave, float edge, int) { const float t = 0.064f * (1.0f + 0.32f * fbm(p * 5.0f, 3, 5063) + 0.20f * gn(p * 42.0f, 5064) + 0.5f * edge) * mix(1.0f, 0.45f, cave); LEANING = 0.10f * step01(0.70f, 0.95f, n.y); return {V(1.08f, 1.0f, 0.88f) * t, 0.90f, 0.45f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.e.y - BLOCK[AT.id].half.y > -0.5f && BLOCK[AT.id].dish > 0.0f ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), line_(p.x)) - 0.36f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
