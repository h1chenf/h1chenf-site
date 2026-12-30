// 塌剩大半边的房子山墙（崖脚那间用）：右边一溜直上直下的角石，右上是屋顶的坡，压着一溜平石片，掉了两片；左边一级一级塌下来。
// 乱石头一层一层码平的，坡底下留着三个搁檩子的方窝。坡的角度不能动：顺着它往右下看，正好是那盏灯（x 7.5，高 2.17）。
// 坐标是试验间的：x 0 是试验间的 x 0，前脸在 z 0.25，墙往后厚。
#include "core.hpp"
static const box BOX = {{-4.75f, -0.14f, -1.62f}, {3.25f, 8.10f, 1.34f}};
#ifndef CELL
#define CELL 0.0125f
#endif
#define GAP 0.011f
#include "erode.hpp"
#define EACH_COURSE
#include "coursed.hpp"

static const float FACE = 0.25f, SX = 0.56652f, SY = 0.82404f, EAVE = SX * -0.60f + SY * 7.80f, SLAB = 0.115f;      // 坡：从 (-0.6, 7.8) 到 (2.6, 5.6)
static const float ALONG[2] = {0.82404f, -0.56652f};                                                               // 顺着坡往右下
static float thick(float y) { return 1.60f - 0.70f * sat(y / 8.0f); }
static float rear(float, float y) { return FACE - thick(y); }
static float front(float, float) { return FACE; }
static float corner(float y) { return 2.65f - 0.05f * sat(y / 5.6f); }
static const std::vector<float>& courses() { static const std::vector<float> Y = {0.0f, 0.47f, 0.92f, 1.35f, 1.77f, 2.17f, 2.56f, 2.95f, 3.33f, 3.70f, 4.06f, 4.42f, 4.77f, 5.12f, 5.46f, 5.80f, 6.14f, 6.48f, 6.82f, 7.16f, 7.46f, 7.74f}; return Y; }      // 每层的底。摆石头比这儿先跑，写成一个数组会是空的
#define LAY courses()
// 左边塌成三级大台阶（离地两米七、四米四、六米三）：每一层从哪个 x 起。第 5、10、15 层是台子，往外伸；台子底下那一层往里咬一口
static const float STEP[21] = {-3.55f, -3.44f, -3.50f, -3.02f, -2.44f, -2.80f, -2.20f, -2.26f, -2.10f, -1.72f, -2.06f, -1.50f, -1.56f, -1.42f, -1.03f, -1.40f, -0.88f, -0.94f, -0.80f, -0.83f, -0.72f};
static int course_at(float y) { int k = 0; while (k < 20 && y > LAY[k + 1]) k++; return k; }
static float broken(float y) { return STEP[course_at(y)]; }
static const float NEST[3] = {1.66f, 0.68f, -0.30f};                                                               // 三个搁檩子的窝，正中在哪个 x；在第 14、16、18 层
static const std::vector<int>& stack_of() { static const std::vector<int> G = {2, 1, 2, 1, 2, 1, 1, 2, 1, 1}; return G; }      // 角石：从下往上，每块顶几层
static float topline(float x) { return std::fmin((EAVE - SX * x) / SY, x > -0.6f ? 9.0f : 7.8f); }

static void lay() {
	std::vector<hole> H;
	for (int i = 0; i < 3; i++) H.push_back({NEST[i] - 0.135f, NEST[i] + 0.135f, LAY[14 + 2 * i], LAY[15 + 2 * i]});
	const std::vector<shear> roof = {{SX, SY, EAVE - SLAB - 0.045f}};
	H.push_back({-2.44f, -1.05f, LAY[10], LAY[11]});                                                               // 留给往外戳的那块长石
	auto left = [](int k, float) { return STEP[k] + 0.10f * (rnd1(k, 8101) - 0.5f); };
	auto rf = [](int k, float y) { const int i = quoin_of(stack_of(), k); return i < 0 ? corner(y) + 0.10f : corner(y) - arm_of(i, true) + 0.006f; };
	auto rb = [](int k, float y) { const int i = quoin_of(stack_of(), k); return i < 0 ? corner(y) + 0.10f : corner(y) - arm_of(i, false) + 0.006f; };
	for (const float* b : {(const float[3]){-1.95f, 0.92f, 1}, (const float[3]){0.42f, 0.70f, 2}, (const float[3]){-0.85f, 0.78f, 4}, (const float[3]){0.95f, 0.62f, 6}, (const float[3]){-1.45f, 0.66f, 7}, (const float[3]){0.10f, 0.74f, 9}, (const float[3]){-0.72f, 0.58f, 12}})
		BIG.push_back({b[0] - 0.5f * b[1], b[0] + 0.5f * b[1], LAY[(int)b[2]], LAY[(int)b[2] + 2]});
	BIG.push_back({STEP[5], -1.90f, LAY[5], LAY[6]}); BIG.push_back({STEP[15], -0.58f, LAY[15], LAY[16]});           // 台子沿上那块长：一多半还压在墙里，才搁得住
	auto easy = [](float, float) { return 0.0f; };
	auto leftb = [](int k, float) { return STEP[k] + 0.06f + 0.14f * rnd1(k, 8102); };
	std::vector<cellstone> F = coursed(LAY, left, rf, front, 1.0f, H, roof, 0.46f, 1.0f, 8110, easy, 1.0f);
	coursed(LAY, leftb, rb, rear, -1.0f, {}, roof, 0.80f, 1.25f, 8210, easy);
	quoins(LAY, stack_of(), corner, FACE, [](float y) { return FACE - thick(y); }, 8300);
	// 过墙的长石：里头一多半还压在墙里，外头那截戳出来三十厘米。上头垫两片薄的找平
	crag(V(-1.735f, LAY[10] + 0.132f, FACE - 0.185f), V(0.690f, 0.128f, 0.235f), {{V(0.02f, 1, 0.03f), 0.126f}, {V(-0.015f, -1, 0.02f), 0.126f}, {V(-1, 0.22f, 0.10f), 0.650f}, {V(-0.55f, 0.10f, -1), 0.420f}, {V(-1, -0.60f, 0.30f), 0.735f}, {V(1, 0.05f, 0), 0.680f}, {V(0.02f, 0.05f, 1), 0.231f}, {V(0, 0, -1), 0.231f}}, 8361, 1.5f, 0.0f, 0.8f).wear = 0.014f;
	crag(V(-1.690f, LAY[10] + 0.312f, FACE - 0.20f), V(0.255f, 0.046f, 0.21f), {{V(0.05f, 1, 0.04f), 0.045f}, {V(0, -1, 0), 0.045f}, {V(-1, 0.1f, 0.3f), 0.235f}, {V(1, 0.05f, 0.1f), 0.250f}, {V(0.06f, 0.08f, 1), 0.200f}}, 8362, 3.0f, 0.0f, -1.2f);
	crag(V(-1.235f, LAY[10] + 0.312f, FACE - 0.20f), V(0.185f, 0.046f, 0.21f), {{V(-0.04f, 1, 0.04f), 0.045f}, {V(0, -1, 0), 0.045f}, {V(-1, 0.1f, 0.2f), 0.180f}, {V(1, 0.05f, 0), 0.182f}, {V(-0.05f, 0.06f, 1), 0.202f}}, 8363, -2.0f, 0.0f, 0.8f);
	// 窝底下垫的薄石头
	for (int i = 0; i < 3; i++) { const float y = LAY[14 + 2 * i]; crag(V(NEST[i], y + 0.040f, FACE - 0.20f), V(0.145f, 0.040f, 0.21f), {{V(0.02f, 1, 0.03f), 0.039f}, {V(0, -1, 0), 0.039f}, {V(1, 0, 0.02f), 0.143f}, {V(-1, 0, 0.02f), 0.143f}, {V(0, 0.03f, 1), 0.205f}, {V(0, 0, -1), 0.205f}}, 8390 + i); }
	// 檐口挑出来的垫石：顶住坡上的石片，不让它们往下溜
	crag(V(2.50f, 5.500f, FACE - 0.5f * thick(5.5f)), V(0.30f, 0.125f, 0.5f * thick(5.5f) + 0.06f), {{V(SX, SY, 0), 0.128f}, {V(0, -1, 0), 0.123f}, {V(1, 0.10f, 0.02f), 0.292f}, {V(-1, 0, 0), 0.295f}, {V(0.02f, 0.02f, 1), 0.5f * thick(5.5f) + 0.052f}, {V(0, 0.02f, -1), 0.5f * thick(5.5f) + 0.052f}}, 8398).wear = 0.013f;
	// 坡上压着的平石片：从檐口往上一片挨一片，掉了两片
	const float L = 3.88f; const int N = 7;
	for (int i = 0; i < N; i++) {
		if (i == 2 || i == 4) continue;
		const float a = (i == 0 ? 0.06f : L * i / N + 0.05f * (rnd1(i, 8401) - 0.5f)) + 0.006f, b = (i == N - 1 ? L - 0.10f : L * (i + 1) / N + 0.05f * (rnd1(i + 1, 8401) - 0.5f)) - 0.006f, m = 0.5f * (a + b), t = SLAB * 0.5f, y = 7.8f + ALONG[1] * m, w = 0.5f * thick(y) + 0.075f;
		const v3 r = V(0.5f * (b - a), t, w), at = V(-0.6f + ALONG[0] * m - SX * t, y - SY * t, FACE - 0.5f * thick(y));
		slate(at, r, 8420 + i, 1.0f * (rnd1(i, 8411) - 0.5f), 10.5f + 4.0f * (rnd1(i, 8412) - 0.5f), -34.51f + 0.5f * (rnd1(i, 8413) - 0.5f));      // 都往前耷拉十来度：坡在人头顶上，不耷拉就看不见它湿亮的面
	}
	// 左边塌下来的断面里：墙心的碎石
	for (int i = 0; i < 90; i++) {
		const float y = 0.15f + 7.2f * rnd1(i, 8501), T = thick(y), r = 0.075f + 0.070f * rnd1(i, 8502), x = broken(y) + 0.10f + 0.42f * rnd1(i, 8503);
		if (SX * x + SY * y > EAVE - 0.42f) continue;
		lump(V(x, y, FACE - 0.5f * T + (T - 0.62f) * (rnd1(i, 8504) - 0.5f)), V(r * 1.35f, r * 0.75f, r), 8510 + i, 360.0f * rnd1(i, 8505), 30.0f * (rnd1(i, 8506) - 0.5f), 30.0f * (rnd1(i, 8507) - 0.5f)).mud = 0;
	}
	// 塌下来的：台阶上搁着几块没滚下去的，脚下堆一摊，里头有坡上掉的那两片
	auto drop = [](int n, float x0, float x1, float y0, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.70f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), y0 + 0.27f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.35f + 0.5f * rnd1(i, seed + 3)), r * (0.62f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 40.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(17, -3.95f, -2.45f, 0.40f, 0.58f, 0.92f, 0.30f, 8600);
	drop(9, -4.30f, -3.98f, 0.35f, -1.00f, 0.15f, 0.26f, 8640);
	drop(5, -1.60f, 1.50f, 0.30f, 0.52f, 0.95f, 0.16f, 8660);
	drop(3, -2.66f, -2.34f, 2.72f, -0.62f, 0.02f, 0.17f, 8700);                                                    // 三级台子上没滚下去的
	drop(2, -1.92f, -1.66f, 4.58f, -0.55f, 0.00f, 0.15f, 8720);
	drop(1, -1.16f, -1.06f, 6.30f, -0.30f, -0.10f, 0.20f, 8740);
	{ ash& s = flag(V(-1.75f, 0.62f, 0.78f), 0.46f, 0.30f, 0.110f, 8681, 14.0f, 48.0f, -10.0f); freed(s); }
	{ ash& s = flag(V(-2.95f, 5.4f, 0.78f), 0.40f, 0.32f, 0.105f, 8682, -30.0f, 20.0f, 16.0f); freed(s); }
#ifndef UNSETTLED
	#include "settled/ruin_gable.inc"
#endif
	for (ash& s : STONES) if (s.loose == 11) s.at.y = -90.0f;                                                    // 这块正好立在左边第一级上，黑影子里像个蹲着的人，不要
}
static float soil(v3 p) {
	static const float M[][5] = {{-3.25f, 0.45f, 1.25f, 0.62f, 0.20f}, {-3.95f, -0.45f, 0.62f, 0.95f, 0.16f}, {-0.60f, 0.22f, 1.60f, 0.42f, 0.07f}, {1.70f, 0.20f, 1.25f, 0.40f, 0.09f}};
	float d = p.y < 1.2f ? mound(p, M) : 9.0f;
	const float w = 0.045f * gn(p * 2.9f, 66) + 0.016f * gn(p * 9.0f, 67), T = thick(p.y), z = p.z - (FACE - 0.5f * T);
	if (p.x > -3.9f && p.y < 7.6f) {
		float in = 9.0f;                                                                                              // 墙心：泥和碎石，从断面往里缩一拃，跟着台阶走
		for (int k = 0; k < 21; k++) in = std::fmin(in, std::fmax(STEP[k] + 0.27f - p.x, std::fmax((k ? LAY[k] : -1.0f) - p.y, p.y - LAY[k + 1] + (k == 5 || k == 10 || k == 15 ? 0.09f : 0.0f))));
		float c = smax(std::fabs(z) - (0.5f * T - 0.27f) + w, in + w, 0.06f);
		c = smax(c, std::fmax(SX * p.x + SY * p.y - EAVE + SLAB + 0.17f + w, p.x - corner(p.y) + 0.36f), 0.05f);
		for (int i = 0; i < 3; i++) { const v3 q = p - V(NEST[i], 0.5f * (LAY[14 + 2 * i] + LAY[15 + 2 * i]), FACE); c = std::fmax(c, -std::fmax(std::fabs(q.x) - 0.15f, std::fmax(std::fabs(q.y) - 0.17f, std::fabs(q.z) - 0.42f))); }
		d = smin(d, c, 0.06f);
	}
	return d;
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define TONE 0.55f                   // 正面背着光要黑得住（0.8 到 1.5），比别的件暗
#define OWN_PAINT
#include "masonry_skin.hpp"
static void own_paint(const touch& t, v3 p, v3 n, float cave, float edge, Paint& c) {
	const ash& s = STONES[t.i];
	if (s.kind == 3 && s.along && p.y > 5.0f) {                                                                   // 坡上的石片：湿的，水一汪一汪挂在上头，零碎地亮，当中隔着糙的
		const float pool = step01(0.02f, 0.24f, fbm(p * V(7.0f, 7.0f, 4.0f), 3, 871, 0.55f) + 0.25f * gn(p * 23.0f, 872) - 0.10f);
		c.alb = c.alb * mix(0.86f, 0.56f, pool); c.rough = mix(std::fmax(c.rough, 0.74f), 0.22f, pool * (1.0f - 0.5f * sat(edge))); c.damp = std::fmax(c.damp, pool);
	} else if (s.seed >= 8300 && s.seed < 8440 && n.x > 0.35f) { const float k = step01(0.30f, 0.70f, n.x); c.alb = c.alb * mix(1.0f, 0.36f, k); c.rough = mix(c.rough, std::fmax(c.rough, 0.93f), k); }      // 右边那溜角石朝着灯那头的面：一条竖着的亮边，比正面亮、比天暗（3 到 4.5），不压它就跟天混成一片
	(void)cave;
}
