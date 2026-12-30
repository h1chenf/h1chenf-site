// 平路卯：上回发水，泥从坡上下来，漫过路面、翻过路沿，到前头分成三股：左边一股淌到坎脚摊开，当中一股淌到半截停了，右边那股只在沿口耷拉下来一点。水退了以后又淋了几场雨，泥上冲出几道细沟。
// 谁做的：水。人走的那一条踩实了，跟石板一样平。
// 影子：硬邦邦的一溜路沿上搭着三条软的，一条比一条短，像没拧干的布。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0062f;
static const box BOX = {{-0.44f, -0.84f, -1.16f}, {4.04f, 0.20f, 2.06f}};
static const int VAR = 34;
static const slab S[] = {
	{0.02f, 0.76f, -0.12f, 1.00f, 0.155f,  0.002f, 0.010f, -0.006f,  0.00f, -0.04f},
	{0.81f, 1.70f, -0.09f, 0.97f, 0.140f, -0.012f, 0.012f, 0.018f, -0.04f,  0.03f},
	{1.75f, 2.36f, -0.13f, 0.95f, 0.135f, -0.020f, 0.006f, 0.020f,  0.03f, -0.05f},
	{2.41f, 3.30f, -0.10f, 0.99f, 0.150f, -0.004f, -0.012f, 0.012f, -0.05f,  0.02f},
	{3.35f, 3.99f, -0.13f, 1.01f, 0.150f,  0.001f, 0.010f, 0.004f,  0.02f,  0.00f},
	{0.36f, 1.46f, -1.02f, -0.17f, 0.150f, -0.004f, -0.004f, 0.004f, 0.03f,  0.04f},
	{1.51f, 2.10f, -0.97f, -0.14f, 0.150f,  0.004f, 0.008f, -0.004f, 0.04f, -0.03f},
	{2.15f, 3.50f, -1.03f, -0.15f, 0.150f, -0.004f, 0.004f, 0.006f, -0.03f, 0.02f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f,  0.03f},
};
static const int N = 9, FRONT = 5;
static const block BLOCK[] = {
	{V(1.400f, -0.225f, 1.150f), V(0.120f, 0.075f, 0.100f),  0.300f, 0.200f, 0.140f,  3401, 0.88f, 2, 0, 0.74f, 0, 0, 0.018f, 0},             // 泥里带下来的
	{V(0.960f, -0.560f, 1.480f), V(0.150f, 0.090f, 0.120f), -0.400f, 0.260f, -0.160f, 3402, 0.90f, 4, 0, 0.72f, 0, 0, 0, 0},
	{V(2.140f, -0.620f, 1.300f), V(0.110f, 0.066f, 0.090f),  0.700f, 0.180f, 0.200f,  3403, 0.88f, 1, 0, 0.74f, 0, 0, 0, 0},
	{V(1.640f, -0.650f, 1.660f), V(0.080f, 0.050f, 0.066f), -0.200f, 0.120f, 0.120f,  3404, 0.88f, 2, 0, 0.76f, 0, 0, 0, 0},
	{V(1.800f, -0.330f, 0.780f), V(0.200f, 0.095f, 0.180f),  0.080f, 0.050f, -0.040f, 3405, 0.90f, 1, 0, 0.52f, 0, 0, 0.020f, 0},
	{V(3.060f, -0.330f, 0.740f), V(0.190f, 0.095f, 0.180f), -0.120f, 0.040f, 0.050f,  3411, 0.90f, 1, 0, 0.50f, 0, 0, 0.020f, 0},             // 没埋住的老路基
	{V(3.180f, -0.540f, 0.900f), V(0.230f, 0.100f, 0.190f),  0.090f, 0.080f, -0.040f, 3412, 0.90f, 2, 0, 0.46f, 0, 0, 0.022f, 0},
	{V(0.720f, -0.420f, 0.780f), V(0.150f, 0.085f, 0.160f),  0.180f, 0.050f, 0.060f,  3413, 0.90f, 1, 0, 0.48f, 0, 0, 0.018f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
// 泥：从右后头斜着漫过来，到前头分成三股翻过路沿：左边一股最大，淌到坎脚摊开；当中一股淌到半截停了；右边那股只在沿口耷拉下来一点。股和股之间路沿照旧露着
struct tongue { float c, w, end, far, drift; };
static const tongue TONGUE[] = {{1.300f, 0.300f, 1.40f, 0.64f, -0.16f}, {2.020f, 0.190f, 0.66f, 0.20f, 0.10f}, {2.480f, 0.150f, 0.36f, 0.09f, 0.05f}};
static float silt(v3 p) {
	if (p.y > 0.22f) return p.y - 0.15f;
	const v3 w = p + V(0.055f * gn(V(p.y * 2.6f, p.z * 2.2f, 0.4f), 3420) + 0.022f * gn(V(p.y * 8.0f, p.z * 8.0f, 0.4f), 3421), 0, 0.030f * gn(p * V(3.0f, 2.0f, 3.0f), 3424) + 0.014f * gn(p * V(9.0f, 6.0f, 9.0f), 3425));
	// 路面上那一层：当中厚、两边薄；人走的那条踩平了。前沿那儿收成三股
	const float mid = 1.90f + 0.46f * (0.9f - p.z), wide = 0.86f + 0.05f * p.z, across = std::fabs(w.x - mid) / wide, trod = bell(p.z - 0.10f, 0.42f);
	float lip = 0.0f; for (const tongue& t : TONGUE) lip = std::fmax(lip, step01(1.35f, 0.70f, std::fabs(w.x - t.c) / t.w));
	const float full = sat((1.0f - across) * 2.2f) * mix(1.0f, lip, step01(0.55f, 0.95f, p.z));
	const float top = -0.034f + mix(0.074f, 0.040f, trod) * full + 0.026f * bell(p.z - 0.93f, 0.20f) * lip + 0.009f * gn(p * V(3.1f, 0, 3.1f), 3422) * full + 0.005f * gn(p * V(9.0f, 0, 9.0f), 3423);
	float d = smax(p.y - top, (p.z - 0.985f) * 0.9f, 0.080f); d = smax(d, (across - 1.10f) * 0.5f, 0.05f);
	if (p.z > 0.62f) for (const tongue& t : TONGUE) {
		const float u = std::fmax(top - p.y, 0.0f) / 0.66f, c = t.c + t.drift * u, ww = t.w * (1.0f - 0.22f * bell(u - 0.30f, 0.20f) + 0.75f * sqr(std::fmin(u, 1.1f)) * (t.end > 1.0f ? 1.0f : 0.10f)), x = (w.x - c) / ww;
		if (std::fabs(x) > 1.8f || u > t.end + 0.25f) continue;
		const float reach = 1.025f + t.far * std::pow(u, 1.15f) + (t.end < 1.0f ? 0.035f * bell(u - t.end + 0.12f, 0.12f) : 0.0f), out = (w.z - reach + 0.42f * ww * x * x) * (t.end > 1.0f ? 0.72f : 0.88f);
		d = smin(d, smax(smax(out, (std::fabs(x) - 1.12f) * ww * 0.8f, 0.05f), std::fmax((u - t.end) * 0.62f + 0.05f * x * x, p.y - top), 0.045f), 0.050f);
	}
	return d;
}
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 2; return silt(p); }
#define BOTTOM(p) ((p).x < 0.60f || (p).x > 3.00f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.40f - 0.120f * ((p).z + 1.1f))
#define GULLY 1.5f
#define PLUG 0.05f
#define SOIL_STONES 0.4f
static const inkline INK[] = {{1, 0.78f, 0.022f, 0.01f, -0.15f, 1}, {1, 3.32f, 0.024f, 0.00f, -0.15f, 2}};
#include "pave.hpp"
