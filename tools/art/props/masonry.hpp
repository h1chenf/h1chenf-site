// 砌石头：旧城的墙、柱、拱、门框、碎石堆共用。一件东西 = 一块块石头，一块块放上去；塌了就是少几块、歪几块、断几块。
// 同一座城靠四样：同一种石灰岩（limestone.hpp），同一张层高表 LV，同一个墙厚，同一种磨法。所以哪两件叠在一起，砖缝都对得上。
// 用它的 .cpp 先写好 BOX、包进 erode.hpp，再包这份，然后写：
//   lay()       把石头放进来
//   soil(p)     脚下的土（没有就返回 9）
//   CELL        格子多密（米）
// 最后包 masonry_skin.hpp（细处和颜色）。
#pragma once
#include "core.hpp"

// 每一层的顶有多高。下头的厚，越往上越薄
static const float LV[] = {-0.46f, 0.00f, 0.43f, 0.82f, 1.18f, 1.52f, 1.84f, 2.14f, 2.42f, 2.68f, 2.94f, 3.18f, 3.42f, 3.66f, 3.90f, 4.14f, 4.38f};
static const float WALL = 0.36f;                      // 墙厚的一半

enum { PX = 1, NX = 2, PY = 4, NY = 8, PZ = 16, NZ = 32 };      // 哪几面是露在外头的（泥缩进去），别的面跟邻居挨着（泥填出来）
struct ash {
	int kind = 0;                                     // 0 方的，1 圆鼓（轴是自己的上下），2 拱石（自己的上头朝外，两侧朝着拱心收）
	v3 at{}, r{};                                     // 正中；半宽、半高、半厚。圆鼓：底半径、半高、顶半径
	v3 ax{1, 0, 0}, ay{0, 1, 0}, az{0, 0, 1};         // 自己的右、上、前
	float arc = 0, R = 0;                             // 拱石：占多少弧度的一半，正中离拱心多远
	float wear = 0.014f;                              // 棱崩掉多深（米）
	int seed = 0, show = PZ;
	float mud = 0.012f;                               // 石头之间的泥往外填多少；0 = 散石头，没有泥
	int cuts = 0; plane cut[3];                       // 断掉的几刀（照自己的方向）
	float rough = 1.0f;                               // 断口多糙
	float tone = 1.0f, old = 1.0f;                    // 深浅；断了多久（1 = 断口也长黑了）
	float hole = 0;                                   // 圆鼓端面正中的方眼（对榫用的），半宽
	int loose = 0;                                    // 掉下来的：落在哪儿由 tumble.py 真的让它滚一遍算出来
	float reach = 0;
};
static std::vector<ash> STONES;

static inline void aim(ash& s, float yaw, float pitch, float roll) {            // 左右转、前后倒、左右歪（度），和 into() 一个转法
	const float k = 0.01745329f; yaw *= k; pitch *= k; roll *= k;
	auto back = [&](v3 v) {
		float c = std::cos(roll), t = std::sin(roll); v = V(c * v.x - t * v.y, t * v.x + c * v.y, v.z);
		c = std::cos(pitch); t = std::sin(pitch); v = V(v.x, c * v.y - t * v.z, t * v.y + c * v.z);
		return roty(v, -yaw);
	};
	s.ax = back(V(1, 0, 0)); s.ay = back(V(0, 1, 0)); s.az = back(V(0, 0, 1));
}
static ash& put(v3 at, v3 r, int seed, float yaw = 0, float pitch = 0, float roll = 0) {
	ash s; s.at = at; s.r = r; s.seed = seed; aim(s, yaw, pitch, roll);
	s.tone = 0.90f + 0.24f * (rnd1(seed, 901) - 0.5f) * 2.0f * 0.75f;
	s.wear = 0.010f + 0.013f * rnd1(seed, 902);
	STONES.push_back(s);
	return STONES.back();
}
static void snap(ash& s, v3 n, float d) { if (s.cuts < 3) s.cut[s.cuts++] = {norm(n), d}; }      // 断一刀：朝 n 那头、离正中 d 米以外的没了

// 整个挪一挪：从第 from 块到最后一块，绕着 pivot 转（度），再平移
static void shove(size_t from, v3 pivot, float yaw, float pitch, float roll, v3 by) {
	ash f; aim(f, yaw, pitch, roll);
	auto turn = [&](v3 v) { return f.ax * v.x + f.ay * v.y + f.az * v.z; };
	for (size_t i = from; i < STONES.size(); i++) {
		ash& s = STONES[i];
		s.at = pivot + turn(s.at - pivot) + by; s.ax = turn(s.ax); s.ay = turn(s.ay); s.az = turn(s.az);
	}
}

// 砌一层：第 c 层（顶在 LV[c+1]），前后两排各砌各的，竖缝错开。xl、xr 前后两排各到哪儿。
// 每一块都稍微推出来一点、缩进去一点。返回这一层头一块是第几块
struct joints { std::vector<float> x[2]; };
static size_t course(int c, float fl, float fr, float bl, float br, int seed, joints& below, float zc = 0.0f, float half = WALL) {
	size_t first = STONES.size();
	const float y0 = LV[c], y1 = LV[c + 1], hy = (y1 - y0) * 0.5f;
	const float cutz = zc + 0.10f * (rnd1(c, seed + 3) - 0.5f);              // 前排厚还是后排厚
	joints now;
	for (int leaf = 0; leaf < 2; leaf++) {
		float x = leaf ? bl : fl, end = leaf ? br : fr;
		int n = 0;
		while (end - x > 0.05f && n < 40) {
			uint32_t h = hsh(c, leaf, n++, seed);
			float want = (0.46f + 0.52f * rnd(h)) * (c < 3 ? 1.12f : 0.96f), best = want;
			float bad = 9.0f;
			for (int t = 0; t < 7; t++) {                                        // 挑一个和下头那层的竖缝错得开的
				float w = want + (t - 3) * 0.075f, near = 9.0f;
				for (float j : below.x[leaf]) near = std::fmin(near, std::fabs(x + w - j));
				float b = std::fmax(0.17f - near, 0.0f) * 6.0f + std::fabs(w - want);
				if (b < bad) { bad = b; best = w; }
			}
			float w = best;
			if (end - x - w < 0.24f) w = end - x;                             // 剩一小条就并进来
			if (w > 1.25f) w *= 0.5f;
			float z0 = leaf ? zc - half : cutz, z1 = leaf ? cutz : zc + half;
			float out = 0.013f * (rnd(mixh(h + 5)) - 0.45f) * 2.0f;             // 推出来一点还是缩进去一点
			ash& s = put(V(x + w * 0.5f, (y0 + y1) * 0.5f + 0.004f * (rnd(mixh(h + 6)) - 0.5f), (z0 + z1) * 0.5f + (leaf ? -out : out)),
				V(w * 0.5f - 0.0035f, hy - 0.0035f, (z1 - z0) * 0.5f - 0.003f), (int)(h & 0xffff),
				1.3f * (rnd(mixh(h + 7)) - 0.5f), 0.9f * (rnd(mixh(h + 8)) - 0.5f), 0.9f * (rnd(mixh(h + 9)) - 0.5f));
			s.show = leaf ? NZ : PZ;
			now.x[leaf].push_back(x + w);
			x += w;
		}
	}
	below = now;
	return first;
}

// ---------------- 一块石头离多远 ----------------

struct touch { int i = -1; float d = 9, mud = 9, cut = 9; v3 q{}; };          // 哪一块、离它多远、离泥多远、离断口多远、在它身上的位置

static inline v3 tint(const ash& s, v3 q) { return q + V((s.seed % 97) * 0.37f, (s.seed % 53) * 0.61f, (s.seed % 31) * 0.83f); }
static inline float broke(v3 u, float k) { return k * (0.050f * facets(u, 0.27f, 511) + 0.020f * facets(u, 0.105f, 512)) + 0.011f * chips(u, 0.060f, 513); }

static float stone_d(const ash& s, v3 p, touch* t) {
	v3 e = p - s.at;
	float far = len(e) - s.reach;
	if (far > 0.15f) { if (t) t->cut = 9; return far; }
	v3 q = V(dot(e, s.ax), dot(e, s.ay), dot(e, s.az));
	float a, b, c;
	if (s.kind == 1) { a = std::sqrt(q.x * q.x + q.z * q.z) - mix(s.r.x, s.r.z, sat(q.y / (2 * s.r.y) + 0.5f)); b = std::fabs(q.y) - s.r.y; c = -9.0f; }
	else if (s.kind == 2) { a = (std::fabs(q.x) - (q.y + s.R) * std::tan(s.arc)) * std::cos(s.arc) + 0.0035f; b = std::fabs(q.y) - s.r.y; c = std::fabs(q.z) - s.r.z; }
	else { a = std::fabs(q.x) - s.r.x; b = std::fabs(q.y) - s.r.y; c = std::fabs(q.z) - s.r.z; }
	float d = std::fmax(a, std::fmax(b, c));
	// 离得远就不细算
	if (d > 0.13f) { if (t) { t->q = q; t->mud = 9; t->cut = 9; } return d; }
	v3 u = tint(s, q);
	// 泥：挨着邻居的面填出去，露在外头的面缩进去
	float m = 9.0f;
	if (s.mud > 0) {
		float g = s.mud + 0.007f * gn(p * 6.0f, 521), in = -0.026f - 0.012f * gn(p * 4.0f, 522);
		auto side = [&](float x, float r, int hi, int lo) { return std::fmax(x - r - (s.show & hi ? in : g), -x - r - (s.show & lo ? in : g)); };
		if (s.kind == 1) m = std::fmax(a - in, side(q.y, s.r.y, PY, NY));
		else m = std::fmax(s.kind == 2 ? a - g : side(q.x, s.r.x, PX, NX), std::fmax(side(q.y, s.r.y, PY, NY), side(q.z, s.r.z, PZ, NZ)));
	}
	// 面不是尺子画的：大处鼓一点凹一点
	float und = 0.0065f * gn(u * 2.9f, 501) + 0.0030f * gn(u * 8.0f, 502);
	a += und; b += und; c += und;
	d = std::fmax(a, std::fmax(b, c));
	// 棱：崩掉一溜一溜的口子，角崩得大
	float ch = chips(u, 0.075f, 504), w = s.wear * (0.45f + 1.9f * sat(gn(u * 3.7f, 503) + 0.10f)) + 0.45f * s.wear * ch;
	uint32_t h = hsh(q.x > 0, q.y > 0, q.z > 0, s.seed);
	float corner = 2.4f * w + (rnd(h) < 0.30f ? 0.075f * rnd(mixh(h)) : 0.0f) + 0.012f * ch;
	const float R2 = 0.70710678f, R3 = 0.57735027f;
	float ed = (a + b) * R2 + w;
	if (c > -8.0f) { ed = std::fmax(ed, std::fmax((b + c) * R2 + w, (a + c) * R2 + w)); ed = std::fmax(ed, (a + b + c) * R3 + corner); }
	d = smax(d, ed, 0.006f);
	if (s.hole > 0) d = std::fmax(d, -std::fmax(std::fmax(std::fabs(q.x) - s.hole, std::fabs(q.z) - s.hole), s.r.y - 0.11f - std::fabs(q.y)));
	float k = 9.0f;
	if (s.cuts) {
		float f = broke(u, s.rough);
		for (int i = 0; i < s.cuts; i++) {
			float x = dot(s.cut[i].n, q) - s.cut[i].d + f;
			d = smax(d, x, 0.004f); k = std::fmin(k, std::fabs(x));
			if (s.mud > 0) m = std::fmax(m, x + 0.012f);
		}
	}
	if (t) { t->q = q; t->mud = m; t->cut = k; }
	return d;
}

// ---------------- 查得快一点：一格记着附近有哪几块 ----------------

static const float HOOD = 0.14f;
static struct { v3 o; float h = 0.20f; int nx = 0, ny = 0, nz = 0; std::vector<std::vector<uint16_t>> at; } NEAR;
static void index_stones() {
	for (ash& s : STONES) s.reach = s.kind == 1 ? std::hypot(std::fmax(s.r.x, s.r.z), s.r.y) + 0.01f : (s.kind == 2 ? len(V((s.R + s.r.y) * std::tan(s.arc), s.r.y, s.r.z)) : len(s.r)) + 0.01f;
	NEAR.o = BOX.lo; NEAR.nx = (int)std::ceil((BOX.hi.x - BOX.lo.x) / NEAR.h) + 1; NEAR.ny = (int)std::ceil((BOX.hi.y - BOX.lo.y) / NEAR.h) + 1; NEAR.nz = (int)std::ceil((BOX.hi.z - BOX.lo.z) / NEAR.h) + 1;
	NEAR.at.assign((size_t)NEAR.nx * NEAR.ny * NEAR.nz, {});
	for (size_t i = 0; i < STONES.size(); i++) {
		const ash& s = STONES[i];
		float rx = s.kind == 1 ? std::fmax(s.r.x, s.r.z) : (s.kind == 2 ? (s.R + s.r.y) * std::tan(s.arc) : s.r.x), rz = s.kind == 1 ? rx : s.r.z;
		v3 x = V(std::fabs(s.ax.x) * rx + std::fabs(s.ay.x) * s.r.y + std::fabs(s.az.x) * rz, std::fabs(s.ax.y) * rx + std::fabs(s.ay.y) * s.r.y + std::fabs(s.az.y) * rz, std::fabs(s.ax.z) * rx + std::fabs(s.ay.z) * s.r.y + std::fabs(s.az.z) * rz);
		v3 lo = s.at - x - V(HOOD, HOOD, HOOD) - NEAR.o, hi = s.at + x + V(HOOD, HOOD, HOOD) - NEAR.o;
		for (int c = std::max(0, (int)std::floor(lo.z / NEAR.h)); c <= std::min(NEAR.nz - 1, (int)std::floor(hi.z / NEAR.h)); c++)
			for (int b = std::max(0, (int)std::floor(lo.y / NEAR.h)); b <= std::min(NEAR.ny - 1, (int)std::floor(hi.y / NEAR.h)); b++)
				for (int a = std::max(0, (int)std::floor(lo.x / NEAR.h)); a <= std::min(NEAR.nx - 1, (int)std::floor(hi.x / NEAR.h)); a++) NEAR.at[((size_t)c * NEAR.ny + b) * NEAR.nx + a].push_back((uint16_t)i);
	}
}
static inline const std::vector<uint16_t>* around_here(v3 p) {
	v3 e = (p - NEAR.o) * (1.0f / NEAR.h);
	int a = (int)std::floor(e.x), b = (int)std::floor(e.y), c = (int)std::floor(e.z);
	if (a < 0 || b < 0 || c < 0 || a >= NEAR.nx || b >= NEAR.ny || c >= NEAR.nz) return nullptr;
	return &NEAR.at[((size_t)c * NEAR.ny + b) * NEAR.nx + a];
}
// 离最近那块石头多远；泥也算在里头
static float pile_d(v3 p, touch* best = nullptr) {
	const auto* L = around_here(p);
	float d = HOOD, m = HOOD;
	if (L) for (uint16_t i : *L) {
		touch t;
		float x = stone_d(STONES[i], p, &t);
		m = std::fmin(m, t.mud);
		if (best && x < best->d) { *best = t; best->i = i; best->d = x; }
		d = std::fmin(d, x);
	}
	if (best) best->mud = m;
	return std::fmin(d, m);
}

// 掉下来的石头：先放在半空，tumble.py 让它们真的落一遍、滚一遍，停在哪儿记进 settled/<名字>.inc，下回直接用
static int LOOSE = 0;
static ash& fall(v3 at, v3 r, int seed, float yaw = 0, float pitch = 0, float roll = 0) {
	ash& s = put(at, r, seed, yaw, pitch, roll);
	s.loose = ++LOOSE; s.mud = 0; s.show = 63; s.wear *= 1.5f;
	return s;
}
static void settled(const float (*t)[12], int n) {
	for (ash& s : STONES) if (s.loose > 0 && s.loose <= n) {
		const float* q = t[s.loose - 1];
		s.at = V(q[0], q[1], q[2]); s.ax = V(q[3], q[4], q[5]); s.ay = V(q[6], q[7], q[8]); s.az = V(q[9], q[10], q[11]);
	}
}

// 每件自己写的
static void lay();
static float soil(v3 p);
#ifndef CELL
#define CELL 0.0065f                 // 格子多密（米），件大就疏一点
#endif

static float base(v3 p) {
	float d = pile_d(p), s = soil(p);
	return s > 0.10f + d ? d : smin(d, s, 0.022f);
}
static const bool LAID = []() { lay(); index_stones(); return true; }();

#ifndef WASH
#define WASH 1.0f                    // 雨磨得多狠
#endif
extern "C" void prepare() {
	auto any = [](v3 p, v3 n) {
		touch t; pile_d(p, &t);
		float f = t.i >= 0 ? step01(0.03f, 0.01f, t.cut) * (1.0f - 0.6f * STONES[t.i].old) : 0.0f;
		return (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - 0.8f * f) * step01(0.02f, 0.20f, p.y + 0.05f) * mix(1.0f, 0.35f, step01(0.80f, 0.97f, n.y));
	};
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 2.0f);
	const float area = (BOX.hi.x - BOX.lo.x) * (BOX.hi.z - BOX.lo.z);
	if (WASH > 0) {
		erode(G, (int)(16000 * area), 240, 0.00021f * WASH, 0.024f, 0.55f, 0.50f, 1, any);
		redistance(G, 4);
		erode(G, (int)(60000 * area), 260, 0.00012f * WASH, 0.011f, 0.40f, 0.45f, 2, any);
	}
	soften(G, 1, 0.40f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 5);
}
