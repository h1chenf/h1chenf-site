// 平路未：路基是一整块黑石头，里头斜着穿过一道白石脉，从左下一直跑到右上，巴掌宽，中间错开过一回。石脉比旁边的石头硬，黑石头一年年往里退，它就一点一点凸出来。
// 谁做的：天生的。铺路的人只把顶上凿平了，石板直接搁在上头。怎么坏的：沿着石脉渗水，脉底下崩掉了两大片，落在脚下，有一片还带着白的。
// 影子：平平的路沿底下一大块黑，里头斜着一道细细的白，走到当中跳了一格。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.15f, 1.76f}};
static const int VAR = 69;
static const slab S[] = {
	{0.02f, 0.76f, -0.14f, 0.98f, 0.150f,  0.002f, -0.003f,  0.005f,  0.00f,  0.02f},
	{0.81f, 1.46f, -0.10f, 0.97f, 0.145f, -0.001f,  0.011f,  0.003f,  0.02f,  0.03f},
	{1.51f, 2.54f, -0.12f, 0.97f, 0.133f, -0.003f, -0.009f, -0.002f,  0.03f,  0.01f},
	{2.59f, 3.10f, -0.11f, 0.99f, 0.143f,  0.002f,  0.011f, -0.003f,  0.01f, -0.02f},
	{3.15f, 3.99f, -0.12f, 0.99f, 0.150f,  0.000f,  0.012f,  0.003f, -0.02f,  0.00f},
	{0.36f, 1.43f, -1.03f, -0.20f, 0.123f, -0.006f, -0.006f, -0.002f,  0.00f, -0.01f},
	{1.48f, 2.27f, -0.99f, -0.16f, 0.140f,  0.005f,  0.002f, -0.005f, -0.01f, -0.00f},
	{2.32f, 3.29f, -1.03f, -0.18f, 0.140f,  0.005f, -0.009f,  0.008f, -0.00f, -0.05f},
	{3.34f, 4.32f, -1.00f, -0.17f, 0.130f, -0.007f,  0.011f,  0.019f, -0.05f,  0.00f},
};
static const int N = 9, FRONT = 5;
static const block BLOCK[] = {
	{V(1.560f, -0.640f, 1.480f), V(0.210f, 0.070f, 0.130f),  0.300f,  0.180f, -0.140f, 7601, 0.62f, 3, 0, 0.72f, 0, 0, 0, 0},          // 崩下来的两大片
	{V(2.480f, -0.660f, 1.440f), V(0.150f, 0.058f, 0.110f), -0.450f,  0.120f,  0.100f, 7602, 0.66f, 3, 0, 0.70f, 0, 0, 0, 0},
	{V(1.940f, -0.710f, 1.580f), V(0.070f, 0.040f, 0.052f),  0.800f,  0.080f,  0.060f, 7603, 0.84f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(1.180f, -0.715f, 1.540f), V(0.052f, 0.034f, 0.044f), -0.300f,  0.080f, -0.080f, 7604, 0.86f, 2, 0, 0.66f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
// 石脉：一片斜插进石头里的板，中间让一道错缝挪上去一格；岔出去两根细的
static inline float slip_at(v3 p) { return p.x - 2.120f + 0.42f * (p.y + 0.42f) + 0.020f * gn(V(0.5f, p.y * 7.0f, p.z * 3.0f), 7611); }                  // 错缝：左边负、右边正
static inline float vein_y(float x) { return -0.585f + 0.118f * (x - 0.60f) + 0.040f * gn(V(x * 1.25f, 0.5f, 0.5f), 7612) + 0.014f * gn(V(x * 4.3f, 0.5f, 0.5f), 7613); }
static float vein(v3 p) {                                              // 里头是负的
	const v3 q = p + V(0.0f, 0.010f * gn(p * 9.0f, 7614) + 0.004f * gn(p * 26.0f, 7615), 0.0f); const float up = slip_at(p) > 0.0f ? 0.092f : 0.0f, dip = 0.30f * (p.z - 1.0f);
	float d = std::fabs(q.y - vein_y(q.x) - up - dip) - (0.036f + 0.020f * gn(V(p.x * 2.3f, 0.5f, 0.5f), 7616) + 0.007f * gn(V(p.x * 8.0f, 0.5f, 0.5f), 7617));
	const float a = q.x - 1.30f, b = 3.05f - q.x;                                                                                                            // 岔出去的两根，越走越细
	if (a > 0.0f) d = std::fmin(d, std::fabs(q.y - vein_y(1.30f) + 0.34f * a + 0.05f * std::sin(5.0f * a) - dip) - 0.0105f * step01(0.85f, 0.0f, a));
	if (b > 0.0f) d = std::fmin(d, std::fabs(q.y - vein_y(3.05f) - 0.092f + 0.20f * b - 0.12f * b * b - dip) - 0.0090f * step01(0.75f, 0.0f, b));
	return d * 0.9f;
}
static inline float crack_(float v, float w) { return w - std::fabs(v); }
static float rock(v3 p) {
	const float side = std::fmax(0.40f + 0.10f * gn(V(0.4f, p.y * 4.0f, p.z * 2.0f), 7621) - p.x, p.x - 3.60f - 0.10f * gn(V(0.8f, p.y * 4.0f, p.z * 2.0f), 7622));
	if (side > 0.25f) return side;
	const v3 w = p + V(gn(p * 1.9f, 7623), gn(p * 1.9f, 7624), gn(p * 1.9f, 7625)) * 0.040f;
	// 一大块一大块的平面，斜的；竖着三道大缝把它分成四块，各退各的
	const int k = w.x < 1.05f + 0.10f * (w.y + 0.4f) ? 0 : w.x < 2.12f - 0.42f * (w.y + 0.42f) ? 1 : w.x < 2.98f + 0.16f * (w.y + 0.4f) ? 2 : 3;
	static const float OUT[4] = {1.040f, 1.078f, 1.036f, 1.066f}, LEAN_[4] = {0.15f, 0.24f, 0.14f, 0.21f}, TURN[4] = {0.03f, -0.03f, 0.05f, -0.03f}, MID[4] = {0.72f, 1.58f, 2.55f, 3.30f};
	float z = w.z - OUT[k] + LEAN_[k] * (w.y + 0.30f) - TURN[k] * (w.x - MID[k]) - 0.10f * step01(-0.52f, -0.74f, w.y);
	z += 0.080f * std::fmax(chips(p * V(1.0f, 1.25f, 1.0f), 0.420f, 7626) - 0.06f, 0.0f) + 0.060f * std::fmax(chips(p * V(1.0f, 1.5f, 1.0f), 0.230f, 7627), 0.0f) + 0.014f * chips(p, 0.070f, 7628) + 0.014f * gn(p * 7.0f, 7629);
	z += 0.105f * step01(0.0f, 0.05f, vein_y(p.x) - 0.045f - p.y) * step01(1.36f, 1.42f, p.x) * step01(1.86f, 1.78f, p.x) * step01(-0.70f, -0.62f, p.y);          // 脉底下崩掉的一大片
	z -= 0.017f * step01(0.010f, -0.006f, vein(p)) * step01(-0.35f, 0.10f, gn(p * V(9.0f, 2.0f, 9.0f), 7630));                                                                              // 石脉凸出来一指，断断续续
	float d = z * 0.88f;
	d = smax(d, crack_(slip_at(p), 0.0085f) * step01(0.40f, 0.80f, p.z) * 1.0f, 0.004f);
	d = smax(d, crack_(w.x - 1.05f - 0.10f * (w.y + 0.4f), 0.0075f * step01(-0.52f, -0.24f, p.y) - 0.002f), 0.004f); d = smax(d, crack_(w.x - 2.98f - 0.16f * (w.y + 0.4f), 0.0070f * step01(-0.24f, -0.50f, p.y) - 0.002f), 0.004f);
	return smax(smax(d, p.y + 0.142f + 0.010f * gn(p * V(3.0f, 0, 3.0f), 7631), 0.024f), side, 0.05f);
}
static float dig(v3 p) { return 0.34f * step01(0.42f, 0.80f, p.x) * step01(3.58f, 3.20f, p.x) * step01(-0.72f, -0.60f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return rock(p); }
#define ROCK_BED(p) ((p).y + 0.60f * (p).x)
#define ROCK_LIP(p) (-0.15f - (p).y)
#define ROUGH_PITS 0.30f
#define NEW(p) (0.55f * step01(0.0f, 0.05f, vein_y((p).x) - 0.045f - (p).y) * step01(1.36f, 1.42f, (p).x) * step01(1.86f, 1.78f, (p).x))
#define PLUG 0.07f
#define GULLY 0.45f
static const inkline INK[] = {{1, 1.62f, 0.022f, 0.00f, -0.15f, 1}, {1, 3.24f, 0.020f, 0.00f, -0.15f, 2}};
static void quartz(v3 p, Paint& c);
#define TINT(p, n, c) quartz(p, c)
#include "pave.hpp"
// 白石脉：石英，半透的白，里头一道一道细裂，沾着锈
static void quartz(v3 p, Paint& c) {
	if (AT.kind != 4) return; const float in = step01(0.004f, -0.003f, vein(p));
	c.alb = c.alb * mix(0.40f + 0.10f * gn(p * V(2.0f, 5.0f, 2.0f), 7645), 1.0f, in); if (in <= 0.0f) return;                                       // 石头本身是黑的，脉才看得见
	const float g = 1.0f + 0.25f * gn(p * 21.0f, 7641) + 0.20f * chips(p, 0.030f, 7642), rust = step01(0.10f, 0.45f, gn(p * V(6.0f, 9.0f, 6.0f), 7643) + 0.3f * gn(p * 30.0f, 7644));
	c.alb = mix(c.alb, V(1.0f, 0.99f, 0.95f) * (0.60f * g * mix(1.0f, 0.55f, rust)), in); c.rough = mix(c.rough, 0.46f + 0.15f * rust, in);
}
