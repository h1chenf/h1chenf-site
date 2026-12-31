// 路里头那半边，捌（泥路用）：草皮从后头往路上爬。人走的那一溜踩得光秃秃，往里两步就是草皮，薄薄一层，前沿撕得烂糟糟，断成四截；截跟截当中让牛羊踩成了缓坡，没有坎。
// 谁做的：没人做。怎么坏的：走的人少了，草从后头一年往前挪一拃；牛羊挑着豁口踩进去，把坎边踩塌了几块，草皮连着土掉在路上。
// 影子：贴着路一条平平的泥，往里四小截不到一拃高的薄坎，前后错开，当中三个软口子；坎上一把一把的枯草茬，坎底下歪着三块掉下来的草皮。坎高了、连成一条，就是一道黑横在他小腿后头。
static const int VAR = 165;
#define INNER_MUD(x) 1.0f
#include "inner.hpp"
// 草皮：正的 = 在草皮里头（往里），离前沿多远
static inline float into(float x, float z) {
	const float e = -2.42f + 0.40f * gn(V(x * 0.50f, 0.5f, 0.5f), 16501) + 0.20f * gn(V(x * 1.45f, 0.5f, 0.5f), 16502) - 0.42f * bell(x - 3.30f, 0.38f) - 0.30f * bell(x - 6.72f, 0.26f) + 0.24f * bell(x - 4.72f, 0.46f);
	return e - z + 0.075f * gn(V(x * 3.6f, 0.5f, z * 3.6f), 16503) + 0.036f * gn(V(x * 9.5f, 0.5f, z * 9.5f), 16504);
}
static inline float torn(float x) {                                     // 前沿断开的地方：1 = 踩成缓坡了，没有坎
	const float w = x + 0.10f * gn(V(x * 1.7f, 0.5f, 0.5f), 16520), g[4][2] = {{-0.30f, 0.34f}, {1.62f, 0.52f}, {4.02f, 0.44f}, {6.02f, 0.50f}}; float a = 0.0f;
	for (const auto& k : g) a = std::fmax(a, step01(1.0f, 0.55f, std::fabs(w - k[0]) / k[1])); return a;
}
static inline float mat_(float x, float z) {                           // 草皮多厚：前沿一道陡坎，坎后头高高低低，踩出几个秃坑
	const float d = into(x, z); if (d < -0.02f) return 0.0f;
	const float thick = clampf(0.050f + 0.040f * gn(V(x * 0.62f, 0.5f, 0.5f), 16505), 0.026f, 0.082f) * mix(1.0f, step01(-0.05f, 0.80f, d), torn(x)) + 0.045f * step01(0.35f, 1.0f, d), top = 0.036f * gn(V(x * 2.0f, 0.5f, z * 2.4f), 16506) + 0.020f * gn(V(x * 5.2f, 0.5f, z * 5.2f), 16507);
	const float wx = x + 0.13f * gn(V(x * 4.2f, 0.5f, z * 4.2f), 16517) + 0.05f * gn(V(x * 11.0f, 0.5f, z * 11.0f), 16519), wz = z + 0.10f * gn(V(x * 4.2f, 2.5f, z * 4.2f), 16517);
	const float bald = 0.66f * pit(wx, wz, 1.45f, -2.90f, 0.40f, 0.19f, 0.60f, 16508) + 0.52f * pit(wx, wz, 5.62f, -2.78f, 0.28f, 0.17f, 0.60f, 16511);      // 踩秃了的两处，边子毛毛糙糙
	return (thick * (1.0f - bald) + top * step01(0.02f, 0.18f, d)) * step01(-0.014f, 0.034f, d);
}
// 掉下来的草皮块：正中、朝向、半长、半宽、多厚、往两边歪多少。四角各削掉一刀，削多少不一样
struct clod { float x, z, yaw, hx, hz, h, tu, tw; int seed; };
static const clod CLOD[] = {{1.18f, -1.99f, 0.38f, 0.21f, 0.125f, 0.052f, 0.10f, -0.10f, 1}, {4.05f, -2.13f, -0.46f, 0.19f, 0.125f, 0.042f, -0.12f, 0.12f, 2}, {6.62f, -2.06f, 0.95f, 0.20f, 0.135f, 0.060f, 0.08f, 0.14f, 3}};
static inline float clods(float x, float z) {
	float a = 0; for (const clod& c : CLOD) {
		const float dx = x - c.x, dz = z - c.z; if (dx * dx + dz * dz > 0.36f) continue;
		const float u = std::cos(c.yaw) * dx + std::sin(c.yaw) * dz, w = -std::sin(c.yaw) * dx + std::cos(c.yaw) * dz; float d = std::fmin(c.hx - std::fabs(u), c.hz - std::fabs(w));
		for (int k = 0; k < 4; k++) { const float sx = k & 1 ? 1.0f : -1.0f, sz = k & 2 ? 1.0f : -1.0f; d = std::fmin(d, (sx * -u * 0.62f + sz * -w * 0.78f) + 0.62f * c.hx + 0.78f * c.hz - (0.02f + 0.10f * rnd1(k + 4 * c.seed, 16509))); }
		d += 0.022f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 16510); if (d <= 0) continue;
		a = std::fmax(a, std::fmax(c.h + c.tu * u + c.tw * w, 0.012f) * step01(0.0f, 0.026f, d));
	}
	return a;
}
static inline float sods(float x, float z) { return std::fmax(mat_(x, z), clods(x, z)); }
static float LAND(float x, float z, float y) {
	const float in = step01(-1.75f, -2.60f, z), n = gn(V(x * 0.8f, 0.5f, z * 1.5f), 16511), m = gn(V(x * 2.4f, 0.5f, z * 3.2f), 16512);
	y += in * (0.018f * n + 0.014f * m) + 0.012f * gn(V(x * 1.6f, 0.5f, z * 4.0f), 16513) * step01(-1.15f, -1.45f, z);
	y -= 0.030f * bell(z + 1.90f + 0.24f * gn(V(x * 0.55f, 0.5f, 0.5f), 16514), 0.09f + 0.05f * gn(V(x * 1.3f, 2.5f, 0.5f), 16518)) * step01(0.02f, 0.42f, gn(V(x * 0.62f, 1.5f, 0.5f), 16515));      // 坎前头踩烂的两三处，汪着水
	return y + sods(x, z);
}
static float SPARED(float x, float z) { return 0.45f * step01(-1.5f, -2.0f, z) * (1.0f - step01(0.0f, 0.02f, sods(x, z))) * step01(-0.02f, -0.12f, into(x, z)); }      // 坎边上不让雨冲，免得冲成梳子
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float s = step01(0.005f, 0.035f, sods(x, z)), in = step01(-1.9f, -2.6f, z); m.sod = -0.30f + 0.20f * in + 0.60f * s; m.grit = 0.06f * (1.0f - in) - 0.04f - 0.3f * s; m.litter = -0.06f + 0.14f * in * (1.0f - s) + 0.16f * bell(into(x, z) + 0.05f, 0.05f); return m; }
static float BRIGHT(float x, float z) { return mix(0.75f, 0.22f, step01(-1.5f, -2.4f, z)) + 0.10f * step01(0.0f, 0.04f, sods(x, z)); }
static void STONES(std::vector<block>& q) {
	PAVED = 0;
	drop_stone(q, 2.420f, -2.180f, V(0.110f, 0.065f, 0.085f), 0.6f, 0.08f, 0.10f, 16521, 0.34f, 0.78f, 1.0f, 3, 0.010f);
	drop_stone(q, 5.480f, -2.060f, V(0.140f, 0.080f, 0.105f), 1.5f, -0.08f, 0.10f, 16522, 0.34f, 0.80f, 1.0f, 3, 0.012f);
	drop_stone(q, 3.180f, -2.420f, V(0.070f, 0.036f, 0.055f), 0.2f, 0.08f, -0.08f, 16523, 0.36f, 0.76f, 0.9f, 2, 0.008f);
	for (int i = 0; i < 34; i++) { const float x = 0.30f + 7.4f * rnd1(i, 16531), z = -1.20f - 1.9f * rnd1(i, 16532), r = 0.010f + 0.030f * std::pow(rnd1(i, 16533), 2.2f); if (sods(x, z) > 0.01f) continue; drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 16534), 0.4f * (rnd1(i, 16535) - 0.5f), 0.4f * (rnd1(i, 16536) - 0.5f), 16540 + i, 0.36f, 0.62f + 0.3f * rnd1(i, 16537), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {                              // 枯草茬全长在草皮上：前沿一把一把往外耷拉，后头稀几把高的；掉下来的三块上也带着
	for (int i = 0, k = 0; i < 90 && k < 30; i++) {
		const float x = 0.45f + 7.1f * rnd1(i, 16581), z = -2.05f - 1.35f * rnd1(i, 16582), d = into(x, z); if (d < 0.03f || mat_(x, z) < 0.020f) continue; const bool lip = d < 0.22f; if (!lip && rnd1(i, 16586) < 0.45f) continue; k++;
		tuft_at(q, x, z, 0.024f + 0.022f * rnd1(i, 16583), lip ? 0.060f + 0.050f * rnd1(i, 16584) : 0.110f + 0.110f * rnd1(i, 16584), lip ? 0.55f + 0.45f * rnd1(i, 16585) : 0.20f + 0.40f * rnd1(i, 16585), lip ? 1.57f + 1.6f * (rnd1(i, 16587) - 0.5f) : 6.28f * rnd1(i, 16587), 16600 + i);
	}
	for (const clod& c : CLOD) for (int k = 0; k < 2; k++) tuft_at(q, c.x + c.hx * 0.7f * (rnd1(c.seed * 7 + k, 16588) - 0.5f), c.z + c.hz * 0.6f * (rnd1(c.seed * 7 + k, 16589) - 0.5f), 0.020f + 0.010f * k, 0.070f + 0.050f * rnd1(c.seed * 7 + k, 16590), 0.8f, 1.57f + c.yaw + 1.2f * (rnd1(c.seed * 7 + k, 16591) - 0.5f), 16700 + c.seed * 7 + k);
}
#include "inner_skin.hpp"
