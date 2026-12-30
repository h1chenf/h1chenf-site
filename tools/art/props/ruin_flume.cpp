// 断了的引水槽：粗木头掏空了接成一条水槽，架在叉起来的木架上，本来是把山上的水引到磨那边去的。
// 影子靠一条折线：左边两副架子还平平地托着一截，过了第二副就折了，一头栽到地上，折的地方还连着几丝木头；再往右那副架子空站着，看得出水本来还要往前走。
// 架子是两根圆木互相咬半口、拿木销子穿住，不用绳子绑（叉着的细竿绑黑绳子是日本院子里的东西）。没有水。
#include "core.hpp"
static const box BOX = {{-2.22f, -0.14f, -1.32f}, {2.30f, 2.24f, 1.36f}};
#ifndef CELL
#define CELL 0.0074f
#endif
#include "erode.hpp"
#define WOODY
#define EXTRA
#ifndef WASH
#define WASH 0.16f
#endif
#define NICKS 30
#include "rubble.hpp"

// 水槽走的线：往右、往镜头这边偏 22 度。s 顺着槽，w 横着
static v3 way(float s, float y, float w) { return V(-0.15f + 0.9272f * s - 0.3746f * w, y, -0.15f + 0.3746f * s + 0.9272f * w); }

static void lay() {
	// 架子脚下塞着的石头，槽子砸下来的地方压着两块
	const struct { float s, y, w; v3 r; float turn; } ST[] = {
		{-1.88f, 0.25f, 0.74f, V(0.150f, 0.095f, 0.120f), 20.0f}, {-0.98f, 0.25f, -0.62f, V(0.140f, 0.090f, 0.110f), 60.0f}, {-1.30f, 0.22f, 0.80f, V(0.095f, 0.062f, 0.080f), 100.0f},
		{1.42f, 0.50f, 0.42f, V(0.175f, 0.115f, 0.140f), 35.0f}, {1.98f, 0.45f, 0.20f, V(0.150f, 0.100f, 0.120f), 150.0f}, {0.22f, 0.25f, 0.70f, V(0.125f, 0.080f, 0.100f), 80.0f}, {2.18f, 0.25f, -0.20f, V(0.120f, 0.080f, 0.100f), 15.0f}};
	for (int i = 0; i < 7; i++) { const auto& a = ST[i]; const float s = a.s, w = a.w; falling(V(-0.15f + 0.9272f * s - 0.3746f * w, a.y, -0.15f + 0.3746f * s + 0.9272f * w), a.r, 9601 + i, a.turn); }
	for (int i = 0; i < 8; i++) { const float r = 0.030f + 0.034f * rnd1(i, 9611); falling(V(-0.5f + 2.2f * rnd1(i, 9612), 0.16f + 0.05f * i, 0.62f + 0.55f * rnd1(i, 9613)), V(r * 1.5f, r * 0.7f, r), 9620 + i, 360.0f * rnd1(i, 9614)); }
#ifndef UNSETTLED
	#include "settled/ruin_flume.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.6f) return 9.0f;
	static const float M[][5] = {{-1.62f, -0.70f, 0.75f, 0.72f, 0.070f}, {1.42f, 0.55f, 0.72f, 0.62f, 0.120f}, {-0.10f, -0.12f, 0.80f, 0.74f, 0.055f}, {1.90f, 0.62f, 0.62f, 0.70f, 0.060f}};
	return mound(p, M);
}

// ---------------- 木头 ----------------
static const float PITH[2] = {0.012f, -0.010f};
static const float RINGW = 0.015f, RELIEF = 0.0048f;
static const knot KNOT[] = {{0.55f, 80.0f, 0.022f}, {1.42f, 210.0f, 0.020f}, {3.80f, 100.0f, 0.022f}, {6.90f, 60.0f, 0.020f}, {12.60f, 95.0f, 0.020f}, {20.85f, 265.0f, 0.036f}, {21.92f, 200.0f, 0.030f}, {30.90f, 240.0f, 0.034f}};
static const split SPLIT[] = {{85.0f, 0.10f, 1.30f, 0.0080f, 0.035f, 1}, {95.0f, 3.60f, 4.80f, 0.0080f, 0.035f, 2}, {80.0f, 6.40f, 7.60f, 0.0070f, 0.030f, 3}, {265.0f, 20.9f, 22.3f, 0.0130f, 0.060f, 4}, {200.0f, 20.0f, 21.0f, 0.0090f, 0.050f, 5}, {250.0f, 30.0f, 31.7f, 0.0120f, 0.060f, 6}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o;
		auto leg = [&](v3 a, v3 b, float r0, float r1, float t0, int torn, int seed) { o.push_back({a, b, r0, r1, 0.0f, t0, torn, seed, true, V(0, 0, 0), V(0.2f * (rnd1(seed, 3) - 0.5f), 1.0f, 0.3f * (rnd1(seed, 4) - 0.5f)), 0.018f}); };
		// 冒过槽子的木头头只留一拃，有长有短：齐齐叉出来像日本神社屋脊上那对木头
		leg(way(-1.62f, -0.10f, 0.66f), way(-1.329f, 1.90f, -0.322f), 0.062f, 0.050f, 0.0f, 0, 141); leg(way(-1.26f, -0.10f, -0.60f), way(-1.514f, 1.79f, 0.309f), 0.060f, 0.049f, 3.0f, 0, 143);      // 头一副
		leg(way(-0.07f, -0.10f, 0.64f), way(0.139f, 1.71f, -0.282f), 0.061f, 0.050f, 6.0f, 0, 145); leg(way(0.20f, -0.10f, -0.58f), way(0.005f, 1.64f, 0.290f), 0.060f, 0.052f, 9.0f, 0, 147);          // 第二副，槽子过了它就折了
		leg(way(1.86f, -0.10f, 0.58f), way(2.198f, 1.30f, -0.220f), 0.058f, 0.050f, 12.0f, 0, 149); leg(way(2.24f, -0.10f, -0.54f), way(2.085f, 1.03f, 0.138f), 0.057f, 0.052f, 15.0f, 1, 151);            // 第三副，空站着，有一根过了叉口就折了
		auto peg = [&](float s0, float y, float w, float t0, int seed) { o.push_back({way(s0 - 0.165f, y + 0.012f, w), way(s0 + 0.165f, y - 0.010f, w), 0.0165f, 0.0150f, 0.0f, t0, 0, seed, true, V(0, 0, 0), V(0, 0, 0), 0.0f}); };
		peg(-1.433f, 1.197f, 0.023f, 18.0f, 153); peg(0.067f, 1.108f, 0.024f, 18.4f, 154); peg(2.100f, 0.856f, 0.034f, 18.8f, 155);      // 穿架子的木销
		return o;
	}();
	return P;
}
// 掏空的一截：粗圆木削掉顶，挖一道圆底的沟。a 到 b，up 朝哪边开口
struct gutter { v3 a, b, up; float r0, r1, t0; int torn, seed; };
static float hollow(const gutter& k, v3 p, tim* q) {
	const v3 ba = k.b - k.a; const float l = len(ba); const v3 t = ba * (1.0f / l), y = norm(k.up - t * dot(k.up, t)), x = cross(y, t), e = p - k.a;
	const float z = dot(e, t); float u = dot(e, x), v = dot(e, y);
	const float far0 = std::fmax(std::hypot(u, v) - 0.19f, std::fmax(-z, z - l) - 0.16f);
	if (far0 > 0.10f) return far0;
	u += 0.016f * gn(V(z * 1.2f, 0.5f, (float)k.seed), 71); v += 0.014f * gn(V(z * 1.2f, 4.5f, (float)k.seed), 72);
	if (q) *q = {k.t0 + z, u, v};
	const float an = std::atan2(v, u), R = mix(k.r0, k.r1, sat(z / l)) * (1.0f + 0.07f * gn(V(z * 2.6f, std::cos(an), std::sin(an) + k.seed), 73)) * (1.0f + 0.05f * std::cos(2.0f * an + k.seed));
	float d = std::hypot(u, v) - R;
	d = smax(d, v - 0.058f - 0.010f * gn(V(z * 2.0f, u * 4.0f, 0.5f + k.seed), 74) + 0.003f * chips(V(z * 0.6f, u, v), 0.05f, 75), 0.010f);      // 顶削平
	const float in = std::hypot(u * 0.98f, (v - 0.052f) * 0.92f) - (R - 0.046f) - 0.004f * chips(V(z * 0.8f, u, v), 0.045f, 76);                // 里头是锛子一口一口挖的
	d = smax(d, -in, 0.007f);
	d = smax(d, k.torn & 2 ? (-z - spikes(u, v, 0.018f, 0.14f, 85 + k.seed) + 0.5f * u) * 0.4f : -z + 0.0025f * chips(V(z, u, v), 0.03f, 77), 0.004f);
	d = smax(d, k.torn & 1 ? (z - l - spikes(u, v, 0.018f, 0.16f, 75 + k.seed) + 0.6f * v) * 0.4f : z - l + 0.0025f * chips(V(z, u, v), 0.03f, 78), 0.004f);
	if (k.torn & 8) d = smax(d, -std::fmax((std::fabs(z - 1.02f) - 0.24f - 0.10f * gn(V(v * 9.0f, 0.5f, 7.0f), 80)) * 0.6f, std::fmax(0.026f - v + 0.020f * gn(V(z * 9.0f, 0.5f, 2.0f), 81), u - 0.02f)), 0.004f);      // 前头那片帮子烂掉了一口
	return d + 0.0030f * chips(V(z * 0.55f, u, v + k.seed), 0.080f, 79);
}
static float extra(v3 p, float d, tim* q) {
	static const gutter G2[2] = {
		{way(-1.98f, 1.713f, 0.02f), way(0.34f, 1.556f, 0.03f), norm(V(0.02f, 1.0f, 0.24f)), 0.166f, 0.158f, 20.0f, 1 | 8, 5},                  // 还架着的那截：稍往镜头这边歪，看得见里头是掏空的
		{way(0.28f, 1.520f, 0.03f), way(1.80f, 0.085f, 0.10f), norm(V(0.30f, 0.75f, 0.55f)), 0.158f, 0.150f, 30.0f, 2, 9}};                  // 折下来的那截：一头挨着断口，一头栽进泥里
	for (const gutter& k : G2) { tim t{}; const float r = hollow(k, p, &t); if (r < d) { d = r; if (q) *q = t; } }
	return d;
}
static float damp_at(v3 p, const tim& q) { return clampf(step01(0.42f, 0.04f, p.y + 0.07f * gn(p * 3.5f, 41)), q.t > 19.5f && q.t < 34.0f ? 0.50f : 0.34f, 0.66f); }
#include "timber.hpp"
static float woodwork(v3 p) {
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f || q.t > 39.0f) return d;
	return cracks(d + 0.0050f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.46f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.62f, 0.012f, 0.014f, 371}, {0.95f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
