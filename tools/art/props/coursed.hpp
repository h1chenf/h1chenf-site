// 一层一层码平的乱石墙：给七八米高的断墙、山墙用。包在 rubble.hpp 后头。
// 每一层的底和顶都是平的，层里头有整块的、有两片摞着的，竖缝跟底下一层错开；拐角那一溜大一号的角石另放（quoins）。
// 墙的影子不管塌成什么样，石头都躺平：别顺着外形歪，一歪就成了天然的石山。
#pragma once
#include "rubble.hpp"

struct hole { float x0, x1, y0, y1; };                // 墙上留空的地方：窗洞、搁檩子的窝。上下要跟某一层的底和顶对齐
struct shear { float nx, ny, d; };                    // 墙面上切一刀，留下 n·p <= d 的那边（屋顶的坡）

static std::vector<hole> BIG;                         // 跨两层的大石头，朝镜头那面才有：一层层码到底太齐了，像砖
// Y：每层的底，最后一个是顶；left(k, y)、right(k, y)：第 k 层、这个高度从哪儿到哪儿；face(x, y) 墙面在哪个 z；out = 1 朝镜头，-1 朝后；
// whole 整块的占几成；wide 石头长多少（1 = 高的一倍到三倍）；calm(x, y) 这儿要多平（1 = 平平整整）；ragged 左头是塌掉的毛茬，多毛
template <class L, class R, class Z, class Q> static std::vector<cellstone> coursed(const std::vector<float>& Y, L left, R right, Z face, float out, const std::vector<hole>& H, const std::vector<shear>& T, float whole, float wide, int seed, Q calm, float ragged = 0.0f) {
	std::vector<cellstone> made;
	std::vector<float> below, here;
	const int n = (int)Y.size() - 1;
	int q = 0, m = 0;
	auto bed = [&](int k, float x) { return Y[k] + (k == 0 ? 0.0f : 0.020f * gn(V(x * 1.3f, k * 3.7f, seed * 0.013f), 71)); };
	auto one = [&](std::vector<pt> P, float torn = 0.0f) {                          // torn：塌掉的那头，歪一点、缺一口、往外错一点
		const int sd = (int)(hsh(m++, 7, 9, seed) & 0xffff);
		auto r = [&](int k) { return rnd1(k, sd + 40000); };
		if (r(20) < 0.45f && P.size() == 4) {                                      // 掉了一个角的：缺口里露泥，或者塞一片碎石
			const pt c = P[(int)(3.99f * r(21))];
			float cx = 0, cy = 0; for (pt p : P) { cx += 0.25f * p.x; cy += 0.25f * p.y; }
			float a = std::atan2(c.y - cy, c.x - cx); a = std::copysign(0.785f + 0.5f * (r(22) - 0.5f), a) + (std::fabs(a) > 1.5708f ? std::copysign(1.5708f, a) : 0.0f);
			const float nx = std::cos(a), ny = std::sin(a); P = clip(P, nx, ny, nx * c.x + ny * c.y - (0.030f + 0.075f * r(23)));
		}
		if (torn > 0 && P.size() > 2 && r(24) < 0.6f) {                             // 左上角缺一大口
			float x = 9, y = -9; for (pt p : P) { x = std::fmin(x, p.x); y = std::fmax(y, p.y); }
			const float a = 2.0f + 0.7f * r(25), nx = std::cos(a), ny = std::sin(a); P = clip(P, nx, ny, nx * x + ny * y - (0.07f + 0.16f * r(26)));
		}
		for (const shear& t : T) if (P.size() > 2) P = clip(P, t.nx, t.ny, t.d);
		if (P.size() < 3) return;
		float S = 0, cx = 0, cy = 0;
		for (size_t k = 0; k < P.size(); k++) { pt u = P[k], v = P[(k + 1) % P.size()]; float c = u.x * v.y - v.x * u.y; S += c; cx += (u.x + v.x) * c; cy += (u.y + v.y) * c; }
		if (S < 0.016f) return;
		cx /= 3 * S; cy /= 3 * S;
		float lx = 9, hx = -9, ly = 9, hy = -9;
		for (pt& p : P) { p.x -= cx; p.y -= cy; lx = std::fmin(lx, p.x); hx = std::fmax(hx, p.x); ly = std::fmin(ly, p.y); hy = std::fmax(hy, p.y); }
		if (hy - ly < 0.05f || hx - lx < 0.05f) return;
		const std::vector<pt> keep = P;
		if (out < 0) { std::vector<pt> B; for (size_t k = P.size(); k-- > 0;) B.push_back({-P[k].x, P[k].y}); P = B; }
		const float flat = calm(cx, cy), zf = face(cx, cy), deep = clampf((0.95f + 0.8f * r(2)) * std::sqrt(S * 0.5f), 0.24f, 0.62f), push = 0.034f * (r(3) - 0.42f) * 2.0f * (1.0f - 0.75f * flat);
		ash& s = hewn(V(cx, cy, zf + out * (push - deep * 0.5f)), P, deep, 0.004f + 0.006f * r(4), 0.008f + 0.040f * std::sqrt(S * 0.5f) * (0.5f + 0.9f * r(5)) * (1.0f - 0.4f * flat), sd);
		aim(s, (out < 0 ? 180.0f : 0.0f) + 7.0f * (r(6) - 0.5f) * (1.0f - 0.7f * flat), 6.0f * (r(7) - 0.5f) * (1.0f - 0.7f * flat), 1.6f * (r(8) - 0.5f));
		if (torn > 0) { aim(s, (out < 0 ? 180.0f : 0.0f) + 16.0f * (r(27) - 0.5f), 6.0f * (r(7) - 0.5f), (out < 0 ? -1.0f : 1.0f) * torn * (9.0f * r(28) - 2.0f)); s.at.x -= 0.05f * r(29); }
		s.show = PZ;
		made.push_back({STONES.size() - 1, cx, cy, hx - lx, hy - ly, keep});
	};
	for (const hole& o : BIG) if (out > 0) one({{o.x0 + 0.012f, o.y0}, {o.x1 - 0.012f, o.y0 + 0.01f}, {o.x1 - 0.004f, o.y1 - 0.01f}, {o.x0 + 0.004f, o.y1}});
	for (int k = 0; k < n; k++) {
#ifdef EACH_COURSE                    // 每一层的石头各自从头数：改这一层，别的层不跟着变
		q = k * 64; m = 20000 + k * 256;
#endif
		const float ym = 0.5f * (Y[k] + Y[k + 1]), h = Y[k + 1] - Y[k];
		std::vector<std::pair<float, float>> S = {{left(k, ym), right(k, ym)}};
		std::vector<hole> A = H; if (out > 0) A.insert(A.end(), BIG.begin(), BIG.end());
		for (const hole& o : A) if (o.y0 < ym && o.y1 > ym) {
			std::vector<std::pair<float, float>> N;
			for (auto& s : S) { if (o.x1 <= s.first || o.x0 >= s.second) { N.push_back(s); continue; } if (o.x0 - s.first > 0.06f) N.push_back({s.first, o.x0}); if (s.second - o.x1 > 0.06f) N.push_back({o.x1, s.second}); }
			S = N;
		}
		here.clear();
		for (auto& seg : S) {
			float x = seg.second, tilt1 = 0.0f;
			while (x - seg.first > 0.10f) {
				const float room = x - seg.first;
				float w = room, score = -9;
				for (int t = 0; t < 7; t++) {
					float u = clampf(h * (1.05f + 1.9f * std::pow(rnd1(q, seed + 100 + t), 1.4f)) * wide, 0.27f, 1.30f);
					if (room - u < 0.25f) u = room > 1.30f ? room * 0.5f : room;
					float away = 9; for (float b : below) away = std::fmin(away, std::fabs(x - u - b));
					const float sc = std::fmin(away, 0.15f) + 0.03f * rnd1(q, seed + 200 + t);
					if (sc > score) { score = sc; w = u; }
				}
				const float x0 = x - w, x1 = x, tilt0 = w >= room - 1e-4f ? 0.0f : 0.036f * (rnd1(q, seed + 301) - 0.5f) * 2.0f;
				const pt a = {x0 - tilt0, bed(k, x0)}, b = {x1 - tilt1, bed(k, x1)}, c = {x1 + tilt1, bed(k + 1, x1)}, d = {x0 + tilt0, bed(k + 1, x0)};
				auto at = [&](float u, float v) { const float ax = mix(a.x, b.x, u), ay = mix(a.y, b.y, u), dx = mix(d.x, c.x, u), dy = mix(d.y, c.y, u); return pt{mix(ax, dx, v), mix(ay, dy, v)}; };
				const float f = calm(0.5f * (x0 + x1), ym), torn = &seg == &S.front() && x0 < seg.first + 0.02f ? ragged : 0.0f;
				if (w > 0.40f && h > 0.27f && rnd1(q, seed + 302) > whole + 0.3f * f) {      // 两片摞着，长的那片再断一刀
					const float l = 0.36f + 0.28f * rnd1(q, seed + 303), r = l + 0.10f * (rnd1(q, seed + 304) - 0.5f);
					for (int up = 0; up < 2; up++) {
#ifdef EACH_COURSE
						if (up && torn > 0 && k + 1 < n && left(k + 1, ym + h) < x1 - 0.10f) {} else      // 上头还压着石头的，这片掉不了
#endif
						if (up && torn > 0 && rnd1(q, seed + 309) < 0.55f) continue;                  // 上头那片早掉了
						auto lay1 = [&](float u0, float u1) { const float torn1 = u0 < 0.01f ? torn : 0.0f; if (up) one({at(u0, mix(l, r, u0)), at(u1, mix(l, r, u1)), at(u1, 1), at(u0, 1)}, torn1); else one({at(u0, 0), at(u1, 0), at(u1, mix(l, r, u1)), at(u0, mix(l, r, u0))}, torn1); };
						if (w > 0.56f && rnd1(q, seed + 305 + up) < 0.62f) { const float s = 0.34f + 0.32f * rnd1(q, seed + 307 + up); lay1(0, s); lay1(s, 1); } else lay1(0, 1);
					}
				} else one({a, b, c, d}, torn);
				x = x0; tilt1 = tilt0; here.push_back(x0); q++;
			}
		}
		below = here;
	}
	return made;
}
// 拐角的角石，大一号：一块长边朝左、一块长边朝后，错着码；有的一块顶两层。G：每块顶几层
static int quoin_of(const std::vector<int>& G, int k) { int i = 0; for (int n : G) { if (k < n) return i; k -= n; i++; } return -1; }                                       // 第 k 层归第几块角石，-1 = 角石到不了这么高
static float arm_of(int i, bool front) { return ((i & 1) == (front ? 0 : 1) ? 1.16f : 0.60f) - 0.020f * i + 0.09f * (rnd1(i, front ? 731 : 732) - 0.5f); }                 // 往左伸多远
template <class X, class B> static void quoins(const std::vector<float>& Y, const std::vector<int>& G, X xr, float zf, B zb, int seed) {
	int k = 0;
	for (int i = 0; i < (int)G.size(); k += G[i], i++) {
		const float y0 = Y[k], y1 = Y[k + G[i]], h = (y1 - y0) * 0.5f, ym = y0 + h, x = xr(ym), T = zf - zb(ym), proud = 0.032f;
		const float bf = i & 1 ? std::fmin(1.00f, T - 0.30f) : 0.54f, bb = i & 1 ? T - bf : 0.48f, mid = T - bf - bb;
		auto stone = [&](float a, float z1, float z0, int id) {                       // 从 z1（近）到 z0（远），往左伸 a
			const v3 r = V(a * 0.5f, h - 0.005f, (z1 - z0) * 0.5f - 0.004f);
			auto j = [&](int q) { return rnd1(q, seed + i * 11 + id) - 0.5f; };
			const float turn = 0.21f + 0.14f * j(14);                                 // 前排的右面往镜头这边偏十来度：从正前方也看得见一条，接得到右后来的光，竖着连成一道亮边
			crag(V(x + proud - r.x + 0.022f * j(1), ym, 0.5f * (z0 + z1) + 0.016f * j(2)), r,
				{{V(0.03f * j(3), 1, 0.03f * j(4)), r.y * 0.99f}, {V(0.03f * j(5), -1, 0.0f), r.y * 0.99f}, id == 1 ? plane{V(1, 0.05f + 0.05f * j(6), turn), (r.x - 0.012f) / std::sqrt(1.0f + turn * turn)} : plane{V(1, 0.07f * j(6), 0.06f * j(7)), r.x * 0.98f}, {V(-1, 0.06f * j(8), 0.05f), r.x * 0.98f}, {V(0.05f * j(9), 0.05f * j(10), 1), r.z * 0.98f}, {V(0.05f, 0.05f, -1), r.z * 0.98f}},
				seed + i * 11 + id, 1.8f * j(11), 1.5f * j(12), 1.2f * j(13)).wear = 0.014f;
		};
		stone(arm_of(i, true), zf + proud, zf - bf, 1);
		if (bb > 0.18f) stone(arm_of(i, false), zf - T + bb, zf - T - proud, 2);
		if (mid > 0.18f) stone(0.50f, zf - bf, zf - bf - mid, 3);
	}
}
// 一片平石板：六个面是平的，四个竖角各磕掉一点。r 半长、半厚、半宽（自己的 y 是厚）；要排成一条直线的（屋顶坡上压的）用它，别用 flag
static ash& slate(v3 at, v3 r, int seed, float yaw, float pitch, float roll) {
	ash& s = put(at, r, seed, yaw, pitch, roll);
	s.kind = 3; s.show = 63; s.mud = 0; s.face = s.flake = 0; s.wear = 0.008f; s.along = true;
	auto j = [&](int k) { return rnd1(k, seed) - 0.5f; };
	std::vector<plane> h = {{norm(V(0.010f * j(1), 1, 0.020f * j(2))), r.y}, {norm(V(0.03f * j(3), -1, 0.03f * j(4))), r.y}, {norm(V(1, 0.10f * j(5), 0.10f * j(6))), r.x}, {norm(V(-1, 0.10f * j(7), 0.10f * j(8))), r.x}, {norm(V(0.14f * j(9), 0.10f * j(10), 1)), r.z}, {norm(V(0.14f * j(11), 0.10f * j(12), -1)), r.z}};
	for (int i = 0; i < 4; i++) { const v3 n = norm(V(i & 1 ? 1 : -1, 0.25f * j(20 + i), (i & 2 ? 1 : -1) * (0.6f + 0.8f * rnd1(24 + i, seed)))); h.push_back({n, std::fabs(n.x) * r.x + std::fabs(n.z) * r.z - (0.010f + 0.10f * sqr(rnd1(30 + i, seed)))}); }
	for (int i = 0; i < 4; i++) { const v3 n = norm(V(i < 2 ? (i & 1 ? 1 : -1) : 0.0f, i & 1 ? 1.0f : -1.0f, i < 2 ? 0.0f : (i & 1 ? 1 : -1))); h.push_back({n, dot(V(std::fabs(n.x), std::fabs(n.y), std::fabs(n.z)), r) - (0.006f + 0.022f * sqr(rnd1(40 + i, seed)))}); }
	s.hull = (int)HULLS.size(); HULLS.push_back(h);
	return s;
}
