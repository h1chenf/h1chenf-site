// 压着石磨的枯井（第一章底图 2 号）：乱石头垒的井台；一扇大石磨让人拖上来硬压在口上，右边的井台给压塌了，石头挤出来一摊，石磨歪着卡在里头，左边的井台反倒比它的边高。
// 井台和石磨是两件（以后主角从底下把石磨顶开），原点是同一个，摆在同一处就对上。
//   PART 0 两件一起，只拿来看样子；1 井台（ruin_drywell_base.cpp）；2 石磨（ruin_drywell_lid.cpp）
// 井口朝上是空的，人能从里头上来：口子里半径 0.43，往下是空的，底下接别的。
#ifndef PART
#define PART 0
#endif
#include "core.hpp"
#if PART == 2
static const box BOX = {{-0.70f, 0.46f, -0.90f}, {1.20f, 1.30f, 1.00f}};
#define CELL 0.0044f
#define WASH 0.14f                   // 石磨是后来才盖上去的，没淋几年雨，槽还利着；雨大了会顺着槽钻出一个个圆坑
#else
static const box BOX = {{-1.46f, -0.14f, -1.12f}, {1.50f, 1.42f, 1.36f}};
#endif
#ifndef CELL
#define CELL 0.0058f
#endif
#include "erode.hpp"
#define MARKS
#define NICKS 46
#define NICK_AT(s, q) step01(0.68f, 0.75f, std::hypot((q).x, (q).z))      // 只磕石磨的边：敲在槽上会成一个个圆窝
#include "rubble.hpp"

enum { STONE = 9701 };
static const v3 MID = {0.0f, 0.0f, -0.02f};
static const float IN = 0.40f, OUT = 0.62f, TOP = 1.14f;                                              // 井口里半径、井台外半径、多高
static const float MR = 0.78f, MH = 0.115f;                                                            // 石磨半径、半厚
static const v3 LIDAT = {0.29f, 0.850f, 0.04f};
static const float LEAN[3] = {14.0f, 9.0f, -15.5f};                                                    // 转、往前栽、往右歪（度）
static float under_lid(float x, float z) {                                                            // 石磨的底在这儿多高：井台垒到这儿为止，不许顶进石磨里
	static const v3 n = []() { ash f; aim(f, LEAN[0], LEAN[1], LEAN[2]); return f.ay; }();
	return LIDAT.y - (n.x * (x - LIDAT.x) + n.z * (z - LIDAT.z) + MH) / n.y;
}
static float crest(float x, float z) {                                                                // 井台垒到多高：石磨底下的，贴着石磨的底；右边给压塌了
	const float a = std::atan2(z - MID.z, x - MID.x) * 57.29578f;
	return under_lid(x, z) - 0.006f - 0.27f * step01(0.42f, 0.90f, std::cos((a - 22.0f) * 0.01745329f));
}
// 石磨上头的：当中方眼，一圈往外开的槽，边上一道箍过东西的浅沟；磨得久，当中凹下去
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed != STONE) return d;
	const float k = std::sqrt(q.x * q.x + q.z * q.z);
	if (q.y > 0) {
		const float t = step01(0.16f, 0.30f, k) * step01(0.70f, 0.58f, k);
		const float dish = 0.016f * t + 0.004f * gn(u * 6.0f, 541) * t;                                  // 磨得久，当中凹下去
		const float a = std::atan2(q.z, q.x) / 6.2831853f * 8.0f, f = a - std::floor(a), x = k * std::sin(f * 0.785398f) + 0.0022f * gn(u * 5.0f, 542);      // 八瓣，每瓣里几道槽，都跟这一瓣的头一条边平行
		const float h = x - 0.074f * std::floor(x / 0.074f + 0.5f), deep = (x < 0.037f ? 0.017f : 0.0135f) * (1.0f - 0.75f * step01(0.60f, 0.73f, k));      // 到边上磨平了，不然像齿轮
		const float cut = step01(-0.0205f, -0.0160f, h) * std::fmin(1.0f, std::fmax(0.0f, (0.0235f - h) / 0.0360f));      // 錾出来的槽一边直着下去，一边斜着上来
		d = std::fmax(d, q.y - s.r.y + dish + deep * cut * step01(0.14f, 0.18f, k) * step01(-0.16f, 0.12f, gn(u * 2.1f, 543)));
	}
	return d;
}
static void lay() {
#if PART != 2
	// 井台：先垒成一面直的，再卷起来。右前头塌了一截
	const float R = 0.5f * (IN + OUT), L = 6.2831853f * R;
	auto keep = [&](float u, float y, float h) { const float a = (250.0f - u / R * 57.29578f) * 0.01745329f; return y + 0.50f * h < crest(MID.x + R * std::cos(a), MID.z + R * std::sin(a)) && u > 0.0f && u < L; };
	auto face = [&](float, float y) { return 0.5f * (OUT - IN) + 0.055f * (1.0f - y / TOP); };
	auto back = [&](float, float) { return -0.5f * (OUT - IN); };
	std::vector<cellstone> F = dry(0.0f, L, 0.0f, TOP, keep, face, 1.0f, 0.185f, 9715);
	dry(0.0f, L, 0.0f, TOP, keep, back, -1.0f, 0.13f, 9725);
	pins(F, keep, face, 1.0f, 0.16f, 9735);
	curl(0, MID, R, 0.0f, 250.0f);
	for (int i = 0; i < 9; i++) {                                                                       // 石磨底下垫的几块薄石片，塞在高低不平的地方
		const float a = (150.0f + 24.0f * i + 14.0f * rnd1(i, 9741)) * 0.01745329f, x = MID.x + (R + 0.05f) * std::cos(a), z = MID.z + (R + 0.05f) * std::sin(a), r = 0.10f + 0.05f * rnd1(i, 9742);
		lump(V(x, crest(x, z) - 0.030f, z), V(r * 1.3f, 0.034f, r), 9743 + i, 360.0f * rnd1(i, 9744), 8.0f * (rnd1(i, 9745) - 0.5f), 8.0f * (rnd1(i, 9746) - 0.5f)).mud = 0;
	}
	// 右边让石磨压得往外挤出来的几块，石磨的低边就搁在它们身上
	crag(V(0.80f, 0.150f, 0.13f), V(0.25f, 0.18f, 0.28f), {{V(0.25f, 1, 0.10f), 0.165f}, {V(-1, 0.10f, 0), 0.235f}, {V(1, 0.45f, 0.1f), 0.215f}, {V(0.10f, 0.25f, 1), 0.255f}, {V(0, 0.1f, -1), 0.26f}, {V(0, -1, 0), 0.17f}}, 9791, 12.0f);
	crag(V(0.76f, 0.425f, 0.04f), V(0.21f, 0.125f, 0.25f), {{V(0.30f, 1, 0.12f), 0.112f}, {V(-1, 0.10f, 0), 0.215f}, {V(1, 0.35f, 0.1f), 0.205f}, {V(0.15f, 0.20f, 1), 0.230f}, {V(0, 0.1f, -1), 0.235f}, {V(0, -1, 0), 0.115f}}, 9792, -8.0f, 0, -9.0f);
	crag(V(0.66f, 0.330f, 0.42f), V(0.20f, 0.120f, 0.17f), {{V(0.20f, 1, 0.25f), 0.108f}, {V(-1, 0.10f, 0), 0.185f}, {V(1, 0.30f, 0.1f), 0.180f}, {V(0.05f, 0.25f, 1), 0.150f}, {V(0, 0.1f, -1), 0.160f}, {V(0, -1, 0), 0.110f}}, 9793, 24.0f, 7.0f, -12.0f);
	// 左边井台顶上没掉的两块大的，顶在石磨的边上，把它卡住
	crag(V(-0.560f, 0.905f, 0.130f), V(0.165f, 0.115f, 0.235f), {{V(-0.10f, 1, 0.05f), 0.102f}, {V(-1, 0.12f, 0.05f), 0.150f}, {V(1, 0.20f, 0.0f), 0.150f}, {V(-0.10f, 0.15f, 1), 0.215f}, {V(0, 0.1f, -1), 0.220f}, {V(0, -1, 0), 0.105f}}, 9794, 9.0f, 3.0f, -7.0f);
	crag(V(-0.470f, 0.925f, -0.345f), V(0.215f, 0.125f, 0.185f), {{V(0.08f, 1, 0.05f), 0.112f}, {V(-1, 0.18f, 0.05f), 0.200f}, {V(1, 0.10f, 0.0f), 0.195f}, {V(0.10f, 0.15f, 1), 0.165f}, {V(0, 0.1f, -1), 0.170f}, {V(0, -1, 0), 0.115f}}, 9795, 32.0f, 0, -9.0f);
	// 塌下来的，右前头一小摊；左边倒着一根撬石磨用的石头条
	for (int i = 0; i < 13; i++) { const float r = 0.14f * (0.42f + 0.70f * sqr(rnd1(i, 9751))); falling(V(0.80f + 0.46f * rnd1(i, 9752), 0.25f + 0.16f * i, 0.52f + 0.36f * rnd1(i, 9753)), V(r * (1.35f + 0.5f * rnd1(i, 9754)), r * (0.62f + 0.25f * rnd1(i, 9755)), r), 9760 + i, 360.0f * rnd1(i, 9756), 40.0f * (rnd1(i, 9757) - 0.5f), 0); }
	{ ash& s = beam(V(-1.36f, 0.055f, 0.62f), V(-0.30f, 0.075f, 1.02f), 0.085f, 0.070f, 9781, 12.0f); s.tone = 0.86f; }
#endif
#if PART != 1
	{ ash& s = put(LIDAT, V(MR, MH, MR * 0.985f), STONE, LEAN[0], LEAN[1], LEAN[2]); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.0f; s.hole = 0.080f; s.wear = 0.022f; s.tone = 0.92f; s.old = 0.7f; snap(s, V(-0.93f, 0.12f, 0.36f), 0.565f, 1.0f); }      // 左前头磕掉一块边
#endif
#ifndef UNSETTLED
#if PART != 2
	#include "settled/ruin_drywell.inc"
	for (ash& s : STONES) if (s.loose > 0 && s.at.y > 0.50f) s.at.y = -90.0f;                             // 落在石磨上头的不要：石磨以后要拿走
#endif
#endif
}
static float soil(v3 p) {
#if PART == 2
	(void)p; return 9.0f;
#else
	static const float M[][5] = {{0.86f, 0.55f, 0.62f, 0.48f, 0.13f}, {-0.60f, 0.38f, 0.72f, 0.52f, 0.09f}, {0.10f, 0.76f, 0.70f, 0.38f, 0.07f}, {-0.82f, -0.35f, 0.50f, 0.55f, 0.10f}, {0.82f, -0.40f, 0.50f, 0.55f, 0.09f}};
	const float x = p.x - MID.x, z = p.z - MID.z, k = std::hypot(x, z), w = 0.026f * gn(p * 3.7f, 66) + 0.010f * gn(p * 11.0f, 67);
	float d = p.y < 0.7f ? mound(p, M) : 9.0f;
	d = std::fmax(d, IN + 0.05f - k);                                                                 // 井口里没有土
	const float top = crest(p.x, p.z);
	return smin(d, smax(std::fabs(k - 0.5f * (IN + OUT)) - 0.5f * (OUT - IN) + 0.105f + w, p.y - top + 0.12f + w, 0.05f), 0.05f);      // 两层石头当中填的泥
#endif
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.16f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.05f, 0.012f, 0.014f, 371}, {0.55f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define RETONE {9701, 0.74f}                              // 石磨那一大面正朝着光，压半档，湿亮的地方别过 7
#define OWN_RELIEF
#include "masonry_skin.hpp"
// 石磨上的槽淋过雨软了，照錾子錾的样子再刻一遍：一边直着下去，一边斜着上来，棱上崩着小口；磨得久的地方浅，靠边一圈磨平了
static float own_relief(const touch& t, v3 p, v3 n, float d, float r) {
	const ash& s = STONES[t.i];
	if (s.seed != STONE || t.q.y < 0.0f) return r;
	const v3 q = t.q, u = tint(s, q);
	const float k = std::sqrt(q.x * q.x + q.z * q.z), in = step01(0.140f, 0.170f, k) * step01(0.745f, 0.690f, k) * step01(0.55f, 0.85f, dot(n, s.ay));
	if (in < 0.01f) return r;
	const float w = step01(0.16f, 0.30f, k) * step01(0.70f, 0.58f, k), dish = 0.016f * w + 0.004f * gn(u * 6.0f, 541) * w;
	const float a = std::atan2(q.z, q.x) / 6.2831853f * 8.0f, f = a - std::floor(a), x = k * std::sin(f * 0.785398f) + 0.0022f * gn(u * 5.0f, 542) + 0.0016f * chips(u, 0.022f, 548);
	const float h = x - 0.074f * std::floor(x / 0.074f + 0.5f), deep = (x < 0.037f ? 0.017f : 0.0135f) * (1.0f - 0.75f * step01(0.60f, 0.73f, k));
	const float cut = step01(-0.0205f, -0.0175f, h) * std::fmin(1.0f, std::fmax(0.0f, (0.0235f - h) / 0.0360f));
	const float left = step01(-0.16f, 0.12f, gn(u * 2.1f, 543)), e = q.y - s.r.y + dish + deep * cut * step01(0.14f, 0.18f, k) * left;
	return mix(r, e + (r - d) * 0.8f + 0.0012f * facets(p, 0.016f, 551), 0.85f * in * left);      // 磨平了的那几片不动，留着雨水的样子
}
