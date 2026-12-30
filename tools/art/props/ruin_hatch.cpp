// 盖着板的废梯井（第一章底图 10 号）：地上一个口子，四面用乱石头垒了一圈，左高右低，斜着盖一扇厚木板；底下是石阶，早没人走了。
// 板子烂了一块，看得见底下是黑的；右下头让一块大石头顶着。
// 井圈和板是两件（以后主角从底下把板顶开），原点是同一个，摆在同一处就对上。
//   PART 0 两件一起，只拿来看样子；1 井圈（ruin_hatch_base.cpp）；2 板（ruin_hatch_lid.cpp）
#ifndef PART
#define PART 0
#endif
#include "core.hpp"
#if PART == 2
static const box BOX = {{-1.16f, 0.24f, -0.72f}, {1.14f, 1.36f, 0.80f}};
#else
static const box BOX = {{-1.36f, -0.14f, -1.12f}, {1.42f, 1.36f, 1.22f}};
#endif
#ifndef CELL
#define CELL 0.0052f
#endif
#include "erode.hpp"
#if PART != 1
#define WOODY
#endif
#include "rubble.hpp"

static const float INX = 0.58f, INZ = 0.39f, WIDE = 0.31f;                                           // 口子半宽、半深，墙多厚
static float rim(float x, float z) { return 0.80f - 0.330f * x - 0.20f * z; }                          // 石头垒到多高：左高右低，往镜头这边再低一点
static const v3 UP = norm(V(0.330f, 1.0f, 0.20f));                                                    // 板子朝哪边
static void lay() {
#if PART != 2
	auto wall = [](float x0, float x1, v3 at, float yaw, int seed) {                                  // 一面墙：外头一层、里头一层，转到位
		const size_t from = STONES.size();
		const float c = std::cos(yaw * 0.01745329f), s = std::sin(yaw * 0.01745329f);
		auto world = [&](float u, float w) { return V(at.x + c * u + s * w, 0, at.z - s * u + c * w); };
		auto keep = [&](float u, float y, float h) { const v3 q = world(u, 0); return y + 0.50f * h < rim(q.x, q.z) - 0.012f && u > x0 + 0.07f && u < x1 - 0.07f && !(q.z > INZ - 0.05f && std::fabs(q.x) > INX - 0.04f); };      // 前头两个角让给角石
		auto out = [](float, float y) { return 0.5f * WIDE + 0.05f * (1.0f - y); };
		auto in = [](float, float) { return -0.5f * WIDE; };
		std::vector<cellstone> F = dry(x0, x1, 0.0f, 1.10f, keep, out, 1.0f, 0.175f, seed);
		dry(x0, x1, 0.0f, 1.10f, keep, in, -1.0f, 0.13f, seed + 10);
		pins(F, keep, out, 1.0f, 0.14f, seed + 20);
		shove(from, V(0, 0, 0), -yaw, 0, 0, V(at.x, 0, at.z));
	};
	wall(-INX - WIDE, INX + WIDE, V(0, 0, INZ + 0.5f * WIDE), 0.0f, 9810);                             // 朝镜头
	wall(-INX - WIDE, INX + WIDE, V(0, 0, -INZ - 0.5f * WIDE), 180.0f, 9840);                          // 朝后
	wall(-INZ, INZ, V(-INX - 0.5f * WIDE, 0, 0), -90.0f, 9870);                                        // 左
	wall(-INZ, INZ, V(INX + 0.5f * WIDE, 0, 0), 90.0f, 9900);                                          // 右
	// 前头两个角：大石头一长一短咬着，左边三层半，右边两层
	auto quoin = [](float x, float y, float z, float rx, float ry, float rz, int seed, float yaw, float roll) {
		crag(V(x, y, z), V(rx, ry, rz), {{V(0, 1, 0.03f), ry * 0.96f}, {V(0, -1, 0), ry * 0.96f}, {V(1, 0.04f, 0), rx * 0.96f}, {V(-1, 0.05f, 0.05f), rx * 0.95f}, {V(0.04f, 0.06f, 1), rz * 0.96f}, {V(0, 0.02f, -1), rz * 0.96f}}, seed, yaw, 0, roll);
	};
	quoin(-0.700f, 0.150f, 0.540f, 0.215f, 0.155f, 0.165f, 9921, 2.0f, 0.6f); quoin(-0.755f, 0.420f, 0.480f, 0.150f, 0.118f, 0.225f, 9922, -3.0f, -1.0f); quoin(-0.690f, 0.655f, 0.545f, 0.225f, 0.120f, 0.160f, 9923, 1.5f, -1.5f); quoin(-0.765f, 0.838f, 0.500f, 0.140f, 0.066f, 0.195f, 9924, -4.0f, -9.0f);
	quoin(0.735f, 0.130f, 0.535f, 0.175f, 0.140f, 0.170f, 9926, -2.0f, -0.6f); quoin(0.700f, 0.345f, 0.540f, 0.205f, 0.088f, 0.160f, 9927, 3.0f, -7.0f);
	// 往下的石阶，头两级看得见；右下头顶着板子的大石头
	for (int i = 0; i < 2; i++) crag(V(-0.22f + 0.36f * i, 0.02f - 0.20f * i, 0.0f), V(0.24f, 0.10f, INZ - 0.02f), {{V(0, 1, 0), 0.10f}, {V(0, -1, 0), 0.10f}, {V(1, 0.05f, 0), 0.235f}, {V(-1, 0, 0), 0.235f}, {V(0, 0, 1), INZ - 0.03f}, {V(0, 0, -1), INZ - 0.03f}}, 9930 + i);
	crag(V(1.13f, 0.17f, 0.34f), V(0.24f, 0.21f, 0.27f), {{V(0.5f, 1, 0.12f), 0.185f}, {V(-1, 0.55f, 0.0f), 0.185f}, {V(1, 0.25f, 0.2f), 0.215f}, {V(0.15f, 0.1f, 1), 0.245f}, {V(0, 0, -1), 0.25f}, {V(0, -1, 0), 0.20f}}, 9941);
	for (int i = 0; i < 7; i++) { const float r = 0.13f * (0.45f + 0.65f * sqr(rnd1(i, 9951))); falling(V(-1.05f + 0.50f * rnd1(i, 9952), 0.22f + 0.15f * i, 0.86f + 0.22f * rnd1(i, 9953)), V(r * 1.5f, r * 0.72f, r), 9960 + i, 360.0f * rnd1(i, 9954), 30.0f * (rnd1(i, 9955) - 0.5f), 0); }
#else
	guard(V(-0.1f, 0.5f, -0.1f), V(0.1f, 0.6f, 0.1f));
#endif
#ifndef UNSETTLED
#if PART != 2
	#include "settled/ruin_hatch.inc"
#endif
#endif
}
static float soil(v3 p) {
#if PART == 2
	(void)p; return 9.0f;
#else
	static const float M[][5] = {{-0.80f, 0.86f, 0.80f, 0.42f, 0.10f}, {0.75f, 0.88f, 0.62f, 0.40f, 0.08f}, {1.10f, -0.10f, 0.40f, 0.85f, 0.09f}, {-1.05f, -0.10f, 0.42f, 0.85f, 0.10f}};
	const float w = 0.024f * gn(p * 3.7f, 66) + 0.010f * gn(p * 11.0f, 67);
	float d = p.y < 0.7f ? mound(p, M) : 9.0f;
	const float hole = std::fmax(std::fabs(p.x) - INX, std::fabs(p.z) - INZ);                          // 口子里没有土
	d = std::fmax(d, -hole + 0.03f);
	const float ring = std::fmax(std::fmax(std::fabs(p.x) - INX - WIDE, std::fabs(p.z) - INZ - WIDE), -hole);
	return smin(d, smax(ring + 0.10f + w, p.y - rim(p.x, p.z) + 0.10f + w, 0.05f), 0.05f);
#endif
}
#if PART != 1
// ---------------- 板：四块厚板并着，底下两根横档；第三块烂断了 ----------------
#include "poles.hpp"
static const float PITH[2] = {0.030f, -0.060f};
static const float RINGW = 0.018f, RELIEF = 0.0040f;
static const knot KNOT[] = {{0.62f, 90.0f, 0.020f}, {5.95f, 90.0f, 0.024f}, {11.10f, 90.0f, 0.018f}, {15.60f, 90.0f, 0.022f}};
static const split SPLIT[] = {{90.0f, -0.1f, 0.85f, 0.0060f, 0.030f, 1}, {90.0f, 6.0f, 7.1f, 0.0070f, 0.034f, 2}, {90.0f, 11.3f, 12.0f, 0.0060f, 0.030f, 3}, {90.0f, 15.0f, 15.9f, 0.0055f, 0.028f, 4}};
static float damp_at(v3 p, const tim& q) { return sat(0.42f + 0.55f * step01(0.35f, 1.0f, p.x) + 0.25f * gn(V(q.t * 2.0f, q.a * 9.0f, 0.5f), 41)); }
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> P;
		const v3 along = norm(cross(UP, V(0, 0, 1)) * 1.0f), side = norm(cross(along, UP));             // 顺着坡往右下；横着
		auto at = [&](float a, float s, float up) { return V(0, 0.80f, 0) + along * a + side * s + UP * up; };
		const float Z[4] = {-0.455f, -0.155f, 0.150f, 0.462f}, W[4] = {0.148f, 0.140f, 0.152f, 0.146f}, A[4] = {-1.00f, -0.90f, -1.07f, -0.95f}, B[4] = {0.90f, 1.10f, 0.14f, 1.00f};
		for (int i = 0; i < 4; i++) P.push_back({at(A[i], Z[i], 0.060f + 0.006f * i), at(B[i], Z[i] + (i == 3 ? 0.028f : (i == 1 ? 0.004f : -0.012f)), 0.052f + 0.012f * (i & 1)), W[i], 0.030f, 0.0f, 5.0f * i, i == 2 ? 1 : 0, 31 + i, false, V(0, 0, 0), V(0, 0, 0), 0.010f});
		P.push_back({at(0.60f, 0.158f, 0.022f), at(0.99f, 0.142f, 0.056f), 0.140f, 0.028f, 0.0f, 25.0f, 2, 41, false, V(0, 0, 0), V(0, 0, 0), 0.0f});      // 断掉那块剩在下头的一截
		P.push_back({at(-0.62f, -0.60f, 0.002f), at(-0.60f, 0.60f, 0.004f), 0.052f, 0.030f, 0.0f, 30.0f, 0, 42, false, V(0, 0, 0), V(0, 0, 0), 0.0f});      // 横档
		P.push_back({at(0.52f, -0.59f, 0.002f), at(0.55f, 0.61f, 0.004f), 0.052f, 0.030f, 0.0f, 35.0f, 0, 43, false, V(0, 0, 0), V(0, 0, 0), 0.0f});
		return P;
	}();
	return P;
}
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d > 0.03f ? d : cracks(d, q); }
#endif
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.16f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.05f, 0.012f, 0.014f, 371}, {0.55f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
