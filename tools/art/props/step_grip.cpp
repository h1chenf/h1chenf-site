// 让树根抱住的石阶：坡后头一棵老树，两条大根从踏步的墙角里横着爬出来，翻过石头沿子，贴着朝镜头那面往左下淌，一路分岔，把砌石一块一块兜在怀里。四米升两米。
// 谁做的：石阶是修城的石匠一层一层砌的，根是后来的。怎么坏的：根一年比一年粗，第五级让它从底下顶起来，第六级往外挤出半拳，一块砌石整个拔了出来，悬在根的丫杈里。树早死了，根还没松手。
// 根梢都钻回土里去，没有一个尖是悬着的。
// 影子：台阶的线照旧是一级一级的，两处鼓着圆背；朝镜头那面是几条弯弯的粗根压在横平竖直的石缝上，一粗一细往左下收。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define GULLY 0.5f
#define PLUG 0.20f
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.78f}};
static const int VAR = 42;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.58f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const int NS = 11;
static std::vector<block> make() {
	std::vector<block> q; int id = 4600;
	for (int i = 0; i < NS; i++) {
		const float x0 = 0.400f + 0.300f * i, y = 0.186f + 0.1815f * i, w = 0.440f + 0.02f * (rnd1(i, 4501) - 0.5f);
		v3 at = V(x0 + w * 0.5f, y - 0.092f, 0.012f + 0.03f * (rnd1(i, 4502) - 0.5f)), half = V(w * 0.5f, 0.092f, 0.985f + 0.035f * (rnd1(i, 4503) - 0.5f));
		float yaw = 0.014f * (rnd1(i, 4504) - 0.5f), pitch = 0.024f + 0.010f * rnd1(i, 4505), roll = 0.012f * (rnd1(i, 4506) - 0.5f);
		if (i == 4) { at.y += 0.030f; roll = -0.055f; pitch = -0.020f; }                    // 让根从底下顶起来的
		if (i == 5) { at.z += 0.062f; at.x -= 0.014f; yaw = -0.040f; }                      // 往外挤出去的
		if (i == 2) { roll = -0.030f; at.y -= 0.010f; }
		q.push_back({at, half, yaw, pitch, roll, id++, 0.30f + 0.12f * rnd1(i, 4507), i % 3 == 0 ? 2 : 1, 0, 0.92f + 0.18f * rnd1(i, 4508), 0.024f, 0, 0.012f, i == 7 ? 0.22f : i == 4 ? -0.36f : 0.0f});
	}
	for (int row = 0; row < 12; row++) {
		const float y = 1.980f - 0.176f * row - 0.270f; float x = 0.10f + 0.30f * rnd1(row, 4511);
		for (int k = 0; k < 14; k++) {
			const int h = row * 40 + k; const float w = 0.27f + 0.36f * rnd1(h, 4512), cx = x + w * 0.5f; x += w + 0.008f;
			const float top = 0.186f + 0.1815f * std::floor((cx - 0.400f) / 0.300f) - 0.184f, deep = top - y;
			if (cx > 3.78f || cx < 0.42f || deep < 0.02f || deep > 0.74f) continue;
			if (std::hypot(cx - 2.40f, (y - 0.72f) * 1.6f) < 0.22f) continue;              // 拔出来的那块空下的窝
			if (rnd1(h, 4513) < 0.08f && deep > 0.2f) continue;
			q.push_back({V(cx, y, 0.784f + 0.036f * (rnd1(h, 4514) - 0.5f)), V(w * 0.5f - 0.004f, 0.084f, 0.175f), 0.030f * (rnd1(h, 4515) - 0.5f), 0.010f * (rnd1(h, 4516) - 0.5f), 0.020f * (rnd1(h, 4517) - 0.5f), id++, 0.42f + 0.28f * rnd1(h, 4518), rnd1(h, 4519) < 0.4f ? 2 : 1, 0, 0.54f + 0.24f * rnd1(h, 4520), 0, 0, 0.010f, 0});
		}
	}
	q.push_back({V(2.390f, 0.690f, 1.090f), V(0.150f, 0.084f, 0.120f), 0.320f, 0.160f, -0.260f, id++, 0.52f, 2, 0, 0.86f, 0, 0, 0.012f, 0});          // 拔出来的那块，根的丫杈托着
	q.push_back({V(1.380f, 0.030f, 1.330f), V(0.120f, 0.070f, 0.095f), 0.600f, 0.200f, -0.240f, id++, 0.86f, 2, 0, 0.66f, 0, 0, 0.012f, 0});
	q.push_back({V(2.800f, 0.330f, 1.300f), V(0.090f, 0.055f, 0.070f), -0.400f, 0.200f, 0.300f, id++, 0.88f, 1, 0, 0.64f, 0, 0, 0, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();

#include "roots.hpp"
static const v3 A1[] = {V(2.900f, 1.680f, -1.24f), V(2.790f, 1.560f, -0.70f), V(2.705f, 1.530f, -0.10f), V(2.690f, 1.520f, 0.50f), V(2.660f, 1.470f, 0.88f), V(2.590f, 1.300f, 1.055f), V(2.450f, 1.110f, 1.060f), V(2.230f, 0.950f, 1.040f), V(1.980f, 0.810f, 1.070f), V(1.720f, 0.590f, 1.050f), V(1.490f, 0.370f, 1.060f), V(1.220f, 0.190f, 1.100f), V(0.970f, -0.050f, 1.140f), V(0.800f, -0.215f, 1.130f), V(0.700f, -0.400f, 1.030f), V(0.660f, -0.560f, 0.860f)};
static const v3 A2[] = {V(3.480f, 2.030f, -1.24f), V(3.370f, 1.930f, -0.60f), V(3.305f, 1.895f, 0.00f), V(3.275f, 1.885f, 0.50f), V(3.250f, 1.835f, 0.86f), V(3.200f, 1.660f, 1.045f), V(3.070f, 1.430f, 1.050f), V(2.970f, 1.160f, 1.050f), V(2.890f, 0.880f, 1.080f), V(2.750f, 0.620f, 1.100f), V(2.610f, 0.360f, 1.170f), V(2.440f, 0.140f, 1.230f), V(2.340f, -0.090f, 1.080f)};
static const v3 F1[] = {V(2.330f, 1.010f, 1.045f), V(2.215f, 0.760f, 1.110f), V(2.120f, 0.530f, 1.080f), V(2.070f, 0.280f, 1.110f), V(1.910f, 0.040f, 1.170f), V(1.830f, -0.180f, 1.240f), V(1.710f, -0.360f, 1.080f)};
static const v3 F2[] = {V(3.130f, 1.530f, 1.045f), V(3.250f, 1.310f, 1.065f), V(3.350f, 1.140f, 1.040f), V(3.370f, 0.930f, 1.080f), V(3.470f, 0.770f, 1.120f), V(3.450f, 0.580f, 1.210f)};
static const v3 F3[] = {V(1.860f, 0.710f, 1.065f), V(1.720f, 0.690f, 1.095f), V(1.610f, 0.735f, 1.065f), V(1.555f, 0.800f, 0.960f), V(1.530f, 0.785f, 0.700f), V(1.500f, 0.770f, 0.320f), V(1.430f, 0.752f, 0.020f)};          // 一条细的翻回踏面上，贴着墙角往里钻
static const v3 F4[] = {V(1.300f, 0.240f, 1.090f), V(1.180f, 0.020f, 1.190f), V(1.220f, -0.180f, 1.230f), V(1.110f, -0.400f, 1.060f)};
static const v3 F5[] = {V(2.910f, 0.930f, 1.075f), V(2.720f, 0.990f, 1.045f), V(2.560f, 0.850f, 1.050f), V(2.400f, 0.590f, 1.150f), V(2.230f, 0.560f, 1.090f)};          // 从右边绕过来，托住拔出来的那块
static const v3 C1[] = {V(2.600f, 1.240f, 1.050f), V(2.400f, 1.225f, 0.990f), V(2.120f, 1.130f, 0.998f), V(1.900f, 1.020f, 0.985f), V(1.700f, 0.950f, 0.995f), V(1.560f, 0.860f, 0.990f)};
static const v3 C2[] = {V(1.560f, 0.440f, 1.070f), V(1.360f, 0.500f, 1.010f), V(1.180f, 0.420f, 0.990f), V(0.980f, 0.330f, 1.000f), V(0.820f, 0.200f, 0.990f)};
static const v3 C3[] = {V(3.020f, 1.300f, 1.060f), V(2.840f, 1.330f, 1.000f), V(2.740f, 1.210f, 0.995f), V(2.640f, 1.050f, 1.010f)};
static const v3 C4[] = {V(2.080f, 0.330f, 1.110f), V(2.200f, 0.150f, 1.150f), V(2.180f, -0.040f, 1.240f), V(2.060f, -0.200f, 1.340f)};
static const v3 H1[] = {V(1.920f, 0.760f, 1.140f), V(1.900f, 0.600f, 1.170f), V(1.935f, 0.450f, 1.160f), V(1.910f, 0.330f, 1.170f)}, H2[] = {V(2.700f, 0.560f, 1.160f), V(2.720f, 0.420f, 1.200f), V(2.690f, 0.290f, 1.210f)}, H3[] = {V(3.360f, 1.040f, 1.120f), V(3.340f, 0.900f, 1.150f), V(3.365f, 0.760f, 1.150f)}, H4[] = {V(1.050f, 0.040f, 1.190f), V(1.030f, -0.100f, 1.230f), V(1.055f, -0.240f, 1.240f)};
static const v3 B1[] = {V(2.560f, 1.260f, 1.120f), V(2.600f, 1.330f, 1.230f), V(2.590f, 1.340f, 1.310f)}, B2[] = {V(1.800f, 0.660f, 1.100f), V(1.760f, 0.700f, 1.190f), V(1.700f, 0.710f, 1.240f)};
static const root ROOT[] = {
	{A1, 16, 0.112f, 0.024f, 1, 41}, {A2, 13, 0.092f, 0.020f, 1, 42},
	{F1, 7, 0.064f, 0.015f, 1, 43}, {F2, 6, 0.050f, 0.013f, 1, 44}, {F3, 7, 0.038f, 0.011f, 1, 45}, {F4, 4, 0.044f, 0.013f, 1, 46}, {F5, 5, 0.040f, 0.014f, 1, 47},
	{C1, 6, 0.026f, 0.010f, 0, 48}, {C2, 5, 0.022f, 0.009f, 0, 49}, {C3, 4, 0.020f, 0.010f, 0, 50}, {C4, 4, 0.028f, 0.011f, 0, 51},
	{B1, 3, 0.036f, 0.024f, 2, 52}, {B2, 3, 0.026f, 0.018f, 2, 53},
	{H1, 4, 0.0110f, 0.0066f, 0, 54}, {H2, 3, 0.0095f, 0.0064f, 0, 55}, {H3, 3, 0.0100f, 0.0064f, 0, 56}, {H4, 3, 0.0095f, 0.0064f, 0, 57},
};
static const int NRT = sizeof(ROOT) / sizeof(ROOT[0]);
static const bool GROWN = grow(ROOT, NRT);
static float dig(v3 p) { return 0.10f * step01(-0.62f, -0.46f, p.y - (p.x - R0) / (R1 - R0) * RISE) + 0.14f * std::exp(-sqr((p.x - 2.40f) / 0.20f) - sqr((p.y - 0.72f) / 0.13f)); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { on_root o; float d = roots(p, &o); *k = 20;
	if (o.which >= 0 && d < 0.05f && o.which < 2 && p.z < 0.72f) d = smax(d, p.y - o.mid.y - 0.66f * o.r, 0.45f * o.r);              // 踩得着的那一段顶上磨平了
	return d; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.12f, 0.50f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.96f, 0.030f, 0.34f, -0.05f, 1}, {1, 3.52f, 0.026f, 1.96f, 1.50f, 2}, {1, 2.06f, 0.024f, 1.02f, 0.70f, 3}};
static float soil_near(v3 p) { return std::fmin(earth(p), blocks(BLOCK, p, nullptr, nullptr)); }
static float trodden(v3 p) { return bell(p.z - 0.12f, 0.50f); }
static float peeled(v3 p, const on_root& o) {                                         // 朝天、朝右的地方皮先掉；踩的地方全光了；背阴贴石头的还包着
	const float up = o.sa, v = 0.55f * gn(V(o.along * 1.9f, o.which * 2.3f, o.ca * 1.1f), 4551) + 0.25f * gn(V(o.along * 6.0f, o.which * 2.3f, o.ca * 2.6f), 4552) + 0.10f * gn(p * 24.0f, 4553);
	return step01(-0.04f, 0.05f, v + 0.34f * up - 0.10f + 0.75f * trodden(p) * step01(0.0f, 0.6f, up) - 0.35f * step01(0.09f, 0.0f, soil_near(p)));
}
static float extra_skin(v3 p, float d, int) { on_root o; roots(p, &o); if (o.which < 0) return d; RT = o; return root_skin(p, d); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) { on_root o; roots(p, &o); if (o.which < 0) return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; RT = o; return root_paint(p, n, flow, cave, edge); }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < NS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f), 0.30f) - p.y);
	}
}
