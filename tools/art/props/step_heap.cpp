// 乱石堆里爬上去的路：没有人修过。山上垮下来的大石头卡成一堆，一块压一块，缝里是空的、黑的；人挑着顶上平的那几块踩，隔着一条缝迈过去。四米升两米，七块。
// 谁做的：没人。哪几块踩得住，是走的人试出来的，踩得多的那几块顶上磨平了。怎么坏的：底下的小石头年年往外滚，有两块松了，歪着，后来的人在跟前塞了几块垫脚的。
// 影子：一高一低七个大疙瘩，高低、长短、歪法没有两个一样，当中一道一道黑口子直通到脚底下。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define PLUG 0.30f
#define GULLY 0.7f
#define NICKS 120
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.36f, 1.78f}};
static const int VAR = 151;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.50f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static inline float slope(float x) { return clampf((x - R0) / (R1 - R0), 0.0f, 1.0f) * RISE; }
static const int TREAD = 14;
static std::vector<block> make() {
	std::vector<block> q; int id = 15100;
	// 踩人的：正中左右、半宽、顶面多高、里外从哪儿到哪儿、多厚、左右歪、前后倒、转多少
	static const float M[TREAD][9] = {
		{0.760f, 0.335f, 0.225f, -0.260f, 1.200f, 0.250f,  0.070f,  0.070f, -0.16f},          // 靠外的七块：大的躺着，当中夹着立起来的小的
		{1.262f, 0.150f, 0.600f, -0.050f, 0.860f, 0.330f, -0.240f,  0.030f,  0.30f},
		{1.810f, 0.390f, 0.850f, -0.320f, 1.340f, 0.255f,  0.085f,  0.090f,  0.10f},
		{2.322f, 0.132f, 1.210f,  0.020f, 0.840f, 0.340f, -0.300f,  0.020f, -0.34f},
		{2.745f, 0.318f, 1.410f, -0.220f, 1.200f, 0.260f,  0.110f,  0.070f, -0.12f},
		{3.200f, 0.142f, 1.780f, -0.200f, 0.900f, 0.320f, -0.200f,  0.030f,  0.26f},
		{3.548f, 0.205f, 1.958f, -0.120f, 1.080f, 0.230f,  0.030f,  0.030f, -0.05f},
		{0.680f, 0.260f, 0.200f, -1.080f, -0.280f, 0.220f, -0.040f, -0.020f,  0.12f},          // 靠里的七块，缝跟外头的错开
		{1.110f, 0.225f, 0.470f, -1.060f, -0.170f, 0.250f,  0.080f,  0.030f, -0.15f},
		{1.570f, 0.270f, 0.735f, -1.080f, -0.330f, 0.230f, -0.050f,  0.020f,  0.10f},
		{2.040f, 0.235f, 1.050f, -1.070f, -0.100f, 0.260f,  0.050f, -0.030f,  0.04f},
		{2.480f, 0.240f, 1.300f, -1.080f, -0.240f, 0.240f, -0.090f,  0.040f, -0.12f},
		{2.930f, 0.255f, 1.590f, -1.060f, -0.270f, 0.240f,  0.050f,  0.020f,  0.16f},
		{3.400f, 0.270f, 1.900f, -1.080f, -0.150f, 0.250f, -0.030f,  0.020f, -0.08f},
	};
	for (int i = 0; i < TREAD; i++) {
		const float* m = M[i]; const bool out = i < 7;
		q.push_back({V(m[0], m[2] - m[5], 0.5f * (m[3] + m[4])), V(m[1], m[5], 0.5f * (m[4] - m[3])), m[8], m[7], m[6], id++, out ? 0.92f : 0.84f, out ? 2 + (i % 3 == 1) : 2, (rnd1(i, 15101) - 0.5f) * 0.5f, out ? 0.96f + 0.16f * rnd1(i, 15102) : 0.86f, 0.012f, out ? 0.05f * rnd1(i, 15103) : 0.0f, i % 2 ? 0.012f : 0.016f, i == 2 ? -0.34f : i == 4 ? 0.42f : 0.0f});
	}
	// 压在底下撑着的：靠外两排，大小不一，个个歪着，缝留着
	static const float U[][8] = {
		{0.500f, 0.170f, 0.140f, 0.98f, 0.20f, -0.30f,  0.20f,  0.10f}, {1.020f, 0.250f, 0.150f, 1.00f, 0.23f,  0.24f, -0.14f,  0.12f}, {1.480f, 0.180f, 0.120f, 1.06f, 0.18f, -0.40f,  0.26f,  0.16f}, {1.980f, 0.270f, 0.140f, 0.96f, 0.22f,  0.16f,  0.10f,  0.08f},
		{2.420f, 0.190f, 0.170f, 1.04f, 0.19f, -0.22f, -0.30f,  0.18f}, {2.900f, 0.240f, 0.130f, 1.02f, 0.21f,  0.34f,  0.16f,  0.10f}, {3.340f, 0.200f, 0.150f, 0.98f, 0.20f, -0.12f, -0.12f,  0.14f}, {3.720f, 0.170f, 0.110f, 0.92f, 0.17f,  0.26f,  0.10f,  0.06f}};
	for (int i = 0; i < 8; i++) { const float* u = U[i]; q.push_back({V(u[0], slope(u[0]) - 0.545f - 0.04f * rnd1(i, 15111), u[3]), V(1.14f * u[1], 1.12f * u[2], 1.10f * u[4]), u[5], u[7], 1.3f * u[6], id++, 0.95f, 2 + i % 2, 0.3f * (rnd1(i, 15112) - 0.5f), 0.60f + 0.16f * rnd1(i, 15113), 0, 0, 0.012f, 0}); }
	// 里头再垫一排，免得从缝里望进去是平的土
	for (int i = 0; i < 9; i++) { const float x = 0.62f + 0.36f * i + 0.10f * (rnd1(i, 15121) - 0.5f), r = 0.13f + 0.07f * rnd1(i, 15122); q.push_back({V(x, slope(x) - 0.470f - 0.10f * rnd1(i, 15123), 0.52f + 0.16f * rnd1(i, 15124)), V(r * 1.2f, r * 0.8f, r), 1.2f * (rnd1(i, 15125) - 0.5f), 0.3f * (rnd1(i, 15126) - 0.5f), 0.7f * (rnd1(i, 15127) - 0.5f), id++, 0.95f, 2, 0, 0.44f + 0.14f * rnd1(i, 15128), 0, 0, 0, 0}); }
	// 后来的人塞的垫脚石：够不着的那三处，一处两块
	static const float W[7][7] = {{1.085f, 0.340f, 0.420f, 0.095f, 0.060f, 0.150f, 0.10f}, {1.060f, 0.330f, 0.780f, 0.080f, 0.052f, 0.110f, -0.30f}, {2.085f, 0.935f, 0.380f, 0.090f, 0.066f, 0.140f, -0.12f}, {2.110f, 0.915f, 0.700f, 0.075f, 0.050f, 0.095f, 0.34f}, {2.995f, 1.510f, 0.330f, 0.085f, 0.062f, 0.150f, 0.06f}, {2.985f, 1.480f, 0.660f, 0.070f, 0.050f, 0.090f, -0.36f}, {0.470f, 0.030f, 0.560f, 0.100f, 0.050f, 0.170f, 0.10f}};
	for (int i = 0; i < 7; i++) q.push_back({V(W[i][0], W[i][1], W[i][2]), V(W[i][3], W[i][4], W[i][5]), W[i][6], 0.10f * (rnd1(i, 15131) - 0.5f), 0.24f * (rnd1(i, 15132) - 0.5f), id++, 0.80f, 1 + i % 2, 0, 0.78f + 0.16f * rnd1(i, 15133), 0, 0, 0, 0});
	// 滚到外头去的碎石
	for (int i = 0; i < 26; i++) { const float x = 0.45f + 3.2f * rnd1(i, 15141), r = 0.022f + 0.050f * std::pow(rnd1(i, 15142), 1.8f), z = 1.16f + 0.34f * rnd1(i, 15143); q.push_back({V(x, slope(x) - 0.60f - 0.10f * rnd1(i, 15144) + 0.02f, z), V(r * (1.1f + 0.5f * rnd1(i, 15145)), r * (0.6f + 0.3f * rnd1(i, 15146)), r), 3.0f * rnd1(i, 15147), 0.4f * (rnd1(i, 15148) - 0.5f), 0.4f * (rnd1(i, 15149) - 0.5f), id++, 0.9f, 1, 0, 0.56f + 0.2f * rnd1(i, 15150), 0, 0, 0, 0}); }
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3 p) { return 0.34f * step01(0.05f, -0.10f, p.y - slope(p.x)) * step01(-0.80f, -0.56f, p.y - slope(p.x)) - 0.10f * step01(-0.52f, -0.70f, p.y - slope(p.x)); }          // 石头缝里是空的，土缩在后头
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return 0.9f * bell(p.z - 0.16f, 0.40f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.56f, 0.026f, 0.80f, 0.36f, 1}, {1, 2.50f, 0.034f, 1.34f, 0.80f, 2}, {1, 3.36f, 0.022f, 1.86f, 1.40f, 3}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < TREAD ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.30f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
