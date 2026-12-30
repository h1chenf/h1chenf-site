// 陷在泥里的水车轮：水渠早干了，轮子从架子上掉下来，三成埋进泥里，往后仰着一点，再也没人抬。
// 影子靠它自己：一个正对着人的大圆圈，断口只有右上一处；外头一圈伸出来的拨水板像缺了牙的齿，里头两对平行的木头井字一样夹着轴（不是车轮那种一根根辐条）。
// 别斜着放：前后两道圈一错开，涂黑了像一截链子。掉下来的那段弯木就躺在断口底下。轮子不转、没有水。
#include "core.hpp"
static const box BOX = {{-1.66f, -0.14f, -0.98f}, {1.96f, 2.14f, 1.24f}};
#ifndef CELL
#define CELL 0.0068f
#endif
#include "erode.hpp"
#define WOODY
#define EXTRA
#ifndef WASH
#define WASH 0.16f
#endif
#define NICKS 30
#include "rubble.hpp"

// 轮子自己的架子：正对着镜头，往后仰 10 度。写成死数，摆石头那会儿要算的数还没算出来
static const v3 HUB = {0.0f, 0.62f, -0.10f};
static const v3 AX = {-0.0343f, 0.1736f, 0.9842f}, EX = {0.9994f, 0.0f, 0.0349f}, EY = {0.0061f, 0.9848f, -0.1735f};
static v3 whl(float x, float y, float z) { return HUB + EX * x + EY * y + AX * z; }
static v3 spun(float r, float deg, float z) { return whl(r * std::cos(deg * 0.01745329f), r * std::sin(deg * 0.01745329f), z); }

static void lay() {
	// 轮子砸进泥里翻出来的石头，左边一块大的顶着它，不让它再往后倒
	falling(V(-1.12f, 0.32f, 0.10f), V(0.230f, 0.150f, 0.180f), 9701, 25.0f); falling(V(-0.86f, 0.25f, 0.56f), V(0.120f, 0.075f, 0.100f), 9702, 70.0f); falling(V(0.20f, 0.30f, 0.66f), V(0.155f, 0.095f, 0.120f), 9703, 10.0f);
	falling(V(-1.40f, 0.25f, -0.22f), V(0.110f, 0.080f, 0.090f), 9704, 120.0f); falling(V(-0.34f, 0.22f, 0.80f), V(0.085f, 0.055f, 0.070f), 9705, 200.0f);
	for (int i = 0; i < 6; i++) { const float r = 0.030f + 0.035f * rnd1(i, 9711); falling(V(-1.20f + 2.3f * rnd1(i, 9712), 0.16f + 0.05f * i, 0.62f + 0.34f * rnd1(i, 9713)), V(r * 1.5f, r * 0.7f, r), 9720 + i, 360.0f * rnd1(i, 9714)); }
	guard(V(-0.98f, -0.1f, -0.42f), V(0.98f, 0.30f, 0.42f)); guard(V(0.52f, -0.1f, 0.62f), V(1.44f, 0.20f, 0.98f)); guard(V(1.20f, -0.1f, -0.10f), V(1.90f, 0.14f, 0.62f));
#ifndef UNSETTLED
	#include "settled/ruin_wheel.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.6f) return 9.0f;
	static const float M[][5] = {{-0.10f, -0.05f, 1.25f, 0.70f, 0.110f}, {-0.85f, 0.18f, 0.62f, 0.55f, 0.105f}, {0.70f, 0.20f, 0.62f, 0.50f, 0.075f}, {1.32f, 0.60f, 0.58f, 0.46f, 0.035f}};
	return mound(p, M);
}

// ---------------- 木头 ----------------
static const float PITH[2] = {0.014f, -0.012f};
static const float RINGW = 0.015f, RELIEF = 0.0048f;
static const knot KNOT[] = {{0.62f, 70.0f, 0.022f}, {4.55f, 250.0f, 0.020f}, {7.90f, 80.0f, 0.022f}, {13.4f, 95.0f, 0.020f}, {30.55f, 60.0f, 0.030f}, {42.3f, 90.0f, 0.018f}, {47.1f, 80.0f, 0.018f}, {73.3f, 88.0f, 0.016f}, {81.35f, 95.0f, 0.018f}};
static const split SPLIT[] = {{85.0f, 0.10f, 0.95f, 0.0080f, 0.040f, 1}, {80.0f, 3.90f, 5.00f, 0.0080f, 0.040f, 2}, {95.0f, 9.10f, 10.2f, 0.0070f, 0.035f, 3}, {75.0f, 30.0f, 31.2f, 0.0120f, 0.080f, 4}, {200.0f, 30.2f, 31.3f, 0.0100f, 0.070f, 5}, {85.0f, 41.3f, 41.9f, 0.0065f, 0.035f, 6}, {92.0f, 45.0f, 45.7f, 0.0065f, 0.035f, 7}, {88.0f, 52.4f, 53.0f, 0.0065f, 0.035f, 8}};
// 锯断的头上年轮别凸得太高：拨水板的头会像一根螺丝杆，轴的头会像靶子。轴头上靠几道往芯子里走的干裂
static float sawn(const tim& q) {
	if (q.t > 29.0f && q.t < 33.0f) return 0.9f * step01(0.126f, 0.108f, std::hypot(q.a, q.b));
	const float i = q.t - 70.0f; return i > -0.5f && i < 20.5f ? 0.95f * step01(0.280f, 0.292f, std::fabs(i - std::round(i))) : 0.0f;
}
#define CALM(q) sawn(q)
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o;
		// 平放在轮子面里的方木：宽的一面顺着轮子
		auto beam = [&](v3 a, v3 b, float w, float h, float t0, int torn, int seed) {
			const v3 t = norm(b - a), x = norm(cross(std::fabs(t.y) < 0.9f ? V(0, 1, 0) : V(1, 0, 0), t)), y = cross(t, x), in = cross(AX, t);
			o.push_back({a, b, w, h, std::atan2(dot(in, y), dot(in, x)) * 57.29578f, t0, torn, seed, false, V(0, 0, 0), V(0, 0, 0), 0.006f});
		};
		// 夹着轴的两对木头，前后圈各一副，两副差两度：装的时候就没对齐
		for (int s = 0; s < 2; s++) for (int k = 0; k < 4; k++) {
			const float turn = 17.0f + 2.5f * s, z = s ? 0.196f : -0.196f, off = (k & 1 ? 0.150f : -0.150f) + 0.008f * (rnd1(k, 31 + s) - 0.5f), lift = k < 2 ? 0.0f : 0.058f * (s ? -1.0f : 1.0f);      // 横的一对压在竖的一对外头
			const float c = std::cos(turn * 0.01745329f), n = std::sin(turn * 0.01745329f), dx = k < 2 ? c : -n, dy = k < 2 ? n : c, L = 1.075f;
			const float cut = s && k == 1 ? 0.36f : L;                                                          // 前头那副右上的一根撅断了
			beam(whl(-dy * off - dx * L, dx * off - dy * L, z + lift), whl(-dy * off + dx * cut, dx * off + dy * cut, z + lift), 0.054f, 0.031f, 3.0f * (4 * s + k), s && k == 1 ? 1 : 0, 41 + 4 * s + k);
		}
		o.push_back({whl(0.012f, -0.010f, -0.62f), whl(-0.010f, 0.012f, 0.80f), 0.128f, 0.136f, 0.0f, 30.0f, 0, 61, true, V(0, 0, 0), V(0.42f, 0.30f, 0.86f), 0.0f});      // 轴：一根粗圆木，头上锯齐的
		// 掉在右边泥里的两块拨水板
		o.push_back({V(1.30f, 0.045f, 0.52f), V(1.84f, 0.080f, 0.34f), 0.175f, 0.0150f, 9.0f, 95.0f, 1, 71, false, V(0, 0, 0), V(0, 0, 0), 0.0f});
		o.push_back({V(1.28f, -0.12f, 0.10f), V(1.66f, 0.34f, -0.06f), 0.165f, 0.0150f, 34.0f, 97.0f, 0, 73, false, V(0, 0, 0), V(0.35f, 0.9f, 0.1f), 0.0f});
		return o;
	}();
	return P;
}
// 一段弯木（轮圈是八段拼的，一段锯成一个弯的板）：l 是轮子架子里的点，k 第几段
static const float RIM = 1.105f, DEEP = 0.065f, THICK = 0.029f;
static float felloe(v3 l, float am, float half, int id, tim* q) {
	const float r = std::hypot(l.x, l.y), W = 1.0f + 0.07f * gn(V(am * 7.0f, 0.5f, id * 1.7f), 591), u = r - RIM - 0.010f * (rnd1(id, 592) - 0.5f), v = l.z - 0.010f * (rnd1(id, 593) - 0.5f);
	float d = smax(std::fabs(u) - DEEP * W, std::fabs(v) - THICK * W, 0.010f);
	d = smax(d, (std::fabs(u) / DEEP + std::fabs(v) / THICK - 1.86f) * THICK * 0.72f, 0.006f);
	d = smax(d, (std::fabs(am) - half) * r + 0.0025f + 0.004f * gn(V(u * 20.0f, v * 20.0f, (float)id), 594), 0.003f);                    // 段和段之间的缝
	if (q) *q = {40.0f + 1.15f * id + RIM * (am + 0.5f), u, v};
	return d + 0.0030f * chips(V(am * 0.6f, u, v + id), 0.070f, 595);
}
static float ring_of(v3 l, int side, float a0, float a1, tim* q) {
	const float z = side ? 0.268f : -0.268f, r = std::hypot(l.x, l.y), seg = 0.78539816f;
	const float far0 = std::hypot(std::fmax(std::fabs(r - RIM) - DEEP, 0.0f), std::fmax(std::fabs(l.z - z) - THICK, 0.0f));
	if (far0 > 0.10f) return far0 - 0.02f;
	const float a = std::atan2(l.y, l.x), x = (a - (side ? 0.21f : 0.55f)) / seg; const int k = (int)std::floor(x); const float am = (x - k - 0.5f) * seg; const int id = ((k % 8) + 8) % 8 + 8 * side;
	float d = felloe(V(l.x, l.y, l.z - z), am, seg * 0.5f, id, q);
	const float c = 0.5f * (a0 + a1), w = std::fabs(std::remainder(a - c, 6.2831853f)) - 0.5f * (a1 - a0);      // 塌掉的那一截：两头撕断
	const float u = r - RIM, v = l.z - z;
	return smax(d, (-w * r + spikes(u, v, 0.017f, 0.10f, 97 + side) * 1.0f - 0.04f) * 0.55f, 0.004f);
}
// 拨水板：二十块，插在两圈轮子当中，往外伸一拃。有的没了，有的剩半截，有的耷拉着
static float floats(v3 l, tim* q) {
	const float r = std::hypot(l.x, l.y), pitch = 0.31415927f;
	const float far0 = std::hypot(std::fmax(std::fabs(r - 1.170f) - 0.215f, 0.0f), std::fmax(std::fabs(l.z) - 0.320f, 0.0f));
	if (far0 > 0.12f) return far0;
	const float a = std::atan2(l.y, l.x); const int i0 = (int)std::floor(a / pitch + 0.5f); float best = 0.16f + far0;
	for (int k = i0 - 1; k <= i0 + 1; k++) {
		const int i = ((k % 20) + 20) % 20; static const int GONE[] = {1, 2, 3, 4, 7, 12}; bool no = false; for (int g : GONE) no |= g == i;
		if (no) continue;
		const float an = i * pitch + 0.030f * (rnd1(i, 601) - 0.5f), c = std::cos(an), s = std::sin(an), tip = (i == 5 ? 24.0f : (i == 9 ? -17.0f : 9.0f * (rnd1(i, 602) - 0.5f))) * 0.01745329f;
		const float R = l.x * c + l.y * s - 1.055f, N = -l.x * s + l.y * c, u = R * std::cos(tip) + N * std::sin(tip) - 0.115f - 0.022f * rnd1(i, 603), n = -R * std::sin(tip) + N * std::cos(tip), z = l.z - 0.012f * (rnd1(i, 604) - 0.5f);
		const float cup = 0.010f * (rnd1(i, 605) - 0.3f) * (1.0f - sqr(u / 0.19f));                              // 泡久了翘起来
		float d = smax(smax(std::fabs(u) - 0.188f, std::fabs(n - cup) - 0.0148f, 0.006f), std::fabs(z) - 0.300f - 0.012f * rnd1(i, 606), 0.006f);
		if (i == 6 || i == 0 || i == 14) d = smax(d, ((i == 0 ? -z : z) - 0.02f - 0.10f * rnd1(i, 607) - spikes(u, n * 4.0f, 0.017f, 0.12f, 98 + i)) * 0.4f, 0.004f);      // 剩半截的
		if (i == 10 || i == 17) d = smax(d, (u - 0.05f - spikes(z, n * 4.0f, 0.020f, 0.07f, 118 + i)) * 0.45f, 0.004f);                                               // 外沿劈掉的
		if (d < best) { best = d; if (q) *q = {70.0f + 1.0f * i + z, u, n}; }
	}
	return best;
}
static float extra(v3 p, float d, tim* q) {
	const v3 e = p - HUB, l = V(dot(e, EX), dot(e, EY), dot(e, AX));
	auto take = [&](float r, const tim& t) { if (r < d) { d = r; if (q) *q = t; } };
	{ tim t{}; const float r = ring_of(l, 1, 0.52f, 1.18f, &t); take(r, t); }
	{ tim t{}; const float r = ring_of(l, 0, 0.60f, 1.26f, &t); take(r, t); }
	{ tim t{}; const float r = floats(l, &t); take(r, t); }
	if (p.x > 0.35f && p.y < 0.60f && p.z > 0.30f) {                                                       // 掉下来的那段弯木：躺在断口底下，一头翘着
		static const v3 A = norm(V(-0.12f, 0.98f, 0.13f)), W = V(0.978f, 0.0f, 0.208f), X = norm(W - A * dot(A, W)), Y = cross(A, X), C = V(0.97f, 0.215f, 0.80f) - Y * RIM;
		const v3 f = p - C, m = V(dot(f, X), dot(f, Y), dot(f, A)); const float an = std::remainder(std::atan2(m.y, m.x) - 1.5708f, 6.2831853f);
		tim t{}; float r = std::fabs(an) > 0.9f ? 0.25f : felloe(m, an, 0.40f, 21, &t); take(r, t);
	}
	return d;
}
static float damp_at(v3 p, const tim&) { return clampf(step01(0.52f, 0.04f, p.y + 0.08f * gn(p * 3.5f, 41)), 0.34f, 0.66f); }      // 封顶六成多：烂成小块的只留几片
#include "timber.hpp"
// 轴头上的干裂：外沿最宽，往芯子里尖下去，有长有短，顺着轴往里走越来越窄。一道大的，两道小的，多了像切好的饼
static float checks(float d, const tim& q) {
	if (q.t < 30.5f || q.t > 33.0f || d > 0.03f) return d;
	static const float K[][4] = {{52.0f, 0.0105f, 0.004f, 0.90f}, {186.0f, 0.0068f, 0.045f, 0.55f}, {287.0f, 0.0052f, 0.066f, 0.35f}};      // 朝哪边、外沿半宽、从离芯子多远起、往里走多长
	const float r = std::hypot(q.a, q.b);
	for (auto& k : K) {
		const float c = std::cos(k[0] * 0.01745329f), s = std::sin(k[0] * 0.01745329f); if (q.a * c + q.b * s < 0) continue;
		const float lat = -q.a * s + q.b * c + 0.0060f * gn(V(r * 28.0f, k[0], q.t * 3.0f), 521) + 0.0022f * gn(V(r * 90.0f, k[0], q.t * 9.0f), 522), w = k[1] * sat((r - k[2]) / (0.130f - k[2])) * step01(31.42f - k[3], 31.42f - 0.2f * k[3], q.t);
		if (w > 0.0008f) d = smax(d, w - std::fabs(lat), 0.0020f);
	}
	return d;
}
static float woodwork(v3 p) {
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f) return d;
	return checks(cracks(d + 0.0050f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q), q);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.46f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.62f, 0.012f, 0.014f, 371}, {0.95f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
