// 平路甲十：崖上掉下来一大片石头，薄薄的，比人还长，滑到路边正好让路沿挡住，斜着靠在那儿，一头扎进泥里。没砸坏路，也没人搬得动，年头久了，后头的缝里塞满了碎石和土。
// 谁做的：没人，是山做的。怎么坏的：落地的时候磕断了左上角，断下来的那块躺在脚边，当中也磕断了，左边那截往下坐了一掌。
// 影子：路沿底下斜着一大片，右边高，快够着石板，左边低，一条长长的斜线；斜线底下全黑，右头露着一个三角的黑窟窿。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.92f, -1.16f}, {4.04f, 0.15f, 1.98f}};
static const int VAR = 94;
static const slab S[] = {
	{0.02f, 0.59f, -0.12f, 0.99f, 0.150f,  0.002f,  0.007f,  0.005f,  0.00f,  0.04f},
	{0.64f, 1.64f, -0.12f, 0.96f, 0.132f, -0.007f,  0.007f,  0.012f,  0.04f, -0.01f},
	{1.69f, 2.44f, -0.11f, 1.00f, 0.145f, -0.007f,  0.010f,  0.016f, -0.01f,  0.01f},
	{2.49f, 3.37f, -0.12f, 1.00f, 0.132f, -0.007f,  0.010f,  0.014f,  0.01f, -0.01f},
	{3.42f, 3.99f, -0.10f, 0.98f, 0.150f,  0.000f,  0.012f, -0.003f, -0.01f,  0.00f},
	{0.36f, 1.52f, -1.00f, -0.19f, 0.148f,  0.001f,  0.010f,  0.014f,  0.00f,  0.05f},
	{1.57f, 2.39f, -1.02f, -0.20f, 0.138f,  0.003f,  0.007f,  0.004f,  0.05f,  0.01f},
	{2.44f, 3.45f, -1.02f, -0.18f, 0.125f, -0.002f,  0.010f,  0.009f,  0.01f, -0.01f},
	{3.50f, 4.32f, -1.01f, -0.18f, 0.136f, -0.010f, -0.006f,  0.009f, -0.01f,  0.00f},
};
static const int N = 9, FRONT = 5;
static const block BLOCK[] = {
	{V(0.700f, -0.300f, 0.840f), V(0.170f, 0.070f, 0.170f),  0.080f, 0.040f,  0.030f, 9851, 0.84f, 2, 0, 0.56f, 0, 0, 0.012f, 0},              // 后头原来的路基，只剩几块看得见
	{V(1.180f, -0.290f, 0.830f), V(0.200f, 0.066f, 0.170f), -0.060f, 0.030f, -0.030f, 9852, 0.84f, 1, 0, 0.58f, 0, 0, 0.012f, 0},
	{V(0.860f, -0.440f, 0.880f), V(0.220f, 0.070f, 0.170f),  0.100f, 0.050f,  0.020f, 9853, 0.86f, 2, 0, 0.52f, 0, 0, 0.012f, 0},
	{V(3.480f, -0.300f, 0.830f), V(0.190f, 0.074f, 0.170f), -0.080f, 0.040f,  0.040f, 9854, 0.84f, 2, 0, 0.54f, 0, 0, 0.012f, 0},
	{V(3.360f, -0.460f, 0.890f), V(0.210f, 0.074f, 0.170f),  0.060f, 0.050f, -0.030f, 9855, 0.86f, 1, 0, 0.50f, 0, 0, 0.012f, 0},
	{V(0.960f, -0.715f, 1.620f), V(0.190f, 0.052f, 0.130f),  0.340f, 0.170f, -0.090f, 9856, 0.50f, 3, 0, 0.84f, 0, 0, 0.012f, 0.0f},           // 磕断的那个角
	{V(1.250f, -0.755f, 1.700f), V(0.066f, 0.034f, 0.050f), -0.500f, 0.080f,  0.080f, 9857, 0.80f, 2, 0, 0.70f, 0, 0, 0, 0},
	{V(2.960f, -0.215f, 1.030f), V(0.070f, 0.044f, 0.056f),  0.300f, 0.200f,  0.200f, 9858, 0.82f, 2, 0, 0.72f, 0, 0, 0, 0},                   // 卡在后头缝里的
	{V(2.560f, -0.330f, 1.060f), V(0.090f, 0.052f, 0.060f), -0.400f, 0.300f, -0.150f, 9859, 0.84f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(2.190f, -0.480f, 1.120f), V(0.100f, 0.056f, 0.066f),  0.600f, 0.250f,  0.120f, 9860, 0.84f, 2, 0, 0.56f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
// 那一大片：自己的坐标里 u 顺着长、v 往上、w 是厚；整片往右上斜 15 度，往路沿这边靠着
static const v3 AT_ = V(2.120f, -0.565f, 1.370f), W_ = norm(V(0.10f, 0.44f, 0.89f)), U_ = norm(V(0.970f, 0.205f, -0.165f) - W_ * dot(V(0.970f, 0.205f, -0.165f), W_)), V_ = cross(W_, U_);
static inline v3 in_(v3 p) { const v3 g = p - AT_; return V(dot(g, U_), dot(g, V_), dot(g, W_)); }
static inline float snap_(v3 e) { return e.x - 0.180f - 0.36f * e.y - 0.045f * gn(V(0.5f, e.y * 3.0f, 0.5f), 9871) - 0.030f * chips(V(0.3f * e.x, e.y, 0.4f * e.z), 0.160f, 9872); }          // 落地磕断的那一道
static float flake_(v3 p) {
	v3 e = in_(p); const float rude = std::fmax(std::fabs(e.x) - 1.42f, std::fmax(std::fabs(e.y) - 0.62f, std::fabs(e.z) - 0.18f)); if (rude > 0.12f) return rude;
	const float c = snap_(e); const bool left = c < 0.0f; if (left) { e.y += 0.052f + 0.050f * (0.18f - e.x); e.z += 0.030f + 0.035f * (0.18f - e.x); }                   // 左边那截往下坐了一点，也往后倒了一点
	const v3 w = e + V(gn(e * 1.4f, 9861), gn(e * 1.4f, 9862), 0.5f * gn(e * 1.4f, 9863)) * 0.040f;
	// 外形：几条不平行的直边，断茬。上沿右高左低，左上角磕掉，右头斜着断
	static const float P[][4] = {{0.05f, 1.00f, 0.330f, 0.07f}, {-0.50f, 0.86f, 0.690f, 0.10f}, {-0.98f, -0.20f, 1.180f, 0.08f}, {0.90f, 0.44f, 1.110f, 0.10f}, {0.99f, -0.16f, 1.180f, 0.09f}, {-0.06f, -1.0f, 0.480f, 0.08f}};
	float side = -9.0f; for (int i = 0; i < 6; i++) { const float n = 1.0f / std::hypot(P[i][0], P[i][1]), t = (P[i][0] * w.x + P[i][1] * w.y) * n - P[i][2] + P[i][3] * 0.60f * std::fmax(chips(V(e.x, e.y, 0.25f * e.z + 1.7f * i), 0.340f, 9864), 0.0f) + 0.026f * std::fmax(chips(V(e.x, e.y, 0.6f * e.z), 0.100f, 9865), 0.0f); side = i ? smax(side, t, 0.006f) : t; }
	// 厚薄：右头厚，往左越来越薄；前脸揭掉过两层，留着两道台阶
	const float thick = 0.072f + 0.022f * w.x + 0.010f * gn(V(e.x * 1.5f, e.y * 2.0f, 0.5f), 9866), bend = 0.030f * gn(V(e.x * 1.6f, e.y * 1.6f, 0.5f), 9867);
	const float s1 = e.y - 0.080f - 0.34f * e.x + bend + 0.060f * std::fmax(chips(V(e.x, e.y, 0.5f), 0.260f, 9868), 0.0f), s2 = e.x - 0.780f + 0.55f * e.y + bend + 0.050f * std::fmax(chips(V(e.x, e.y, 1.5f), 0.220f, 9873), 0.0f);
	const float front = w.z - thick + 0.026f * step01(-0.008f, 0.008f, s1) + 0.020f * step01(-0.008f, 0.008f, s2) + 0.022f * std::fmax(chips(V(e.x, e.y, 0.5f * e.z), 0.300f, 9869), 0.0f), back = -w.z - thick * 0.9f;
	float d = smax(smax(front, side, 0.005f), back, 0.005f);
	d += 0.007f * gn(V(6.0f * e.x + 2.0f * e.y, 6.0f * e.y - 1.6f * e.x, 5.0f * e.z), 9870) + 0.0035f * gn(e * 21.0f, 9874);
	return smax(d, 0.0075f + 0.020f * step01(-0.10f, 0.30f, e.y) - std::fabs(c), 0.003f);
}
static float dig(v3 p) { return (0.15f + 0.16f * step01(2.30f, 2.80f, p.x) * step01(-0.62f, -0.36f, p.y)) * step01(0.46f, 0.74f, p.x) * step01(3.58f, 3.34f, p.x) * step01(-0.84f, -0.72f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return flake_(p); }
#define ROCK_BED(p) (in_(p).z)
#define ROCK_LIP(p) (0.40f - in_(p).y)
#define ROUGH_PITS 0.30f
#define BOTTOM(p) ((p).x < 0.52f || (p).x > 3.60f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.36f - 0.150f * ((p).z + 1.1f))
#define PLUG 0.06f
#define GULLY 0.5f
#define NICKS 60
static const inkline INK[] = {{1, 1.66f, 0.024f, 0.00f, -0.15f, 1}, {1, 3.39f, 0.024f, 0.00f, -0.15f, 2}};
#include "pave.hpp"
