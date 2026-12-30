// 石板路走着走着没了：左头还是石板路，石板越来越稀、越陷越深，末了只剩几块单放着垫脚的，右头就是泥路。
// 谁做的：铺到这儿料用完了，后来的人捡剩下的一块一块往前垫。怎么坏的：底下是软土，年年往外滑；有一回路肩连着一块石板整个滑下去，摊成一舌泥，石板歪在上头。
// 滑下去的那块朝右倾着，路肩缺着的那一弯把光放进来，正照在它身上。
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#define DIRT(x) step01(0.80f, 2.00f, x)
#define PLUG 0.03f
#define GULLY 1.3f
#define SOIL_STONES 0.0f
#define MELT 1
#define MUD_EDGE(x) std::fmax(0.0f, 0.29f - 0.30f * std::pow(std::fabs((x) - 2.42f) / 0.72f, 2.6f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {1.30f, 0.030f, 0.03f, 0.070f}, {1.44f, -0.035f, -0.03f, 0.150f}, {1.575f, 0.100f, 0.01f, 0.060f}, {1.72f, 0.020f, 0.02f, 0.110f}, \
	{1.95f, -0.045f, 0.00f, 0.125f}, {2.07f, 0.085f, 0.00f, 0.125f}, {2.26f, 0.015f, 0.00f, 0.125f}, {2.41f, -0.030f, 0.00f, 0.125f}, {2.56f, 0.105f, 0.00f, 0.125f}, {2.80f, 0.030f, 0.00f, 0.125f}, {2.92f, -0.050f, 0.00f, 0.125f}, \
	{3.05f, -0.030f, -0.01f, 0.120f}, {3.155f, 0.125f, 0.00f, 0.045f}, {3.36f, 0.050f, 0.03f, 0.085f}, {3.43f, -0.062f, -0.06f, 0.175f}, {3.60f, 0.035f, 0.03f, 0.080f}, {3.67f, 0.095f, 0.01f, 0.055f}, {3.82f, 0.000f, 0.00f, 0.125f}}
#define MUD_RUT(x) step01(2.00f, 3.10f, x)
#define MUD_LOW(x) (0.020f * bell((x) - 2.80f, 0.55f))
#define SPARE(p) ((p).x > 1.5f && (p).x < 3.1f && (p).z > 0.75f ? 0.45f : step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 0.15f, 1.72f}};
static const int VAR = 7;
static const float CELL = 0.0061f;
static const slab S[] = {
	{0.02f, 0.68f, -0.10f, 1.00f, 0.160f,  0.004f,  0.018f, -0.008f,  0.00f,  0.05f},
	{0.74f, 1.40f, -0.06f, 0.96f, 0.140f, -0.020f,  0.040f, -0.030f,  0.05f, -0.04f},
	{0.36f, 1.12f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.010f,  0.03f,  0.05f},
	{1.18f, 1.76f, -0.94f, -0.24f, 0.140f, -0.028f, 0.050f, -0.045f,  0.05f, -0.06f},
	{3.56f, 4.32f, -1.00f, -0.18f, 0.150f, -0.006f, 0.006f, -0.004f,  0.00f,  0.03f},
};
static const int N = 5, FRONT = 2;
static const block BLOCK[] = {
	{V(1.790f, -0.075f, 0.170f), V(0.290f, 0.072f, 0.330f),  0.140f,  0.050f, -0.050f, 401, 0.34f, 2, 0, 0.98f, 0.010f, 0.08f, 0.020f, 0},          // 陷下去、往右歪的最后一块
	{V(2.560f, -0.034f, -0.020f), V(0.225f, 0.058f, 0.235f), -0.300f, 0.030f, -0.020f, 402, 0.42f, 1, 0, 0.94f, 0.008f, 0.07f, 0.014f, 0},          // 单放着垫脚的三块
	{V(3.130f, -0.030f, 0.090f), V(0.190f, 0.055f, 0.200f),  0.450f,  0.045f, -0.035f, 403, 0.50f, 2, 0, 0.88f, 0.006f, 0.08f, 0.014f, 0},
	{V(3.560f, -0.040f, 0.000f), V(0.140f, 0.050f, 0.165f), -0.150f, 0.030f, 0.045f,  404, 0.55f, 1, 0, 0.84f, 0.0f, 0.0f, 0.012f, 0},
	{V(2.460f, -0.330f, 1.235f), V(0.345f, 0.062f, 0.265f),  0.240f,  0.190f, -0.270f, 405, 0.32f, 2, 0, 1.00f, 0.012f, 0.11f, 0.024f, 0},          // 滑下去的那块
	// 路基的石头，越往右越没有
	{V(0.860f, -0.300f, 0.735f), V(0.200f, 0.105f, 0.190f),  0.120f,  0.040f, 0.060f,  411, 0.85f, 2, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(1.300f, -0.330f, 0.770f), V(0.150f, 0.120f, 0.170f), -0.200f,  0.080f, -0.080f, 412, 0.90f, 1, 0, 0.46f, 0, 0, 0, 0},
	{V(1.060f, -0.520f, 0.920f), V(0.210f, 0.085f, 0.170f),  0.050f,  0.100f, 0.040f,  413, 0.88f, 2, 0, 0.48f, 0, 0, 0, 0},
	{V(1.600f, -0.560f, 1.090f), V(0.130f, 0.080f, 0.110f),  0.600f,  0.200f, -0.300f, 414, 0.88f, 1, 0, 0.56f, 0, 0, 0, 0},
	// 泥舌头带下来的
	{V(2.980f, -0.530f, 1.420f), V(0.105f, 0.066f, 0.085f), -0.400f,  0.200f, 0.250f,  421, 0.88f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(2.020f, -0.470f, 1.330f), V(0.080f, 0.050f, 0.065f),  0.900f,  0.100f, 0.200f,  422, 0.90f, 1, 0, 0.72f, 0, 0, 0, 0},
	{V(3.140f, -0.610f, 1.300f), V(0.060f, 0.040f, 0.050f),  0.300f,  0.100f, -0.100f, 423, 0.90f, 1, 0, 0.60f, 0, 0, 0, 0},
	{V(3.500f, -0.330f, 0.940f), V(0.060f, 0.038f, 0.050f),  0.500f,  0.000f, 0.120f,  424, 0.90f, 1, 0, 0.62f, 0, 0, 0, 0},
	// 沿口里露着的石子
	{V(1.545f, -0.105f, 0.975f), V(0.044f, 0.030f, 0.038f),  0.300f,  0.150f, -0.180f, 431, 0.90f, 1, 0, 0.88f, 0, 0, 0, 0},
	{V(1.690f, -0.165f, 0.930f), V(0.060f, 0.040f, 0.050f), -0.500f,  0.100f, 0.150f,  432, 0.88f, 2, 0, 0.78f, 0, 0, 0, 0},
	{V(3.130f, -0.110f, 0.985f), V(0.050f, 0.034f, 0.042f),  0.800f,  0.200f, 0.050f,  433, 0.90f, 1, 0, 0.84f, 0, 0, 0, 0},
	{V(3.265f, -0.185f, 0.920f), V(0.066f, 0.042f, 0.056f),  0.150f,  0.080f, -0.200f, 434, 0.86f, 2, 0, 0.74f, 0, 0, 0, 0},
	{V(3.395f, -0.120f, 1.000f), V(0.034f, 0.024f, 0.030f), -0.300f,  0.150f, 0.200f,  435, 0.90f, 1, 0, 0.92f, 0, 0, 0, 0},
	{V(3.760f, -0.140f, 0.970f), V(0.046f, 0.032f, 0.038f),  0.600f,  0.100f, 0.100f,  436, 0.90f, 1, 0, 0.84f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static const v3 A1[] = {V(1.86f, -0.095f, 0.60f), V(2.06f, -0.130f, 0.76f), V(2.14f, -0.230f, 0.86f), V(2.22f, -0.350f, 0.93f), V(2.18f, -0.460f, 1.02f)};
static const v3 A2[] = {V(3.02f, -0.090f, 0.78f), V(2.90f, -0.150f, 0.92f), V(2.93f, -0.270f, 1.00f), V(2.87f, -0.390f, 1.04f), V(2.90f, -0.480f, 1.10f)};
static const v3 A3[] = {V(2.44f, -0.100f, 0.58f), V(2.52f, -0.170f, 0.72f), V(2.48f, -0.260f, 0.80f), V(2.52f, -0.330f, 0.86f)};
// 沿口断开的地方垂着的须根
static const v3 H1[] = {V(1.500f, -0.110f, 1.010f), V(1.492f, -0.205f, 1.055f), V(1.516f, -0.300f, 1.050f), V(1.500f, -0.395f, 1.070f)};
static const v3 H2[] = {V(1.452f, -0.120f, 1.000f), V(1.440f, -0.190f, 1.040f), V(1.458f, -0.260f, 1.045f)};
static const v3 H3[] = {V(3.475f, -0.110f, 1.040f), V(3.466f, -0.215f, 1.085f), V(3.490f, -0.320f, 1.080f), V(3.472f, -0.440f, 1.095f)};
static const v3 H4[] = {V(3.540f, -0.120f, 1.040f), V(3.556f, -0.200f, 1.080f), V(3.540f, -0.290f, 1.085f), V(3.560f, -0.350f, 1.095f)};
static const v3 H5[] = {V(3.512f, -0.120f, 1.045f), V(3.520f, -0.180f, 1.090f), V(3.508f, -0.240f, 1.095f)};
static const v3 H6[] = {V(3.085f, -0.110f, 1.000f), V(3.076f, -0.180f, 1.040f), V(3.094f, -0.250f, 1.045f)};
static const strand STRAND[] = {{A1, 5, 0.019f, 0.009f, 10, 1}, {A2, 5, 0.017f, 0.009f, 10, 2}, {A3, 4, 0.012f, 0.008f, 10, 3}, {H1, 4, 0.0100f, 0.0072f, 10, 4}, {H2, 3, 0.0088f, 0.0070f, 10, 5}, {H3, 4, 0.0105f, 0.0072f, 10, 6}, {H4, 4, 0.0095f, 0.0070f, 10, 7}, {H5, 3, 0.0088f, 0.0070f, 10, 8}, {H6, 3, 0.0090f, 0.0070f, 10, 9}};
static const bool STRUNG = (string_up(STRAND, 9, 0.40f), true);
static float dig(v3) { return 0.0f; }
// 滑坡留下的一弯：朝镜头敞着，左头那一截壁朝右，照得亮
static float scar(v3 p) {
	float x = p.x - 2.42f, bow = 0.66f + 0.30f * std::pow(std::fabs(x) / 0.72f, 2.6f) + 0.045f * gn(V(p.x * 2.6f, p.y * 1.5f, 0.5f), 771) + 0.018f * facets(p, 0.12f, 772);      // 弯口在哪儿
	float in = bow + 0.42f * std::fmin(p.y + 0.06f, 0.0f) * -1.0f - 0.060f * bell(p.y + 0.20f, 0.07f) + 0.045f * step01(-0.13f, -0.09f, p.y);                      // 往下往外斜，草皮探着
	return (in - p.z) * 0.80f;
}
static float cut(v3 p) { return p.x < 1.4f || p.x > 3.4f || p.z < 0.45f ? 9.0f : scar(p); }
// 滑下来的那一舌泥：上头平，边上鼓着，一道一道横着的裂口
static float tongue(v3 p) {
	float x = p.x - 2.50f - 0.08f * gn(V(0.5f, 0.5f, p.z * 2.0f), 773), far = std::fmax(std::fabs(x) - 1.0f, 0.55f - p.z);
	if (far > 0.10f) return far;
	float reach = 1.50f - 0.40f * sqr(x / 0.80f) + 0.05f * gn(V(p.x * 3.0f, 0.5f, 0.5f), 774);
	float y = -0.315f - 0.20f * (p.z - 0.80f) - 0.10f * sqr(x / 0.70f) - 0.34f * sqr(step01(reach - 0.26f, reach + 0.10f, p.z)) + 0.030f * gn(p * V(3.0f, 0, 3.0f), 775) + 0.016f * gn(p * V(8.0f, 0, 8.0f), 776);
	y -= 0.040f * step01(0.045f, 0.0f, std::fabs(gn(V(p.x * 1.6f, 0.5f, p.z * 5.0f), 777))) * step01(0.75f, 0.95f, p.z);                                       // 拉开的裂口
	return std::fmax((p.y - y) * 0.80f, p.z - reach - 0.04f);
}
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) {
	on_cord o = cords(p); *k = 10; float d = o.d;
	if (p.x > 1.3f && p.x < 3.7f && p.y < 0.0f) { float t = tongue(p); if (t < d) { d = t; *k = 2; } }
	if (p.y < -0.32f && p.z > 0.8f) { float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } }
	return d;
}
#include "way.hpp"
#include "dirt.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }                           // 左头是石板路、右头是泥路，不能拿左头去接右头；右头的断面在 mud.hpp 里定死了，雨在那儿不冲
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.24f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3 p, float d, int) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "dirtskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 5 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : (AT.kind == 2 ? p.y - mix(0.0f, mud_top(p), DIRT(p.x)) : p.y); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), -0.25f - 0.154f * (p.z + 1.1f) - p.y);
	}
}
