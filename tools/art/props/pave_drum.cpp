// 平路庚：路基拿旧石柱垫的。不知道哪座房子塌了，两截柱子滚过来横着一放，正好挡土；左边一截长的压裂了，右边一截短的朝镜头斜出来，露着断面和当中那个卯眼。
// 谁做的：修路的人图省事。怎么坏的：长的那截让路面压裂成两段，错开一指。
// 影子：路沿底下两道圆鼓鼓的长条，一长一短，圆的断面朝外，别的石头都是方的，就它俩是圆的。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.15f, 1.80f}};
static const int VAR = 27;
static const slab S[] = {
	{0.02f, 0.74f, -0.11f, 1.00f, 0.155f,  0.002f, 0.012f, -0.006f,  0.00f,  0.03f},
	{0.79f, 1.88f, -0.13f, 0.90f, 0.130f, -0.004f, 0.004f, 0.008f,  0.03f, -0.04f},
	{1.93f, 2.46f, -0.09f, 0.94f, 0.145f, -0.012f, 0.020f, 0.016f, -0.04f,  0.05f},
	{2.51f, 3.26f, -0.12f, 0.88f, 0.130f,  0.004f, -0.006f, 0.010f, 0.05f, -0.02f},
	{3.31f, 3.99f, -0.13f, 1.01f, 0.150f,  0.001f, 0.010f, 0.004f, -0.02f,  0.00f},
	{0.36f, 1.52f, -1.02f, -0.18f, 0.150f, -0.004f, -0.004f, 0.004f, 0.03f,  0.05f},
	{1.57f, 2.20f, -0.97f, -0.14f, 0.150f,  0.006f, 0.010f, -0.004f, 0.05f, -0.03f},
	{2.25f, 3.50f, -1.03f, -0.17f, 0.150f, -0.004f, 0.004f, 0.006f, -0.03f, 0.02f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f,  0.03f},
};
static const int N = 9, FRONT = 5;
static const block BLOCK[] = {
	{V(0.900f, -0.590f, 1.180f), V(0.130f, 0.070f, 0.120f),  0.300f, 0.100f, 0.260f,  2701, 0.88f, 2, 0, 0.70f, 0, 0, 0.018f, 0},             // 塞在柱子底下别着的两块楔石
	{V(2.140f, -0.610f, 1.220f), V(0.110f, 0.060f, 0.100f), -0.400f, 0.120f, -0.200f, 2702, 0.88f, 2, 0, 0.72f, 0, 0, 0, 0},
	{V(3.240f, -0.330f, 0.730f), V(0.160f, 0.095f, 0.170f), -0.120f, 0.040f, 0.050f,  2703, 0.90f, 1, 0, 0.50f, 0, 0, 0.020f, 0},
	{V(3.280f, -0.540f, 0.880f), V(0.200f, 0.090f, 0.180f),  0.140f, 0.070f, -0.040f, 2704, 0.90f, 2, 0, 0.46f, 0, 0, 0.022f, 0},
	{V(2.380f, -0.655f, 1.560f), V(0.060f, 0.040f, 0.052f),  0.700f, 0.100f, 0.120f,  2705, 0.88f, 1, 0, 0.78f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
// 柱子：从 a 到 b，半径 r，往一头收一点；面上是一道一道竖着剁出来的浅槽，磨得快没了。两头的断面一头齐、一头是崩断的
struct drum { v3 a, b; float r, thin; int seed; float hole; };
static const drum DRUM[] = {
	{V(0.700f, -0.395f, 0.905f), V(1.500f, -0.405f, 0.925f), 0.232f, 0.004f, 1, 0.0f},                 // 长的那截，压裂的左半
	{V(1.512f, -0.425f, 0.935f), V(2.120f, -0.450f, 0.960f), 0.230f, 0.012f, 2, 0.0f},                 // 右半，沉下去一指
	{V(2.360f, -0.420f, 0.720f), V(2.900f, -0.455f, 1.330f), 0.215f, 0.0f, 3, 0.046f},                 // 短的那截，斜出来，断面朝镜头，当中一个方卯眼
};
static float drums(v3 p, int* which, v3* own) {
	float d = 9.0f;
	for (int i = 0; i < 3; i++) {
		const drum& k = DRUM[i]; const v3 ax = k.b - k.a; const float L = len(ax); const v3 X = ax * (1.0f / L), g = p - k.a; const float t = dot(g, X); const v3 q = g - X * t; const float r = len(q);
		const float far = std::fmax(r - k.r, std::fmax(-t, t - L)); if (far > 0.10f) { if (far - 0.05f < d) d = far - 0.05f; continue; }
		const v3 Y = norm(cross(V(0, 0, 1) - X * X.z, X)), Z = cross(X, Y); const float y = dot(q, Y), z = dot(q, Z), a = std::atan2(z, y);
		const float R = k.r - k.thin * t / L + 0.010f * gn(V(t * 2.0f, a * 0.8f, k.seed * 3.1f), 2710) + 0.0032f * std::cos(a * 22.0f) * step01(-0.25f, 0.25f, gn(V(t * 2.6f, a * 1.1f, k.seed * 1.7f), 2711)) + 0.008f * facets(p, 0.16f, 2712);
		const float lo = -t + (k.seed == 2 ? 0.016f * chips(p, 0.10f, 2713) : k.seed == 1 ? 0.030f * chips(p, 0.13f, 2714) : 0.0f), hi = t - L + (k.seed == 1 ? 0.016f * chips(p, 0.10f, 2715) : k.seed == 2 ? 0.045f * chips(p, 0.13f, 2716) : 0.004f * gn(p * 9.0f, 2717));
		float v = smax(r - R, std::fmax(lo, hi), 0.010f + 0.010f * sat(gn(p * 6.0f, 2718)));
		v += 0.034f * std::fmax(chips(p, 0.11f, 2719) - 0.02f, 0.0f) * step01(-0.09f, 0.0f, std::fmax(lo, hi)) + 0.016f * std::fmax(chips(p, 0.15f, 2720) - 0.10f, 0.0f);
		if (k.hole > 0.0f) v = smax(v, -std::fmax(std::fmax(std::fabs(y + 0.006f) - k.hole, std::fabs(z) - k.hole), L - 0.085f - t), 0.008f);
		if (v < d) { d = v; if (which) *which = i; if (own) *own = V(t, y, z); }
	}
	return d;
}
static float dig(v3 p) { return 0.24f * step01(0.58f, 0.80f, p.x) * step01(3.05f, 2.80f, p.x) * step01(-0.14f, -0.22f, p.y) * step01(-0.72f, -0.56f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return drums(p, nullptr, nullptr); }
static float grain(v3 p) { int i = 0; v3 e = p; drums(p, &i, &e); return 0.6f * e.x + 0.35f * e.y + 0.9f * i; }
#define ROCK_BED(p) grain(p)
#define ROCK_LIP(p) (-0.20f - (p).y)
#define ROUGH_PITS 0.26f
#define BOTTOM(p) ((p).x < 0.62f || (p).x > 3.10f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.36f - 0.130f * ((p).z + 1.1f))
#define GULLY 0.6f
static const inkline INK[] = {{1, 1.24f, 0.024f, 0.01f, -0.14f, 1}, {1, 3.06f, 0.022f, 0.00f, -0.14f, 2}};
#include "pave.hpp"
