// 踏脚石：过浅水的一溜石头，八步，一步一个样子。有山溪里原来就在的，有从断了的路上、塌了的桥上搬来的。
// 从左往右：滑下来的一块路面石板；一块河里磨圆的，身上一道白筋；一块平顶的大石头，分着层，右边缺了一级；一块裂成两半、右半往外歪；
// 一块翻了的，原来朝天踩亮的那一面斜着冲镜头；两块小的，一前一后；老桥墩剩的两层方石，顶上还有个榫眼；最后是右岸伸出来的石棚。
// 谁做的：走这条路的人，一辈一辈添的。怎么坏的：发大水冲的。水在面下二三十厘米；水再低半米，底下也有样子：石头往下越来越宽，坐在溪底的碎石上。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
static const box BOX = {{-4.24f, -0.68f, -0.98f}, {4.20f, 0.17f, 1.16f}};
#define FLOOR_Y -0.68f
#include "erode.hpp"
static const block BLOCK[] = {
	{V(-3.540f, -0.090f, 0.060f), V(0.460f, 0.068f, 0.420f),  0.170f, 0.130f, -0.120f, 201, 0.34f, 2, 0, 1.00f, 0.018f, 0.09f, 0.022f, 0},          // 滑下来的路面石板
	{V(2.720f, -0.170f, -0.030f), V(0.330f, 0.162f, 0.365f), -0.300f, 0.100f, 0.070f,  202, 0.30f, 2, 0, 0.98f, 0.014f, 0.06f, 0.016f, 0},          // 老桥墩的上一层
	{V(2.800f, -0.520f, 0.080f), V(0.430f, 0.190f, 0.500f),   0.090f, 0.060f, -0.060f, 203, 0.44f, 2, 0, 0.62f, 0, 0.08f, 0.022f, 0},               // 下一层，错开一点
	// 溪里的：垫脚的、滚来的
	{V(-3.040f, -0.560f, 0.600f), V(0.180f, 0.090f, 0.140f),  0.400f, 0.200f, 0.150f,  211, 0.90f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(-1.980f, -0.600f, 0.700f), V(0.150f, 0.080f, 0.120f), -0.500f, 0.200f, -0.100f, 212, 0.90f, 1, 0, 0.55f, 0, 0, 0, 0},
	{V(-0.880f, -0.540f, 0.660f), V(0.170f, 0.085f, 0.130f),  0.700f, 0.250f, 0.100f,  213, 0.90f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(-0.900f, -0.480f, -0.420f), V(0.150f, 0.110f, 0.120f), 0.200f, 0.0f, 0.250f,    214, 0.90f, 1, 0, 0.55f, 0, 0, 0, 0},
	{V(0.240f, -0.560f, 0.720f), V(0.130f, 0.075f, 0.100f),  -0.300f, 0.250f, -0.150f, 215, 0.90f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(1.280f, -0.530f, 0.680f), V(0.180f, 0.090f, 0.130f),   0.500f, 0.200f, 0.150f,  216, 0.90f, 1, 0, 0.58f, 0, 0, 0, 0},
	{V(1.300f, -0.560f, -0.400f), V(0.180f, 0.110f, 0.150f), -0.200f, 0.0f, 0.100f,    217, 0.90f, 1, 0, 0.55f, 0, 0, 0, 0},
	{V(2.260f, -0.600f, -0.340f), V(0.140f, 0.090f, 0.120f),  0.900f, 0.0f, 0.0f,      218, 0.90f, 1, 0, 0.55f, 0, 0, 0, 0},
	{V(3.420f, -0.580f, 0.780f), V(0.120f, 0.070f, 0.100f),  -0.700f, 0.200f, 0.200f,  219, 0.90f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(-3.960f, -0.560f, 0.660f), V(0.140f, 0.080f, 0.110f),  0.300f, 0.200f, -0.200f, 220, 0.90f, 1, 0, 0.55f, 0, 0, 0, 0},
	{V(1.560f, -0.640f, 0.820f), V(0.090f, 0.055f, 0.075f),   1.100f, 0.100f, 0.100f,  221, 0.90f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(-0.140f, -0.640f, 0.840f), V(0.080f, 0.050f, 0.070f),  0.200f, 0.100f, 0.100f,  222, 0.90f, 1, 0, 0.60f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static const bool AWAKE = (lay(BLOCK, NB, BOX), true);
// 大水冲来的枯枝，卡在两块石头中间
static const v3 D1[] = {V(-1.16f, -0.205f, 0.44f), V(-0.92f, -0.150f, 0.40f), V(-0.62f, -0.185f, 0.52f), V(-0.30f, -0.160f, 0.60f), V(-0.06f, -0.215f, 0.66f)};
static const v3 D2[] = {V(-1.02f, -0.250f, 0.54f), V(-0.80f, -0.165f, 0.47f), V(-0.58f, -0.120f, 0.36f), V(-0.46f, -0.020f, 0.40f)};
static const v3 D3[] = {V(-0.98f, -0.180f, 0.30f), V(-0.76f, -0.190f, 0.50f), V(-0.60f, -0.260f, 0.64f)};
static const v3 D4[] = {V(-0.62f, -0.185f, 0.52f), V(-0.52f, -0.135f, 0.60f), V(-0.38f, -0.110f, 0.70f)};
static const strand STRAND[] = {{D1, 5, 0.021f, 0.010f, 11, 51}, {D2, 4, 0.016f, 0.008f, 11, 52}, {D3, 3, 0.013f, 0.008f, 11, 53}, {D4, 3, 0.011f, 0.007f, 11, 54}};
static const bool STRUNG = (string_up(STRAND, 4, 0.30f), true);

// ---------------- 溪里原来的石头 ----------------
static inline v3 warp(v3 p, float a) { return p + V(gn(p * 1.9f, 1), 0.5f * gn(p * 1.9f, 2), gn(p * 1.9f, 3)) * a; }
// 二：磨圆的
static const v3 C2 = {-2.520f, -0.420f, 0.070f};
static const plane H2[] = {face(-4, 0.34f, 0.505f), face(40, 0.30f, 0.515f), face(86, 0.20f, 0.480f), face(131, 0.40f, 0.535f), face(178, 0.62f, 0.590f), face(228, 0.45f, 0.53f), face(275, 0.35f, 0.52f), face(322, 0.45f, 0.52f), side(0.05f, 1.0f, 0.15f, 0.392f), side(-0.52f, 1.0f, 0.38f, 0.470f), side(0.10f, 1.0f, 0.95f, 0.545f)};
static inline float vein(v3 p);
static float s2(v3 p) {
	v3 g = p - C2, e = warp(g, 0.040f);
	float d = hull(e, H2, 11, 0.075f) + 0.012f * gn(e * 4.5f, 11);
	if (d > 0.2f || d < -0.2f) return d;
	float c = dot(g, norm(V(0.86f, 0.40f, 0.30f))) - 0.420f + 0.022f * gn(g * 6.0f, 14);                      // 崩口：贝壳样，一圈一圈的纹
	c += 0.055f * bell(len(V(g.y - 0.12f, 0, g.z - 0.10f)), 0.22f) + 0.0022f * std::sin(len(g - V(0.40f, 0.42f, 0.32f)) * 105.0f + 2.0f * gn(g * 8.0f, 15));
	d = smax(d, c, 0.008f);
	return d - 0.006f * step01(0.024f, 0.012f, std::fabs(vein(p)));                                         // 白筋硬，鼓着一点
}
static inline float vein(v3 p) { return dot(p - C2, norm(V(0.62f, 0.66f, -0.34f))) - 0.085f + 0.022f * gn(p * 4.0f, 12) + 0.006f * gn(p * 15.0f, 13); }
// 三：平顶的，分层
static const v3 C3 = {-1.440f, -0.420f, -0.040f};
static const plane H3[] = {face(-6, 0.18f, 0.490f), face(34, 0.26f, 0.565f), face(80, 0.10f, 0.520f), face(126, 0.34f, 0.605f), face(173, 0.42f, 0.535f), face(222, 0.35f, 0.56f), face(270, 0.25f, 0.55f), face(318, 0.3f, 0.55f), side(-0.02f, 1.0f, 0.13f, 0.424f)};
static inline float lie3(v3 e) { return e.y + 0.09f * e.x - 0.10f * e.z + 0.012f * gn(e * 2.6f, 21); }
static float s3(v3 p) {
	v3 e = p - C3, w = warp(e, 0.045f);
	float rim, d = hull(w, H3, 9, 0.030f, &rim);
	if (d > 0.25f || d < -0.25f) return d;
	float y = lie3(e);
	d -= 0.040f * strata(y, e, 0.150f, 22, 0.8f) + 0.012f * strata(y + 0.02f, e, 0.040f, 23, 0.35f);
	d += 0.10f * std::fmax(chips(e * V(0.7f, 1.3f, 0.7f), 0.24f, 24) - 0.10f, 0.0f) * step01(0.22f, 0.06f, rim);
	d = smax(d, std::fmin(e.x - 0.235f + 0.30f * e.z + 0.05f * gn(e * 5.0f, 25), y - 0.335f), 0.012f);                 // 右边最上头那一层没了
	return d + 0.018f * facets(e, 0.26f, 26);
}
// 四：裂成两半
static const v3 C4 = {-0.350f, -0.430f, 0.110f};
static const plane H4[] = {face(-3, 0.42f, 0.535f), face(41, 0.32f, 0.530f), face(88, 0.24f, 0.540f), face(133, 0.42f, 0.535f), face(180, 0.36f, 0.500f), face(229, 0.4f, 0.52f), face(275, 0.35f, 0.56f), face(322, 0.4f, 0.52f), side(0.03f, 1.0f, 0.12f, 0.432f), side(-0.75f, 1.0f, 0.45f, 0.520f), side(0.80f, 1.0f, 0.10f, 0.560f)};
static const v3 N4 = norm(V(0.95f, 0.10f, 0.26f));
static inline float gash(v3 e) { return dot(N4, e) - 0.030f + 0.020f * gn(e * 3.0f, 31) + 0.020f * facets(e, 0.20f, 32) + 0.006f * facets(e, 0.07f, 33); }
static inline v3 other4(v3 e) {                                                       // 右半边歪出去以前在哪儿
	const float c = std::cos(0.165f), s = std::sin(0.165f), px = 0.22f, py = -0.50f;
	float x = e.x - px - 0.030f, y = e.y - py + 0.034f;
	return V(c * x - s * y + px, s * x + c * y + py, e.z - 0.045f);
}
static float whole4(v3 e) { v3 w = warp(e, 0.050f); return hull(w, H4, 11, 0.055f) + 0.024f * facets(e, 0.30f, 34) + 0.010f * facets(e, 0.11f, 35); }
static float s4(v3 p, bool* right = nullptr) {
	v3 e = p - C4; float r = len(e) - 1.05f;
	if (r > 0.1f) return r;
	v3 o = other4(e);
	float a = smax(whole4(e), gash(e) + 0.005f, 0.007f), b = smax(whole4(o), 0.005f - gash(o), 0.007f);
	if (right) *right = b < a;
	return std::fmin(a, b);
}
// 五：翻了的那块，厚板子一样，底下是让水掏空的砂，靠一块石头垫着
static const v3 C5 = {0.800f, -0.215f, 0.100f};
static inline v3 in5(v3 p) { return into(p - C5, 0.20f, 0.470f, -0.300f); }
static const plane H5[] = {face(-4, -0.10f, 0.40f), face(47, 0.05f, 0.41f), face(93, -0.04f, 0.36f), face(140, 0.10f, 0.42f), face(181, -0.05f, 0.40f), face(228, 0.0f, 0.42f), face(272, 0.05f, 0.36f), face(317, 0.0f, 0.41f), side(0.02f, 1.0f, -0.03f, 0.120f), side(0.10f, -1.0f, 0.15f, 0.150f), side(-0.6f, -1.0f, 0.5f, 0.300f)};
static float s5(v3 p) {
	v3 e = in5(p); float r = len(e) - 0.62f;
	if (r > 0.1f) return r;
	float d = hull(warp(e, 0.030f), H5, 11, 0.045f);
	d += 0.030f * bell(e.y - 0.12f, 0.08f) * std::exp(-sqr((e.x + 0.02f) / 0.24f) - sqr((e.z + 0.03f) / 0.19f));               // 几辈人踩出来的窝
	return d + 0.018f * facets(e, 0.22f, 41) * step01(0.10f, 0.02f, e.y) - 0.012f * strata(e.y, e, 0.055f, 42, 0.4f) * step01(0.10f, 0.04f, e.y);
}
static const v3 C5b = {0.620f, -0.640f, -0.060f};
static const plane H5b[] = {face(10, 0.75f, 0.52f), face(62, 0.55f, 0.50f), face(118, 0.55f, 0.55f), face(170, 0.70f, 0.50f), face(230, 0.5f, 0.52f), face(300, 0.5f, 0.52f), side(-0.15f, 1.0f, 0.05f, 0.33f), side(0.6f, 1.0f, 0.3f, 0.40f)};
static float s5b(v3 p) { v3 e = warp(p - C5b, 0.05f); return hull(e, H5b, 8, 0.035f) + 0.036f * facets(e, 0.28f, 43) + 0.012f * facets(e, 0.10f, 47) - 0.018f * strata(e.y - 0.25f * e.x, e, 0.12f, 48, 0.5f); }
// 六：小的，一前一后
static const v3 C6 = {1.670f, -0.230f, 0.020f}, C7 = {2.030f, -0.300f, 0.480f}, C67 = {1.820f, -0.560f, 0.220f};
static const plane H6[] = {face(8, 0.10f, 0.300f), face(58, -0.12f, 0.270f), face(112, 0.05f, 0.265f), face(168, 0.20f, 0.300f), face(236, 0.1f, 0.28f), face(302, 0.1f, 0.29f), side(-0.06f, 1.0f, 0.18f, 0.170f), side(0.66f, 1.0f, 0.25f, 0.225f), side(0.1f, -1.0f, 0.1f, 0.24f), side(-0.6f, -1.0f, 0.4f, 0.26f)};
static const plane H7[] = {face(-14, 0.22f, 0.205f), face(44, 0.05f, 0.190f), face(103, -0.08f, 0.185f), face(170, 0.28f, 0.205f), face(230, 0.1f, 0.19f), face(292, 0.2f, 0.20f), side(0.12f, 1.0f, 0.24f, 0.165f), side(0.0f, -1.0f, 0.2f, 0.20f), side(0.7f, 1.0f, -0.1f, 0.20f)};
static float s6(v3 p) { v3 e = warp(p - C6, 0.030f); return hull(e, H6, 10, 0.050f) + 0.014f * facets(e, 0.17f, 51); }
static float s7(v3 p) { v3 e = warp(p - C7, 0.030f); return hull(e, H7, 9, 0.040f) + 0.010f * facets(e, 0.13f, 52); }
static const plane H67[] = {face(2, 0.30f, 0.46f), face(47, 0.35f, 0.54f), face(95, 0.22f, 0.60f), face(143, 0.35f, 0.54f), face(185, 0.35f, 0.44f), face(238, 0.4f, 0.54f), face(298, 0.4f, 0.54f), side(-0.08f, 1.0f, 0.10f, 0.165f)};
static float s67(v3 p) { v3 e = warp(p - C67, 0.05f); return hull(e, H67, 8, 0.030f) + 0.030f * facets(e, 0.26f, 53) - 0.022f * strata(e.y - 0.1f * e.x, e, 0.10f, 54, 0.6f); }
// 八：右岸伸出来的石棚，一层一层往左边低下去
static const v3 C8 = {3.720f, -0.430f, 0.000f};
static const plane H8[] = {face(0, 0.0f, 0.440f), face(58, 0.30f, 0.66f), face(92, 0.24f, 0.60f), face(136, 0.50f, 0.585f), face(180, 0.62f, 0.465f), face(225, 0.5f, 0.55f), face(270, 0.3f, 0.62f), face(312, 0.3f, 0.66f), side(0.02f, 1.0f, 0.12f, 0.428f)};
static inline float lie8(v3 e) { return e.y - 0.20f * e.x + 0.08f * e.z + 0.012f * gn(e * 2.4f, 61); }
static float s8(v3 p) {
	v3 e = p - C8, w = warp(e, 0.050f);
	float rim, d = hull(w, H8, 9, 0.022f, &rim);
	if (d > 0.25f || d < -0.25f) return d;
	float y = lie8(e);
	d -= 0.046f * strata(y, e, 0.125f, 62, 0.8f) + 0.010f * strata(y + 0.02f, e, 0.034f, 63, 0.35f);
	d += 0.12f * std::fmax(chips(e * V(0.7f, 1.4f, 0.7f), 0.26f, 64) - 0.10f, 0.0f) * step01(0.24f, 0.08f, rim);
	return d + 0.020f * facets(e, 0.24f, 65);
}
// 一底下垫着的
static const v3 C1b = {-3.600f, -0.580f, -0.020f};
static const plane H1b[] = {face(4, 0.30f, 0.50f), face(52, 0.35f, 0.55f), face(101, 0.16f, 0.50f), face(150, 0.40f, 0.58f), face(192, 0.45f, 0.56f), face(250, 0.4f, 0.58f), face(305, 0.4f, 0.53f), side(0.16f, 1.0f, 0.14f, 0.390f), side(-0.55f, 1.0f, 0.35f, 0.47f)};
static float s1b(v3 p) { v3 e = warp(p - C1b, 0.05f); return hull(e, H1b, 9, 0.030f) + 0.036f * facets(e, 0.30f, 44) + 0.012f * facets(e, 0.11f, 45) - 0.020f * strata(e.y + 0.2f * e.x, e, 0.11f, 46, 0.5f); }
static const int BIG = 10;
static float boulder(int i, v3 p) {
	switch (i) {
	case 0: return s2(p); case 1: return s3(p); case 2: return s4(p); case 3: return s5(p); case 4: return s5b(p); case 5: return s6(p); case 6: return s7(p); case 7: return s8(p); case 8: return s1b(p); default: return s67(p);
	}
}
static const v3 BC[BIG] = {C2, C3, C4, C5, C5b, C6, C7, C8, C1b, C67};
static const float BR[BIG] = {0.90f, 0.86f, 0.94f, 0.50f, 0.82f, 0.40f, 0.30f, 0.88f, 0.86f, 0.82f};          // 左右前后占多大
static float bed_of_creek(v3 p, int* who) {
	float d = 0.35f; *who = -1;
	for (int i = 0; i < BIG; i++) {
		float far = std::fmax(std::fabs(p.x - BC[i].x), std::fabs(p.z - BC[i].z)) - BR[i];
		if (far > d) continue;
		float v = far > 0.15f ? far : boulder(i, p);
		if (v < d) { d = v; *who = i; }
	}
	return d;
}
// 桥墩上的榫眼：从前插栏杆柱子的，四方，一指来深，里头汪着水
static float mortise(v3 p) {
	v3 e = to_block(p, BLOCK[1], LAID[1]);
	return std::fmax(std::fmax(std::fabs(e.x - 0.10f) - 0.055f - 0.004f * gn(e * 30.0f, 71), std::fabs(e.z + 0.02f) - 0.050f), BLOCK[1].half.y - 0.070f - e.y);
}
struct hit { float d; int kind, id; v3 e; float over; };
static hit nearest(v3 p) {
	hit h{9, 4, 0, p, 9};
	int w; v3 e = p;
	float m = bed_of_creek(p, &w); if (w >= 0) h = {m, 4, w, p, 9};
	float b = blocks(BLOCK, p, &w, &e); if (b < h.d && w >= 0) h = {b, 3, w, e, 9};
	on_cord o = cords(p, 0.05f); if (o.which >= 0 && o.d < h.d) h = {o.d, 10, o.which, p, 9};
	return h;
}
static float base(v3 p) {
	int w; float d = std::fmin(bed_of_creek(p, &w), blocks(BLOCK, p, nullptr, nullptr));
	if (std::fabs(p.x - 2.72f) < 0.35f && p.y > -0.2f) d = smax(d, -mortise(p), 0.006f);
	return std::fmin(d, cords(p, 0.10f).d);
}
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0068f, base, 3.0f);
	auto dry = [](v3 p, v3 n) { return step01(-0.36f, -0.12f, p.y) * (n.y > 0.93f && std::fabs(p.z - 0.05f) < 0.30f ? 0.1f : 1.0f); };
	knock(G, 420, 0.012f, 0.060f, 81, dry);
	soften(G, 5, 0.50f, [](v3 p) { return step01(-0.06f, -0.26f, p.y + 0.05f * gn(p * 3.0f, 82)); });      // 水底下磨得圆，水面上还有棱
	soften(G, 1, 0.45f, [](v3) { return 1.0f; });
	erode(G, 90000, 200, 0.00010f, 0.0150f, 0.25f, 0.45f, 83, [](v3 p, v3 n) {
		float flat5 = len(p - C5) < 0.62f ? step01(0.04f, 0.09f, in5(p).y) : 0.0f;                             // 翻过来的那一面是人踩平的，雨才冲了几年，冲不出沟
		return step01(-0.55f, -0.30f, p.y) * step01(-0.3f, 0.0f, n.y) * step01(0.97f, 0.75f, n.y) * (1.0f - 0.92f * flat5); });
	knock(G, 260, 0.010f, 0.034f, 84, dry, true);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float earth(v3) { return 9.0f; }
static float pebbles(v3) { return 9.0f; }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.30f); }
static float FRESH(v3 p) {
	if (p.y < -0.30f || std::fabs(p.x - C4.x) > 0.6f) return 0.0f;
	v3 e = p - C4, o = other4(e);
	return 0.7f * std::fmax(step01(0.030f, 0.010f, std::fabs(gash(e))), step01(0.030f, 0.010f, std::fabs(gash(o)))) * step01(0.10f, 0.0f, std::fabs(whole4(e)) < 0.02f ? 0.1f : 0.0f);
}
#define FOOT(p) ((p).y + 0.68f)
static const float LOW = 0.10f;
static const inkline INK[] = {{1, -1.62f, 0.030f, 0.0f, -0.40f, 1}, {1, -1.16f, 0.016f, -0.02f, -0.30f, 2}, {1, 2.58f, 0.022f, 0.0f, -0.34f, 3}, {1, 3.62f, 0.026f, -0.01f, -0.36f, 4}, {1, -0.50f, 0.018f, 0.0f, -0.30f, 5}};
static float lie(v3 p);
#define ROCK_BED(p) lie(p)
#define ROCK_LIP(p) (-walk(p))
#define LODE(p) (AT.kind == 4 && AT.id == 0 ? step01(0.021f, 0.013f, std::fabs(vein(p))) : 0.0f)
// 水线上下：石头常年一湿一干的那一圈发黑，长着滑腻的绿苔，上沿一缕一缕的；再高一点溅湿
static inline float tide(v3 p) { return step01(-0.055f, -0.175f, p.y + 0.030f * gn(V(p.x * 3.0f, 0.5f, p.z * 3.0f), 91) + 0.022f * gn(V(p.x * 17.0f, p.y * 3.0f, p.z * 17.0f), 92)); }
#define LAST_COAT(p, n, c) { const float lode = LODE(p), t = tide(p), sp = step01(0.02f, -0.10f, (p).y + 0.03f * gn((p) * 9.0f, 93)), g = step01(-0.10f, 0.30f, gn((p) * V(5.0f, 2.0f, 5.0f), 94)); \
	c.alb = mix(c.alb, V(0.60f, 0.60f, 0.58f) * mix(1.0f, 0.5f, cave), 0.85f * lode * (1.0f - 0.6f * t)); \
	c.alb = mix(c.alb * mix(1.0f, 0.80f, sp), mix(c.alb * 0.36f, V(0.060f, 0.074f, 0.040f) * (1.0f + 0.7f * edge) * mix(1.0f, 0.4f, cave), 0.30f + 0.45f * g), t); \
	c.rough = mix(mix(c.rough, 0.62f, 0.5f * sp), mix(0.46f, 0.62f, g), t); c.damp = std::fmax(c.damp, std::fmax(0.55f * sp, 0.95f * t)); \
	if (AT.kind == 4 && AT.id == 3) { c.rough = std::fmax(c.rough, 0.80f); c.damp *= 0.6f; } }                       // 一大片平面正冲着光，再滑就反成一块白板了
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "stonework.hpp"
static float lie(v3 p) {
	switch (AT.id) {
	case 0: return 0.3f + (p.y - C2.y) + 0.35f * (p.x - C2.x); case 1: return lie3(p - C3); case 2: return p.y - 0.22f * p.x + 1.3f; case 3: { v3 e = in5(p); return 0.25f * e.y + 0.05f * e.x + 2.1f; } case 7: return lie8(p - C8) + 3.0f;
	default: return p.y + 0.2f * p.x + 1.7f * AT.id;
	}
}
static float walk(v3 p) {
	if (AT.kind == 3) return AT.id < 2 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f;
	if (AT.kind != 4) return -0.5f;
	auto over = [&](const plane& q, v3 e) { return dot(q.n, e) - q.d; };
	switch (AT.id) {
	case 0: return over(H2[8], p - C2); case 1: { float o = over(H3[8], p - C3); return p.x > C3.x + 0.24f && o < -0.05f ? std::fmin(o + 0.090f, 0.0f) : o; }
	case 2: { bool r = false; s4(p, &r); return over(H4[8], r ? other4(p - C4) : p - C4); }
	case 3: return over(H5[8], in5(p)); case 5: return over(H6[6], p - C6); case 6: return over(H7[6], p - C7); case 7: return over(H8[8], p - C8);
	}
	return -0.5f;
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) out[((size_t)k * ny + j) * nx + i] = filled(V(ox + i * h, oy + j * h, oz + k * h));
}
