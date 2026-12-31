// 平路丙二：路基是三块大方石头，一块有一人长，搁在土里就没动过。当中那块沿口上还留着一溜楔子眼，深深浅浅，是开石头的人打到一半不打了；右边那块斜着裂开，掉了一个角。
// 谁做的：开石场的人，三块都是人家挑剩下的。怎么坏的：右边那块自己裂的，水钻进层缝里，年年胀。
// 影子：最安静的一截：路沿底下三大块平脸，当中两道黑缝；大石头比路面探出来一拃，沿上一条细光，让楔子眼咬断几处。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.86f, -1.16f}, {4.04f, 0.15f, 1.76f}};
static const int VAR = 74;
static const slab S[] = {
	{0.02f, 0.78f, -0.14f, 1.00f, 0.150f,  0.000f,  0.011f,  0.003f,  0.00f,  0.05f},
	{0.83f, 1.93f, -0.12f, 0.99f, 0.132f,  0.003f, -0.009f,  0.002f,  0.05f,  0.04f},
	{1.98f, 2.70f, -0.09f, 0.98f, 0.142f,  0.003f,  0.011f,  0.013f,  0.04f,  0.00f},
	{2.75f, 3.33f, -0.13f, 0.98f, 0.142f, -0.003f,  0.008f,  0.015f,  0.00f,  0.01f},
	{3.38f, 3.99f, -0.14f, 0.99f, 0.150f,  0.003f, -0.003f,  0.003f,  0.01f,  0.00f},
	{0.36f, 1.27f, -1.01f, -0.20f, 0.130f, -0.001f,  0.007f,  0.022f,  0.00f, -0.04f},
	{1.32f, 2.18f, -1.02f, -0.17f, 0.133f, -0.006f,  0.009f,  0.018f, -0.04f, -0.01f},
	{2.23f, 3.44f, -1.00f, -0.16f, 0.141f,  0.002f,  0.011f,  0.021f, -0.01f, -0.03f},
	{3.49f, 4.32f, -1.02f, -0.18f, 0.136f, -0.001f,  0.009f,  0.001f, -0.03f,  0.00f},
};
static const int N = 9, FRONT = 5;
static const block BLOCK[] = {
	{V(1.985f, -0.176f, 0.960f), V(0.150f, 0.018f, 0.110f),  0.050f, 0.020f,  0.020f, 8101, 0.72f, 2, 0, 0.70f, 0, 0, 0.004f, 0},              // 当中那块矮，上头垫了两层薄的
	{V(2.360f, -0.174f, 0.980f), V(0.180f, 0.016f, 0.120f), -0.080f, 0.020f, -0.016f, 8102, 0.74f, 1, 0, 0.64f, 0, 0, 0.004f, 0},
	{V(1.690f, -0.178f, 0.940f), V(0.110f, 0.015f, 0.100f),  0.120f, 0.020f,  0.030f, 8103, 0.76f, 2, 0, 0.60f, 0, 0, 0.004f, 0},
	{V(3.290f, -0.655f, 1.480f), V(0.170f, 0.082f, 0.120f), -0.350f, 0.180f, -0.300f, 8104, 0.56f, 3, 0, 0.84f, 0, 0, 0.010f, 0},              // 右边那块掉下来的角
	{V(3.030f, -0.705f, 1.560f), V(0.060f, 0.040f, 0.050f),  0.600f, 0.080f,  0.100f, 8105, 0.84f, 2, 0, 0.72f, 0, 0, 0, 0},
	{V(1.480f, -0.710f, 1.420f), V(0.075f, 0.040f, 0.056f), -0.500f, 0.100f, -0.080f, 8106, 0.84f, 2, 0, 0.66f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
struct big { v3 at, half; float yaw, pitch, roll; int seed; };
static const big BIG[] = {
	{V(1.085f, -0.480f, 0.780f), V(0.492f, 0.318f, 0.400f),  0.030f, 0.055f,  0.010f, 8111},
	{V(2.165f, -0.500f, 0.760f), V(0.548f, 0.292f, 0.415f), -0.022f, 0.040f, -0.014f, 8112},
	{V(3.115f, -0.470f, 0.790f), V(0.372f, 0.314f, 0.400f),  0.040f, 0.060f,  0.016f, 8113},
};
struct wedge_ { float x, w, deep, down; };
static const wedge_ HOLE[] = {{-0.402f, 0.022f, 0.070f, 0.085f}, {-0.262f, 0.028f, 0.090f, 0.120f}, {-0.090f, 0.024f, 0.060f, 0.070f}, {0.046f, 0.030f, 0.095f, 0.135f}, {0.232f, 0.018f, 0.045f, 0.042f}};      // 楔子眼：在哪、半宽、往里多深、往下多深
static float mass(v3 p, int* w) {
	*w = -1; float best = 0.12f;
	for (int i = 0; i < 3; i++) {
		const big& b = BIG[i]; const v3 g = p - b.at; const float rude = std::fmax(std::fmax(std::fabs(g.x) - b.half.x, std::fabs(g.y) - b.half.y), std::fabs(g.z) - b.half.z); if (rude > 0.15f) continue;
		const v3 q0 = into(g, b.yaw, b.pitch, b.roll), s = V(b.seed * 1.3f, 0, 0), q = q0 + V(gn(q0 * 2.1f + s, 8121), gn(q0 * 2.1f + s, 8122), gn(q0 * 2.1f + s, 8123)) * 0.030f;
		float d = smax(smax(std::fabs(q.x) - b.half.x + 0.030f * (q.y / b.half.y), std::fabs(q.y) - b.half.y, 0.030f), std::fabs(q.z) - b.half.z, 0.026f);
		d += 0.075f * std::fmax(chips(q * V(1.0f, 1.3f, 1.0f) + s, 0.400f, 8124) - 0.10f, 0.0f) + 0.040f * std::fmax(chips(q * V(1.0f, 1.6f, 1.0f) + s, 0.170f, 8125), 0.0f) + 0.010f * chips(q + s, 0.060f, 8126) + 0.010f * gn(q * 8.0f + s, 8127);
		d += 0.055f * step01(0.10f, 0.42f, gn(V(q.x * 5.0f, q.z * 5.0f, b.seed * 0.7f), 8128)) * step01(b.half.y - 0.085f, b.half.y - 0.01f, q.y) * step01(b.half.z - 0.10f, b.half.z - 0.02f, q.z);                                       // 沿口崩掉的
		d += 0.016f * bell(std::fmod(q.y + 0.05f * q.x + 0.012f * gn(q * 4.0f, 8129) + 10.0f, 0.148f) - 0.074f, 0.007f) * step01(-0.05f, 0.25f, gn(V(q.x * 2.4f, q.y * 7.0f, b.seed), 8130));                                        // 石头自己的层缝，断断续续
		if (i == 1) for (const wedge_& h : HOLE) { const v3 u = q0 - V(h.x, b.half.y, b.half.z); d = smax(d, std::fmin(std::fmin(h.w * (0.80f - 0.35f * u.y / h.down * -1.0f) - std::fabs(u.x + 0.010f * gn(u * 30.0f, 8131)), u.y + h.down), u.z + h.deep), 0.005f); }
		if (i == 2) {                                                     // 斜着裂开、掉了角的
			const float c = q0.x * 0.80f - q0.y * 0.60f - 0.160f + 0.030f * gn(V(q0.y * 5.0f, q0.z * 3.0f, 0.5f), 8132) + 0.010f * gn(q0 * 16.0f, 8133), low = step01(0.10f, 0.02f, q0.y + 0.10f * gn(V(q0.x * 4.0f, 0.5f, q0.z * 3.0f), 8134));
			d = smax(d, c - 0.05f * (1.0f - low) * 9.0f, 0.006f); d = smax(d, 0.0070f - std::fabs(c + 0.004f), 0.004f);
		}
		if (d < best) { best = d; *w = i; }
	}
	return best;
}
static float dig(v3 p) { return 0.30f * step01(0.40f, 0.70f, p.x) * step01(3.66f, 3.40f, p.x) * step01(-0.80f, -0.70f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { int w; *k = 4; return mass(p, &w); }
#define ROCK_BED(p) ((p).y + 0.05f * (p).x)
#define ROCK_LIP(p) (-0.18f - (p).y)
#define ROUGH_PITS 0.32f
#define NEW(p) (0.5f * step01(0.20f, 0.0f, std::fabs(((p).x - 3.115f) * 0.80f - ((p).y + 0.47f) * 0.60f - 0.160f)) * step01(-0.44f, -0.56f, (p).y) * step01(3.10f, 3.20f, (p).x))
#define PLUG 0.07f
#define GULLY 0.4f
static const inkline INK[] = {{1, 1.60f, 0.024f, 0.00f, -0.30f, 1}, {1, 2.70f, 0.022f, 0.00f, -0.30f, 2}};
#include "pave.hpp"
