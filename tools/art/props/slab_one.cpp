// 过沟的大石板：一整块三米多长的石板搁在两摞石头上，水从底下过。板子当中压裂了，往下沉了一点，后来的人在裂缝底下又摞了几块石头顶着，摞得有点歪。
// 谁做的：修路的人从山上揭下来的一张板，上沿还留着一排开石头打的錾眼。怎么坏的：车和脚压的，年头久了。
#include "core.hpp"
#define SAG 2.6f
#include "block.hpp"
#include "strand.hpp"
#define PLUG 0.06f
#define FLOOR_Y -0.95f
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -1.06f, -1.16f}, {4.04f, 0.16f, 1.62f}};
static const int VAR = 5;
static const float CELL = 0.0060f;
static const slab S[] = {
	{0.02f, 0.44f, -0.10f, 0.98f, 0.165f,  0.004f, 0.010f, 0.008f,  0.00f, 0.02f},
	{3.68f, 3.99f, -0.14f, 1.02f, 0.150f,  0.000f, 0.012f, 0.008f, -0.02f, 0.00f},
	{0.36f, 0.62f, -1.02f, -0.15f, 0.150f, -0.006f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const block BLOCK[] = {
	{V(2.065f, -0.108f, 0.010f), V(1.600f, 0.122f, 1.010f), 0.010f, 0.036f, 0.0f, 81, 0.34f, 2, 0, 1.00f, 0.020f, 0.07f, 0.030f, 0.36f},             // 大石板
	// 左边那一摞
	{V(0.700f, -0.325f, 0.300f), V(0.330f, 0.085f, 0.720f),  0.040f, 0.010f, 0.030f,  82, 0.60f, 1, 0, 0.62f, 0, 0.05f, 0.024f, 0},
	{V(0.620f, -0.500f, 0.340f), V(0.360f, 0.088f, 0.780f), -0.050f, 0.020f, -0.040f, 83, 0.70f, 2, 0, 0.54f, 0, 0.05f, 0.024f, 0},
	{V(0.690f, -0.690f, 0.330f), V(0.390f, 0.100f, 0.860f),  0.030f, 0.030f, 0.020f,  84, 0.75f, 1, 0, 0.46f, 0, 0.06f, 0.020f, 0},
	{V(0.640f, -0.890f, 0.380f), V(0.480f, 0.105f, 0.960f), -0.040f, 0.030f, -0.020f, 85, 0.80f, 1, 0, 0.42f, 0, 0.06f, 0.020f, 0},
	// 右边那一摞：两大块，中间垫着片石
	{V(3.420f, -0.400f, 0.280f), V(0.350f, 0.150f, 0.740f), -0.060f, 0.010f, 0.050f,  86, 0.75f, 2, 0, 0.58f, 0, 0.06f, 0.024f, 0},
	{V(3.330f, -0.585f, 0.420f), V(0.210f, 0.036f, 0.500f),  0.120f, 0.0f, -0.060f,   87, 0.70f, 1, 0, 0.50f, 0, 0.03f, 0, 0},
	{V(3.460f, -0.790f, 0.360f), V(0.440f, 0.165f, 0.900f),  0.050f, 0.030f, 0.030f,  88, 0.85f, 2, 0, 0.45f, 0, 0.06f, 0.020f, 0},
	// 裂缝底下后来摞的：小块，歪的
	{V(2.560f, -0.292f, 0.560f), V(0.200f, 0.046f, 0.270f),  0.350f, 0.020f, 0.060f,  91, 0.55f, 1, 0, 0.72f, 0, 0, 0, 0},
	{V(2.500f, -0.392f, 0.590f), V(0.165f, 0.054f, 0.210f), -0.200f, 0.0f, -0.070f,   92, 0.70f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(2.580f, -0.515f, 0.560f), V(0.230f, 0.068f, 0.250f),  0.150f, 0.030f, 0.040f,  93, 0.65f, 2, 0, 0.66f, 0, 0, 0.016f, 0},
	{V(2.520f, -0.660f, 0.600f), V(0.190f, 0.076f, 0.230f), -0.450f, 0.020f, -0.030f, 94, 0.80f, 1, 0, 0.55f, 0, 0, 0, 0},
	{V(2.560f, -0.850f, 0.580f), V(0.270f, 0.120f, 0.300f),  0.250f, 0.040f, 0.050f,  95, 0.85f, 2, 0, 0.50f, 0, 0, 0.016f, 0},
	// 沟里的
	{V(1.400f, -0.930f, 0.900f), V(0.170f, 0.090f, 0.130f),  0.700f, 0.100f, 0.200f,  96, 0.80f, 2, 0, 0.60f, 0, 0, 0, 0},
	{V(1.860f, -0.970f, 0.350f), V(0.120f, 0.080f, 0.100f), -0.300f, 0.0f, 0.150f,    97, 0.85f, 1, 0, 0.50f, 0, 0, 0, 0},
	{V(3.020f, -0.960f, 1.080f), V(0.110f, 0.070f, 0.090f),  0.400f, 0.100f, -0.200f, 98, 0.85f, 1, 0, 0.60f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static float dig(v3) { return 0.0f; }
// 沟：两边的土让石头挡着，中间空的
static float cut(v3 p) {
	float w = 0.030f * gn(V(0.4f, p.y * 4.0f, p.z * 2.3f), 481) + 0.014f * gn(V(0.4f, p.y * 11.0f, p.z * 9.0f), 482);
	float l = 0.74f - 0.10f * (p.y + 0.25f) + w - p.x, r = p.x - 3.36f - 0.10f * (p.y + 0.25f) + w;
	return std::fmax(std::fmax(l, r), p.y + 0.12f);
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
// 錾眼：开石头的时候沿着一条线从上往下打几个眼，塞楔子撑开，石头顺着裂了，朝镜头的边上留着半圆的竖槽。就剩三道，一长两短，隔得远近不一；别的连着崩掉的那几片一起没了
struct drill { float x, deep, r; };
static const drill DRILL[] = {{-1.020f, 0.150f, 0.0195f}, {-0.665f, 0.058f, 0.0165f}, {-0.105f, 0.102f, 0.0180f}};
static float carve(v3 p, float d) {
	if (std::fabs(d) > 0.05f || p.z < 0.70f) return d;
	v3 e = to_block(p, BLOCK[0], LAID[0]);
	if (std::fabs(e.y) > 0.16f || e.x < -1.15f || e.x > 0.10f || e.z < 0.80f) return d;
	const float v = BLOCK[0].half.y - e.y;
	for (const drill& k : DRILL) {
		float u = e.x - k.x - 0.05f * v;
		if (std::fabs(u) > k.r + 0.004f) continue;
		return d + std::sqrt(std::fmax(k.r * k.r - u * u, 0.0f)) * (0.85f + 0.35f * gn(V(e.x * 9.0f, e.y * 14.0f, 0.5f), 494)) * step01(k.deep, k.deep - 0.018f, v) * step01(0.895f, 0.950f, e.z);
	}
	return d;
}
#define CARVE(p, d) carve(p, d)
// 正面的水只从几处下来：雨水照算是一条挨一条往下淌的，冲出来的沟、淌出来的黑道一样宽、一样远，像搓衣板。别处的水收掉，只留三道墨痕边上的，再加右头一小片
static const float RUNS[][2] = {{1.045f, 0.058f}, {1.960f, 0.036f}, {3.300f, 0.040f}, {3.720f, 0.090f}};
static float runs(v3 p) {
	if (p.z < 0.78f || p.y < -0.30f || p.y > -0.004f) return 1.0f;
	float k = 0.0f;
	for (const float* r : RUNS) k = std::fmax(k, bell(p.x - r[0] - 0.03f * gn(V(p.y * 5.0f, 0.5f, r[0] * 7.0f), 223), r[1]));
	return 0.05f + 0.95f * k;
}
#define SPARE(p) runs(p)
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) {
	float w = hand(p.x);
	return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w);
}
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.55f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.95f)
static const float LOW = 0.07f;
// 正面的水痕一共四道：最左一道长的顺着錾眼到底，当中一道只到一半，裂缝里一道，右头一道细的。别的地方只留一点淡的，深浅成片，不排队
static const inkline INK[] = {{1, 1.045f, 0.034f, 0.01f, -0.24f, 1}, {1, 1.960f, 0.020f, 0.01f, -0.130f, 2}, {1, 3.300f, 0.022f, 0.0f, -0.21f, 3}};
#define HANG(p) ((p).z > 0.80f && (p).y > -0.27f ? 0.22f * gn(V((p).x * 21.0f, (p).y * 1.7f, (p).z * 21.0f), 221) + 0.34f * gn(V((p).x * 2.6f, (p).y * 2.2f, 0.5f), 222) - 0.10f : gn(V((p).x * 21.0f, (p).y * 1.7f, (p).z * 21.0f), 221))
#define FLOWN(p, f) ((f) * runs(p))
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 1 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y; }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), p.x < 0.35f || p.x > 3.75f ? -0.25f - 0.154f * (p.z + 1.1f) - p.y : -1.0f);
	}
}
