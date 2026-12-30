// 水推的大木锤：一根长木头架在两根桩子当中，右头穿着一截又粗又重的大锤头，左头让水轮轴上的拨子一下一下往下压，锤头就一下一下抬起来、砸进石臼里。
// 停在抬起来的那一下：拨子还压着左头，锤头悬在半空，底下的石臼早砸裂了，右边小半个滑开，断面朝右上接着光，看得见里头半个圆窝。
// 影子靠三样：右头斜着的大锤头，它跟石臼当中一道亮缝，往右上斜着的细长杆。杆子细、锤头粗，差两倍多，才不像炮；左头的轴只留一根长拨子，两根都长长地翘着就像人举着胳膊。最高的是锤头，不过一米三。
#include "core.hpp"
static const box BOX = {{-2.32f, -0.14f, -1.60f}, {1.86f, 1.36f, 1.42f}};
#ifndef CELL
#define CELL 0.0075f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define EXTRA
#define ROUND                            // 不要锯出来的大花纹，只有顺着长的丝：泡了多少年的老木头，不是新刨的板子
#ifndef WASH
#define WASH 0.14f
#endif
#define NICKS 30
#define CROWN 0.35f
enum { BOWL = 9801, SHARD = 9802 };
#define NICK_AT(s, q) ((s).seed == BOWL || (s).seed == SHARD ? 0.5f : 1.0f)
#define prepare rained_on               // 淋雨照走，走完把砸裂的那一面补利，见 prepare()
#include "rubble.hpp"
#undef prepare

static v3 spun(v3 v) { return V(0.8988f * v.x - 0.4384f * v.z, v.y, 0.4384f * v.x + 0.8988f * v.z); }      // 整架机器斜过来 26 度，右头朝镜头：正着看，左头那根轴缩成一个圆，底下一根桩，像站着个人
static const v3 CUT = {0.9318f, 0.2924f, 0.2151f};                                          // 裂开的那一面朝右上、往镜头偏一点，才露得出来又接得着光
static const float AT = 0.055f;
static float hollow(v3 q) {                                                                  // 臼窝：口上宽、底下尖，砸了多少年磨得溜光
	const v3 r = V(0.245f, 0.420f, 0.245f), e = V((q.x + 0.010f * gn(q * 5.0f, 731)) / r.x, (q.y - 0.215f) / r.y, q.z / r.z); const float l = len(e);
	return (l - 1.0f) * l / std::fmax(len(V(e.x / r.x, e.y / r.y, e.z / r.z)), 0.5f);
}
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != BOWL && s.seed != SHARD) return d;
	const float rim = std::hypot(q.x, q.z);
	d += 0.022f * facets(u, 0.34f, 721) + 0.009f * facets(u, 0.13f, 722) * step01(-0.10f, 0.25f, gn(u * 2.4f, 723));
	{ const float w = (q.y + 0.5f * q.x) / 0.050f + 0.8f * gn(u * 3.0f, 724), k = w - std::floor(w); d += 0.0105f * std::pow(1.0f - std::fabs(2.0f * k - 1.0f), 1.5f) * step01(-0.32f, 0.10f, gn(u * 2.6f, 725)) * step01(0.215f, 0.10f, q.y); }      // 外头拿尖镐剔过，一道一道的
	d = smax(d, q.y - 0.232f + 0.014f * step01(0.330f, 0.255f, rim) - 0.006f * gn(u * 9.0f, 726), 0.010f);      // 口沿：平的，靠窝那一圈让锤头蹭低了
	d = smax(d, -hollow(q), 0.014f);
	const float sg = s.seed == BOWL ? 1.0f : -1.0f, x = sg * (dot(q, CUT) - AT + 0.020f * facets(u, 0.34f, 727) + 0.006f * facets(u, 0.12f, 728) + 0.0020f * chips(u, 0.045f, 729));
	d = smax(d, x, 0.004f); TORN = std::fmin(TORN, std::fabs(x));
	return d;
}
static void half(v3 at, int seed, float yaw, float pitch, float roll) {
	ash& s = crag(at, V(0.48f, 0.29f, 0.45f), {{V(0, 1, 0), 0.235f}, {V(0, -1, 0), 0.28f}, {V(0.97f, 0.10f, 0.15f), 0.455f}, {V(-0.96f, 0.16f, 0.12f), 0.460f}, {V(0.06f, 0.14f, 0.98f), 0.425f}, {V(0.03f, 0.10f, -0.99f), 0.430f}, {V(0.70f, 0.12f, 0.70f), 0.460f}, {V(-0.68f, 0.14f, 0.72f), 0.450f}, {V(0.70f, 0.10f, -0.70f), 0.440f}, {V(-0.70f, 0.10f, -0.70f), 0.440f}, {V(-0.45f, 0.86f, 0.25f), 0.345f}, {V(0.30f, 0.86f, 0.42f), 0.350f}}, BOWL, yaw, pitch, roll);
	s.seed = seed; s.wear = 0.012f; s.tone = 0.96f; s.old = 0.35f; s.rough = 0.40f;
}
static void lay() {
	half(spun(V(1.085f, 0.045f, 0.215f)), BOWL, 0.0f, 0.0f, 2.0f);
	half(spun(V(1.085f, 0.000f, 0.215f)) + V(0.300f, 0.0f, 0.075f), SHARD, -16.0f, 4.0f, -19.0f);
	falling(spun(V(-0.34f, 0.30f, 0.50f)), V(0.150f, 0.090f, 0.120f), 9811, 30.0f); falling(spun(V(-0.80f, 0.32f, 0.44f)), V(0.125f, 0.080f, 0.100f), 9812, 80.0f); falling(spun(V(-0.62f, 0.40f, 0.62f)), V(0.095f, 0.060f, 0.080f), 9813, 200.0f); falling(spun(V(-0.30f, 0.36f, -0.42f)), V(0.140f, 0.090f, 0.110f), 9814, 300.0f); falling(spun(V(0.62f, 0.26f, 0.62f)), V(0.100f, 0.055f, 0.085f), 9815, 140.0f);
	falling(spun(V(-1.62f, 0.30f, 0.56f)), V(0.135f, 0.080f, 0.105f), 9818, 20.0f); falling(spun(V(-2.16f, 0.30f, 0.50f)), V(0.110f, 0.075f, 0.090f), 9819, 120.0f); falling(spun(V(-1.90f, 0.42f, 0.78f)), V(0.085f, 0.050f, 0.070f), 9820, 70.0f);
	falling(spun(V(1.62f, 0.40f, 0.72f)), V(0.080f, 0.050f, 0.065f), 9816, 40.0f); falling(spun(V(1.72f, 0.40f, 0.30f)), V(0.060f, 0.040f, 0.050f), 9817, 10.0f);
	for (int i = 0; i < 12; i++) { const float r = 0.024f + 0.030f * sqr(rnd1(i, 9821)); falling(spun(V(0.75f + 1.10f * rnd1(i, 9822), 0.16f + 0.05f * i, 0.62f + 0.26f * rnd1(i, 9823))), V(r * 1.5f, r * 0.6f, r), 9830 + i, 360.0f * rnd1(i, 9824)); }
	guard(spun(V(-0.520f, 0.500f, 0.230f)) - V(0.13f, 0.600f, 0.13f), spun(V(-0.520f, 0.500f, 0.230f)) + V(0.13f, 0.600f, 0.13f)); guard(spun(V(-0.500f, 0.500f, -0.220f)) - V(0.13f, 0.600f, 0.13f), spun(V(-0.500f, 0.500f, -0.220f)) + V(0.13f, 0.600f, 0.13f)); guard(spun(V(-1.920f, 0.400f, 0.510f)) - V(0.13f, 0.500f, 0.13f), spun(V(-1.920f, 0.400f, 0.510f)) + V(0.13f, 0.500f, 0.13f)); guard(spun(V(-1.970f, 0.400f, -0.510f)) - V(0.13f, 0.500f, 0.13f), spun(V(-1.970f, 0.400f, -0.510f)) + V(0.13f, 0.500f, 0.13f));
#ifndef UNSETTLED
	#include "settled/ruin_hammer.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.5f) return 9.0f;
	static const float M[][5] = {{-1.66f, -0.72f, 0.62f, 0.78f, 0.070f}, {-0.43f, -0.15f, 0.90f, 0.85f, 0.055f}, {1.02f, 0.70f, 0.78f, 0.66f, 0.080f}};
	return mound(p, M);
}
// ---------------- 木头 ----------------
static const float PITH[2] = {0.020f, -0.012f};
static const float RINGW = 0.0085f, RELIEF = 0.0036f;
static const knot KNOT[] = {{0.62f, 60.0f, 0.020f}, {1.75f, 200.0f, 0.018f}, {10.55f, 20.0f, 0.016f}, {14.70f, 120.0f, 0.018f}};
static const split SPLIT[] = {{85.0f, 0.10f, 1.30f, 0.0060f, 0.050f, 1}, {188.0f, 0.40f, 1.70f, 0.0075f, 0.055f, 6}, {171.0f, 1.65f, 2.70f, 0.0065f, 0.050f, 7}, {270.0f, 1.90f, 2.90f, 0.0050f, 0.040f, 2},      // 长杆
	{32.0f, 10.12f, 10.95f, 0.0085f, 0.060f, 8}, {60.0f, 10.05f, 10.60f, 0.0060f, 0.045f, 3}, {12.0f, 14.10f, 14.85f, 0.0065f, 0.050f, 9}, {36.0f, 30.10f, 30.80f, 0.0080f, 0.055f, 10}, {18.0f, 34.10f, 35.05f, 0.0070f, 0.050f, 11},      // 四根桩
	{95.0f, 20.10f, 21.10f, 0.0080f, 0.060f, 5}, {38.0f, 20.15f, 21.05f, 0.0070f, 0.050f, 12}, {150.0f, 20.05f, 20.85f, 0.0060f, 0.045f, 13}, {64.0f, 30.66f, 31.50f, 0.0095f, 0.075f, 14}, {118.0f, 30.80f, 31.45f, 0.0060f, 0.050f, 15}, {350.0f, 30.74f, 31.45f, 0.0070f, 0.055f, 16}};      // 轮轴；锤头从上往下裂的
#include "poles.hpp"
static const v3 TAIL = {-1.63f, 0.267f, -0.112f}, NOSE = {1.45f, 1.170f, 0.225f};              // 长杆的两头
static const v3 LD = norm(NOSE - TAIL), LU = norm(V(0, 1, 0) - LD * LD.y), LS = cross(LD, LU), HEAD = TAIL + LD * 2.860f;      // 顺着杆子、垂直杆子朝上、横着；锤头穿在杆子的哪儿
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() { std::vector<pole> o = {
		{TAIL, NOSE, 0.060f, 0.080f, 4.0f, 0.0f, 2, 91, false, V(0, 0, 0), V(1.0f, 0.10f, 0.15f), 0.030f},                       // 长杆：左头让拨子砸劈了
		{HEAD + LU * 0.098f - LD * 0.345f, HEAD + LU * 0.104f + LD * 0.280f, 0.040f, 0.019f, 0.0f, 8.0f, 0, 93, false, V(0, 0, 0), V(0, 0, 0), 0.0f},                // 卡锤头的楔子，退出来半截
		{HEAD + LD * 0.272f - LU * 0.150f, HEAD + LD * 0.264f + LU * 0.150f, 0.020f, 0.024f, 0.0f, 12.0f, 0, 92, true, V(0, 0, 0), V(0, 0, 0), 0.0f},              // 杆子头上的销子，锤头才甩不出去
		{V(-0.555f, -0.12f, 0.265f), V(-0.475f, 0.850f, 0.200f), 0.092f, 0.080f, 0.0f, 10.0f, 0, 94, true, V(0, 0, 0), V(-0.25f, 1.0f, 0.10f), 0.020f},             // 前头的桩
		{V(-0.455f, -0.12f, -0.250f), V(-0.550f, 0.760f, -0.195f), 0.090f, 0.076f, 0.0f, 14.0f, 1, 95, true, V(0, 0, 0), V(0, 0, 0), -0.025f},                      // 后头的桩，顶上劈了
		{V(-0.512f, 0.594f, -0.350f), V(-0.500f, 0.602f, 0.400f), 0.040f, 0.037f, 0.0f, 17.0f, 0, 96, true, V(0, 0, 0), V(0, 0, 0), 0.0f},                          // 穿过去的轴
		{V(-0.500f, 0.420f, -0.300f), V(-0.990f, -0.060f, -0.440f), 0.048f, 0.050f, 0.0f, 18.0f, 0, 97, true, V(0, 0, 0), V(0, 0, 0), 0.015f},                      // 后头的斜撑
		{V(-1.940f, -0.12f, 0.520f), V(-1.826f, 0.705f, 0.487f), 0.104f, 0.092f, 0.0f, 30.0f, 0, 99, true, V(0, 0, 0), V(0.30f, 1.0f, 0.05f), 0.020f},             // 架轴的前桩，断矮了
		{V(-1.960f, -0.12f, -0.520f), V(-1.980f, 0.960f, -0.486f), 0.100f, 0.086f, 0.0f, 34.0f, 0, 100, true, V(0, 0, 0), V(-0.10f, 1.0f, 0), -0.020f},             // 架轴的后桩
		{V(-0.505f, -0.010f, -0.560f), V(-0.520f, -0.015f, 0.640f), 0.105f, 0.075f, 0.0f, 20.0f, 0, 98, false, V(0, 0, 0), V(0.10f, 0.05f, 1.0f), 0.0f}};           // 地梁
		for (pole& k : o) { k.a = spun(k.a); k.b = spun(k.b); k.na = spun(k.na); k.nb = spun(k.nb); }
		return o; }();
	return P;
}
// 水轮的轴：两根木头十字穿过去，四个头就是拨子，断了一个；一根正压着长杆的左头，锤头就停在半空。前头的桩子断矮了，轴往镜头这边栽
static const v3 HUB = {-1.885f, 0.800f, 0.0f}, W = {0.1600f, -0.1700f, 0.9724f}, X = {0.9868f, 0.0f, -0.1624f}, Y = {0.0276f, 0.9856f, 0.1678f};
static float shaft(v3 p, float* wood, tim* q) {
	const v3 g0 = V(0.8988f * p.x + 0.4384f * p.z, p.y, 0.8988f * p.z - 0.4384f * p.x), e = g0 - HUB; const float t = dot(e, W), a = dot(e, X), b = dot(e, Y), r = std::hypot(a, b);
	if (std::fabs(std::fabs(t) - 0.50f) < 0.16f && r < 0.4f) *wood = smax(*wood, 0.066f - (b > 0 ? std::fabs(a) : r), 0.006f);      // 桩子顶上的豁口，轴颈搁在里头
	const float far0 = std::fmax(r - 0.58f, std::fabs(t) - 0.66f); if (far0 > 0.08f) return far0;
	const float an = std::atan2(b, a); float d = r - 0.168f * (1.0f + 0.05f * std::cos(2.0f * an + 1.0f) + 0.05f * gn(V(t * 1.7f, 2.0f * std::cos(an), 2.0f * std::sin(an)), 741)) + 0.0035f * chips(V(t * 0.55f, a, b), 0.070f, 742);
	d = smax(d, std::fabs(t) - 0.385f + 0.02f * a + 0.003f * chips(V(t, a, b), 0.03f, 743), 0.006f);
	d = std::fmin(d, smax(r - 0.056f, std::fabs(t) - 0.600f, 0.006f));                                       // 两头的轴颈
	tim best = {20.6f + t, a, b};
	static const float S[2][4] = {{-0.80f, 0.020f, 0.310f, 0.570f}, {0.77f, 0.190f, 0.385f, 0.235f}};           // 拨子：朝哪边、在轴上哪儿、两头各伸多长；第二根的一头断了
	for (int i = 0; i < 2; i++) {
		const float c = std::cos(S[i][0]), s = std::sin(S[i][0]), l = c * a + s * b, m = -s * a + c * b, k = t - S[i][1];
		const float g = smax(smax(std::fabs(k) - 0.048f, std::fabs(m) - 0.040f + 0.012f * step01(0.20f, 0.50f, std::fabs(l)), 0.010f), std::fmax(i == 1 ? (l - S[i][3] - spikes(k, m, 0.014f, 0.10f, 745)) * 0.45f : l - S[i][3], -l - S[i][2]), 0.006f) + 0.0025f * chips(V(l * 0.5f, k, m), 0.05f, 746 + i);
		if (g < d) { d = g; best = {25.0f + 2.0f * i + l, k, m}; }
	}
	if (q) *q = best;
	return d;
}
// 锤头：一截砍成八棱的粗木头，越往下越粗，底下砸了多少年，边上翻开花了，裂了几道口子
static float maul(v3 p, float* wood, tim* q) {
	const v3 e = V(0.8988f * p.x + 0.4384f * p.z, p.y, 0.8988f * p.z - 0.4384f * p.x) - HEAD; const float s = dot(e, LU), a = dot(e, LD), b = dot(e, LS), r = std::hypot(a, b), far0 = std::fmax(r - 0.29f, std::fabs(s + 0.125f) - 0.36f);
	if (far0 > 0.08f) return far0;
	const float an = std::atan2(b, a), low = sat((0.17f - s) / 0.59f), R = (mix(0.192f, 0.220f, low) + 0.018f * step01(-0.33f, -0.42f, s) * (0.6f + 0.8f * rnd1((int)std::floor(an * 3.5f + 20.0f), 751))) * (1.0f + 0.03f * gn(V(s * 3.0f, 2.0f * std::cos(an), 2.0f * std::sin(an)), 752));
	const float hew = std::cos(std::fmod(an + 6.2831853f + 0.30f, 0.7853982f) - 0.3926991f) / 0.9239f;                 // 八个砍出来的面
	float d = r * mix(1.0f, hew, 0.75f) - R + 0.0045f * chips(V(s * 0.55f, a, b), 0.075f, 753);
	d = smax(d, s - 0.170f - 0.05f * a + 0.004f * chips(V(s, a, b), 0.035f, 754), 0.012f);
	const float brush = 0.016f * std::fabs(gn(V(a * 34.0f, s * 2.0f, b * 34.0f), 757)) + 0.008f * std::fabs(gn(V(a * 80.0f, s * 4.0f, b * 80.0f), 758));      // 底下砸了多少年：圆了，木丝一撮一撮炸开，像把秃刷子
	d = smax(d + 0.6f * brush * step01(-0.31f, -0.40f, s), (-s - 0.430f + 2.00f * r * r + brush + 0.010f * gn(V(a * 9.0f, 0.5f, b * 9.0f), 755)) * 0.90f, 0.022f);
	static const float C[][3] = {{0.35f, 0.0080f, 0.30f}, {1.55f, 0.0055f, 0.20f}, {2.70f, 0.0070f, 0.24f}, {4.05f, 0.0085f, 0.33f}, {5.20f, 0.0050f, 0.17f}};      // 从底下往上裂的口子：朝哪边、多宽、多高
	for (const auto& c : C) { const float w = c[1] * step01(c[2] - 0.42f, -0.42f, s) + 0.0f, da = an - c[0] - 0.05f * gn(V(s * 9.0f, c[0], 0.5f), 756), side = r * std::sin(da); if (std::cos(da) > 0 && w > 0.0004f) d = smax(d, std::fmin(w - std::fabs(side), r - 0.055f), 0.003f); }
	d = smax(d, -std::fmax(std::fabs(b) - 0.076f, std::fabs(s - 0.018f) - 0.108f), 0.004f);                                 // 穿杆子的方孔，比杆子大一圈
	if (q) *q = {31.0f + s, a + 0.02f, b - 0.03f};
	return d;
}
static float extra(v3 p, float d, tim* q) {
	tim t{}; const float r = shaft(p, &d, &t); if (r < d) { d = r; if (q) *q = t; }
	const float m = maul(p, &d, &t); if (m < d) { d = m; if (q) *q = t; }
	return d;
}
static float damp_at(v3 p, const tim&) { return clampf(0.64f - 0.40f * step01(0.02f, 0.42f, p.y + 0.06f * gn(p * 4.0f, 41)) + 0.10f * gn(p * 5.0f, 42), 0.24f, 0.62f); }
static float ends(const tim& q) { return q.t > 3.19f && q.t < 3.5f ? 0.8f : (q.t > 20.0f && q.t < 21.2f && std::fabs(q.t - 20.6f) > 0.362f && std::hypot(q.a, q.b) > 0.062f ? 0.8f : 0.0f); }      // 长杆头上、轮轴两头的锯口：压平了，不然像海绵
#define CALM(q) ends(q)
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.05f ? d : cracks(d + 0.0055f * gullies(q), q); }      // 竖着一道道雨水冲出来的沟，隔三五厘米一道
extern "C" void prepare() {
	rained_on();
	if (std::getenv("TAPER_FORM")) return;
	const field wet = G;
	fill(G, BOX.lo, BOX.hi, CELL, [&](v3 p) {
		const float d = wet.at(p);
		if (std::fabs(d) > 0.05f) return d;
		touch t; const float k = pile_d(p, &t);
		return t.i >= 0 && (STONES[t.i].seed == BOWL || STONES[t.i].seed == SHARD) && t.cut < 0.030f ? std::fmin(d, k) : d;
	}, 1.6f);
	redistance(G, 2);
	humble(G);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
#define WOODRUNS 0.45f
static const crack CRACK[] = {{V(0, 1, 0), 9.0f, 0.02f, 0.5f, 641}};
static const seam SEAM[] = {{0.42f, 0.012f, 0.014f, 471}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
