// 拦土的石笼：路边的坡老往下滑，人拿荆条编了齐胸高的大筐，一只挨一只摆在坡脚，里头装满石头压着。左边那只还好好的，石头冒了尖；当中那只鼓得太狠，朝右前头撑爆了，石头滚了一地；右边那只散了上半截，往外歪着。
// 影子靠三只高矮不一的胖筐：左边那只是实的，一点不透亮，当中那只破了，看得见天，断荆条往外翻着，右边那只越散越矮。荆条要粗、要少，细了密了远看是一团碎点，走起来还会闪。
#include "core.hpp"
static const box BOX = {{-1.98f, -0.12f, -0.98f}, {2.16f, 1.70f, 1.34f}};
#ifndef CELL
#define CELL 0.0080f
#endif
#include "erode.hpp"
#define WOODY
#define EXTRA
#define ROUND
#ifndef WASH
#define WASH 0.16f
#endif
#define NICKS 30
#include "rubble.hpp"

// 一只筐：底在哪、怎么歪；多粗、多高；破口朝哪边（弧度，0 朝右、往镜头是正）、半宽、正中多高、半高；上沿散掉几成、从哪边散起
struct cage { float x, y, z, yaw, pitch, roll, R, H; int seed; float gap, wide, mid, high, rag, ragat; };
static const cage CAGE[3] = {{-1.08f, -0.06f, -0.16f, 10.0f, -3.0f, 5.0f, 0.505f, 1.22f, 11, 0, 0, 0, 0, 0, 0},
	{0.02f, -0.06f, 0.04f, 0.0f, 2.0f, -7.0f, 0.525f, 1.16f, 23, 0.62f, 0.86f, 0.62f, 0.42f, 0.14f, 0.7f},
	{1.16f, -0.06f, -0.16f, 0.0f, -5.0f, -14.0f, 0.500f, 0.92f, 37, 0, 0, 0, 0, 0.56f, 0.35f}};
static const ash& stand(int n) { static const std::vector<ash> F = []() { std::vector<ash> o; for (const cage& c : CAGE) { ash f; aim(f, c.yaw, c.pitch, c.roll); o.push_back(f); } return o; }(); return F[n]; }
static v3 out_of(int n, v3 q) { const ash& f = stand(n); return V(CAGE[n].x, CAGE[n].y, CAGE[n].z) + f.ax * q.x + f.ay * q.y + f.az * q.z; }      // 筐自己的位置换成世界里的
static float belly(const cage& c, float y, float th) { const float m = sat(y / c.H); return c.R * (0.92f + 0.13f * std::sin(3.14159f * std::pow(m, 0.8f))) + 0.030f * gn(V(1.3f * std::cos(th), 2.1f * y, 1.3f * std::sin(th) + c.seed), 800); }
static float brim(const cage& c, float th) { return c.H * (1.0f - c.rag * (0.5f + 0.5f * std::cos(th - c.ragat))); }
static float turned(float a) { return a - 6.2831853f * std::round(a / 6.2831853f); }
struct rod { float y, r; int k; };
static const std::vector<rod>& rods(int n) {          // 一圈一圈的荆条：底下一道密的，往上隔一道空、编一道，顶上再一道密的
	static const std::vector<std::vector<rod>> A = []() {
		std::vector<std::vector<rod>> o;
		for (const cage& c : CAGE) {
			std::vector<rod> v; float y = 0.03f; int k = 0;
			for (int b = 0; y < c.H - 0.02f; b++) {
				const int many = b == 0 ? 4 : 3 + (int)(1.60f * rnd1(b, c.seed + 1));
				for (int i = 0; i < many && y < c.H - 0.02f; i++, k++) { v.push_back({y, 0.0190f + 0.0055f * rnd1(k, c.seed + 2), k}); y += 0.0445f + 0.006f * rnd1(k, c.seed + 3); }
				y += c.H - y < 0.24f ? 0.0f : 0.075f + 0.035f * rnd1(b, c.seed + 4);
			}
			o.push_back(v);
		}
		return o;
	}();
	return A[n];
}
static void lay() {
	int seed = 11000;
	for (int n = 0; n < 3; n++) {
		const cage& c = CAGE[n]; ash f; aim(f, c.yaw, c.pitch, c.roll); const v3 at = V(c.x, c.y, c.z);
		auto world = [&](v3 q) { return at + f.ax * q.x + f.ay * q.y + f.az * q.z; };
		auto wall = [&](float th, float y0, float y1) {                                      // 滚石头的时候筐是挡板
			if (y1 - y0 < 0.05f) return;
			const float R = c.R * 0.965f; ash& s = put(world(V(R * std::cos(th), 0.5f * (y0 + y1), R * std::sin(th))), V(0.030f, 0.5f * (y1 - y0), 0.135f), 1); s.kind = 5;
			s.ax = f.ax * std::cos(th) + f.az * std::sin(th); s.ay = f.ay; s.az = f.az * std::cos(th) - f.ax * std::sin(th);
		};
		for (int i = 0; i < 14; i++) {
			const float th = 6.2831853f * i / 14, top = brim(c, th) + (n == 0 ? 5.60f : 0.03f), h = c.wide > 0 ? 1.0f - sqr(turned(th - c.gap) / c.wide) : 0.0f;
			if (h > 0) { const float half = c.high * std::sqrt(h); wall(th, 0.0f, c.mid - half); if (n != 1) wall(th, c.mid + half, top); } else wall(th, 0.0f, top);
		}
		const int many = n == 0 ? 63 : (n == 1 ? 70 : 42);
		for (int i = 0; i < many; i++) {
			const float a = i * 2.39996f + rnd1(i, seed + 1), R = c.R * 0.48f * std::sqrt(rnd1(i, seed + 2)) + (i % 5 ? 0.06f : 0.0f), r = 0.096f + 0.058f * sqr(rnd1(i, seed + 3)) + (i < 6 ? 0.020f : 0.0f);
			const float a0 = n ? a : 2.0944f * (i % 3) + 0.9f * (i / 3), R0 = n ? R : 0.245f, y0 = n ? 0.18f + 0.105f * i : 0.20f + 0.235f * (i / 3);      // 装满的那只三块一层往下放，四周的挡板接得高高的，一块也别蹦出去
			falling(world(V(R0 * std::cos(a0), y0, R0 * std::sin(a0))), V(r * (1.05f + 0.35f * rnd1(i, seed + 4)), r * (0.70f + 0.25f * rnd1(i, seed + 5)), r), seed + 100 + i, 360.0f * rnd1(i, seed + 6), 40.0f * (rnd1(i, seed + 7) - 0.5f)); 
		}
		seed += 300;
	}
	for (int i = 0; i < 16; i++) { const float r = 0.030f + 0.040f * sqr(rnd1(i, 12001)); falling(V(mix(-1.5f, 1.9f, rnd1(i, 12002)), 0.10f + 0.03f * i, mix(0.62f, 1.10f, rnd1(i, 12003))), V(r * 1.4f, r * 0.7f, r), 12010 + i, 360.0f * rnd1(i, 12004)); }
#ifndef UNSETTLED
	#include "settled/ruin_cage.inc"
	for (ash& s : STONES) if (s.loose > 0 && len(s.at - V(1.59f, 0.53f, -0.55f)) < 0.05f) s.at.y = -90.0f;      // 这块尖头朝上立在筐边上，涂黑了像个花苞，不要
#endif
}
static float soil(v3 p) {
	float core_ = 9.0f;
	{                                                                                             // 左边那只的石头缝里填着土，不透亮；当中那只早让雨冲空了
		const cage& c = CAGE[0]; const ash& f = stand(0); const v3 e = p - V(c.x, c.y, c.z); const float x = dot(e, f.ax), y = dot(e, f.ay), z = dot(e, f.az), r = std::hypot(x, z);
		core_ = smax(r - c.R * 0.62f - 0.05f * gn(p * 3.1f, 811) - 0.015f * gn(p * 9.0f, 812), y - c.H + 0.15f + 0.05f * gn(p * 4.0f, 813), 0.06f);
		const cage& g = CAGE[2]; const ash& h = stand(2); const v3 w = p - V(g.x, g.y, g.z); const float u = dot(w, h.ax), v = dot(w, h.ay), k = dot(w, h.az), o = std::hypot(u, k);      // 右边那只底下还剩一堆
		core_ = std::fmin(core_, smax(o - g.R * 0.70f - 0.05f * gn(p * 3.1f, 814), v - 0.50f + 1.5f * o * o + 0.05f * gn(p * 4.0f, 815), 0.10f));
	}
	if (p.y > 0.5f) return core_;
	static const float M[][5] = {{-1.15f, -0.10f, 0.78f, 0.80f, 0.120f}, {0.10f, 0.10f, 0.95f, 0.95f, 0.095f}, {1.20f, 0.00f, 0.85f, 0.85f, 0.110f}, {0.95f, 0.62f, 0.70f, 0.50f, 0.055f}};
	return std::fmin(core_, mound(p, M));
}
// ---------------- 荆条 ----------------
static const float PITH[2] = {0.001f, -0.001f};
static const float RINGW = 0.006f, RELIEF = 0.0014f;
static const knot KNOT[] = {{0, 0, 0}};
static const split SPLIT[] = {{0, 0, 0, 0, 0, 0}};
#include "poles.hpp"
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = {      // 崩出来掉在地上的
		{V(0.60f, 0.045f, 0.98f), V(1.42f, 0.050f, 1.12f), 0.0215f, 0.0160f, 0.0f, 60.0f, 3, 81, true, V(0, 0, 0), V(0, 0, 0), 0.050f}, {V(-0.62f, 0.040f, 0.92f), V(0.16f, 0.045f, 1.10f), 0.0195f, 0.0150f, 0.0f, 62.0f, 1, 82, true, V(0, 0, 0), V(0, 0, 0), -0.040f},
		{V(1.05f, 0.060f, 0.70f), V(1.78f, 0.045f, 0.98f), 0.0280f, 0.0215f, 0.0f, 64.0f, 3, 83, true, V(0, 0, 0), V(0, 0, 0), 0.015f}};
	return P;
}
static thread_local float FRESH = 0.0f;               // 刚断开的头：浅的
static float one_cage(int n, v3 p, tim* q) {
	const cage& c = CAGE[n]; const ash& f = stand(n); const v3 e = p - V(c.x, c.y, c.z);
	const float x = dot(e, f.ax), y = dot(e, f.ay), z = dot(e, f.az), r = std::hypot(x, z), far0 = std::fmax(std::fabs(r - c.R) - 0.26f, std::fmax(-y - 0.12f, y - c.H - 0.34f));
	if (far0 > 0.10f) return far0;
	const float th = std::atan2(z, x), N = 10.0f, u = N * (th + 0.09f * std::sin(2.0f * th + c.seed) + 0.04f * std::sin(5.0f * th + 2.0f * c.seed)) / 6.2831853f, R = belly(c, y, th), top = brim(c, th), ga = turned(th - c.gap);
	float m = 9.0f; tim best{0, 0, 0}; auto take = [&](float d, float t, float a, float b) { if (d < m) { m = d; best = {t, a, b}; } };
	auto torn = [&](float v, int k) { const float h = c.wide > 0 ? 1.0f - sqr((v - c.mid) / c.high) : 0.0f; return h <= 0 ? -9.0f : c.wide * std::sqrt(h) * (0.72f + 0.50f * rnd1(2 * k + (ga > 0), c.seed + 5)); };      // 这一根在口子那边断在离正中多大的角上
	const float sag = 0.015f * gn(V(1.5f * std::cos(th), 1.3f * y, 1.5f * std::sin(th) + c.seed), 801);
	for (const rod& w : rods(n)) {                                                               // 横着编的，一根里一根外
		if (std::fabs(y - sag - w.y) > 0.20f) continue;
		const float half = torn(w.y, w.k), past = half - std::fabs(ga); if (past > 0.4f) continue;
		float flare = 0, droop = 0, lean = 0;
		if (half > -8.0f) { const float g = sat(1.0f + past / 0.55f), far1 = 0.200f * (0.35f + 0.95f * rnd1(2 * w.k + (ga > 0), c.seed + 9)); flare = far1 * g * g; lean = 2.0f * far1 * g / 0.55f / R; droop = 0.15f * g * g * (rnd1(2 * w.k + (ga > 0), c.seed + 10) - 0.30f); }
		const float lim = top + 0.05f * (rnd1(w.k, c.seed + 12) - 0.5f), over = 0.0265f * std::cos(3.14159265f * (u + w.k)), a = (r - (R + over + flare)) / std::sqrt(1.0f + lean * lean), b = y - sag - w.y + droop;
		float d = std::hypot(a, b) - w.r * (1.0f + 0.10f * gn(V(4.0f * std::cos(th), 4.0f * std::sin(th), (float)w.k), 802));
		d = std::fmax(d, past * r); d = std::fmax(d, (w.y - lim) * 0.6f);
		take(d, c.R * th + 3.1f * w.k + 100.0f * n, a, b);
	}
	for (int o = -1; o <= 1; o++) {                                                               // 竖着的桩子
		const float k = std::round(u) + o; const int id = ((int)k % 10 + 10) % 10; const float len = 0.035f + 0.23f * sqr(rnd1(id, c.seed + 20)), up = top + len, loose = step01(top - 0.12f, top + 0.12f, y);
		const float side = (u - k) * 6.2831853f / N * r + 0.05f * loose * (rnd1(id, c.seed + 21) - 0.5f) * 2.0f * (y - top + 0.12f) / 0.24f, half = torn(c.mid, 90 + id); float out = 0.35f * c.rag * std::fmax(y - top + 0.10f, 0.0f) * (0.3f + rnd1(id, c.seed + 22));
		float hole = 9.0f;
		if (c.wide > 0 && std::fabs(ga) < half * 0.80f) { /* 撑爆的那一片，桩子从破口往上全没了，留半截悬着没人扶 */ const float y0 = c.mid - c.high * (0.15f + 0.55f * rnd1(id, c.seed + 23)), y1 = 9.0f; hole = std::fmin(y - y0, y1 - y); if (y < y0) out += 0.16f * sqr(step01(y0 - 0.34f, y0, y)); }
		const float a = r - R - out, rs = mix(0.0285f, 0.0205f, sat(y / 1.3f)); float d = std::hypot(side, a) - rs * (1.0f + 0.08f * gn(V(y * 7.0f, (float)id, 0.5f), 803));
		d = std::fmax(d, (y - up - spikes(side, a, 0.010f, 0.05f, 88 + id)) * 0.6f); if (hole < 9.0f) d = std::fmax(d, (hole + spikes(side, a, 0.010f, 0.04f, 188 + id)) * 0.6f);
		take(d, y + 7.0f * id + 100.0f * n + 50.0f, side, a);
	}
	if (c.rag < 0.5f) for (int s = 0; s < 2; s++) {                                               // 收口：两股拧着
		const float phi = std::round(c.R / 0.0440f) * th + 3.14159265f * s, a = r - R - 0.0205f * std::cos(phi), b = y - sag - c.H - 0.0205f * std::sin(phi);
		take(std::fmax((std::hypot(a, b) - 0.0225f) * 0.85f, (c.H - 0.035f - top) * 0.6f), 0.9f * c.R * th + 190.0f + 7.0f * s + 100.0f * n, a, b);
	}
	for (int k = 0; k < 7; k++) {                                                                 // 接头：荆条的梢子从筐上支出来一截
		const float t0 = 6.2831853f * rnd1(k, c.seed + 30), y0 = c.H * (0.06f + 0.88f * rnd1(k, c.seed + 31)), R0 = belly(c, y0, t0), way = rnd1(k, c.seed + 33) < 0.5f ? -1.0f : 1.0f; if (y0 > brim(c, t0) || (c.wide > 0 && std::fabs(turned(t0 - c.gap)) < c.wide)) continue;
		const v3 rad = V(std::cos(t0), 0, std::sin(t0)), tan_ = V(-std::sin(t0), 0, std::cos(t0)), A = rad * R0 + V(0, y0, 0), D = norm(rad * (0.45f + 0.5f * rnd1(k, c.seed + 34)) + tan_ * way + V(0, 0.7f * (rnd1(k, c.seed + 35) - 0.35f), 0)), g = V(x, y, z) - A;
		const float L = 0.08f + 0.10f * rnd1(k, c.seed + 32), s = clampf(dot(g, D), 0.0f, L); const v3 v = g - D * s - rad * (-0.10f * s * s / L);
		take(len(v) - mix(0.0150f, 0.0095f, s / L), s + 5.0f * k + 100.0f * n + 30.0f, dot(v, rad), v.y);
	}
	if (q) *q = best;
	return m;
}
static float extra(v3 p, float d, tim* q) {
#ifndef BARE                             // ruin_cage_stones.cpp：只要石头和土，荆条另外一圈一圈扫
	for (int n = 0; n < 3; n++) { tim t{}; const float r = one_cage(n, p, &t); if (r < d) { d = r; if (q) *q = t; } }
#endif
	return d;
}
static float damp_at(v3 p, const tim&) { return clampf(0.60f - 0.35f * step01(0.05f, 0.45f, p.y + 0.06f * gn(p * 4.0f, 41)) + 0.10f * gn(p * 6.0f, 42), 0.22f, 0.62f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); return d; }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{V(0, 1, 0), 9.0f, 0.02f, 0.5f, 641}};
static const seam SEAM[] = {{0.55f, 0.014f, 0.015f, 671}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
// 给 ruin_seen.py 建网格用：每根荆条、每根桩子当中那条线。一根一段：几个点、是不是接成圈，再是每个点的位置、粗细、朝筐外头是哪边。跟 one_cage() 里是同一套数，那边改了这边也要改
extern "C" int lines_out(float* out, int cap) {
	int at = 0; std::vector<v3> P, O; std::vector<float> W;
	auto put_down = [&](bool ring) { if (P.size() > 1 && at + 2 + 7 * (int)P.size() <= cap) { out[at++] = (float)P.size(); out[at++] = ring; for (size_t i = 0; i < P.size(); i++) { out[at++] = P[i].x; out[at++] = P[i].y; out[at++] = P[i].z; out[at++] = W[i]; out[at++] = O[i].x; out[at++] = O[i].y; out[at++] = O[i].z; } } P.clear(); W.clear(); O.clear(); };
	const float PI2 = 6.2831853f;
	for (int n = 0; n < 3; n++) {
		const cage& c = CAGE[n]; const float N = 10.0f;
		auto spin = [&](float th) { return N * (th + 0.09f * std::sin(2.0f * th + c.seed) + 0.04f * std::sin(5.0f * th + 2.0f * c.seed)) / PI2; };
		auto torn = [&](float v, int k, float ga) { const float h = c.wide > 0 ? 1.0f - sqr((v - c.mid) / c.high) : 0.0f; return h <= 0 ? -9.0f : c.wide * std::sqrt(h) * (0.72f + 0.50f * rnd1(2 * k + (ga > 0), c.seed + 5)); };
		auto sag = [&](float th, float y) { return 0.015f * gn(V(1.5f * std::cos(th), 1.3f * y, 1.5f * std::sin(th) + c.seed), 801); };
		auto add = [&](float th, float y, float r, float w) { P.push_back(out_of(n, V(r * std::cos(th), y, r * std::sin(th)))); W.push_back(w); O.push_back(stand(n).ax * std::cos(th) + stand(n).az * std::sin(th)); };
		for (const rod& w : rods(n)) {
			const int M = 144; int gap = -1; std::vector<bool> on(M);
			for (int i = 0; i < M; i++) { const float th = PI2 * i / M - 3.14159265f, ga = turned(th - c.gap); on[i] = torn(w.y, w.k, ga) <= std::fabs(ga) && w.y <= brim(c, th) + 0.05f * (rnd1(w.k, c.seed + 12) - 0.5f); if (!on[i]) gap = i; }
			for (int j = 0; j < M; j++) {
				const int i = (gap + 1 + j) % M; if (!on[i]) { put_down(false); continue; }
				const float th = PI2 * i / M - 3.14159265f, ga = turned(th - c.gap), half = torn(w.y, w.k, ga), y = w.y + sag(th, w.y); float flare = 0, droop = 0;
				if (half > -8.0f) { const float g = sat(1.0f + (half - std::fabs(ga)) / 0.55f), far1 = 0.200f * (0.35f + 0.95f * rnd1(2 * w.k + (ga > 0), c.seed + 9)); flare = far1 * g * g; droop = 0.15f * g * g * (rnd1(2 * w.k + (ga > 0), c.seed + 10) - 0.30f); }
				add(th, y - droop, belly(c, y, th) + 0.0265f * std::cos(3.14159265f * (spin(th) + w.k)) + flare, w.r);
			}
			put_down(gap < 0);
		}
		for (int id = 0; id < 10; id++) {
			float th = turned(PI2 * id / N); for (int i = 0; i < 20; i++) th = turned(PI2 * id / N) - 0.09f * std::sin(2.0f * th + c.seed) - 0.04f * std::sin(5.0f * th + 2.0f * c.seed);
			const float top = brim(c, th), up = top + 0.035f + 0.23f * sqr(rnd1(id, c.seed + 20)), ga = turned(th - c.gap), half = torn(c.mid, 90 + id, ga); const bool holed = c.wide > 0 && std::fabs(ga) < half * 0.80f;
			const float y0 = c.mid - c.high * (0.15f + 0.55f * rnd1(id, c.seed + 23)), y1 = 9.0f; const int M = 24;
			for (int i = 0; i <= M; i++) {
				const float y = mix(-0.10f, up - 0.012f, (float)i / M); if (holed && y > y0 && y < y1) { put_down(false); continue; }
				const float loose = step01(top - 0.12f, top + 0.12f, y); float o = 0.35f * c.rag * std::fmax(y - top + 0.10f, 0.0f) * (0.3f + rnd1(id, c.seed + 22)); if (holed && y < y0) o += 0.16f * sqr(step01(y0 - 0.34f, y0, y));
				const float r = belly(c, y, th) + o; add(th - 0.05f * loose * (rnd1(id, c.seed + 21) - 0.5f) * 2.0f * (y - top + 0.12f) / 0.24f / r, y, r, mix(0.0285f, 0.0205f, sat(y / 1.3f)));
			}
			put_down(false);
		}
		if (c.rag < 0.5f) for (int s = 0; s < 2; s++) {
			const int M = 180; int gap = -1; for (int i = 0; i < M; i++) if (brim(c, PI2 * i / M - 3.14159265f) < c.H - 0.035f) gap = i;
			for (int j = 0; j < M; j++) { const int i = (gap + 1 + j) % M; const float th = PI2 * i / M - 3.14159265f, phi = std::round(c.R / 0.0440f) * th + 3.14159265f * s; if (brim(c, th) < c.H - 0.035f) { put_down(false); continue; } const float y = sag(th, c.H) + c.H; add(th, y + 0.0205f * std::sin(phi), belly(c, y, th) + 0.0205f * std::cos(phi), 0.0225f); }
			put_down(gap < 0);
		}
		for (int k = 0; k < 7; k++) {
			const float t0 = PI2 * rnd1(k, c.seed + 30), y0 = c.H * (0.06f + 0.88f * rnd1(k, c.seed + 31)), R0 = belly(c, y0, t0), way = rnd1(k, c.seed + 33) < 0.5f ? -1.0f : 1.0f; if (y0 > brim(c, t0) || (c.wide > 0 && std::fabs(turned(t0 - c.gap)) < c.wide)) continue;
			const v3 rad = V(std::cos(t0), 0, std::sin(t0)), tan_ = V(-std::sin(t0), 0, std::cos(t0)), A = rad * R0 + V(0, y0, 0), D = norm(rad * (0.45f + 0.5f * rnd1(k, c.seed + 34)) + tan_ * way + V(0, 0.7f * (rnd1(k, c.seed + 35) - 0.35f), 0)); const float L = 0.08f + 0.10f * rnd1(k, c.seed + 32);
			for (int i = 0; i < 9; i++) { const float s = L * i / 8; P.push_back(out_of(n, A + D * s - rad * (0.10f * s * s / L))); W.push_back(mix(0.0150f, 0.0095f, s / L)); O.push_back(stand(n).ax * rad.x + stand(n).az * rad.z); }
			put_down(false);
		}
	}
	return at;
}
