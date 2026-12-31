// 泥把石板一块块带开了：早先这儿是一段铺得好好的缓石阶，底下的坡是软的，年年往下淌一点，石板浮在泥上跟着走，如今一块朝东一块朝西，当中张着的全是泥。四米升一米。
// 谁做的：石板是人铺的，散是泥散的。怎么坏的：没有塌，没有断，就是慢慢走开了；泥从高的那头拱过来，在每块石板的上坡那边堆一道，把边盖住一点，下坡那边空出一条缝。
// 影子：一条缓坡，上头七八块板子各歪各的，一块翘着头，两块已经从路沿滑出去半截，斜挂在外头。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) (step01(0.37f, 0.47f, x) * step01(3.74f, 3.66f, x))
#define PLUG 0.0f
#define GULLY 0.8f
#define NICKS 90
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
#define SOIL_STONES 0.25f
static const float LEN = 4.0f, RISE = 1.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 1.36f, 1.80f}};
static const int VAR = 152;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.50f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static inline float slope(float x) { return clampf((x - R0) / (R1 - R0), 0.0f, 1.0f) * RISE; }
// 漂着的石板：正中左右、里外，半宽、半长，转、左右歪、前后倒，比泥高多少
struct raft { float x, z, hx, hz, yaw, roll, pitch, up; };
static const raft R[] = {
	{0.840f,  0.290f, 0.285f, 0.560f,  0.200f, 0.030f,  0.030f, 0.040f},          // 躺平的，当一级台阶
	{1.370f, -0.100f, 0.235f, 0.500f, -0.330f, 0.430f,  0.010f, 0.070f},          // 翘头的：上坡那边叫泥拱起来了
	{1.880f,  0.400f, 0.300f, 0.480f,  0.160f, 0.110f,  0.060f, 0.060f},
	{2.370f, -0.040f, 0.250f, 0.600f, -0.200f, 0.490f, -0.040f, 0.060f},
	{2.850f,  0.420f, 0.260f, 0.440f,  0.460f, 0.190f,  0.050f, 0.045f},
	{3.320f, -0.020f, 0.250f, 0.560f, -0.100f, 0.370f,  0.010f, 0.040f},
	{0.980f, -0.800f, 0.260f, 0.230f, -0.500f, 0.180f, -0.060f, 0.020f},          // 靠里的几块，埋得深些
	{1.860f, -0.720f, 0.310f, 0.270f,  0.260f, 0.300f, -0.030f, 0.030f},
	{2.860f, -0.760f, 0.240f, 0.260f, -0.240f, 0.200f,  0.020f, 0.020f},
	{1.190f,  1.190f, 0.280f, 0.235f,  0.380f, -0.340f, 0.700f, -0.420f},         // 滑出路沿、掉到坡脚的两块，歪着，半截埋在泥里
	{2.600f,  1.210f, 0.230f, 0.270f,  0.620f, 0.560f,  0.560f, -0.440f},
};
static const int NR = 11, TREAD = 6;
static std::vector<block> make() {
	std::vector<block> q; int id = 15200;
	for (int i = 0; i < NR; i++) {
		const raft& r = R[i]; const float h = 0.072f + 0.018f * rnd1(i, 15201);
		q.push_back({V(r.x, slope(r.x) + r.up - h, r.z), V(r.hx, h, r.hz), r.yaw, r.pitch, r.roll, id++, 0.32f + 0.20f * rnd1(i, 15202), 1 + i % 3, 0, (i < TREAD ? 0.94f : 0.78f) + 0.16f * rnd1(i, 15203), i < TREAD ? 0.018f : 0.0f, i == 0 || i == 4 || i == 9 ? 0.040f : 0.0f, 0.011f, i == 3 ? 0.30f : 0.0f});
	}
	// 早先垫在石板底下的碎石，泥一走，零零碎碎从坡面上露出来
	for (int i = 0; i < 34; i++) {
		const float x = 0.55f + 3.05f * rnd1(i, 15211), z = -0.95f + 2.35f * rnd1(i, 15212), r = 0.026f + 0.058f * std::pow(rnd1(i, 15213), 1.7f); bool on = false; for (int k = 0; k < NR; k++) on = on || (std::fabs(x - R[k].x) < R[k].hx + 0.05f && std::fabs(z - R[k].z) < R[k].hz + 0.05f); if (on && z < 1.0f) continue;
		q.push_back({V(x, slope(x) - (z > 1.0f ? 0.36f + 0.9f * (z - 1.0f) : 0.010f), z), V(r * (1.1f + 0.5f * rnd1(i, 15214)), r * (0.55f + 0.3f * rnd1(i, 15215)), r), 3.0f * rnd1(i, 15216), 0.4f * (rnd1(i, 15217) - 0.5f), 0.4f * (rnd1(i, 15218) - 0.5f), id++, 0.86f, 1, 0, 0.62f + 0.24f * rnd1(i, 15219), 0, 0, 0, 0});
	}
	// 上头一小段还没散的垫层，从右头的坡脸上露着
	for (int i = 0; i < 5; i++) { const float x = 3.02f + 0.17f * i, w = 0.10f + 0.03f * rnd1(i, 15221); q.push_back({V(x, slope(x) - 0.235f - 0.02f * rnd1(i, 15222), 0.86f), V(w, 0.050f, 0.150f), 0.10f * (rnd1(i, 15223) - 0.5f), 0, 0.20f + 0.10f * (rnd1(i, 15224) - 0.5f), id++, 0.60f, 1, 0, 0.56f + 0.16f * rnd1(i, 15225), 0, 0, 0.010f, 0}); }
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// 泥面：一道一道往下拱的弯弓，碰上石板就堆起来。石板上坡那边让泥盖住两指，下坡那边空一条缝
static float silt_y(float x, float z) {
	float y = 0.030f * gn(V(x * 1.1f, 0.5f, z * 0.8f), 15231) + 0.014f * gn(V(x * 3.0f, 0.5f, z * 2.2f), 15232);
	const float bow = x + 0.30f * sqr(z - 0.10f) + 0.06f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 15233), f = bow / 0.27f + 0.5f * gn(V(x * 0.9f, 0.5f, z * 0.5f), 15234), g = f - std::floor(f);
	y += 0.017f * (g < 0.72f ? g / 0.72f : (1.0f - g) / 0.28f) * step01(-0.35f, 0.25f, gn(V(x * 1.4f, 7.5f, z * 1.1f), 15235)) - 0.008f;          // 往下拱的泥，前脸陡、后头缓
	for (int i = 0; i < 9; i++) {
		const raft& r = R[i]; const float dx = x - r.x, dz = z - r.z, c = std::cos(r.yaw), s = std::sin(r.yaw), ex = c * dx + s * dz, ez = -s * dx + c * dz, out = std::fmax(std::fabs(ex) - r.hx, std::fabs(ez) - r.hz) + 0.022f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 15236);
		if (out > 0.22f) continue;
		const float up = step01(-0.6f, 0.6f, ex / r.hx), low = 1.0f - up, plane_ = r.up + (r.roll - RISE / (R1 - R0)) * dx;
		y = mix(y, mix(-0.060f, plane_ + 0.012f + 0.012f * gn(V(z * 3.0f, i * 2.3f, 0.5f), 15237), step01(r.hx - 0.085f, r.hx - 0.015f, ex)), step01(0.020f, -0.020f, out));
		y += step01(0.0f, 0.03f, out) * (0.090f * up * bell(out - 0.050f, 0.075f) - 0.034f * low * bell(out - 0.030f, 0.040f) + 0.012f * bell(out - 0.10f, 0.05f));
	}
	return y;
}
static float mud_top(v3 p) { return silt_y(p.x, p.z) + 0.007f * gn(V(p.x * 6.0f, 0.5f, p.z * 6.0f), 15241) + 0.004f * gn(V(p.x * 14.0f, 0.5f, p.z * 14.0f), 15242) - 0.17f * sqr(step01(0.62f, 1.12f, p.z + 0.10f * gn(V(p.x * 2.2f, 0.5f, 0.5f), 15243))); }
static float mud_lean(v3 p, float y) {
	const float t0 = std::fmax(std::fmax(bell(p.x - 0.92f, 0.20f), 0.8f * bell(p.x - 1.66f, 0.26f)), std::fmax(bell(p.x - 2.36f, 0.22f), 0.7f * bell(p.x - 3.10f, 0.20f))), hang = -0.20f - 0.16f * t0 + 0.05f * gn(V(p.x * 3.4f, 0.5f, 0.5f), 15247);          // 舌头伸到哪儿
	const float mine = 0.890f + (0.06f + 0.20f * t0) * step01(-0.02f, -0.12f, y) * step01(hang - 0.05f, hang + 0.03f, y) + 0.09f * step01(-0.10f, -0.40f, y) + 0.34f * sqr(step01(-0.26f, -0.78f, y)) + 0.070f * gn(V(p.x * 2.2f + 0.8f * p.y, p.y * 1.2f, 0.5f), 15244) + 0.034f * gn(V(p.x * 6.0f, p.y * 6.0f, 0.5f), 15245) - 0.05f * bell(y + 0.30f, 0.09f) * step01(-0.2f, 0.3f, gn(V(p.x * 1.8f, 0.5f, 2.5f), 15246));
	const float road = 0.50f + 0.17f * step01(-0.17f, -0.34f, y) + 0.60f * sqr(step01(-0.32f, -0.72f, y));
	return mix(road, mine, step01(0.40f, 0.90f, p.x) * step01(3.72f, 3.24f, p.x));
}
static float crumbs(v3) { return 9.0f; }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.10f, 0.46f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.70f, 0.026f, 0.60f, 0.16f, 1}, {1, 3.20f, 0.022f, 0.96f, 0.56f, 2}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < 9 ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f) - p.y);
	}
}
