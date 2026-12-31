// 半道上砸下来一块大石头，当中四五级压没了。后来的人搬不动它，左边垫两块石头爬上去，从它背上走过去，再接上原来的石阶。四米升两米。
// 谁做的：石阶是修路的人铺的，石头是崖上掉的，垫脚的是走路的人随手捡的，背上两个踏脚窝是谁凿的不知道。
// 怎么坏的：石头下来的时候左下角先着地，压碎了底下的石板，碎板子从它底下别出来，翘着；石头自己也震裂了，右边小半截往下错了两指。
// 影子：规规矩矩两级，忽然顶上来一整块有棱有角的大石头，顶是一面斜的平面；过了它又是规规矩矩四级。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define GULLY 0.7f
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.82f}};
static const int VAR = 40;
static const float CELL = 0.0066f;
static const slab S[] = {
	{0.02f, 0.44f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.56f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.70f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const block BLOCK[] = {
	// 原来的石阶：左边两级，第二级右头让大石头压下去了、压裂了；右边四级
	{V(0.625f, 0.080f, -0.010f), V(0.218f, 0.092f, 1.000f),  0.012f, 0.020f,  0.010f, 4301, 0.34f, 1, 0, 0.98f, 0.022f, 0.02f, 0.012f, 0},
	{V(0.960f, 0.228f, -0.030f), V(0.262f, 0.092f, 0.970f), -0.020f, 0.026f, -0.095f, 4302, 0.40f, 2, 0, 0.92f, 0.020f, 0.02f, 0.014f, 0.30f},
	{V(2.815f, 1.428f, -0.040f), V(0.225f, 0.092f, 0.960f),  0.018f, 0.018f,  0.022f, 4303, 0.42f, 3, 0, 1.02f, 0.020f, 0.03f, 0.012f, 0},
	{V(3.105f, 1.590f,  0.020f), V(0.220f, 0.090f, 1.000f), -0.014f, 0.024f, -0.008f, 4304, 0.34f, 1, 0, 0.94f, 0.022f, 0.02f, 0.010f, 0},
	{V(3.372f, 1.754f, -0.030f), V(0.216f, 0.092f, 0.975f),  0.010f, 0.016f,  0.012f, 4305, 0.38f, 2, 0, 1.00f, 0.022f, 0.02f, 0.014f, 0},
	{V(3.632f, 1.906f,  0.010f), V(0.206f, 0.090f, 1.010f), -0.012f, 0.022f, -0.006f, 4306, 0.32f, 1, 0, 0.96f, 0.018f, 0.02f, 0.010f, 0},
	// 后来垫的两块：一块方的，一块毛的
	{V(1.040f, 0.424f, 0.060f), V(0.172f, 0.100f, 0.400f), -0.090f, 0.014f,  0.030f, 4311, 0.56f, 2, 0, 0.88f, 0.012f, 0.02f, 0.010f, 0},
	{V(1.212f, 0.614f, -0.040f), V(0.146f, 0.094f, 0.340f),  0.120f, 0.012f, -0.050f, 4312, 0.74f, 2, 0, 0.80f, 0.012f, 0.02f, 0.012f, 0},
	{V(0.985f, 0.300f, 0.540f), V(0.075f, 0.040f, 0.095f),  0.500f, 0.050f,  0.060f, 4313, 0.88f, 1, 0, 0.62f, 0, 0, 0, 0},
	// 压碎了别出来的：左边一块斜着往下插，右边一块翘着，底下几块碎的
	{V(1.270f, 0.060f, 1.200f), V(0.330f, 0.068f, 0.250f),  0.340f, 0.240f, -0.440f, 4321, 0.44f, 3, 0, 0.98f, 0, 0.02f, 0.014f, 0},
	{V(2.900f, 0.900f, 1.120f), V(0.270f, 0.070f, 0.250f), -0.280f, 0.200f,  0.560f, 4322, 0.46f, 3, 0, 0.92f, 0, 0.02f, 0.014f, 0},
	{V(2.720f, 0.170f, 1.460f), V(0.210f, 0.110f, 0.160f),  0.500f, 0.260f, -0.460f, 4323, 0.92f, 3, 0, 0.72f, 0, 0, 0.016f, 0},
	{V(2.180f, -0.360f, 1.520f), V(0.165f, 0.062f, 0.130f), -0.300f, 0.180f, -0.180f, 4324, 0.80f, 2, 0, 0.66f, 0, 0, 0.012f, 0},
	{V(1.690f, -0.440f, 1.540f), V(0.095f, 0.058f, 0.074f),  0.800f, 0.100f,  0.140f, 4325, 0.90f, 2, 0, 0.62f, 0, 0, 0, 0},
	{V(3.180f, 0.560f, 1.420f), V(0.110f, 0.064f, 0.090f),  0.300f, 0.200f, -0.420f, 4326, 0.90f, 1, 0, 0.64f, 0, 0, 0, 0},
	// 石阶底下原先垒的毛石
	{V(0.640f, -0.160f, 0.730f), V(0.205f, 0.112f, 0.200f), 0.080f, 0.030f, 0.040f, 4331, 0.84f, 2, 0, 0.54f, 0, 0, 0.014f, 0},
	{V(1.030f, -0.030f, 0.690f), V(0.170f, 0.098f, 0.190f), -0.140f, 0.040f, -0.120f, 4332, 0.86f, 2, 0, 0.52f, 0, 0, 0.012f, 0},
	{V(3.090f, 1.330f, 0.720f), V(0.190f, 0.120f, 0.200f), 0.120f, 0.040f, 0.140f, 4333, 0.84f, 2, 0, 0.54f, 0, 0, 0.014f, 0},
	{V(3.480f, 1.520f, 0.730f), V(0.205f, 0.125f, 0.200f), -0.090f, 0.030f, 0.090f, 4334, 0.86f, 2, 0, 0.50f, 0, 0, 0.014f, 0},
	{V(3.330f, 1.170f, 0.900f), V(0.215f, 0.105f, 0.180f), 0.160f, 0.050f, 0.220f, 4335, 0.86f, 2, 0, 0.52f, 0, 0, 0.012f, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), STEPS = 8;
// 大石头：十来个断面围出来的，每个面一个点、一个朝向
struct side_ { v3 at, n; };
static const side_ FACE[] = {
	{V(2.010f, 1.090f, 0.100f), V(-0.384f, 0.923f, 0.050f)},          // 背上那面，人从这儿走
	{V(2.000f, 0.400f, 1.340f), V(-0.050f, 0.160f, 0.985f)},          // 朝镜头的大面
	{V(1.450f, 0.350f, 1.140f), V(-0.660f, 0.100f, 0.740f)},
	{V(2.050f, -0.100f, 1.250f), V(0.060f, -0.600f, 0.800f)},         // 底下往里收
	{V(1.290f, 0.450f, 0.500f), V(-0.975f, 0.100f, 0.200f)},
	{V(1.420f, -0.100f, 0.500f), V(-0.700f, -0.700f, 0.140f)},        // 先着地的那只角
	{V(2.820f, 0.900f, 0.400f), V(0.930f, 0.280f, 0.240f)},
	{V(2.660f, 0.600f, 1.100f), V(0.620f, 0.120f, 0.775f)},
	{V(2.020f, 0.960f, 1.180f), V(-0.200f, 0.640f, 0.740f)},          // 前沿上掉了一条
	{V(2.690f, 1.330f, 0.200f), V(0.500f, 0.850f, 0.160f)},           // 右上角
	{V(2.560f, 0.170f, 1.180f), V(0.420f, -0.480f, 0.770f)},          // 右下摔掉的那一片
	{V(2.000f, 0.000f, -1.120f), V(0.000f, 0.100f, -0.995f)},
	{V(2.000f, -0.660f, 0.000f), V(0.000f, -1.000f, 0.000f)},
};
static inline float back_line(float x) { return 1.090f + 0.416f * (x - 2.010f); }          // 背上那面多高
static inline float lay_of(v3 p) { return 0.420f * p.x + 0.800f * p.y + 0.420f * p.z + 0.012f * gn(p * 1.7f, 4340); }          // 岩层歪着：它是从上头掉下来的，层理跟别处不顺
// 震裂的那道缝：右边小半截往下错了一点
static inline float zig(float t, int s) { const int k = int(std::floor(t)); const float f = t - k, a = rnd1(k, s), b = rnd1(k + 1, s); return a + (b - a) * f - 0.5f; }
static inline float rift(v3 p) { return dot(p - V(2.360f, 0.700f, 1.20f), V(0.900f, -0.420f, 0.100f)) + 0.024f * gn(p * 2.4f, 4341) + 0.110f * zig(p.y * 4.7f + 0.6f * p.z, 4342) + 0.028f * zig(p.y * 16.0f + 2.0f * p.z, 4343); }
static float boulder(v3 p) {
	const float k = rift(p); const float over = step01(-0.003f, 0.003f, k);
	p = p + V(-0.012f, 0.030f, -0.022f) * over;          // 错开：右边那截低了三厘米，往镜头这边出来两厘米
	const v3 w = p + V(gn(p * 1.5f, 4344), gn(p * 1.5f, 4345), gn(p * 1.5f, 4346)) * 0.042f + V(gn(p * 5.0f, 4347), gn(p * 5.0f, 4348), gn(p * 5.0f, 4349)) * 0.008f;
	float d = -9.0f; for (const side_& f : FACE) d = smax(d, dot(w - f.at, f.n), 0.022f + 0.020f * step01(-0.1f, 0.3f, gn(p * 2.6f, 4350)));
	if (d > 0.30f || d < -0.25f) return d;
	const float y = lay_of(p), up = step01(0.10f, 0.02f, back_line(p.x) - p.y) * step01(0.95f, 0.75f, std::fabs(p.z));          // 人走的那面别太花
	d += (0.030f * facets(p, 0.36f, 4351) + 0.012f * facets(p, 0.13f, 4352)) * mix(1.0f, 0.35f, up) - 0.034f * strata(y, p, 0.170f, 4353, 0.8f, 0.12f) * mix(1.0f, 0.2f, up) - 0.010f * strata(y + 0.04f, p, 0.046f, 4354, 0.40f);
	d += 0.055f * bell(y - 1.260f - 0.02f * gn(p * 5.0f, 4355), 0.022f) * step01(-0.20f, 0.12f, gn(V(p.x * 1.4f, 0.2f, 0.4f), 4356)) * (1.0f - up);          // 软的一层烂成一道斜的黑槽
	const float e = blocks(V(p.x - 0.3f * p.z, y, p.z + 0.3f * p.x), V(0.46f, 0.170f, 0.60f), 4357); d += step01(0.745f, 0.760f, e) * (0.030f + 0.07f * (e - 0.745f) / 0.255f) * (1.0f - up);          // 顺着节理掉了几块
	d += 0.026f * std::fmax(chips(p, 0.12f, 4358), 0.0f) * step01(-0.09f, 0.0f, d);
	// 背上两个踏脚窝，横着凿的，左浅右深
	static const float H[2][3] = {{1.640f, 0.235f, 0.330f}, {2.150f, 0.250f, 0.380f}};
	for (int i = 0; i < 2; i++) {
		const float floor = back_line(H[i][0]) - 0.012f + 0.006f * gn(p * 9.0f, 4359 + i), x = p.x - H[i][0], hole = std::fmax(std::fmax(floor - p.y, std::fmax(-x - 0.02f, x - H[i][1] + 0.20f * (p.y - floor) + 0.014f * gn(V(p.z * 5.0f, p.y * 5.0f, 0.5f), 4361 + i))), std::fabs(p.z - 0.06f) - H[i][2] - 0.03f * gn(V(p.x * 4.0f, 0.5f, 0.5f), 4363 + i));
		if (hole < 0.05f) d = smax(d, -hole, 0.014f);
	}
	const float g = std::fmin(mix(-0.02f, 0.016f, step01(-0.05f, 0.22f, gn(p * V(0.6f, 2.0f, 0.6f), 4365))) - std::fabs(k), p.z - 0.95f); if (g > -0.04f) d = smax(d, g, 0.003f);
	return d;
}
static float dig(v3 p) { return 0.10f * bell(p.x - 2.0f, 0.60f); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return boulder(p); }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.08f, 0.42f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 0.60f, 0.020f, 0.16f, -0.14f, 1}, {1, 3.10f, 0.024f, 1.66f, 1.36f, 2}, {1, 1.86f, 0.050f, 0.96f, 0.20f, 3}, {1, 2.52f, 0.030f, 1.20f, 0.50f, 4}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define ROCK_BED(p) lay_of(p)
#define ROCK_LIP(p) (-walk(p))
static inline float hairline(v3 p) { return p.z > 0.90f && p.y > -0.4f ? step01(0.0052f, 0.0016f, std::fabs(rift(p)) - 0.0018f * gn(p * 9.0f, 4366)) : 0.0f; }          // 合着的那几段缝
#define ROCK_MARK(p, n) (0.0085f * hairline(p))
#define LAST_COAT(p, n, c) if (AT.kind == 4) c.alb = c.alb * mix(1.0f, 0.24f, hairline(p))
#include "stonework.hpp"
static float walk(v3 p) {
	if (AT.kind == 3) return AT.id < STEPS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f;
	if (AT.kind == 4) return p.y - back_line(p.x) - 0.30f * std::fmax(std::fabs(p.z) - 0.85f, 0.0f);
	return p.y - ramp(p.x);
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f), 0.30f) - p.y);
	}
}
