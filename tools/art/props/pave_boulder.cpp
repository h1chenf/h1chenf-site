// 平路丑：路当中露着一块天生的大石头，搬不走也凿不动，铺路的人照着它的边把石板裁短了绕过去。石头顶上让脚磨平了一片，前头一坡滚下去，扎进土里。
// 谁做的：铺路的人懒得跟它较劲。怎么坏的：石头没坏，是它边上的石板年年让它顶，角都崩了。
// 影子：平平的路沿当中鼓出一个大肚子，圆背朝天，亮一片；左边挨着一块断了角的石板。
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0062f;
static const box BOX = {{-0.44f, -0.84f, -1.16f}, {4.04f, 0.20f, 2.06f}};
static const int VAR = 32;
static const slab S[] = {
	{0.02f, 0.58f, -0.11f, 1.00f, 0.155f,  0.002f, 0.010f, -0.006f,  0.00f,  0.04f},
	{0.63f, 1.18f, -0.13f, 0.96f, 0.140f, -0.010f, -0.020f, 0.016f,  0.04f, -0.09f},
	{2.86f, 3.34f, -0.09f, 0.93f, 0.140f, -0.006f, 0.024f, 0.014f,  0.13f,  0.03f},
	{3.39f, 3.99f, -0.13f, 1.01f, 0.150f,  0.001f, 0.008f, 0.004f,  0.03f,  0.00f},
	{1.16f, 1.96f, -0.14f, 0.32f, 0.130f, -0.004f, -0.006f, 0.010f, -0.05f, 0.04f},                  // 裁短了的两块
	{2.01f, 2.84f, -0.12f, 0.36f, 0.130f,  0.004f, 0.010f, 0.006f,  0.04f,  0.06f},
	{0.36f, 1.40f, -1.02f, -0.18f, 0.150f, -0.004f, -0.004f, 0.004f, 0.03f, -0.03f},
	{1.45f, 2.18f, -0.98f, -0.19f, 0.150f,  0.006f, 0.008f, -0.004f, -0.03f, 0.05f},
	{2.23f, 3.50f, -1.03f, -0.17f, 0.150f, -0.004f, 0.004f, 0.006f,  0.05f,  0.02f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f,  0.03f},
};
static const int N = 10, FRONT = 4;
static const block BLOCK[] = {
	{V(1.060f, -0.330f, 0.780f), V(0.200f, 0.100f, 0.180f),  0.140f, 0.050f, -0.060f, 3201, 0.88f, 1, 0, 0.52f, 0, 0, 0.020f, 0},             // 挤在大石头和老路基中间的
	{V(0.980f, -0.550f, 0.920f), V(0.230f, 0.100f, 0.190f), -0.120f, 0.070f, 0.040f,  3202, 0.90f, 2, 0, 0.48f, 0, 0, 0.022f, 0},
	{V(3.060f, -0.310f, 0.760f), V(0.180f, 0.090f, 0.180f), -0.200f, 0.030f, 0.080f,  3203, 0.88f, 2, 0, 0.54f, 0, 0, 0.020f, 0},
	{V(3.160f, -0.530f, 0.900f), V(0.210f, 0.105f, 0.190f),  0.100f, 0.080f, -0.050f, 3204, 0.90f, 1, 0, 0.48f, 0, 0, 0.022f, 0},
	{V(1.180f, -0.620f, 1.360f), V(0.150f, 0.070f, 0.115f),  0.500f, 0.240f, -0.200f, 3211, 0.50f, 2, 0, 0.94f, 0, 0, 0.018f, 0},             // 石板崩下来的角
	{V(0.900f, -0.655f, 1.400f), V(0.060f, 0.038f, 0.050f), -0.300f, 0.100f, 0.120f,  3212, 0.88f, 1, 0, 0.78f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
// 大石头：一个压扁的大疙瘩，岩层往右后倒，几道斜节理把它切成几大面；右前头掉过一大块，留着一个朝右的斜面
static inline float lie(v3 p) { return 0.94f * p.y - 0.26f * p.x + 0.20f * p.z + 0.020f * gn(p * 1.7f, 3220) + 0.006f * gn(p * 6.0f, 3221); }
static float hump(v3 p) {
	const v3 c = V(2.020f, -0.520f, 0.840f), g = p - c; const float far = len(g * V(0.95f, 1.35f, 1.10f)) - 0.95f; if (far > 0.12f) return far;
	const v3 w = g + V(gn(p * 1.9f, 3222), gn(p * 1.9f, 3223), gn(p * 1.9f, 3224)) * 0.060f;
	float d = (std::pow(std::pow(std::fabs(w.x / 0.92f), 2.6f) + std::pow(std::fabs(w.y / 0.62f), 2.6f) + std::pow(std::fabs(w.z / 0.86f), 2.6f), 1.0f / 2.6f) - 1.0f) * 0.62f;
	auto off = [&](float x, float y, float z, float a) { const v3 n = norm(V(x, y, z)); return dot(w, n) - a; };
	d = smax(d, off(0.72f, 0.42f, 0.55f, 0.560f), 0.050f);                   // 右前头掉下去的那一大面：朝右、朝上，接得着光
	d = smax(d, off(-0.70f, 0.62f, 0.36f, 0.630f), 0.070f);                  // 左肩矮下去一截
	d = smax(d, off(-0.14f, 0.60f, 0.79f, 0.700f), 0.090f);                  // 前头一坡滚下去
	d = smax(d, off(0.30f, -0.10f, 0.95f, 0.740f), 0.050f);
	const float l = lie(p), k = l / 0.105f + 0.5f, f = k - std::floor(k);
	d += 0.020f * bell(f - 0.5f, 0.10f) * step01(-0.10f, 0.30f, gn(V(std::floor(k) * 1.7f, p.x * 1.1f, p.z * 1.1f), 3225));                   // 层缝
	d += 0.026f * facets(p, 0.26f, 3226) + 0.010f * facets(p, 0.085f, 3227) + 0.014f * gn(p * 4.0f, 3228);
	const float top = p.y + 0.004f - 0.010f * gn(p * V(2.1f, 0, 2.1f), 3229) + 0.020f * bell(p.z - 0.45f, 0.35f) * bell(p.x - 1.95f, 0.45f);  // 顶上磨平的一片
	return smax(d, top - 0.012f * step01(0.85f, 1.15f, p.z), 0.060f);
}
static float dig(v3 p) { return 0.14f * step01(0.60f, 1.00f, p.x) * step01(3.40f, 3.00f, p.x) * step01(-0.12f, -0.20f, p.y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return hump(p); }
#define ROCK_BED(p) lie(p)
#define ROCK_LIP(p) (0.02f - (p).y)
#define ROUGH_PITS 0.26f
#define BOTTOM(p) ((p).x < 0.70f || (p).x > 3.35f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.40f - 0.120f * ((p).z + 1.1f))
#define GULLY 0.6f
#define PLUG 0.045f
static const inkline INK[] = {{1, 0.86f, 0.022f, 0.01f, -0.15f, 1}, {1, 3.36f, 0.024f, 0.00f, -0.15f, 2}};
#include "pave.hpp"
