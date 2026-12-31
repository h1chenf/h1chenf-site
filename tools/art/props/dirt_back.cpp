// 泥路贰拾：泥路走着走着又接回石板路。左头还是两道车辙的烂泥，右头石板从泥里一块一块冒出来，先是歪的、沉的，末了才平。
// 谁做的：修到这儿的人从那边往这边铺，铺到料用完。怎么坏的：头一块石板年年叫车轮磕，磕掉一个角，翘着头；它跟前让轮子刨出一个坑，坑里汪着水。
// 影子：左半截泥沿松松垮垮，右半截石头沿又硬又直；当中一块石板翘着，前头那角塌进泥里，斜斜的一道硬边。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) step01(3.42f, 2.30f, x)
#define PLUG 0.03f
#define GULLY 1.2f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.76f, -1.16f}, {4.04f, 0.15f, 1.74f}};
static const int VAR = 86;
#define MUD_RUT(x) step01(2.70f, 1.60f, x)
#define MUD_LOW(x) (0.018f * bell((x) - 1.70f, 0.40f))
#define MUD_MORE(x, z, y) ((y) - 0.060f * bell((x) - 2.02f, 0.17f) * (bell((z) - 0.47f, 0.16f) + 0.8f * bell((z) + 0.40f, 0.15f)))                    // 头一块石板跟前叫轮子刨出来的坑
#define MUD_BITE(p, y) (0.085f * bell((p).x - 1.20f, 0.34f) * bell((y) + 0.36f, 0.13f) + 0.055f * bell((p).x - 2.10f, 0.26f) * bell((y) + 0.24f, 0.10f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.22f, -0.026f, -0.02f, 0.150f}, {0.47f, 0.036f, 0.02f, 0.080f}, {0.70f, -0.018f, 0.00f, 0.135f}, {0.92f, 0.062f, 0.03f, 0.060f}, {1.26f, 0.018f, 0.02f, 0.100f}, {1.47f, -0.030f, -0.03f, 0.160f}, {1.74f, 0.074f, 0.04f, 0.055f}, {2.10f, 0.030f, 0.02f, 0.090f}, {2.46f, 0.010f, 0.00f, 0.110f}, {2.80f, 0.000f, 0.00f, 0.120f}}
#define SPARE(p) ((p).x > 2.6f && (p).z > 0.75f ? 0.5f : step01(0.05f, 0.45f, (p).x))
static const slab S[] = {                                              // 右头这两块跟石板路的接头是死的，别动
	{3.335f, 3.990f, -0.130f, 1.010f, 0.150f, 0.001f, 0.010f, 0.004f, 0.05f, 0.00f},
	{2.860f, 3.500f, -1.020f, -0.180f, 0.145f, -0.012f, -0.030f, 0.020f, 0.03f, 0.02f},
	{3.560f, 4.320f, -1.000f, -0.180f, 0.150f, -0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 3, FRONT = 1;
static const block BLOCK[] = {
	{V(2.900f, -0.092f, 0.470f), V(0.355f, 0.072f, 0.470f),  0.070f,  0.045f, -0.062f, 9301, 0.34f, 2, 0, 0.98f, 0.010f, 0.07f, 0.020f, 0},             // 往泥里沉的一块
	{V(2.255f, -0.070f, 0.250f), V(0.270f, 0.068f, 0.330f), -0.160f,  0.030f, -0.100f, 9302, 0.42f, 3, 0, 0.96f, 0.008f, 0.12f, 0.022f, 0.10f},           // 头一块：左头翘着，磕掉一个角，当中裂了
	{V(2.420f, -0.076f, -0.620f), V(0.230f, 0.060f, 0.250f),  0.240f,  0.020f,  0.050f, 9303, 0.44f, 2, 0, 0.92f, 0.008f, 0.08f, 0.016f, 0},
	{V(1.700f, -0.060f, -0.080f), V(0.150f, 0.050f, 0.170f),  0.500f,  0.030f,  0.040f, 9304, 0.52f, 2, 0, 0.86f, 0.006f, 0.05f, 0.014f, 0},             // 再往左只剩一块垫脚的
	{V(1.930f, -0.118f, 0.560f), V(0.090f, 0.030f, 0.070f),  0.900f,  0.160f, -0.120f, 9305, 0.66f, 3, 0, 0.84f, 0, 0, 0.010f, 0},                       // 磕下来的那个角，还在坑里
	// 右头的路基：石板底下垫的石头，往左越来越少
	{V(3.640f, -0.300f, 0.800f), V(0.250f, 0.105f, 0.200f),  0.080f,  0.050f,  0.040f, 9311, 0.76f, 2, 0, 0.54f, 0, 0, 0.018f, 0},
	{V(3.160f, -0.320f, 0.780f), V(0.190f, 0.112f, 0.190f), -0.140f,  0.070f, -0.070f, 9312, 0.80f, 2, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(3.450f, -0.530f, 0.930f), V(0.260f, 0.095f, 0.190f),  0.060f,  0.090f,  0.030f, 9313, 0.80f, 2, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(2.760f, -0.390f, 0.830f), V(0.150f, 0.100f, 0.160f),  0.260f,  0.100f, -0.140f, 9314, 0.84f, 2, 0, 0.50f, 0, 0, 0, 0},
	{V(2.980f, -0.590f, 1.040f), V(0.170f, 0.080f, 0.140f), -0.300f,  0.140f,  0.120f, 9315, 0.84f, 1, 0, 0.52f, 0, 0, 0, 0},
	{V(3.860f, -0.560f, 0.960f), V(0.130f, 0.090f, 0.150f),  0.200f,  0.080f, -0.050f, 9316, 0.82f, 1, 0, 0.48f, 0, 0, 0, 0},
	{V(2.470f, -0.610f, 1.180f), V(0.120f, 0.066f, 0.100f),  0.700f,  0.160f,  0.200f, 9317, 0.86f, 2, 0, 0.60f, 0, 0, 0, 0},                           // 滚下来的
	{V(1.560f, -0.630f, 1.280f), V(0.085f, 0.050f, 0.066f), -0.500f,  0.100f, -0.140f, 9318, 0.88f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(0.640f, -0.290f, 0.920f), V(0.070f, 0.044f, 0.056f),  0.300f,  0.080f,  0.090f, 9319, 0.88f, 2, 0, 0.62f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) { *k = 2; return p.y < -0.32f && p.z > 0.8f && p.x < 2.7f ? fallen_mud(p) : 9.0f; }
#include "way.hpp"
#include "dirt.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }                           // 左头是泥路、右头是石板路，不能拿左头去接右头
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.24f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "dirtskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 4 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : (AT.kind == 2 ? p.y - mix(0.0f, mud_top(p), DIRT(p.x)) : p.y); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		const v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -0.25f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
