// 乱石头垒的：田边的矮墙、井台、碾盘底下的墩子、塌下来的一堆。石头不方不齐，一块挤着一块，底下大、上头小，缝里塞碎石。
// 包在 masonry.hpp 后头。一面墙是这么来的：先一排排撒上点，每个点占一块地盘（多边形），再把每块地盘做成一块有厚薄、磕掉了角的石头。
// 所以它们本来就是挤着的：塌口里那几块拿去让 tumble.py 真的倒一遍，掉在地上的就是墙上少的。
#pragma once
#include "masonry.hpp"

struct pt { float x, y; };
static std::vector<pt> clip(const std::vector<pt>& P, float nx, float ny, float d) {          // 留下 n·p <= d 的那边
	std::vector<pt> o;
	for (size_t i = 0; i < P.size(); i++) {
		const pt a = P[i], b = P[(i + 1) % P.size()];
		const float u = nx * a.x + ny * a.y - d, v = nx * b.x + ny * b.y - d;
		if (u <= 0) o.push_back(a);
		if ((u < 0) != (v < 0) && std::fabs(u - v) > 1e-9f) { float t = u / (u - v); o.push_back({a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t}); }
	}
	return o;
}
// 一块多边形（中心在原点，逆时针）往里做成石头。z 从 -deep/2 到 deep/2，朝外的一面在 z 正的那头；往里收着，角和边都磕掉
static std::vector<plane> chunky(const std::vector<pt>& P, float deep, float gap, float bite, int seed) {
	std::vector<plane> h;
	const int n = (int)P.size();
	auto r = [&](int k) { return rnd1(k, seed); };
	std::vector<v3> N(n);
	std::vector<float> D(n);
	for (int i = 0; i < n; i++) {
		pt a = P[i], b = P[(i + 1) % n];
		float ex = b.x - a.x, ey = b.y - a.y, l = std::hypot(ex, ey);
		if (l < 1e-4f) { N[i] = V(0, 0, 0); continue; }
		v3 m = V(ey / l, -ex / l, 0);
		D[i] = m.x * a.x + m.y * a.y - gap; N[i] = m;
		v3 t = norm(m + V(0, 0, -0.02f - 0.20f * r(i + 10)));                      // 往里收
		h.push_back({t, (D[i] + t.z / std::fmax(std::hypot(t.x, t.y), 0.5f) * (deep * 0.38f)) * std::hypot(t.x, t.y)});
		float up = 0.55f + 0.75f * r(i + 30);                                       // 朝外那一圈边磕掉一溜
		v3 e = norm(m + V(0, 0, up));
		h.push_back({e, dot(e, m * D[i] + V(0, 0, deep * 0.5f)) - bite * (0.35f + 1.3f * sqr(r(i + 50)))});
	}
	for (int i = 0; i < n; i++) {                                                 // 角
		const int j = (i + n - 1) % n;
		if (dot(N[i], N[i]) < 0.5f || dot(N[j], N[j]) < 0.5f) continue;
		v3 c = norm(N[i] + N[j] + V(0, 0, 0.45f * (r(i + 70) - 0.35f)));
		h.push_back({c, c.x * P[i].x + c.y * P[i].y + c.z * deep * 0.25f - gap - bite * (0.35f + 3.6f * std::pow(r(i + 90), 4.0f))});
	}
	h.push_back({norm(V(0.16f * (r(1) - 0.5f), 0.16f * (r(2) - 0.5f), 1.0f)), deep * 0.5f});
	h.push_back({norm(V(0.40f * (r(3) - 0.5f), 0.40f * (r(4) - 0.5f), -1.0f)), deep * 0.5f});
	return h;
}
static ash& hewn(v3 at, const std::vector<pt>& P, float deep, float gap, float bite, int seed) {      // 放一块；自己的 x、y 是多边形的那一面，z 朝外
	float rx = 0.02f, ry = 0.02f;
	for (pt q : P) { rx = std::fmax(rx, std::fabs(q.x)); ry = std::fmax(ry, std::fabs(q.y)); }
	ash& s = put(at, V(rx, ry, deep * 0.5f), seed);
	s.kind = 3; s.face = s.flake = 0; s.mud = 0; s.wear = 0.006f + 0.010f * rnd1(seed, 907);
	s.hull = (int)HULLS.size(); HULLS.push_back(chunky(P, deep, gap, bite, seed));
	return s;
}
// 扁石板：盖在墙顶上的、铺井台的。躺着，自己的 z 朝上。rx、rz 半长半宽
static ash& flag(v3 at, float rx, float rz, float thick, int seed, float yaw = 0, float pitch = 0, float roll = 0) {
	std::vector<pt> P;
	const int n = 6 + (int)(2.99f * rnd1(1, seed));
	for (int i = 0; i < n; i++) { float a = 6.2831853f * (i + 0.7f * (rnd1(i + 5, seed) - 0.5f)) / n, k = 0.86f + 0.24f * rnd1(i + 25, seed); P.push_back({rx * k * std::cos(a) * 1.12f, rz * k * std::sin(a) * 1.12f}); }
	ash& s = hewn(at, P, thick, 0.0f, thick * 0.22f, seed); s.along = true;
	ash f; aim(f, yaw, pitch, roll);
	auto turn = [&](v3 v) { return f.ax * v.x + f.ay * v.y + f.az * v.z; };        // 先放平（z 朝上），再转
	s.ax = turn(V(1, 0, 0)); s.ay = turn(V(0, 0, -1)); s.az = turn(V(0, 1, 0));
	return s;
}

// 长条石：从 a 到 b 一根，截面四方带歪，两头断口斜着，b 那头细一点。wide、thick 半宽半厚，twist 绕着自己拧多少度
static ash& beam(v3 a, v3 b, float wide, float thick, int seed, float twist = 0) {
	const v3 e = b - a; const float L = 0.5f * len(e);
	ash& s = put((a + b) * 0.5f, V(wide * 1.12f, L * 1.02f, thick * 1.12f), seed);
	s.kind = 3; s.show = 63; s.mud = 0; s.face = s.flake = 0; s.wear = 0.009f; s.along = true;
	auto r = [&](int k) { return rnd1(k, seed) - 0.5f; };
	std::vector<plane> h;
	const float slim = 0.10f * (wide + thick) / L;                                 // 往 b 那头收一点
	h.push_back({norm(V(1, slim + 0.03f * r(1), 0.16f * r(2))), wide}); h.push_back({norm(V(-1, slim + 0.03f * r(3), 0.16f * r(4))), wide * (0.94f + 0.12f * r(5))});
	h.push_back({norm(V(0.14f * r(6), slim + 0.03f * r(7), 1)), thick}); h.push_back({norm(V(0.14f * r(8), slim + 0.03f * r(9), -1)), thick});
	h.push_back({norm(V(0.42f + 0.3f * r(10), 1, 0.35f * r(11))), L * 0.93f}); h.push_back({norm(V(0.4f * r(12), -1, 0.4f * r(13))), L * 0.98f});
	for (int i = 0; i < 4; i++) { const float x = i & 1 ? 1 : -1, z = i & 2 ? 1 : -1; h.push_back({norm(V(x * thick, 0.05f * r(20 + i), z * wide)), std::hypot(wide, thick) * 0.0f + 2 * wide * thick / std::hypot(wide, thick) * (0.93f - 0.16f * rnd1(30 + i, seed))}); }      // 四条长棱
	h.push_back({norm(V(0.75f, 0.62f, 0.5f)), 0.62f * L + 0.55f * wide}); h.push_back({norm(V(-0.8f, 0.55f, -0.3f)), 0.55f * L + 0.62f * wide});      // b 头磕掉的角
	s.hull = (int)HULLS.size(); HULLS.push_back(h);
	const v3 up = norm(e); v3 out = norm(V(0, 0, 1) - up * up.z), side = cross(up, out);
	const float c = std::cos(twist * 0.01745329f), t = std::sin(twist * 0.01745329f);
	s.ay = up; s.ax = side * c + out * t; s.az = out * c - side * t;
	return s;
}
// 大石头：几个断面自己定（朝哪边、离正中多远），再随手磕掉几个角
static ash& crag(v3 at, v3 r, const std::vector<plane>& cutface, int seed, float yaw = 0, float pitch = 0, float roll = 0) {
	ash& s = put(at, r, seed, yaw, pitch, roll);
	s.kind = 3; s.show = 63; s.mud = 0; s.face = s.flake = 0; s.wear = 0.022f;
	std::vector<plane> h;
	for (const plane& c : cutface) h.push_back({norm(c.n), c.d});
	for (int i = 0; i < 14; i++) {
		float y = 1.0f - 2.0f * (i + 0.5f) / 14, a = i * 2.39996f + 6.28f * rnd1(seed, 931), l = std::sqrt(1 - y * y);
		v3 n = norm(V(l * std::cos(a), y, l * std::sin(a)) + V(rnd1(i, seed + 1) - 0.5f, rnd1(i, seed + 2) - 0.5f, rnd1(i, seed + 3) - 0.5f) * 0.6f);
		float far = 9.0f;                                                          // 在这个方向上最远到哪儿：往里再收一点，只磕着角
		{ v3 q = V(n.x * r.x, n.y * r.y, n.z * r.z); for (const plane& c : h) { float k = dot(c.n, q); if (k > 1e-3f) far = std::fmin(far, c.d / k); } far *= dot(n, q); }
		h.push_back({n, far * (1.02f + 0.16f * rnd1(i, seed + 4))});
	}
	s.hull = (int)HULLS.size(); HULLS.push_back(h);
	return s;
}

struct cellstone { size_t i; float x, y, w, h; std::vector<pt> P; };              // 第几块、地盘的正中、多宽多高
// 垒一面。x0 到 x1；keep(x, y, h) 这儿还有没有石头（顶、两头、塌口都由它说了算）；face(x, y) 墙面在哪个 z；
// out = 1 朝镜头，-1 朝后；big 最大的石头半径（米），底下才有。先撒大的，再撒中的，剩下的空填小的，跟真垒墙一个次序
template <class K, class Z> static std::vector<cellstone> dry(float x0, float x1, float y0, float y1, K keep, Z face, float out, float big, int seed, bool even = false) {
	struct pit { float x, y, w, s; };
	std::vector<pit> A;
	const float ax = 1.55f;                                                        // 石头平着躺：横的比竖的长
	static const float SIZE[] = {1.0f, 0.76f, 0.58f, 0.44f, 0.33f, 0.24f};
	const float X0 = x0 - 0.7f, X1 = x1 + 0.7f, Y0 = y0 - 0.45f, Y1 = y1 + 0.40f, area = (X1 - X0) / ax * (Y1 - Y0);
	int q = 0;
	for (int c = 0; c < 6; c++) {
		const float R = big * SIZE[c], roof = y0 + (y1 - y0) * (even ? 1.6f : (c == 0 ? 0.42f : (c == 1 ? 0.72f : 1.6f)));      // 大的只在底下（even：铺地的，哪儿都有）
		const int tries = (int)(area / (R * R) * (c < 2 ? 5.0f : 26.0f));
		for (int k = 0; k < tries; k++, q++) {
			const float r = R * (0.88f + 0.24f * rnd1(q, seed + 4)), x = mix(X0, X1, rnd1(q, seed)), y = mix(Y0, std::fmin(roof, Y1), rnd1(q, seed + 1));
			bool ok = true;
			for (const pit& b : A) if (sqr((b.x - x) / ax) + sqr(b.y - y) < sqr(0.93f * (r + b.s))) { ok = false; break; }
			if (ok) A.push_back({x, y, r * r, r});
		}
	}
	std::vector<cellstone> made;
	for (size_t i = 0; i < A.size(); i++) {
		const pit a = A[i];
		if (a.x < x0 - 0.2f || a.x > x1 + 0.2f || a.y < y0 - 0.25f || a.y > y1 + 0.2f) continue;
		std::vector<pt> P = {{-1.2f, -0.9f}, {1.2f, -0.9f}, {1.2f, 0.9f}, {-1.2f, 0.9f}};
		for (size_t j = 0; j < A.size() && P.size() > 2; j++) if (j != i) {
			float dx = A[j].x - a.x, dy = A[j].y - a.y;
			if (std::fabs(dx) > 2.4f || std::fabs(dy) > 1.8f) continue;
			const float nx = dx / (ax * ax), ny = dy, t = 0.5f * (dx * dx / (ax * ax) + dy * dy + a.w - A[j].w) / (nx * dx + ny * dy);      // 两块的界线在它俩连线的几成处
			// 石头有平的底和顶、直的两头：界线往横平竖直里拧一拧。每两块之间都有一道界，拧了也不会叠上，只会多出缝来，缝里塞碎石
			const uint32_t e = hsh((int)std::min(i, j), (int)std::max(i, j), 5, seed);
			const float m = std::fmax(std::fabs(nx), std::fabs(ny)), u = nx / m, v = ny / m, k = 1.35f + 1.3f * rnd(e), tw = 0.16f * (rnd(mixh(e + 1)) - 0.5f);
			float gx = std::copysign(std::pow(std::fabs(u), k), u), gy = std::copysign(std::pow(std::fabs(v), k), v), l = std::hypot(gx, gy);
			const float hx = (gx * std::cos(tw) - gy * std::sin(tw)) / l, hy = (gx * std::sin(tw) + gy * std::cos(tw)) / l;
			P = clip(P, hx, hy, t * (hx * dx + hy * dy));
		}
		if (P.size() < 3) continue;
		float S = 0, cx = 0, cy = 0;
		for (size_t k = 0; k < P.size(); k++) { pt u = P[k], v = P[(k + 1) % P.size()]; float c = u.x * v.y - v.x * u.y; S += c; cx += (u.x + v.x) * c; cy += (u.y + v.y) * c; }
		if (S < 0.004f) continue;
		cx /= 3 * S; cy /= 3 * S;
		float lx = 9, hx = -9, ly = 9, hy = -9;
		for (pt& q : P) { q.x -= cx; q.y -= cy; lx = std::fmin(lx, q.x); hx = std::fmax(hx, q.x); ly = std::fmin(ly, q.y); hy = std::fmax(hy, q.y); }
		const float X = a.x + cx, Y = a.y + cy;
		if (!keep(X, Y, hy - ly)) continue;
		const int sd = (int)(hsh((int)i, 3, 9, seed) & 0xffff);
		auto r = [&](int k) { return rnd1(k, sd + 40000); };
		const float zf = face(X, Y), room = std::fabs(zf) * (0.94f + 0.16f * r(1)), deep = clampf((0.75f + 0.75f * r(2)) * std::sqrt(S * 0.5f) * 1.25f, 0.15f, std::fmax(room, 0.17f));
		if (out < 0) { std::vector<pt> Q; for (size_t k = P.size(); k-- > 0;) Q.push_back({-P[k].x, P[k].y}); P = Q; }      // 朝后的那面：左右翻过来，自己的 z 朝后
		const float push = 0.026f * (r(3) - 0.40f) * 2.0f;
		ash& s = hewn(V(X, Y, zf + out * (push - deep * 0.5f)), P, deep, 0.002f + 0.004f * r(4), 0.006f + 0.045f * std::sqrt(S * 0.5f) * (0.5f + 0.9f * r(5)), sd);
		aim(s, (out < 0 ? 180.0f : 0.0f) + 7.0f * (r(6) - 0.5f), 7.0f * (r(7) - 0.5f), 5.0f * (r(8) - 0.5f));
		s.show = PZ;
		made.push_back({STONES.size() - 1, X, Y, hx - lx, hy - ly, P});
	}
	return made;
}
// 缝里塞的碎石：挑大石头的角上，塞一小块
template <class K, class Z> static void pins(const std::vector<cellstone>& M, K keep, Z face, float out, float some, int seed) {
	int n = 0;
	for (const cellstone& c : M) for (size_t k = 0; k < c.P.size(); k++) {
		n++;
		if (rnd1(n, seed) > some) continue;
		float r = 0.026f + 0.026f * rnd1(n, seed + 1), x = c.x + (out < 0 ? -1 : 1) * c.P[k].x, y = c.y + c.P[k].y;
		if (y < -0.02f || !keep(x - 0.16f, y, 0.1f) || !keep(x + 0.16f, y, 0.1f) || !keep(x, y + 0.12f, 0.1f)) continue;
		ash& s = lump(V(x, y, face(x, y) - out * (0.030f + 0.045f * rnd1(n, seed + 2))), V(r * 1.5f, r * 0.8f, r * 1.2f), seed * 7 + n, 40.0f * (rnd1(n, seed + 3) - 0.5f), 30.0f * (rnd1(n, seed + 4) - 0.5f), 50.0f * (rnd1(n, seed + 5) - 0.5f));
		s.mud = 0; s.wear = 0.006f;
	}
}
// 把垒好的一面卷成一圈（碾盘的墩子、井筒）：原来的左右变成绕着圈走，face 是垒的时候墙面在哪个 z，R 卷成多大，turn 从哪个角度起（度，0 朝右，90 朝镜头）
static void curl(size_t from, v3 mid, float R, float face, float turn) {
	for (size_t i = from; i < STONES.size(); i++) {
		ash& s = STONES[i];
		const float a = turn * 0.01745329f - s.at.x / R, c = std::cos(a), t = std::sin(a), far = R + s.at.z - face;
		auto go = [&](v3 v) { return V(t, 0, -c) * v.x + V(0, 1, 0) * v.y + V(c, 0, t) * v.z; };
		s.at = mid + V(c * far, s.at.y, t * far); s.ax = go(s.ax); s.ay = go(s.ay); s.az = go(s.az);
	}
}
