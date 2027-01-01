// 塌下来的大石板共用的：一块石板是几层厚的叠起来的，每层断在不一样的地方，头上、前脸就是一级一级的断口；整块再歪着躺下。
// 每块自己的坐标：x 顺着石板，y 是层理朝上，z 朝镜头。用它的件先写 #include "cliff.hpp"，再写这个，最后才是 crag.hpp。
#pragma once
#include "cliff.hpp"

struct bed_ { float top, l, r, f; };                                                    // 这一层到多高、左头、右头、前脸在哪儿
struct leaf { float low, back; int n; bed_ b[7]; int seed; };
static float leaf_d(v3 z, const leaf& s) {
	const float e = 0.13f * (notches(z.y + 20.0f, 0.24f, s.seed) - 0.5f) + 0.20f * (notches(z.z + 20.0f + 0.3f * z.y, 0.62f, s.seed + 1) - 0.5f), g = 0.20f * (notches(z.x + 40.0f + 0.35f * z.y, 1.7f, s.seed + 2) - 0.5f);
	float d = 9, last = 0;                                       // 上一层的顶起伏多少，这一层的底跟着起伏：不跟着，两层当中就张开一厘米的缝，格子记不住，漏成一串黑点像拉链
	for (int i = 0; i < s.n; i++) {
		const bed_& b = s.b[i]; const float w = 0.05f * gn(V(z.x * 0.6f, (float)i * 7.0f, z.z * 0.8f), s.seed + 3);
		d = std::fmin(d, smax(smax(std::fmax(z.x - b.r - e, b.l + e - z.x), z.z - b.f - g - 0.15f * e, 0.02f), std::fmax(z.y - b.top - w, (i ? s.b[i - 1].top + last - 0.04f : s.low) - z.y), 0.02f)); last = w;
	}
	return std::fmax(d, s.back - z.z) * 0.85f;
}
struct tumbled { v3 at; float yaw, pitch, roll; int from, n; float far, big; int seed; v3 slide; };      // 躺成什么样；另外用哪几个面掰角；多大；崩口多大；真崖上取哪一段
static inline v3 lie(v3 p, const tumbled& b) { return into(p, b.yaw, b.pitch, b.roll); }

// 这一点归哪块管：真崖的起伏跟着那块一起歪。0 = 不歪的（站着的崖、泥、小石头）
// 八厘米一格记着，四周八格都归同一块就直接用；挨着两块交界的当场再算一遍：照格子用，交界是一级一级的小方台阶，像砌的砖
struct whom { v3 o; float h = 0.08f; int nx = 0, ny = 0, nz = 0; std::vector<uint8_t> a; int (*f)(v3) = nullptr;
	int at(v3 p) const {
		static thread_local v3 was = V(1e9f, 0, 0); static thread_local const whom* by = nullptr; static thread_local int got = 0;       // 一个点接连问好几回，算一次就够
		if (by == this && p.x == was.x && p.y == was.y && p.z == was.z) return got;
		const v3 q = (p - o) * (1.0f / h); const int i = clampi((int)q.x, 0, nx - 2), j = clampi((int)q.y, 0, ny - 2), k = clampi((int)q.z, 0, nz - 2);
		const uint8_t* b = &a[((size_t)k * ny + j) * nx + i]; const size_t X = 1, Y = nx, Z = (size_t)nx * ny; int w = b[0];
		if (b[X] != w || b[Y] != w || b[X + Y] != w || b[Z] != w || b[Z + X] != w || b[Z + Y] != w || b[Z + X + Y] != w) w = f(p);
		was = p; by = this; return got = w;
	} };
static whom owned(const box& b, float cell, int (*f)(v3)) {
	whom g; g.f = f; g.h = cell; g.o = b.lo - V(0.4f, 0.4f, 0.4f); const v3 s = b.hi + V(0.4f, 0.4f, 0.4f) - g.o; g.nx = (int)(s.x / g.h) + 2; g.ny = (int)(s.y / g.h) + 2; g.nz = (int)(s.z / g.h) + 2; g.a.assign((size_t)g.nx * g.ny * g.nz, 0);
	#pragma omp parallel for schedule(dynamic, 1)
	for (int k = 0; k < g.nz; k++) for (int j = 0; j < g.ny; j++) for (int i = 0; i < g.nx; i++) g.a[((size_t)k * g.ny + j) * g.nx + i] = (uint8_t)f(g.o + V((float)i, (float)j, (float)k) * g.h);
	return g;
}
