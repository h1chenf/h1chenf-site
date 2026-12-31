// 石碾子：乱石垒的圆墩子，上头的碾盘顺着当中裂成两半。左半还搁在墩子上，右半塌下来，断口挂在墩子肩上，圆边杵在地上。
// 碾砣从盘上滚下来立在地上，抵着塌下来的那半扇：圆头正对着人，当中的方眼是通的，后头的天光从眼里透过来。木头架子早没了，只剩盘当中一截短桩，和掉在前头的一根断轴。
// 影子：一个有方眼的圆，旁边一道斜坡、一张平的厚盘。认碾子就认那个圆和那个眼：圆的边最多磕掉两小块，眼后头不许摆东西；旁边别支长杆子（像带轮子的炮，也像一堆石板插着棍）。
#include "core.hpp"
static const box BOX = {{-1.72f, -0.14f, -1.06f}, {1.52f, 1.04f, 1.24f}};
#ifndef CELL
#define CELL 0.0050f
#endif
#include "erode.hpp"
#define WOODY
#define MARKS
#define NICKS 60
#define NICK_AT(s, q) step01(0.10f, 0.16f, std::hypot((q).x, (q).z))                          // 轴眼边上不崩，不然眼豁成一个大坑
#include "rubble.hpp"

enum { DISC = 9001, ROLL = 9002 };
static const v3 MID = {-0.66f, 0.0f, -0.12f};                                                         // 墩子站在哪儿
static const float DR = 0.86f, DH = 0.088f, DY = 0.56f;                                               // 碾盘半径、半厚、多高
static const float RR = 0.485f, RW = 0.150f, EYE = 0.082f;                                              // 碾砣半径、半厚、方眼半宽。眼要大、砣要薄，镜头偏二十来度还看得穿
static const v3 ROLLAT = {0.88f, 0.460f, 0.36f};                                                      // 碾砣在哪儿
static inline v3 axle() { return norm(V(-0.105f, 0.035f, 1.0f)); }                                    // 圆头朝哪边：对着人，稍稍转开一点，右边的圆边才接得到光
// 盘面和碾砣上的磨痕
static float marks(const ash& s, v3 q, v3 u, float d) {
	if (s.seed == DISC && q.y > 0) {
		float k = std::sqrt(q.x * q.x + q.z * q.z), t = step01(0.30f, 0.38f, k) * step01(0.71f, 0.64f, k);     // 碾砣走的那一圈
		d = std::fmax(d, q.y - s.r.y + 0.022f * t + 0.004f * gn(u * 6.0f, 541) * t);
		float a = std::atan2(q.z, q.x) / 6.2831853f * 40.0f + 0.35f * gn(u * 4.0f, 542), f = std::fabs(a - std::floor(a) - 0.5f) * 6.2831853f * k / 40.0f;      // 凿出来的一道道，朝四面开
		d = std::fmax(d, q.y - s.r.y + 0.0065f * step01(0.011f, 0.003f, f) * (1.0f - 0.85f * t) * step01(0.14f, 0.20f, k) * step01(0.0f, 0.3f, gn(u * 2.3f, 543) + 0.35f));
	}
	if (s.seed == ROLL) {
		const float k = std::hypot(q.x, q.z), an = std::atan2(q.z, q.x), side = std::fabs(q.y);
		d = std::fmax(d, k - RR + 0.010f + 0.012f * gn(V(q.x / k * 1.7f, 0.5f, q.z / k * 1.7f), 551) + 0.0070f * chips(u, 0.085f, 552));      // 手凿的圆
		{ const float a = an / 6.2831853f * 30.0f + 0.4f * q.y / RW + 0.30f * gn(u * 4.0f, 544), f = std::fabs(a - std::floor(a) - 0.5f) * 6.2831853f * k / 30.0f; d = std::fmax(d, k - RR + 0.0095f * step01(0.015f, 0.004f, f) * step01(0.40f, -0.15f, gn(u * 1.7f, 545))); }      // 滚面上凿的斜道道
		d = std::fmax(d, side - RW + 0.020f * step01(0.185f, 0.205f, k) + 0.010f * step01(0.30f, RR, k) + 0.0040f * gn(u * 5.0f, 553));      // 圆头：当中一圈轮毂高出两指，外头平着
		{ const float a = an / 6.2831853f * 44.0f + 0.5f * gn(u * 5.0f, 554), f = std::fabs(a - std::floor(a) - 0.5f) * 6.2831853f * k / 44.0f; d = std::fmax(d, side - RW + 0.020f + 0.0050f * step01(0.010f, 0.003f, f) * step01(0.22f, 0.26f, k) * step01(-0.30f, 0.10f, gn(u * 2.6f, 555))); }      // 圆头上朝四面开的凿子印
		const float e = EYE + 0.022f * std::pow(sat(side / RW), 3.0f) + 0.0035f * gn(u * 12.0f, 556);      // 方眼：通的，两头让轴磨得往外敞
		d = smax(d, -smax(std::fabs(q.x) - e, std::fabs(q.z) - e, 0.020f), 0.006f);
		static const float BITE[][3] = {{-2.30f, 0.080f, 0.0f}, {0.62f, 0.036f, 0.0f}};                   // 圆边上磕掉的两块：朝哪边、多深。左上那口大，影子上看得见，不然一个圆一个方眼像枚铜钱
		for (const float* b : BITE) { float w = an - b[0]; w -= 6.2831853f * std::floor(w / 6.2831853f + 0.5f); const float cut = k * std::cos(w) - RR + b[1] * (1.0f - 0.5f * sat((RW - q.y) / (2.0f * RW))) + 0.016f * facets(u, 0.07f, 557); if (std::fabs(w) < 0.8f) { TORN = std::fmin(TORN, std::fabs(cut)); d = smax(d, cut, 0.003f); } }
		return d;
	}
	return d;
}

// 墩子里头填的土有多高：往右塌下去，前头也陷了一块。正对着光又正好侧着给人看的一片平土会亮成一条条拉长的丝，所以让它朝前斜，再嵌上垫芯的碎石头
static float plug(float x, float z) { return 0.43f - 0.95f * std::fmax(x + 0.06f, 0.0f) - 0.85f * std::fmax(z + 0.05f, 0.0f); }
static void lay() {
	// 墩子：先垒成一面直的，再卷起来。右边塌了一个口
	const float R = 0.60f, L = 6.2831853f * 0.60f;
	auto lost = [&](float u) { float a = 235.0f - u / R * 57.29578f; return std::cos((a - 8.0f) * 0.01745329f); };       // 1 在塌口正中（右边偏前）
	auto keep = [](float u, float y, float h) { return y + 0.32f * h < 0.49f && u > 0.0f && u < 6.2831853f * 0.60f; };
	auto face = [](float, float y) { return 0.36f - 0.06f * y; };
	dry(0.0f, L, 0.0f, 0.50f, keep, face, 1.0f, 0.165f, 5105);
	std::vector<float> U; for (ash& s : STONES) U.push_back(s.at.x);
	curl(0, MID, R, 0.36f, 235.0f);
	for (size_t i = 0; i < U.size(); i++) {
		ash& s = STONES[i];
		const float c = lost(U[i]);
		if (c < 0.60f || s.at.y < 0.20f) continue;
		freed(s); s.kick = V(0.55f, 0, 0.12f) * (0.3f + 1.4f * s.at.y);
	}
	for (int i = 0; i < 9; i++) { float r = 0.05f + 0.045f * rnd1(i, 74); falling(MID + V(0.30f + 0.40f * rnd1(i, 71), 0.12f + 0.30f * rnd1(i, 72), 0.50f + 0.35f * rnd1(i, 73)), V(r * 1.3f, r * 0.8f, r), 5300 + i, 360 * rnd1(i, 75)); }
	// 碾盘：一道裂口从前到后，两半的断面对得上。两半都往前倾着，盘面让人看得见
	const v3 n = norm(V(1.0f, 0.08f, -0.16f));
	const float off = 0.030f;
	{ ash& s = put(MID + V(0.02f, DY, 0.02f), V(DR, DH, DR), DISC, 0, 8.0f, 2.5f); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.080f; s.wear = 0.012f; s.tone = 0.78f; s.old = 0.6f; s.grime = 0.45f; snap(s, n, off, 1.0f); }
	{ ash& s = put(MID + V(0.375f, 0.465f, 0.10f), V(DR, DH, DR), DISC, 0, 0, 0); s.kind = 1; s.show = 63; s.mud = 0; s.bore = 0.080f; s.wear = 0.012f; s.tone = 0.74f; s.old = 0.6f; s.grime = 0.45f; snap(s, -n, -off, -1.0f); swing(s, s.at, 4.0f, 12.0f, -34.0f, V(0, 0, 0)); }
	// 碾砣：立着，圆头朝人。方眼歪着三十来度，它是滚下来的
	{ ash& s = put(ROLLAT, V(RR, RW, RR), ROLL, 0, 0, 0); s.ay = axle(); const v3 x = norm(cross(s.ay, V(0, 0, 1))); (void)x; const v3 e = norm(V(1, 0, 0) - s.ay * s.ay.x), g = cross(e, s.ay); const float c = std::cos(0.56f), t = std::sin(0.56f); s.ax = e * c + g * t; s.az = cross(s.ax, s.ay); s.kind = 1; s.show = 63; s.mud = 0; s.wear = 0.008f; s.hole = 0; s.tone = 0.96f; s.grime = 0.4f; }
	{ ash& s = crag(V(1.300f, 0.045f, 0.42f), V(0.150f, 0.095f, 0.130f), {{V(-0.60f, 1, 0.05f), 0.070f}, {V(1, 0.4f, 0.1f), 0.120f}, {V(0.1f, 0.2f, 1), 0.110f}, {V(0, 0, -1), 0.12f}, {V(0, -1, 0), 0.09f}}, 9011, 12.0f); s.wear = 0.012f; s.grime = 0.45f; }      // 右边一块石头掩着，才没再往前滚
	guard(MID + V(-0.40f, -0.2f, -0.36f), MID + V(0.14f, 0.50f, 0.36f));
#ifndef UNSETTLED
	#include "settled/ruin_mill.inc"
#endif
	for (int i = 0; i < 13; i++) {                                                                       // 墩子芯里垫的碎石头，露着半个头
		const float x = -0.02f + 0.40f * (i + rnd1(i, 5421)) / 13.0f, z = -0.24f + 0.50f * rnd1(i, 5422), r = 0.042f + 0.034f * rnd1(i, 5423);
		if (std::hypot(x, z) < 0.10f || std::hypot(x, z) > 0.42f) continue;
		lump(MID + V(x, plug(x, z) + 0.25f * r, z), V(r * 1.45f, r * 0.85f, r), 5400 + i, 360.0f * rnd1(i, 5424), 34.0f * (rnd1(i, 5425) - 0.5f), -24.0f + 40.0f * (rnd1(i, 5426) - 0.5f)).mud = 0;
	}
}
static float soil(v3 p) {
	if (p.y > 0.80f) return 9.0f;
	static const float M[][5] = {
{-0.70f, -0.06f, 0.88f, 0.82f, 0.070f}, {-0.02f, 0.12f, 0.62f, 0.62f, 0.085f}, {0.86f, 0.36f, 0.50f, 0.42f, 0.045f},
	};
	float d = mound(p, M), x = p.x - MID.x, z = p.z - MID.z, w = 0.030f * gn(p * 3.7f, 66) + 0.012f * gn(p * 11.0f, 67);
	return smin(d, smax((std::hypot(x, z) - 0.43f + w) * 0.95f, (p.y - plug(x, z) + w) * 0.62f, 0.05f), 0.07f);      // 墩子里头填的土，跟着往右塌
}

// ---------------- 木头：折断的轴桩、碾砣里的断轴、拉碾砣的横杆 ----------------
static const float PITH[2] = {0.012f, -0.008f};
static const float RINGW = 0.016f, RELIEF = 0.0048f;
static const knot KNOT[] = {{10.62f, 60.0f, 0.018f}, {11.18f, 200.0f, 0.020f}, {0.20f, 130.0f, 0.014f}};
static const split SPLIT[] = {
	{ 80.0f, -0.30f, 0.60f, 0.0075f, 0.040f, 1}, {210.0f, 0.05f, 0.70f, 0.0060f, 0.035f, 2},
	{ 75.0f, 9.90f, 11.05f, 0.0080f, 0.045f, 3}, {-20.0f, 10.60f, 11.70f, 0.0070f, 0.040f, 4}, {200.0f, 10.10f, 11.50f, 0.0060f, 0.035f, 5}, {60.0f, 4.90f, 5.60f, 0.0060f, 0.03f, 6},
};
struct pole { v3 a, b; float w, h, roll; float t0; int torn; int seed; };                                       // 从 a 到 b，半宽半厚，拧多少度；t0 = 从哪个数起算长；torn 1 = b 头撕断，2 = 两头都断
static const pole POLES[] = {
	{{-0.665f, 0.10f, -0.120f}, {-0.650f, 0.700f, -0.105f}, 0.062f, 0.060f, 12.0f, 0.0f, 1, 3},           // 当中的木桩，折得只比盘面高一拳
	{{1.44f, 0.046f, 0.74f}, {0.58f, 0.058f, 1.12f}, 0.062f, 0.060f, 24.0f, 5.0f, 2, 5},                      // 碾砣眼里的那根轴，断了掉在前头
};
static const float TAU = 6.2831853f;
static float spikes(float a, float b, float big, float tall, int s);
static float one_pole(const pole& k, v3 p, tim* q) {
	v3 ba = k.b - k.a; float l = len(ba); v3 t = ba * (1.0f / l), x = norm(cross(std::fabs(t.y) < 0.9f ? V(0, 1, 0) : V(1, 0, 0), t)), y = cross(t, x), e = p - k.a;
	float c = std::cos(k.roll * 0.01745329f), s = std::sin(k.roll * 0.01745329f), u = dot(e, x), v = dot(e, y), a = c * u + s * v, b = -s * u + c * v, z = dot(e, t);
	a += 0.024f * gn(V(z * 1.1f, 0.5f, (float)k.seed), 71); b += 0.024f * gn(V(z * 1.1f, 4.5f, (float)k.seed), 72);
	if (q) *q = {k.t0 + z, a, b};
	float far = std::fmax(std::hypot(a, b) - k.w * 1.6f, std::fmax(-z, z - l) - 0.12f);
	if (far > 0.10f) return far;
	float w = 1.0f + 0.10f * gn(V(z * 3.0f, a * 6.0f, b * 6.0f + k.seed), 73), d = smax(std::fabs(a) - k.w * w, std::fabs(b) - k.h * w, 0.014f);
	d = smax(d, std::hypot(a, b * k.w / k.h) - k.w * 1.28f, 0.010f);
	d += 0.0035f * chips(V(z * 0.55f, a, b + k.seed), 0.070f, 74);
	d = smax(d, k.torn == 2 ? (-z - spikes(a, b, 0.015f, 0.07f, 85 + k.seed) - 0.5f * b) * 0.35f : -z, 0.005f);
	d = smax(d, (z - l - spikes(a, b, 0.017f, 0.13f, 75 + k.seed) + 0.8f * a) * 0.35f, 0.003f);                 // 撕断的一头
	return d;
}
static int which(v3 p, tim* q, float* d) { int w = 0; float m = 9.0f; for (int i = 0; i < 2; i++) { tim t; float e = one_pole(POLES[i], p, &t); if (e < m) { m = e; w = i; if (q) *q = t; } } if (d) *d = m; return w; }
static tim frame(v3 p) { tim q{}; which(p, &q, nullptr); return q; }
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim&) { return std::fmax(step01(0.16f, 0.0f, p.y + 0.03f * gn(p * 5.0f, 41)), 0.35f); }
#include "timber.hpp"
static float woodwork(v3 p) {
	if (p.x < -1.72f) return 0.2f;
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f) return d;
	return cracks(d + 0.0055f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.30f, 0.20f, 0.93f)), 0.22f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.05f, 0.012f, 0.014f, 371}, {0.55f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define OWN_PAINT
#include "masonry_skin.hpp"
// 塌下去的那半扇正迎着光，不压就白得过了头
static void own_paint(const touch& t, v3 p, v3 n, float cave, float edge, Paint& c) {
	const ash& s = STONES[t.i]; if (s.seed != DISC || s.ax.y > -0.2f) return;
	c.alb = c.alb * 0.60f; c.rough = mix(c.rough, 0.95f, 0.75f); c.damp *= 0.30f;
}
