// 一堆散的：每块是一个凸的多面体（两片顺着岩层的平面、几片节理、磕掉的角）。先随手丢在半空，settle.py 让它们真的落一遍、滚一遍，
// 停在哪儿写进 settled/<名字>.inc；形状函数再照停稳的位置把它们拼起来。谁压着谁、哪条缝空着，都是滚出来的，不是摆的。
// 用它的 .cpp：#include "settled/<名字>.inc"（头一回先跑 settle.py，它会先放一份空的），写 toss() 把每块 add() 进来，base() 里用 pile_d(p)。
#pragma once
#include "core.hpp"

struct loose { v3 at, ax, ay, az, r, push; int seed, n; plane h[18]; float rad; int kind; };      // 正中、自己的右上前、半长半高半厚、推一把（米每秒）、几个面、最远的角多远
static std::vector<loose> PILE;
static void toss();

// 一块：两片平行的层面，四周五六片节理，再磕掉几个角
static loose rubble(v3 r, int seed) {
	loose s{}; s.r = r; s.seed = seed; s.ax = V(1, 0, 0); s.ay = V(0, 1, 0); s.az = V(0, 0, 1);
	auto k = [&](int i) { return rnd1(i, seed * 13 + 5); };
	s.h[s.n++] = {norm(V(0.22f * (k(1) - 0.5f), 1.0f, 0.22f * (k(2) - 0.5f))), r.y};
	s.h[s.n++] = {norm(V(0.26f * (k(3) - 0.5f), -1.0f, 0.26f * (k(4) - 0.5f))), r.y};
	const int m = 4 + (int)(2.99f * k(5));
	for (int i = 0; i < m; i++) {
		float a = 6.2831853f * (i + 0.75f * (k(10 + i) - 0.5f)) / m + k(6);
		v3 n = norm(V(std::cos(a), 1.15f * (k(20 + i) - 0.5f), std::sin(a)));
		s.h[s.n++] = {n, len(V(n.x * r.x, 0.35f * n.y * r.y, n.z * r.z)) * (0.86f + 0.20f * k(30 + i))};
	}
	for (int i = 0; i < 6; i++) {                                                      // 磕掉的角：大小差得多，多数只是一小口
		v3 n = norm(V(k(40 + i) - 0.5f, 0.9f * (k(50 + i) - 0.5f), k(60 + i) - 0.5f));
		s.h[s.n++] = {n, (std::fabs(n.x) * r.x + std::fabs(n.y) * r.y + std::fabs(n.z) * r.z) * (0.54f + 0.32f * std::sqrt(k(70 + i)))};
	}
	if (k(80) < 0.45f) {                                                               // 小半是斜着劈开的，成楔子：全是方块就像砖了
		v3 n = norm(V(k(81) - 0.5f, 0.55f + 0.5f * k(82), k(83) - 0.5f));
		s.h[s.n++] = {n, (std::fabs(n.x) * r.x + std::fabs(n.y) * r.y + std::fabs(n.z) * r.z) * (0.20f + 0.25f * k(84))};
	}
	s.rad = len(r) * 1.08f;
	return s;
}
static void turn(loose& s, float yaw, float pitch, float roll) {                      // 随手转一转（弧度）
	v3 a = into(V(1, 0, 0), yaw, pitch, roll), b = into(V(0, 1, 0), yaw, pitch, roll), c = into(V(0, 0, 1), yaw, pitch, roll);
	s.ax = V(a.x, b.x, c.x); s.ay = V(a.y, b.y, c.y); s.az = V(a.z, b.z, c.z);
}
static inline v3 inside(const loose& s, v3 p) { v3 e = p - s.at; return V(dot(e, s.ax), dot(e, s.ay), dot(e, s.az)); }
static inline float hull_of(const loose& s, v3 q, int* which = nullptr) {
	float r = -1e9f, k = 0.10f * std::fmin(s.r.x, std::fmin(s.r.y, s.r.z)), top = -1e9f;
	for (int i = 0; i < s.n; i++) {
		float d = dot(s.h[i].n, q) - s.h[i].d;
		if (d > top) { top = d; if (which) *which = i; }
		r = i ? smax(r, d, k) : d;
	}
	return r;
}
static void settled_at(const float (*t)[12], int n) {                                // 换成停稳的位置
	for (int i = 0; i < n && i < (int)PILE.size(); i++) {
		loose& s = PILE[i]; const float* q = t[i];
		s.at = V(q[0], q[1], q[2]); s.ax = V(q[3], q[4], q[5]); s.ay = V(q[6], q[7], q[8]); s.az = V(q[9], q[10], q[11]);
	}
}
// settle.py 要的：每块在哪、怎么转、推多快、多大；再从正中往四面八方量到面上的点，拿去当碰撞的壳
extern "C" int pile_out(float* pose, float* pts, int dirs, int most) {
	PILE.clear(); toss();
	int n = std::min((int)PILE.size(), most);
	for (int i = 0; i < n; i++) {
		const loose& s = PILE[i];
		float q[16] = {s.at.x, s.at.y, s.at.z, s.ax.x, s.ax.y, s.ax.z, s.ay.x, s.ay.y, s.ay.z, s.az.x, s.az.y, s.az.z, s.push.x, s.push.y, s.push.z, s.r.x * s.r.y * s.r.z * 8 * (s.kind == 2 ? 0.0f : s.kind ? 700.0f : 2500.0f)};
		std::memcpy(pose + i * 16, q, sizeof q);
		for (int j = 0; j < dirs; j++) {
			float y = 1 - 2 * (j + 0.5f) / dirs, a = j * 2.39996323f, l = std::sqrt(1 - y * y), t = 9;
			v3 d = V(l * std::cos(a), y, l * std::sin(a));
			for (int k = 0; k < s.n; k++) { float c = dot(s.h[k].n, d); if (c > 1e-4f) t = std::fmin(t, s.h[k].d / c); }
			v3 e = d * t;
			pts[(i * dirs + j) * 3] = e.x; pts[(i * dirs + j) * 3 + 1] = e.y; pts[(i * dirs + j) * 3 + 2] = e.z;
		}
	}
	return n;
}
// 这一点归哪一块：最近的那块是谁、在它自己身上的位置、离它哪个面最近
struct owner { v3 p, q; float d; int i, face; };
static const owner& whose(v3 p) {
	static thread_local owner o{{1e9f, 0, 0}, {0, 0, 0}, 0, -1, 0};
	if (o.p.x == p.x && o.p.y == p.y && o.p.z == p.z) return o;
	o.p = p; o.d = 9; o.i = -1;
	for (int i = 0; i < (int)PILE.size(); i++) {
		const loose& s = PILE[i];
		if (len(p - s.at) - s.rad > o.d) continue;
		v3 q = inside(s, p); int w; float d = hull_of(s, q, &w);
		if (d < o.d) { o.d = d; o.i = i; o.q = q; o.face = w; }
	}
	return o;
}
