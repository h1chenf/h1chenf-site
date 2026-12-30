// 弯背的大石头：路修到这儿，底下是一整块光溜溜的石头，搬不走也不用铺，人就从它背上下去，四米下去一米，先平后陡。
// 谁做的：天生的，雨水磨了不知多少年；最陡的那一段，后来的人凿了四个脚窝。怎么坏的：外头一层壳顺着弧面崩掉了一大片，断茬是弯的，掉下来的搁在脚下。
// 影子：别的石阶都是一道斜线，这一件是一条鼓着的弯线；朝镜头那面是一整个素净的大弧面，左边石窝里溢出来的水淌出一道黑印子。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -1.60f
static const float LEN = 4.0f, RISE = -1.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -1.80f, -1.16f}, {4.04f, 0.42f, 1.78f}};
static const int VAR = 37;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.45f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.07f},
	{3.60f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, -0.06f, 0.00f},
	{0.34f, 0.52f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.58f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 背：左头跟路一样高，右头正好落到底下那段路上
static inline float spine(float x) { const float t = clampf((x - 0.36f) / 3.26f, -0.12f, 1.10f); return t <= 0.0f ? 0.05f * t : -std::pow(t, 1.72f); }
static inline float slope(float x) { return (spine(x + 0.02f) - spine(x - 0.02f)) / 0.04f; }
static const int NP = 4;
static const float PX[NP] = {2.160f, 2.575f, 2.905f, 3.275f}, PZ[NP] = {0.40f, 0.16f, 0.38f, 0.10f}, PW[NP] = {0.50f, 0.74f, 0.52f, 0.86f}, PD[NP] = {0.012f, -0.012f, 0.008f, -0.006f};                      // 四个脚窝：左右在哪儿、前后正中、半宽
static inline float foot_y(int i) { return spine(PX[i] + 0.215f) - 0.010f + PD[i]; }                                                                    // 窝底多高
static const block BLOCK[] = {
	{V(2.560f, -1.235f, 1.440f), V(0.330f, 0.050f, 0.185f), 0.140f, 0.500f, -0.360f, 3701, 0.62f, 1, 0, 0.92f, 0, 0, 0.014f, 0},          // 崩下来的石壳，两片叠着，斜靠在石头上
	{V(2.300f, -1.110f, 1.520f), V(0.170f, 0.040f, 0.120f), -0.300f, 0.440f, -0.260f, 3706, 0.70f, 0, 0, 0.80f, 0, 0, 0.010f, 0},
	{V(3.090f, -1.500f, 1.420f), V(0.120f, 0.046f, 0.090f), -0.700f, 0.200f, 0.100f, 3702, 0.75f, 2, 0, 0.74f, 0, 0, 0.008f, 0},
	{V(1.900f, -1.110f, 1.560f), V(0.070f, 0.040f, 0.056f), 0.700f, 0.150f, -0.150f, 3703, 0.85f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(0.780f, -0.700f, 1.520f), V(0.115f, 0.070f, 0.090f), -0.300f, 0.120f, -0.120f, 3704, 0.88f, 2, 0, 0.62f, 0, 0, 0.010f, 0},
	{V(3.420f, -1.590f, 1.340f), V(0.100f, 0.060f, 0.080f), 0.500f, 0.100f, -0.100f, 3705, 0.88f, 1, 0, 0.60f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static const rills RILL[] = {{1.16f, 1.30f, 1, 0.013f, 0.50f, 371}};                                          // 只一道，浅的：并排几道就像蜡往下淌
// 一层一层顺着背弯的石壳：外头那层只剩左边和上沿，里头那层也豁了一截。断茬是跟着背走的长弧线，越往左越薄，薄到没了。返回往里缩多少
static float shells(v3 p, float s, float* seam) {
	const float a = 0.060f * gn(V(p.x * 1.5f, p.y * 1.5f, 0.3f), 3711) + 0.030f * chips(V(p.x, p.y, 0.4f), 0.24f, 3712) + 0.012f * chips(V(p.x, p.y, 0.4f), 0.080f, 3713);
	const float e1 = 0.120f + 0.62f * sqr(std::fmax(2.20f - p.x, 0.0f) / 0.95f) + 0.05f * std::fmax(p.x - 2.9f, 0.0f), e2 = 0.400f + 0.55f * sqr(std::fmax(2.75f - p.x, 0.0f) / 0.75f);       // 两道断茬各在背底下多深
	const float o1 = s - e1 + a, o2 = s - e2 + 0.8f * a, t1 = 0.058f * step01(1.35f, 1.95f, p.x), t2 = 0.070f * step01(2.10f, 2.70f, p.x);
	*seam = std::fmax(0.8f * bell(o1 + 0.060f, 0.008f) * step01(-0.10f, 0.20f, gn(p * 1.9f, 3726)), std::fmax(step01(0.030f, 0.0f, std::fabs(o1 - 0.012f)) * t1 / 0.058f, step01(0.030f, 0.0f, std::fabs(o2 - 0.012f)) * t2 / 0.070f) * 0.35f);
	return t1 * step01(-0.004f, 0.010f, o1) + t2 * step01(-0.004f, 0.010f, o2);
}
static float whale(v3 p) {
	v3 w = p + V(gn(p * 1.1f, 3721), gn(p * 1.1f, 3722), gn(p * 1.1f, 3723)) * 0.050f;
	const float y0 = spine(w.x), k = 1.0f / std::sqrt(1.0f + sqr(slope(w.x)));
	// 竖着切一刀的样子：走的那一条是平的，往镜头这边越弯越陡，最后立起来；靠里还鼓着一道
	const float A = 0.98f + 0.07f * gn(V(p.x * 0.7f, 0.2f, 0.7f), 3724), B = 0.72f, z0 = 0.34f, yc = y0 - B;
	float d;
	if (w.z < z0) { const float hump = (0.17f * step01(-0.42f, -1.05f, w.z) + 0.020f * w.z * w.z) * step01(0.10f, 1.10f, w.x) * step01(3.80f, 2.2f, w.x); d = (w.y - y0 - hump) * k * (w.z < -0.40f ? 0.90f : 1.0f); }
	else if (w.y > yc) { const float u = (w.z - z0) / A, v = (w.y - yc) / B, l = std::hypot(u, v), g = std::hypot(u / A, v / B); d = l > 1e-4f ? l * (l - 1.0f) / g * mix(k, 1.0f, std::fmin(u, 1.0f)) : -0.7f; }
	else d = (w.z - z0 - A) * 0.96f;
	d = std::fmax(d, -0.35f);
	if (d > 0.36f || d < -0.33f) return d;
	const float s = y0 - p.y, front = step01(0.45f, 0.66f, p.z);                                 // 从背上往下多远；背上不碰
	float seam; d += shells(p, s, &seam) * front; d += 0.024f * std::fmin(seam, 1.0f) * front;
	// 水磨过的：慢慢起伏，迎水的那面有一片一片浅窝，窝跟窝当中是一道细棱
	d += 0.030f * gn(p * 1.0f, 3731) + 0.014f * gn(p * V(2.1f, 2.6f, 2.1f), 3732) + 0.0050f * gn(p * 6.5f, 3733);
	{ const cell c = worley(V(p.x * 6.2f + 1.2f * p.y, p.y * 8.5f, p.z * 6.2f), 3741); d -= 0.013f * sqr(sat(c.f1 / 0.62f)) * step01(0.12f, 0.45f, s) * step01(-0.15f, 0.25f, gn(p * 1.3f, 3742)); }
	for (const rills& r : RILL) if (p.z > 0.30f) d += rill_d(p.x + 0.06f * gn(V(p.y * 2.0f, 0.3f, 0.1f), 3734), s - 0.02f, r) * step01(0.40f, 0.75f, p.z);
	// 背上一个浅石窝，存着雨水；溢出来的往前头淌
	{ const float e = std::sqrt(sqr((p.x - 1.23f + 0.05f * gn(p * 3.0f, 3735)) / 0.31f) + sqr((p.z - 0.50f) / 0.17f)); d += 0.050f * step01(1.05f, 0.70f, e); }
	// 脚窝：上沿一道立茬，底是平的，让脚磨圆了；朝镜头这边敞着口
	for (int i = 0; i < NP; i++) {
		const float a = PX[i] + 0.030f * gn(V(p.z * 1.6f, i * 3.0f, 0.5f), 3736) + 0.010f * gn(V(p.z * 6.0f, i * 3.0f, 0.5f), 3743), fy = foot_y(i) + 0.006f * gn(p * V(5.0f, 0.0f, 5.0f) + V(0, i, 0), 3737) - 0.014f * bell(p.z - 0.08f, 0.32f), z = std::fabs(p.z - PZ[i]) - PW[i] - 0.05f * gn(V(p.x * 3.0f, i * 3.0f, 0.5f), 3738);
		d = smax(d, -smax(smax(a - p.x + 0.20f * (p.y - fy), fy - p.y, 0.014f), std::fmax(z, p.x - a - 0.50f), 0.035f), 0.016f);
	}
	d = smax(d, dot(w - V(0.10f, -0.28f, 1.0f), V(-0.960f, 0.240f, 0.120f)), 0.08f);
	return smax(d, dot(w - V(3.86f, -1.10f, 0.96f), V(0.880f, 0.260f, 0.390f)), 0.08f);
}
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.50f - 0.92f * step01(1.05f, 0.45f, p.x + 0.25f * y + 0.10f * gn(p * 2.0f, 3751)) * step01(-0.18f, -0.42f, y) - 0.80f * step01(3.05f, 3.60f, p.x - 0.3f * y + 0.10f * gn(p * 2.0f, 3752)) * step01(-0.22f, -0.46f, y); }          // 两头的土漫上来，把石头的根盖住
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return whale(p); }
#define PLUG 0.30f
#define GULLY 0.6f
#define NICKS 90
#define SPARE(p) (1.0f - 0.75f * step01(0.04f, 0.0f, whale(p)))
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.08f, 0.34f); }
static float FRESH(v3 p) { float seam; if (p.z < 0.6f) return 0.0f; shells(p, spine(p.x) - p.y, &seam); return std::fmin(1.1f * seam, 0.40f); }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.16f, 0.040f, -0.16f, -0.80f, 1}, {1, 1.42f, 0.024f, -0.18f, -0.62f, 2}, {1, 0.78f, 0.020f, -0.12f, -0.44f, 3}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define ROCK_BED(p) ((p).y * 0.94f + 0.34f * (p).x + 0.010f * gn((p) * 2.0f, 3740))
#define ROCK_LIP(p) (spine((p).x) - (p).y)
#define ROUGH_PITS 0.34f
#include "stonework.hpp"
static float walk(v3 p) {
	if (AT.kind == 3) return -0.5f;
	if (AT.kind != 4) return p.y - ramp(p.x);
	float y = spine(p.x); for (int i = 0; i < NP; i++) if (p.x > PX[i] - 0.02f && p.x < PX[i] + 0.21f && std::fabs(p.z - PZ[i]) < PW[i]) y = std::fmin(y, foot_y(i));
	return std::fmin(p.y - y, -0.10f * step01(0.62f, 0.95f, p.z) - 0.10f * step01(-0.42f, -0.70f, p.z));
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x), spine(p.x)) - 0.25f - 0.154f * (p.z + 1.1f) - p.y);          // 斜着切掉看不见的底
	}
}
