// 劈到一半的大石头：石匠在一块大圆石身上凿一圈楔子眼，打进木楔、浇上水，木头一胀，石头从当中裂成两半，右边那半滑下去、往外歪，当中斜着张开一道口子，透出一道天。
// 右半边身上又斜着凿了第二排，从左下一直走到右上头，木楔都插好了，没等劈开人就走了：影子靠这道口子，和右边肩膀上冒头的几根木楔。
// 两半都要又矮又厚，一看就是一块石头掰开的；别收薄、别直上直下，那样立着就像两块碑。左半边的断面朝着右上，正好接着光，是这件唯一亮的一大片。
#include "core.hpp"
static const box BOX = {{-1.92f, -0.14f, -1.12f}, {2.16f, 1.74f, 1.26f}};
#ifndef CELL
#define CELL 0.0064f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define NICKS 40
#define CROWN 0.30f                    // 刚裂开的大石头，顶上别淋黑一圈
#ifndef WASH
#define WASH 0.16f
#endif
enum { LEFT = 9601, RIGHT = 9602, OFFCUT = 9603 };
#define NICK_AT(s, q) ((s).seed == LEFT || (s).seed == RIGHT ? 0.5f : 1.0f)
#define prepare rained_on               // 淋雨照走，走完把劈开的那两面补利，见 prepare()
#include "rubble.hpp"
#undef prepare

// 都是大石头自己的架子（没裂开以前）。劈的那一刀从左上往右下斜 17 度，再往镜头偏 13 度，左半边的断面才露得出来、接得着光。写成死数：摆石头那会儿要算的数还没算出来
static const v3 CUT = {0.9318f, 0.2924f, 0.2151f}, RISE = {-0.2849f, 0.9563f, -0.0658f}, BACK = {-0.2249f, 0.0000f, 0.9744f};      // 朝右上；顺着这一刀往上；往前
static const float AT = -0.03f;                                                             // 离石头正中多远
// 第二排楔子眼：在前脸上从左下往右上斜着走，翻过石头顶沿再往右后头去。NN 这一刀朝哪边，GO 顺着顶往右后，UPP 顺着这一刀往上，C2 这一刀的正中
static const v3 NN = {-0.6401f, 0.5381f, -0.5482f}, GO = {0.6500f, 0.0000f, -0.7599f}, UPP = {0.4089f, 0.8429f, 0.3498f}, C2 = {0.5230f, 0.1200f, 0.0800f};
static const float STEP2 = 0.215f;
static float eye(float x, float along, float deep, float d) { return std::fmax(std::fmax(std::fabs(x) - 0.019f + 0.05f * deep, std::fabs(along) - 0.043f + 0.10f * deep), deep - 0.115f); }      // 一个楔子眼：窄长的方口，往里收
static float eyes(const ash& s, v3 q, float d) {                                          // 离最近的楔子眼多远（负的 = 在眼里）；d 是离石头外皮多远
	float m = 9.0f;
	{ const float a = std::atan2(dot(q, RISE) + 0.10f, dot(q, BACK)) / 0.205f, k = std::round(a); if (k > -1.5f && k < 14.5f) m = std::fmin(m, eye(dot(q, CUT) - AT, (a - k) * 0.205f * 0.86f, -d, d)); }
	if (s.seed == RIGHT) { const v3 v = q - C2; const float x = -dot(v, GO), y = dot(v, UPP), a = std::atan2(y, x) / STEP2, k = std::round(a); if (k > -3.5f && k < 8.5f) m = std::fmin(m, eye(dot(v, NN) - 0.010f * std::sin(k * 2.3f), (a - k) * STEP2 * std::hypot(x, y), -d, d)); }
	return m;
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed == OFFCUT) return d;
	if (s.seed != LEFT && s.seed != RIGHT) return d;
	d += 0.030f * facets(u, 0.55f, 701) + 0.014f * facets(u, 0.24f, 702) * step01(-0.10f, 0.25f, gn(u * 1.9f, 703));      // 山水里滚过的大石头：大面鼓着，掉过几片皮
	const float peel = step01(0.06f, 0.14f, gn(u * V(1.5f, 1.1f, 1.5f), 704) + 0.10f * gn(u * 7.0f, 705));
	d += 0.020f * peel;
	const float was = d, sg = s.seed == LEFT ? 1.0f : -1.0f;                                              // 劈开的面：大处平，一两道浅浅的坎，石匠的活不是砸碎的。两半用同一张起伏，对得上
	const float x = sg * (dot(q, CUT) - AT + 0.022f * facets(u, 0.52f, 706) + 0.007f * facets(u, 0.17f, 707) * step01(-0.05f, 0.25f, gn(u * 2.6f, 708)) + 0.0022f * chips(u, 0.050f, 709));
	d = smax(d, x, 0.004f); TORN = std::fmin(TORN, std::fabs(x));
	return smax(d, -eyes(s, q, was), 0.004f);
}
static const v3 PL = {-0.22f, 0.575f, -0.12f}, PR = {0.36f, 0.525f, -0.02f};                 // 两半现在在哪
static const float TR[3] = {-4.0f, 2.0f, -13.0f};                                            // 右半边：转、前后倒、往右歪
static void half(v3 at, int seed, float yaw, float pitch, float roll) {
	ash& s = crag(at, V(1.36f, 0.84f, 0.86f), {{V(-0.10f, 0.99f, 0.06f), 0.755f}, {V(0.30f, 0.95f, 0.02f), 0.835f}, {V(0.74f, 0.67f, 0.05f), 1.200f}, {V(0.985f, 0.10f, 0.12f), 1.300f}, {V(0.82f, -0.57f, 0.0f), 1.180f},
		{V(-0.46f, 0.88f, 0.04f), 0.880f}, {V(-0.84f, 0.54f, 0.06f), 1.160f}, {V(-0.99f, 0.0f, 0.12f), 1.300f}, {V(-0.80f, -0.60f, 0.05f), 1.180f},
		{V(0.04f, 0.58f, 0.81f), 0.900f}, {V(-0.06f, 0.12f, 0.99f), 0.790f}, {V(-0.62f, 0.24f, 0.75f), 1.060f}, {V(0.58f, 0.20f, 0.79f), 1.060f}, {V(0.05f, -0.52f, 0.85f), 0.850f},
		{V(0.0f, 0.55f, -0.83f), 0.880f}, {V(0.04f, 0.05f, -1.0f), 0.800f}, {V(-0.60f, 0.20f, -0.77f), 1.080f}, {V(0.62f, 0.20f, -0.76f), 1.080f}, {V(0, -1, 0), 0.70f}}, 9601, yaw, pitch, roll);
	s.seed = seed; s.wear = 0.016f; s.tone = 0.92f; s.old = 0.25f; s.rough = 0.42f;
}
static void lay() {
	half(PL, LEFT, 0.0f, 0.0f, 6.0f);
	half(PR, RIGHT, TR[0], TR[1], TR[2]);
	// 上一刀劈下来的一块，平着搁在右前头；脚下崩下来的碎石
	{ ash& s = crag(V(1.84f, 0.085f, 0.66f), V(0.27f, 0.14f, 0.21f), {{V(0.05f, 1.0f, 0.02f), 0.125f}, {V(-0.95f, 0.05f, 0.30f), 0.240f}, {V(0, -1, 0), 0.130f}, {V(0.15f, 0.10f, 0.98f), 0.185f}}, OFFCUT, 24.0f, 6.0f, -11.0f); s.tone = 0.86f; s.wear = 0.012f; s.old = 0.4f; }
	falling(V(0.06f, 0.60f, 0.98f), V(0.150f, 0.090f, 0.120f), 9611, 30.0f); falling(V(0.42f, 0.45f, 1.06f), V(0.110f, 0.065f, 0.085f), 9612, 80.0f); falling(V(-0.26f, 0.40f, 1.04f), V(0.085f, 0.050f, 0.070f), 9613, 200.0f);
	falling(V(-1.62f, 0.30f, 0.30f), V(0.130f, 0.085f, 0.110f), 9614, 60.0f); falling(V(1.36f, 0.30f, 1.00f), V(0.120f, 0.075f, 0.095f), 9615, 10.0f);
	for (int i = 0; i < 12; i++) { const float r = 0.026f + 0.034f * sqr(rnd1(i, 9621)); falling(V(-0.55f + 1.9f * rnd1(i, 9622), 0.16f + 0.05f * i, 0.96f + 0.20f * rnd1(i, 9623)), V(r * 1.5f, r * 0.6f, r), 9630 + i, 360.0f * rnd1(i, 9624)); }
#ifndef UNSETTLED
	#include "settled/ruin_split.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.5f) return 9.0f;
	static const float M[][5] = {{-0.95f, 0.05f, 1.00f, 0.95f, 0.105f}, {0.95f, 0.05f, 1.05f, 0.95f, 0.085f}, {0.05f, 0.55f, 0.75f, 0.60f, 0.045f}, {1.45f, 0.75f, 0.55f, 0.45f, 0.030f}};
	return mound(p, M);
}
// ---------------- 木楔 ----------------
static const float PITH[2] = {0.06f, 0.05f};
static const float RINGW = 0.012f, RELIEF = 0.0030f;
static const knot KNOT[] = {{0, 0, 0}};
static const split SPLIT[] = {{0, 0, 0, 0, 0, 0}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o; ash f; aim(f, TR[0], TR[1], TR[2]); int id = -1;
		for (size_t i = 0; i < STONES.size(); i++) if (STONES[i].seed == RIGHT) id = (int)i;
		auto turn = [&](v3 q) { return f.ax * q.x + f.ay * q.y + f.az * q.z; };
		// 从左下往右上：露出来多高、往旁边歪多少度；0 是掉了或者还没插
		static const float W[][2] = {{0.060f, 5.0f}, {0.075f, -6.0f}, {0.050f, 9.0f}, {0.090f, 3.0f}, {0.070f, -8.0f}, {0.130f, 6.0f}, {0.095f, -4.0f}, {0.170f, -9.0f}, {0.125f, 8.0f}, {0, 0}, {0.150f, 5.0f}, {0, 0}};
		for (int k = -3; k <= 8 && id >= 0; k++) if (W[k + 3][0] > 0) {
			const float a = k * STEP2; const v3 dir = GO * -std::cos(a) + UPP * std::sin(a), side = GO * std::sin(a) + UPP * std::cos(a); float far = 1.5f;
			for (int i = 0; i < 120; i++) { const float h = stone_d(STONES[id], PR + turn(C2 + dir * far + side * 0.0f + NN * 0.045f), nullptr); if (h < 0.002f || far < 0.2f) break; far -= std::fmax(0.7f * h, 0.002f); }      // 从外头往里走到石面（躲开眼，在它边上量）
			const float t = W[k + 3][1] * 0.01745329f; const v3 at = C2 + dir * far + NN * (0.010f * std::sin(k * 2.3f)), A = PR + turn(at - dir * 0.105f), B = PR + turn(at + (dir * std::cos(t) + side * std::sin(t)) * W[k + 3][0]);
			const v3 T = norm(B - A), x = norm(cross(std::fabs(T.y) < 0.9f ? V(0, 1, 0) : V(1, 0, 0), T)), y = cross(T, x), in = turn(side);
			o.push_back({A, B, 0.036f, 0.0160f, std::atan2(dot(in, y), dot(in, x)) * 57.29578f, 3.0f * (k + 3), 0, 31 + k, false, V(0, 0, 0), T + turn(side) * (0.30f * (k & 1 ? 1 : -1)), 0.0f});
		}
		o.push_back({V(0.70f, 0.030f, 1.02f), V(0.90f, 0.050f, 1.12f), 0.036f, 0.0180f, 20.0f, 30.0f, 0, 51, false, V(0, 0, 0), V(0, 0, 0), 0.0f});      // 掉在地上的一根
		return o;
	}();
	return P;
}
static float damp_at(v3 p, const tim&) { return clampf(0.40f + 0.10f * gn(p * 5.0f, 41), 0.30f, 0.60f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.05f ? d : cracks(d, q); }
// 劈开的面是新的，雨没淋几年：淋完照原样补利
extern "C" void prepare() {
	rained_on();
	if (std::getenv("TAPER_FORM")) return;
	const field wet = G;
	fill(G, BOX.lo, BOX.hi, CELL, [&](v3 p) {
		const float d = wet.at(p);
		if (std::fabs(d) > 0.05f) return d;
		touch t; const float k = pile_d(p, &t);
		if (t.i < 0 || (STONES[t.i].seed != LEFT && STONES[t.i].seed != RIGHT)) return d;
		return t.cut < 0.030f || eyes(STONES[t.i], t.q, -0.05f) < 0.012f ? std::fmin(d, k) : d;
	}, 1.6f);
	redistance(G, 2);
	humble(G);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.30f, 0.80f, 0.52f)), 0.58f, 0.036f, 0.9f, 441}};
static const seam SEAM[] = {{0.42f, 0.012f, 0.014f, 471}, {0.86f, 0.010f, 0.012f, 477}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define RUNS (0.30f + 0.45f * step01(-0.2f, 0.4f, gn(p * 1.1f, 445)))      // 大石头面上的水印子：几处重几处轻，别一条挨一条像帘子
#define OWN_PAINT
#include "masonry_skin.hpp"
static void own_paint(const touch& t, v3 p, v3 n, float cave, float edge, Paint& c) {
	const ash& s = STONES[t.i];
	if (s.seed == OFFCUT) { c.alb = c.alb * 0.74f; c.damp *= 0.35f; c.rough = mix(c.rough, 0.94f, 0.7f); return; }      // 崩下来的那块正接着光，湿亮的会过八格
	if (s.seed != LEFT && s.seed != RIGHT) return;
	// 劈开没几年的面：干净、浅、干；老石皮深一档，长了灰白的石花
	const float fresh = step01(0.030f, 0.004f, t.cut + 0.006f * gn(p * 31.0f, 446));
	const float bloom = step01(0.16f, 0.34f, gn(p * 5.2f, 447) + 0.35f * gn(p * 17.0f, 448)) * (1.0f - fresh) * step01(0.25f, 0.8f, p.y);
	c.alb = c.alb * mix(mix(0.80f, 1.00f, bloom), 0.90f, fresh);
	c.rough = mix(c.rough, 0.93f, std::fmax(0.55f * fresh, 0.7f * bloom)); c.damp *= mix(1.0f, 0.38f, std::fmax(fresh, 0.8f * bloom));
}
