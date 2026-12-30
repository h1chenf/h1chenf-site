// 拦着的口子（第一章底图 21 号，下沉坊的入口）：崖边矮墙上开的一个口，往下是石阶，让人拿木头叉死了。
// 两边是断墙头，左高右低，往外头塌下去；当中一根拆来的房梁从左脚斜撑到右墙头上，另一根压着它反着叉过来，后头还横着一块破板；脚底下滚了几块大石头抵着。
// 木头中间全是空的，后头的亮雾透得过来，人从前头走过去看得见。叉着的木头不往两根柱子上架横梁，不成门。
// 两件，原点是同一个（口子正中的地面，墙面在 z 0）：以后打开了，只拿走拦路的那件。
//   PART 0 两件一起，只拿来看样子；1 断墙头和门槛石（ruin_barred_base.cpp）；2 拦路的木头和石头（ruin_barred_bar.cpp）
//   PART 3 单根的（ruin_barred_one.cpp）：山石底下的口子用。一根粗梁从左上斜着栽到右下，头上断了，扎在泥里，两块石头都在右边抵着；左下那一大块全空着，一眼看出钻得进去。叉着的那件缩小了像一张脸
#ifndef PART
#define PART 0
#endif
#include "core.hpp"
#if PART == 3
static const box BOX = {{-1.98f, -0.14f, -0.62f}, {2.92f, 2.26f, 0.98f}};
#elif PART == 2
static const box BOX = {{-1.98f, -0.14f, -0.46f}, {2.24f, 1.62f, 0.92f}};
#else
static const box BOX = {{-2.42f, -0.14f, -0.92f}, {2.42f, 1.62f, 0.98f}};
#endif
#ifndef CELL
#define CELL 0.0066f
#endif
#include "erode.hpp"
#if PART != 1
#define WOODY
#endif
#include "rubble.hpp"

static const float DEEP = 0.46f;                                                                      // 墙多厚
static float crest(float x) {                                                                         // 两边墙头断到多高：一级一级往外塌
	if (x < 0) return x > -1.80f ? 0.82f : (x > -2.04f ? 0.54f : 0.28f);
	return x < 1.74f ? 0.84f : (x < 1.96f ? 0.46f : 0.24f);
}
static void lay() {
#if PART < 2
	auto side = [](float x0, float x1, float s, int seed) {                                            // 一边的断墙头：两层，正对镜头的一层、背后一层
		auto keep = [&](float x, float y, float h) { return y + 0.45f * h < crest(x) + 0.02f && x > x0 && x < x1 && s * x > 1.56f; };
		auto face = [](float, float y) { return 0.03f - 0.05f * y; };
		auto back = [](float, float) { return -DEEP; };
		std::vector<cellstone> F = dry(x0, x1, 0.0f, 1.0f, keep, face, 1.0f, 0.19f, seed);
		dry(x0, x1, 0.0f, 1.0f, keep, back, -1.0f, 0.17f, seed + 10);
		pins(F, keep, face, 1.0f, 0.14f, seed + 20);
	};
	side(-2.26f, -1.17f, -1.0f, 10110);
	side(1.17f, 2.24f, 1.0f, 10140);
	for (ash& s : STONES) if (s.seed == 59300) s.at.y = -90.0f;                                         // 左边墙头外沿孤零零剩的一小块，底下没有东西托着
	// 口子两边的角石：一长一短码着，一边三块；木头就压在顶上那块的里口上
	auto quoin = [](float x, float y, float rx, float ry, int seed, float yaw, float roll) {
		return &crag(V(x, y, -0.5f * DEEP + 0.01f), V(rx, ry, 0.5f * DEEP + 0.02f), {{V(0, 1, 0.03f), ry * 0.96f}, {V(0, -1, 0), ry * 0.96f}, {V(1, 0.05f, 0), rx * 0.95f}, {V(-1, 0.03f, 0.04f), rx * 0.95f}, {V(0.05f, 0.06f, 1), 0.5f * DEEP + 0.012f}, {V(0, 0, -1), 0.5f * DEEP + 0.01f}}, seed, yaw, 0, roll);
	};
	quoin(-1.375f, 0.135f, 0.205f, 0.150f, 10171, 1.5f, 0.6f); quoin(-1.330f, 0.400f, 0.160f, 0.118f, 10172, -2.0f, -0.8f); quoin(-1.430f, 0.655f, 0.260f, 0.140f, 10173, 1.0f, 1.2f);
	quoin(1.355f, 0.150f, 0.185f, 0.165f, 10181, -1.5f, -0.5f); quoin(1.395f, 0.435f, 0.225f, 0.125f, 10182, 2.0f, 0.8f); quoin(1.375f, 0.690f, 0.205f, 0.135f, 10183, -3.0f, 1.0f);
	// 门槛石：三块踩亮了的扁石头，往下的石阶从这儿开始
	flag(V(-0.80f, 0.006f, -0.20f), 0.36f, 0.29f, 0.090f, 10191, 6.0f, 0.6f, 0.5f).mud = 0; flag(V(-0.02f, 0.010f, -0.19f), 0.43f, 0.31f, 0.100f, 10192, -3.0f, -0.5f, -0.6f).mud = 0; flag(V(0.80f, 0.004f, -0.21f), 0.35f, 0.28f, 0.085f, 10193, 4.0f, 0.7f, -0.8f).mud = 0;
	// 从两边墙头掉下来的
	for (int i = 0; i < 8; i++) { const float r = 0.13f * (0.45f + 0.70f * sqr(rnd1(i, 10201))); falling(V(1.72f + 0.40f * rnd1(i, 10202), 0.30f + 0.15f * i, 0.26f + 0.30f * rnd1(i, 10203)), V(r * (1.35f + 0.5f * rnd1(i, 10204)), r * (0.62f + 0.25f * rnd1(i, 10205)), r), 10210 + i, 360.0f * rnd1(i, 10206), 40.0f * (rnd1(i, 10207) - 0.5f), 0); }
	for (int i = 0; i < 6; i++) { const float r = 0.12f * (0.45f + 0.70f * sqr(rnd1(i, 10221))); falling(V(-2.10f + 0.34f * rnd1(i, 10222), 0.30f + 0.15f * i, 0.24f + 0.26f * rnd1(i, 10223)), V(r * (1.35f + 0.5f * rnd1(i, 10224)), r * (0.62f + 0.25f * rnd1(i, 10225)), r), 10230 + i, 360.0f * rnd1(i, 10226), 40.0f * (rnd1(i, 10227) - 0.5f), 0); }
#endif
#if PART == 3
	// 一大一小，都在右边：大的顶着梁头，小的在梁底下前头一点，断口从两块当中露出来
	{ ash& s = crag(V(2.16f, 0.190f, 0.20f), V(0.43f, 0.31f, 0.33f), {{V(0.36f, 1, 0.10f), 0.250f}, {V(-1, 0.62f, 0.10f), 0.360f}, {V(-0.45f, 0.40f, 1), 0.300f}, {V(1, 0.34f, 0.22f), 0.370f}, {V(0.30f, 0.20f, 1), 0.305f}, {V(0.1f, 0.05f, -1), 0.31f}, {V(0, -1, 0), 0.26f}}, 10251, 10.0f, 0.0f, 5.0f); s.wear = 0.024f; }
	{ ash& s = crag(V(1.44f, 0.085f, 0.58f), V(0.235f, 0.165f, 0.190f), {{V(0.45f, 1, 0.1f), 0.122f}, {V(-1, 0.6f, 0.1f), 0.190f}, {V(1, 0.3f, 0.3f), 0.190f}, {V(0.1f, 0.25f, 1), 0.160f}, {V(0, 0, -1), 0.16f}, {V(0, -1, 0), 0.14f}}, 10252, -24.0f, 0.0f, -8.0f); s.wear = 0.022f; }
#elif PART != 1
	// 抵着木头脚的大石头：右边一块顶大的，左边两块
	crag(V(0.98f, 0.17f, 0.45f), V(0.37f, 0.25f, 0.29f), {{V(0.40f, 1, 0.16f), 0.200f}, {V(-1, 0.55f, 0.05f), 0.300f}, {V(-0.55f, 0.35f, 1), 0.270f}, {V(1, 0.30f, 0.25f), 0.330f}, {V(0.30f, 0.20f, 1), 0.275f}, {V(0.1f, 0.05f, -1), 0.27f}, {V(0, -1, 0), 0.22f}}, 10241);
	crag(V(-0.86f, 0.12f, 0.36f), V(0.27f, 0.18f, 0.22f), {{V(0.42f, 1, 0.12f), 0.150f}, {V(-1, 0.45f, 0.1f), 0.225f}, {V(1, 0.30f, 0.2f), 0.230f}, {V(0.12f, 0.16f, 1), 0.195f}, {V(0, 0, -1), 0.20f}, {V(0, -1, 0), 0.17f}}, 10242);
	crag(V(-0.40f, 0.06f, 0.40f), V(0.20f, 0.13f, 0.17f), {{V(0.20f, 1, -0.10f), 0.105f}, {V(-1, 0.4f, 0.2f), 0.165f}, {V(1, 0.50f, 0.1f), 0.160f}, {V(-0.1f, 0.2f, 1), 0.150f}, {V(0, 0, -1), 0.16f}, {V(0, -1, 0), 0.12f}}, 10243);
	crag(V(0.52f, 0.05f, 0.50f), V(0.16f, 0.11f, 0.14f), {{V(0.35f, 1, 0.1f), 0.085f}, {V(-1, 0.6f, 0.1f), 0.130f}, {V(1, 0.3f, 0.3f), 0.130f}, {V(0.1f, 0.2f, 1), 0.120f}, {V(0, 0, -1), 0.12f}, {V(0, -1, 0), 0.10f}}, 10244);
#endif
#ifndef UNSETTLED
#if PART < 2
	#include "settled/ruin_barred.inc"
#endif
#endif
}
static float soil(v3 p) {
	const float w = 0.024f * gn(p * 3.7f, 66) + 0.010f * gn(p * 11.0f, 67);
#if PART == 3
	static const float M[][5] = {{1.94f, 0.32f, 0.70f, 0.50f, 0.13f}, {2.40f, 0.20f, 0.46f, 0.44f, 0.08f}};      // 梁头扎进去，泥拱起来一堆
	return p.y < 0.5f ? mound(p, M) + 0.4f * w : 9.0f;
#elif PART == 2
	static const float M[][5] = {{0.98f, 0.52f, 0.60f, 0.40f, 0.11f}, {-0.78f, 0.42f, 0.55f, 0.34f, 0.09f}, {0.40f, 0.46f, 0.40f, 0.26f, 0.05f}};
	return p.y < 0.5f ? mound(p, M) + 0.4f * w : 9.0f;
#else
	static const float M[][5] = {{-1.78f, 0.18f, 0.90f, 0.56f, 0.080f}, {1.86f, 0.20f, 0.95f, 0.62f, 0.075f}, {0.0f, 0.18f, 1.45f, 0.28f, 0.045f}, {-1.75f, -0.62f, 0.60f, 0.34f, 0.08f}, {1.75f, -0.62f, 0.60f, 0.34f, 0.08f}};
	float d = p.y < 0.6f ? mound(p, M) : 9.0f;
	const float in = std::fmax(1.24f - std::fabs(p.x), std::fabs(p.x) - 2.16f), top = crest(p.x + 0.03f * gn(p * 4.0f, 68));      // 墙心的泥
	return smin(d, smax(std::fmax(std::fabs(p.z + 0.5f * DEEP) - 0.5f * DEEP + 0.10f, in + 0.05f) + w, p.y - top + 0.13f + w, 0.05f), 0.05f);
#endif
}
#if PART != 1
// ---------------- 木头：两根叉着的房梁，后头一块破板 ----------------
#define EXTRA
#include "poles.hpp"
static const float PITH[2] = {0.022f, -0.030f};
static const float RINGW = 0.016f, RELIEF = 0.0042f;
#if PART == 3
static const knot KNOT[] = {{0.56f, 200.0f, 0.026f}, {1.60f, 100.0f, 0.034f}, {3.02f, 170.0f, 0.028f}};
static const split SPLIT[] = {{190.0f, -0.1f, 1.72f, 0.0110f, 0.060f, 1}, {168.0f, 1.90f, 4.3f, 0.0125f, 0.070f, 2}, {95.0f, 0.8f, 2.9f, 0.0095f, 0.050f, 3}};
#else
static const knot KNOT[] = {{0.72f, 90.0f, 0.030f}, {2.30f, 20.0f, 0.026f}, {10.95f, 60.0f, 0.028f}, {12.10f, 100.0f, 0.022f}, {21.10f, 90.0f, 0.020f}};
static const split SPLIT[] = {{80.0f, -0.1f, 1.45f, 0.0105f, 0.060f, 1}, {190.0f, 1.55f, 3.2f, 0.0085f, 0.050f, 2}, {75.0f, 10.8f, 12.6f, 0.0095f, 0.055f, 3}, {200.0f, 10.0f, 11.1f, 0.0080f, 0.045f, 4}, {90.0f, 20.2f, 21.6f, 0.0060f, 0.030f, 5}};
#endif
static float damp_at(v3 p, const tim& q) { return sat(std::fmax(step01(0.36f, 0.02f, p.y + 0.05f * gn(p * 5.0f, 41)), 0.38f + 0.22f * gn(V(q.t * 2.0f, q.a * 9.0f, 0.5f), 42))); }
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = {
#if PART == 3
		{V(-1.70f, 1.930f, -0.29f), V(1.96f, -0.030f, 0.25f), 0.122f, 0.140f, 5.0f, 0.0f, 0, 71, false, V(0, 0, 0), V(0, 0, 0), -0.034f},       // 从左上到右下，右头断了扎在泥里（断口在 extra() 里）
#else
		{V(-1.02f, 0.060f, 0.10f), V(2.04f, 1.290f, -0.20f), 0.082f, 0.094f, 4.0f, 0.0f, 1, 71, false, V(0, 0, 0), V(0, 0, 0), 0.022f},          // 左脚到右墙头：长的那根，上头断了
		{V(-1.86f, 1.152f, -0.10f), V(0.86f, 0.060f, 0.34f), 0.066f, 0.078f, -6.0f, 10.0f, 2, 72, false, V(0, 0, 0), V(0, 0, 0), -0.026f},        // 压着它反叉过来的
		{V(-1.22f, 0.655f, -0.17f), V(1.16f, 0.560f, -0.13f), 0.018f, 0.098f, 3.0f, 20.0f, 1, 73, false, V(0, 0, 0), V(0, 0, 0), 0.018f},        // 后头横着的破板
#endif
	};
	return P;
}
static float extra(v3 p, float d, tim*) {                                                             // 长的那根是房梁拆下来的：身上留着两个空榫眼，一头有个搭榫的缺口
	const pole& k = poles()[0];
	const v3 ba = k.b - k.a; const float l = len(ba); const v3 t = ba * (1.0f / l), x = norm(cross(V(0, 1, 0), t)), y = cross(t, x), e = p - k.a;
	const float z = dot(e, t), u = dot(e, x), v = dot(e, y);
	if (std::hypot(u, v) > 0.25f) return d;
#if PART == 3
	d = smax(d, (z - (l - 0.36f) - spikes(u, v, 0.030f, 0.44f, 191) + 2.3f * (v + 0.25f * u)) * 0.24f, 0.003f);                        // 右头断了：上半截先撕掉，剩底下那半截拖着长刺扎进泥里
	d = smax(d, -smax(smax(std::fabs(z - 0.95f) - 0.085f, std::fabs(v - 0.010f) - 0.030f, 0.008f), -0.055f + u, 0.008f), 0.006f);      // 榫眼从朝镜头那面往里凿
	d = smax(d, -smax(smax(std::fabs(z - 2.28f) - 0.075f, std::fabs(v + 0.004f) - 0.030f, 0.008f), -0.055f + u, 0.008f), 0.006f);
	return smax(d, -std::fmax(z - 0.30f + 0.02f * gn(p * 9.0f, 79), 0.012f - v + 0.010f * gn(p * 14.0f, 78)), 0.008f);            // 左头原来跟别的梁搭着：上半截削掉一块
#endif
	auto slot = [&](float at, float half, float wide, float from) { return smax(smax(std::fabs(z - at) - half, std::fabs(v - 0.006f) - wide, 0.006f), from - u * -1.0f, 0.006f); };      // 从朝镜头那面往里凿
	d = smax(d, -slot(0.92f, 0.070f, 0.024f, -0.045f), 0.005f);
	return smax(d, -slot(2.42f, 0.062f, 0.024f, -0.045f), 0.005f);
}
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.03f ? d : cracks(d, q); }
#endif
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
#if PART == 3
#define WOODRUNS 0.45f
#endif
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.16f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.05f, 0.012f, 0.014f, 371}, {0.55f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
