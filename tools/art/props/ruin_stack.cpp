// 没砌完的石料垛：打好了的方石头码在两根垫木上，四面都凿平了，边上留着夹钳咬的小坑，等着砌。没人来砌。
// 右边那根垫木泡软了，陷下去，整垛往右歪，上头三块滑下来。最右边还有一块在滚木上，推到半路停了：它只劈开、没凿，上沿一排劈石头的楔眼。
// 影子是一级一级的方块，跟那几堆乱石头不一样。
#include "core.hpp"
static const box BOX = {{-1.74f, -0.14f, -0.92f}, {2.18f, 1.62f, 1.02f}};
#ifndef CELL
#define CELL 0.0055f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define NICKS 230
#include "rubble.hpp"

enum { RAW_BLOCK = 8890 };
static const v3 HINGE = {-1.12f, 0.13f, 0.0f};                                                        // 左边那根垫木的顶：整垛绕着它往右歪
static const float LEAN = -4.6f;
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.kind != 0) return d;
	if (s.seed == RAW_BLOCK) {                                                                          // 楔眼：沿着上沿一排，石头从这儿劈开，留下半边
		const float x = q.x + 0.045f, k = std::floor(x / 0.092f + 0.5f), e = x - k * 0.092f + 0.004f * gn(V(k * 3.1f, 0.5f, 0.5f), 551), deep = 0.075f + 0.030f * rnd1((int)k + 40, 8891);
		if (std::fabs(k) < 4) d = std::fmax(d, -std::fmax(std::hypot(e, (q.z - s.r.z - 0.012f)) - 0.0215f, s.r.y - deep - q.y));
		return d;
	}
	if (rnd1(s.seed, 554) < 0.40f) for (int k = 0; k < 2; k++) {                                        // 夹钳咬的坑：前后各一个，偏上；夹过的才有
		const float at = k ? s.r.z : -s.r.z, e = std::hypot((q.x - 0.5f * s.r.x * (rnd1(s.seed, 552) - 0.5f)) * 0.75f, (q.y - (0.25f + 0.25f * rnd1(s.seed, 555)) * s.r.y) * 1.3f), in = std::fabs(q.z - at);
		d = std::fmax(d, -(std::hypot(e, in) - 0.0165f * (1.0f + 0.5f * gn(u * 22.0f, 553))));
	}
	return d;
}
static ash& block(float x0, float x1, float y0, float y1, float z0, float z1, int seed, float yaw = 0) {      // 一块凿好的方石头
	ash& s = put(V((x0 + x1) * 0.5f, (y0 + y1) * 0.5f, (z0 + z1) * 0.5f), V((x1 - x0) * 0.5f - 0.003f, (y1 - y0) * 0.5f - 0.002f, (z1 - z0) * 0.5f - 0.003f), seed, yaw, 1.2f * (rnd1(seed, 61) - 0.5f), 1.0f * (rnd1(seed, 62) - 0.5f));
	s.show = 63; s.mud = 0; s.face = 0; s.wear = 0.009f + 0.016f * sqr(rnd1(seed, 63)); s.tone = 0.80f + 0.30f * (rnd1(seed, 64) - 0.5f); s.grime = 0.45f;
	if (rnd1(seed, 65) > 0.25f) s.flake = 0;
	return s;
}
static void lay() {
	const float Y0 = 0.135f, Y1 = 0.470f, Y2 = 0.760f, Y3 = 1.045f, Y4 = 1.290f;
	// 头一层：前后两排
	block(-1.50f, -0.88f, Y0, Y1, 0.02f, 0.45f, 8101, 0.8f); block(-0.87f, -0.34f, Y0, Y1 - 0.004f, 0.00f, 0.42f, 8102, -1.0f); block(-0.33f, 0.31f, Y0, Y1, 0.02f, 0.44f, 8103, 0.6f);
	block(-1.44f, -0.92f, Y0, Y1, -0.44f, 0.00f, 8104, -0.7f); block(-0.90f, -0.20f, Y0, Y1, -0.43f, -0.02f, 8105, 0.9f); block(-0.19f, 0.27f, Y0, Y1, -0.41f, 0.00f, 8106, -1.2f);
	// 第二层：缝错开，右头少一块
	block(-1.46f, -1.03f, Y1, Y2, 0.00f, 0.42f, 8111, -1.5f); block(-1.02f, -0.29f, Y1, Y2 - 0.003f, 0.03f, 0.44f, 8112, 0.7f);
	block(-1.47f, -0.80f, Y1, Y2, -0.42f, -0.01f, 8114, 0.6f); block(-0.79f, -0.24f, Y1, Y2, -0.40f, 0.01f, 8115, -1.0f);
	// 第三层：一块横着压两排，一块顺着
	block(-1.42f, -1.00f, Y2, Y3, -0.40f, 0.41f, 8121, 1.4f); block(-0.97f, -0.42f, Y2, Y3 - 0.03f, -0.02f, 0.38f, 8122, -3.5f);
	// 顶上随手搁的一块
	block(-1.37f, -0.90f, Y3, Y4, -0.22f, 0.15f, 8131, 13.0f);
	shove(0, HINGE, 0, 0, LEAN, V(0, 0, 0));
	// 滑下来的三块
	{ ash& s = freed(block(-0.20f, 0.36f, Y1 + 0.03f, Y2 + 0.03f, 0.02f, 0.42f, 8201, -8.0f)); swing(s, s.at, 0, 0, -13.0f, V(0.20f, 0.02f, 0.05f)); s.kick = V(0.55f, 0, 0.15f); }
	{ ash& s = freed(block(-0.16f, 0.30f, Y1 + 0.02f, Y2 + 0.01f, -0.40f, -0.02f, 8202, 10.0f)); swing(s, s.at, 0, 0, -10.0f, V(0.26f, 0.03f, -0.06f)); s.kick = V(0.6f, 0, -0.35f); }
	{ ash& s = freed(block(-0.30f, 0.14f, Y3 + 0.16f, Y3 + 0.42f, 0.04f, 0.40f, 8203, 24.0f)); swing(s, s.at, 0, 0, -20.0f, V(0.36f, 0.0f, 0.10f)); s.kick = V(0.35f, 0, 0.6f); }
	for (int i = 0; i < 9; i++) { const float r = 0.035f + 0.030f * rnd1(i, 8301); falling(V(0.30f + 0.55f * rnd1(i, 8302), 0.9f + 0.1f * i, -0.35f + 0.85f * rnd1(i, 8303)), V(r * 1.3f, r * 0.7f, r), 8310 + i, 360 * rnd1(i, 8304)); }      // 磕下来的碎渣
	// 滚木上的那块
	{ ash& s = put(V(1.56f, 0.300f, 0.10f), V(0.345f, 0.178f, 0.225f), RAW_BLOCK, -7.0f, 1.0f, -7.0f); s.show = 63; s.mud = 0; s.face = 0.016f; s.flake = 0.012f; s.wear = 0.024f; s.tone = 0.86f; s.grime = 0.6f; }
	guard(V(-1.20f, -0.1f, -0.56f), V(-1.04f, 0.13f, 0.60f)); guard(V(-0.02f, -0.1f, -0.52f), V(0.14f, 0.05f, 0.64f)); guard(V(1.30f, -0.1f, -0.36f), V(1.44f, 0.13f, 0.56f));
#ifndef UNSETTLED
	#include "settled/ruin_stack.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.6f) return 9.0f;
	static const float M[][5] = {{-1.05f, 0.02f, 0.80f, 0.66f, 0.045f}, {0.10f, 0.05f, 0.72f, 0.66f, 0.105f}, {0.80f, 0.08f, 0.62f, 0.56f, 0.050f}, {1.72f, 0.08f, 0.52f, 0.52f, 0.085f}};
	return mound(p, M);
}

// ---------------- 木头：两根垫木、两根滚木 ----------------
static const float PITH[2] = {0.010f, -0.006f};
static const float RINGW = 0.015f, RELIEF = 0.0046f;
static const knot KNOT[] = {{0.32f, 60.0f, 0.018f}, {5.55f, 200.0f, 0.020f}};
static const split SPLIT[] = {{ 80.0f, 0.05f, 0.90f, 0.0085f, 0.050f, 1}, {200.0f, 4.95f, 5.90f, 0.0080f, 0.050f, 2}, {30.0f, 9.98f, 10.60f, 0.0070f, 0.045f, 3}, {120.0f, 14.98f, 15.70f, 0.0070f, 0.045f, 4}, {0, 0, 0, 0, 0, 0}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = {
		{V(-1.135f, 0.060f, 0.66f), V(-1.105f, 0.062f, -0.60f), 0.078f, 0.068f, 4.0f, 0.0f, 0, 31, false, {}, {}, 0.0f},                 // 左边的垫木
		{V(0.055f, -0.030f, 0.71f), V(0.075f, -0.020f, -0.55f), 0.080f, 0.066f, -9.0f, 5.0f, 1, 33, false, {}, {}, 0.0f},               // 右边的，陷下去了
		{V(1.375f, 0.062f, 0.64f), V(1.320f, 0.070f, -0.42f), 0.068f, 0.063f, 0, 10.0f, 0, 35, true, {}, {}, 0.0f},                        // 滚木
		{V(1.795f, 0.022f, 0.59f), V(1.760f, 0.030f, -0.46f), 0.064f, 0.068f, 0, 15.0f, 0, 37, true, {}, {}, 0.0f},
	};
	return P;
}
static float damp_at(v3 p, const tim&) { return std::fmax(step01(0.22f, 0.02f, p.y + 0.04f * gn(p * 5.0f, 41)), 0.45f); }
#include "timber.hpp"
static float woodwork(v3 p) {
	if (p.y > 0.34f) return 0.2f;
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f) return d;
	return cracks(d + 0.0055f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
