// 石轮的架子：前后各两根木头交叉着架住轴；后头地里另插着一根直树杈，斜着靠过来，杈口上吊着滴水的小罐（另一件，wheel_pot.cpp）；底下半截刨空的木头当水槽。
#include "core.hpp"
static const box BOX{V(-0.80f, -0.06f, -0.64f), V(0.86f, 1.93f, 0.74f)};
static const float CELL = 0.0064f, LOW = 0.18f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "wheel_grind.hpp"

// 前后各两根木头交叉着，轴就搁在交叉的丫口里；底下叉开，透得见亮
static const limb POST[] = {
	grow({V(-0.545f, -0.16f, 0.300f), V(-0.470f, 0.02f, 0.306f), V(-0.260f, 0.38f, 0.330f), V(-0.030f, 0.700f, 0.352f), V(0.075f, 0.880f, 0.360f)}, {0.036f, 0.036f, 0.034f, 0.031f, 0.025f}, 1, 0.95f, 6),
	grow({V(0.500f, -0.16f, 0.372f), V(0.430f, 0.02f, 0.374f), V(0.236f, 0.36f, 0.390f), V(0.028f, 0.690f, 0.408f), V(-0.090f, 0.900f, 0.414f)}, {0.037f, 0.036f, 0.034f, 0.030f, 0.024f}, 2, 0.95f, 6),
	grow({V(-0.470f, -0.16f, -0.372f), V(-0.410f, 0.02f, -0.376f), V(-0.230f, 0.36f, -0.392f), V(-0.026f, 0.692f, -0.408f), V(0.092f, 0.905f, -0.414f)}, {0.037f, 0.036f, 0.034f, 0.030f, 0.024f}, 3, 0.95f, 6),
	grow({V(0.590f, -0.16f, -0.290f), V(0.520f, 0.02f, -0.296f), V(0.270f, 0.40f, -0.326f), V(0.024f, 0.705f, -0.352f), V(-0.112f, 0.876f, -0.358f)}, {0.040f, 0.039f, 0.036f, 0.032f, 0.025f}, 4, 0.95f, 6)};
// 插在后头的直树杈：上半截分了个杈，一长一短
static const limb BRANCH[] = {
	grow({V(0.520f, -0.20f, -0.465f), V(0.470f, 0.00f, -0.425f), V(0.360f, 0.40f, -0.346f), V(0.258f, 0.80f, -0.264f), V(0.152f, 1.18f, -0.190f), V(0.083f, 1.45f, -0.135f), V(0.028f, 1.68f, -0.092f), V(-0.022f, 1.90f, -0.050f)}, {0.0340f, 0.0330f, 0.0305f, 0.0285f, 0.0255f, 0.0225f, 0.0165f, 0.0115f}, 5, 0.95f, 7),
	grow({V(0.090f, 1.420f, -0.140f), V(0.052f, 1.520f, -0.116f), V(-0.018f, 1.600f, -0.084f), V(-0.100f, 1.690f, -0.048f), V(-0.176f, 1.792f, -0.016f)}, {0.0205f, 0.0185f, 0.0165f, 0.0140f, 0.0100f}, 6, 0.95f, 6), grow({V(0.250f, 0.815f, -0.262f), V(0.298f, 0.880f, -0.256f), V(0.322f, 0.925f, -0.254f)}, {0.0190f, 0.0130f, 0.0100f}, 10, 0.95f, 4)};      // 第三截是半腰上掰断的一个短茬
static const spine P1{&POST[0]}, P3{&POST[2]}, P4{&POST[3]}, PB{&BRANCH[0]};
static const strand LASH[] = {coil(P1, 0.945f, 4.2f, 0.0080f, 43, 0.4f, 0.017f, 1.15f, {V(0.02f, -0.05f, 0.02f), V(0.03f, -0.16f, 0.02f)}, 0.8f, 0.055f), coil(P3, 0.930f, 4.2f, 0.0080f, 44, 1.4f, 0.017f, 1.15f, {V(0.02f, -0.05f, -0.02f), V(0.03f, -0.12f, -0.02f)}, 0.8f, 0.050f),
	coil(PB, 0.425f, 4.0f, 0.0080f, 45, -1.57f, 0.017f, 1.15f, {V(0.02f, -0.05f, -0.02f), V(0.03f, -0.13f, -0.02f)}, 0.8f, 0.086f)};      // 末一道把树杈捆在后头那条腿上
// 水槽：半截木头刨空的，搁在前后腿之间绑着的两根短棍上，石轮的下沿正好泡在里头；底下是空的，透亮
static const float WATERY = 0.418f, LOGY = 0.462f;
static const v3 BAR[2][2] = {{V(-0.312f, 0.286f, 0.440f), V(-0.300f, 0.282f, -0.470f)}, {V(0.306f, 0.284f, 0.470f), V(0.318f, 0.280f, -0.440f)}};
static void trough(v3 p, hit& h) {
	v3 q = into(p - V(0.012f, LOGY, 0.0f), 0.03f, 0.0f, 0.018f); float far = std::fmax(std::fabs(q.x) - 0.44f, std::fmax(std::sqrt(q.y * q.y + q.z * q.z) - 0.20f, q.y - 0.06f)); if (far > 0.05f) { h.d = std::fmin(h.d, far); return; }
	float th = std::atan2(q.z, -q.y), rho = std::sqrt(q.y * q.y + q.z * q.z), R = 0.166f + 0.010f * gn(V(q.x * 4.0f, std::cos(th) * 2.0f, std::sin(th) * 2.0f), 761) + 0.006f * gn(V(q.x * 1.6f, std::cos(th) * 5.0f, std::sin(th) * 5.0f), 762), ends = std::fabs(q.x) - 0.395f - 0.012f * gn(V(0.5f, q.y * 14.0f, q.z * 14.0f), 763);
	float in = std::fmax(rho - 0.122f - 0.004f * gn(V(q.x * 12.0f, th * 3.0f, 0.5f), 764), std::fabs(q.x) - 0.318f), top = q.y - 0.012f * gn(V(q.x * 5.0f, 0.5f, q.z > 0), 765) + 0.050f * bell(q.x - 0.21f, 0.06f) * step01(0.05f, 0.12f, q.z); hit k; k.id = 21; k.t = q.x; k.a = th * R; k.b = rho - R; k.L = 0.4f; k.W = 0.2f; k.deep = 1.3f;
	k.d = smax(smax(smax(rho - R, ends, 0.006f), top, 0.005f), -in, 0.006f) * 0.9f; put(h, k); hit w; w.mat = WATER; w.id = 22; w.t = p.x; w.a = p.y; w.b = p.z; w.d = std::fmax(p.y - WATERY, in - 0.002f); put(h, w);
}
// 搁刀的横木：右边两根矮桩顶着，叫刀背压出一道道槽
static const v3 R0 = V(0.560f, 0.900f, -0.235f), R1 = V(0.552f, 0.892f, 0.250f);
static const limb STAKE[] = {grow({V(0.700f, -0.20f, 0.215f), V(0.676f, 0.05f, 0.212f), V(0.604f, 0.50f, 0.206f), V(0.540f, 0.935f, 0.198f)}, {0.030f, 0.029f, 0.026f, 0.024f}, 7, 0.95f, 5), grow({V(0.730f, -0.20f, -0.200f), V(0.700f, 0.05f, -0.196f), V(0.624f, 0.50f, -0.192f), V(0.552f, 0.955f, -0.186f)}, {0.030f, 0.028f, 0.026f, 0.023f}, 8, 0.95f, 5)};
static const spine S7{&STAKE[0]}, S8{&STAKE[1]};
static const strand TIE[] = {coil(S7, 1.080f, 3.4f, 0.0070f, 41, 0.4f, 0.016f, 1.15f, {V(0.02f, -0.05f, 0.02f), V(0.03f, -0.15f, 0.02f)}), coil(S8, 1.090f, 3.4f, 0.0070f, 42, 1.4f, 0.016f, 1.15f, {V(0.02f, -0.05f, -0.02f), V(0.03f, -0.12f, -0.02f)})};
static const rock_ ROCKS[] = {{V(-0.640f, 0.030f, 0.580f), V(0.110f, 0.070f, 0.090f), 0.4f, 0.0f, 81}, {V(0.500f, 0.010f, 0.420f), V(0.090f, 0.070f, 0.080f), 1.0f, 0.1f, 82}, {V(-0.500f, 0.014f, -0.400f), V(0.110f, 0.080f, 0.090f), 0.2f, -0.1f, 83},
	{V(0.470f, 0.030f, -0.530f), V(0.100f, 0.080f, 0.070f), 0.8f, 0.1f, 84}};
static void build(v3 p, hit& h) {
	for (const limb& m : POST) { hit t = branch(p, m, 0.8f); t.deep = 0.7f; t.d = smax(t.d, t.t + t.L - m.k.s.back() + 0.012f, 0.003f); put(h, t); }
	{ hit t = branch(p, BRANCH[0], 0.9f); t.deep = 0.6f; for (int i = 1; i < 3; i++) { hit k = branch(p, BRANCH[i], 0.0f); k.deep = 0.6f; if (i == 2) k.d = smax(k.d, k.t + k.L - BRANCH[2].k.s.back() + 0.006f, 0.002f); float d = smin(t.d, k.d, 0.014f); if (k.d < t.d) t = k; t.d = d; } put(h, t); }
	for (const limb& m : STAKE) { hit t = branch(p, m, 0.8f); t.deep = 0.6f; t.d = smax(t.d, t.t + t.L - m.k.s.back() + 0.012f, 0.004f); put(h, t); }
	put(h, stick(p, R0, R1, 0.0235f, 0.0215f, 9, 1.0f, 0.004f, 0.004f));
	for (const strand& k : TIE) put(h, rope(p, k));
	for (const strand& k : LASH) put(h, rope(p, k));
	trough(p, h); for (int i = 0; i < 2; i++) put(h, stick(p, BAR[i][0], BAR[i][1], 0.0190f, 0.0180f, 11 + i, 0.95f, 0.004f, 0.004f));
	for (const rock_& k : ROCKS) put(h, stone(p, k));
	if (p.y < 0.14f) {
		float o = 9.0f; for (const rock_& k : ROCKS) o = std::fmin(o, std::sqrt(sqr(p.x - k.c.x) + sqr(p.z - k.c.z)) - 0.8f * k.r.x); for (const limb& m : POST) o = std::fmin(o, len(V(p.x - m.k.q[6].x, 0, p.z - m.k.q[6].z)) - 0.040f);
		o = std::fmin(o, std::fmin(len(V(p.x - 0.680f, 0, p.z - 0.212f)), len(V(p.x - 0.706f, 0, p.z + 0.197f))) - 0.03f); if (o < 0.16f) put(h, silt(p, std::fmax(o, -0.03f), 0.036f, 0.12f, 91));
	}
}
extern "C" void prepare() { cast(1.7f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) {                                                   // 水槽常年泡着：里头、口沿、底下那半边都是湿的；轮子甩出来的水打在两边的腿上
	v3 q = into(p - V(0.012f, LOGY, 0.0f), 0.03f, 0.0f, 0.018f); float rho = std::sqrt(q.y * q.y + q.z * q.z), log_ = std::fabs(q.x) < 0.42f && rho < 0.20f && q.y < 0.05f ? step01(0.02f, -0.10f, q.y + 0.05f * gn(p * V(9, 3, 9), 811)) : 0.0f;
	return std::fmax(0.62f * log_, 0.55f * bell(p.z, 0.40f) * step01(0.36f, 0.24f, std::fabs(p.x)) * step01(0.20f, 0.45f, p.y) * step01(0.86f, 0.60f, p.y));
}
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat == WATER) return;
	if (q.mat == WOOD && (q.id >= 5 && q.id <= 10)) { c.damp *= 0.5f; c.rough = mix(c.rough, 0.90f, 0.5f); }                                                          // 细杆子：湿减一半。棱上一线一线的反光比一个像素还细，人一走就闪
	splash(p, n, c, 0.16f, 0.7f);
	// 磨下来的石浆：从槽沿漫出来，顺着外头往下淌，干成一层浅灰的壳；脚底下也是
	v3 l = into(p - V(0.012f, LOGY, 0.0f), 0.03f, 0.0f, 0.018f); float rho = std::sqrt(l.y * l.y + l.z * l.z), run = gn(V(p.x * 21.0f, p.y * 1.6f, p.z * 21.0f), 812) + 0.5f * gn(V(p.x * 55.0f, p.y * 3.0f, p.z * 55.0f), 813), m = 0;
	if (q.id == 21) m = std::fmax(step01(-0.020f, 0.004f, l.y + 0.010f * run), step01(0.05f, 0.45f, run) * step01(-0.16f, 0.0f, l.y)) * step01(0.105f, 0.130f, rho);
	if (q.mat == MUD || q.mat == STONE) m = 0.55f * step01(0.55f, 0.10f, std::sqrt(sqr(p.x) + sqr(p.z * 0.8f)) + 0.12f * gn(p * 9.0f, 814));
	if (q.mat == WOOD && q.id < 5) m = std::fmax(m, 0.8f * step01(0.24f, 0.40f, gn(p * 34.0f, 815) + 0.25f * bell(p.y - 0.52f, 0.20f)) * bell(p.y - 0.50f, 0.26f));
	c.alb = mix(c.alb, V(0.42f, 0.415f, 0.39f) * (0.85f + 0.35f * gn(p * 90.0f, 816)), 0.62f * m); c.rough = mix(c.rough, 0.88f, m); c.damp = mix(c.damp, 0.20f, m);
	if (q.id == 9) { float g = step01(0.35f, 0.75f, gn(V(q.t * 95.0f, 0.5f, 0.0f), 817)); c.alb = mix(c.alb, V(0.045f, 0.044f, 0.042f), 0.7f * g); }                                    // 搁刀的横木，叫刀背压黑了一道道
}
#include "goods_end.hpp"
