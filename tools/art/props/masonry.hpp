// 砌石头：旧城的墙、柱、拱、门框、碎石堆共用；石桥、护坡墙想跟它是同一座城的，也用这份。
// 一件东西 = 一块块石头，一块块放上去；塌了就是少几块、歪几块、断几块、整片坐下去。
// 同一座城靠四样：同一种石灰岩（limestone.hpp），同一张层高表 LV，同一个墙厚，同一种磨法。所以哪两件叠在一起，砖缝都对得上。
// 用它的 .cpp 先写好 BOX、包进 erode.hpp，再包这份，然后写：
//   lay()       把石头放进来（course 砌一层，put 放一块，fall 放一块会自己滚下来的，rift 裂开一道）
//   soil(p)     脚下的土（没有就返回 9）；mound 帮着堆
//   CELL        格子多密（米），件大就疏一点
// 最后包 masonry_skin.hpp（细处和颜色）。
#pragma once
#include "core.hpp"

// 每一层的顶有多高。底下几层又厚又大，越往上越薄越碎
static const float LV[] = {-0.50f, 0.05f, 0.60f, 1.08f, 1.48f, 1.82f, 2.11f, 2.36f, 2.59f, 2.80f, 3.00f, 3.19f, 3.38f, 3.56f, 3.74f, 3.92f, 4.10f, 4.28f, 4.46f, 4.64f};
static const float WALL = 0.36f;                      // 墙厚的一半

enum { PX = 1, NX = 2, PY = 4, NY = 8, PZ = 16, NZ = 32 };      // 哪几面是露在外头的（泥缩进去），别的面跟邻居挨着（泥填出来）
struct snapped { v3 n; float d, sg; };                // 断掉的一刀：朝哪边、离正中多远；sg = 断口的起伏朝哪边（两半对得上）
struct ash {
	int kind = 0;                                     // 0 方的，1 圆鼓（轴是自己的上下），2 拱石（自己的上头朝外，两侧朝着拱心收），3 乱石，4 填在当中的一团泥，5 只在滚石头的时候挡一挡、不画出来的
	v3 at{}, r{};                                     // 正中；半宽、半高、半厚。圆鼓：底半径、半高、顶半径
	v3 ax{1, 0, 0}, ay{0, 1, 0}, az{0, 0, 1};         // 自己的右、上、前
	float arc = 0, R = 0;                             // 拱石：占多少弧度的一半，正中离拱心多远
	float kl = 0, kr = 0, kt = 0;                     // 方的：左边、右边的竖缝斜多少，顶斜多少（一米偏几米）
	float wear = 0.014f;                              // 棱崩掉多深（米）
	float face = 0, flake = 0;                        // 朝外的面没凿平、鼓出来多少；剥掉一层皮，多深
	int seed = 0, show = PZ;
	float mud = 0.012f;                               // 石头之间的泥往外填多少；0 = 散石头，没有泥
	int cuts = 0; snapped cut[3];
	float rough = 1.0f;                               // 断口多糙
	float tone = 1.0f, old = 1.0f;                    // 深浅；断了多久（1 = 断口也长黑了）
	float hole = 0;                                   // 圆鼓端面正中的方眼（对榫用的），半宽
	float bore = 0;                                   // 圆鼓当中通的，内圈半径（井圈、碾盘的轴眼）
	bool either = false;                              // 两刀之间的那一牙没了，剩大半圈（平时是两刀夹着的那一牙留下）
	int loose = 0, hull = -1;                         // 掉下来的第几块：落在哪儿由 tumble.py 真的让它滚一遍算出来；乱石的那圈面在 HULLS 里第几个
	v3 kick{};                                        // 掉的时候先往哪边倒（米每秒）
	float grime = 1.0f;                               // 顶上淋黑几成（常年有人摸、有绳子磨的地方少）
	bool along = false;                               // 岩层顺着自己的长走（长条石）；平时看种子，多数平着躺
	float reach = 0;
};
static std::vector<ash> STONES;
static std::vector<std::vector<plane>> HULLS;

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
	s.tone = 1.0f + 0.34f * (rnd1(seed, 901) - 0.5f) * 2.0f;
	s.wear = 0.009f + 0.017f * sqr(rnd1(seed, 902));
	if (rnd1(seed, 903) < 0.34f) s.face = 0.008f + 0.016f * rnd1(seed, 904);
	if (rnd1(seed, 905) < 0.20f) s.flake = 0.008f + 0.016f * rnd1(seed, 906);
	STONES.push_back(s);
	return STONES.back();
}
// 乱石：一圈十来个歪面围出来的。r = 三个方向各多大
static ash& lump(v3 at, v3 r, int seed, float yaw = 0, float pitch = 0, float roll = 0) {
	ash& s = put(at, r, seed, yaw, pitch, roll);
	s.kind = 3; s.show = 63; s.mud = 0.026f; s.face = s.flake = 0;
	const int N = 12;
	std::vector<plane> h(N);
	for (int i = 0; i < N; i++) {
		float y = 1.0f - 2.0f * (i + 0.5f) / N, a = i * 2.39996f + 6.28f * rnd1(seed, 931), l = std::sqrt(1 - y * y);
		v3 n = norm(V(l * std::cos(a), y, l * std::sin(a)) + V(rnd1(i, seed + 1) - 0.5f, rnd1(i, seed + 2) - 0.5f, rnd1(i, seed + 3) - 0.5f) * 0.75f);
		h[i] = {n, len(V(n.x * r.x, n.y * r.y, n.z * r.z)) * (0.70f + 0.30f * rnd1(i, seed + 4))};
	}
	s.hull = (int)HULLS.size(); HULLS.push_back(h);
	return s;
}
static void fillmud(v3 lo, v3 hi, int seed) {            // 当中填的泥和碎渣：里头是实的，不留空洞
	ash& s = put((lo + hi) * 0.5f, (hi - lo) * 0.5f, seed); s.kind = 4;
}
static void guard(v3 lo, v3 hi, float roll = 0) { ash& s = put((lo + hi) * 0.5f, (hi - lo) * 0.5f, 1, 0, 0, roll); s.kind = 5; }
static void snap(ash& s, v3 n, float d, float sg = 1.0f) { if (s.cuts < 3) s.cut[s.cuts++] = {norm(n), d, sg}; }      // 断一刀：朝 n 那头、离正中 d 米以外的没了

// 整个挪一挪：这几块绕着 pivot 转（度），再平移
static void swing(ash& s, v3 pivot, float yaw, float pitch, float roll, v3 by) {
	ash f; aim(f, yaw, pitch, roll);
	auto turn = [&](v3 v) { return f.ax * v.x + f.ay * v.y + f.az * v.z; };
	s.at = pivot + turn(s.at - pivot) + by; s.ax = turn(s.ax); s.ay = turn(s.ay); s.az = turn(s.az);
}
static void shove(size_t from, v3 pivot, float yaw, float pitch, float roll, v3 by) { for (size_t i = from; i < STONES.size(); i++) swing(STONES[i], pivot, yaw, pitch, roll, by); }

// 砌一层：第 c 层（从 LV[c] 到 LV[c+1]），前后两排各砌各的，竖缝错开。fl、fr 前排从哪儿到哪儿，bl、br 后排。
// 底下的石头又长又齐；越往上越短、越歪、越乱：有的地方两块薄的摞一起，有的矮一截、上头塞几片石头垫平。返回这一层头一块是第几块
struct joints { std::vector<float> x[2]; };
static size_t course(int c, float fl, float fr, float bl, float br, int seed, joints& below, float zc = 0.0f, float half = WALL) {
	const size_t first = STONES.size();
	const float y0 = LV[c], y1 = LV[c + 1], H = y1 - y0, mess = clampf((c - 0.6f) * 0.17f, 0.05f, 1.0f);
	joints now;
	if (std::fmin(fr, br) - std::fmax(fl, bl) > 0.40f) fillmud(V(std::fmax(fl, bl) + 0.10f, y0 - 0.06f, zc - half + 0.15f), V(std::fmin(fr, br) - 0.12f, y1 - 0.06f, zc + half - 0.15f), seed + c);
	for (int leaf = 0; leaf < 2; leaf++) {
		float x = leaf ? bl : fl, end = leaf ? br : fr, lean = 0.0f;
		int n = 0;
		while (end - x > 0.05f && n < 60) {
			const uint32_t h = hsh(c, leaf, n++, seed);
			auto r = [&](int k) { return rnd(mixh(h + 977u * k)); };
			float want = H * (1.05f + 1.65f * r(1)), w = want, bad = 9.0f;
			for (int t = 0; t < 9; t++) {                                        // 挑一个和下头那层的竖缝错得开的
				float v = want * (1.0f + (t - 4) * 0.09f), near = 9.0f;
				for (float j : below.x[leaf]) near = std::fmin(near, std::fabs(x + v - j));
				float b = std::fmax(0.13f + 0.10f * H - near, 0.0f) * 5.0f + std::fabs(v - want);
				if (b < bad) { bad = b; w = v; }
			}
			if (end - x - w < H * 0.75f) w = end - x;                          // 剩一小条就并进来
			if (w > H * 3.4f) w *= 0.5f;
			const float next = (0.03f + 0.17f * mess) * (r(2) - 0.5f);          // 右边那条竖缝往哪边斜
			const float deep = std::fmin(0.215f + 0.12f * r(3), half * 0.97f);
			auto one = [&](float xa, float xb, float ya, float yb, float ka, float kb, int k, float back) {
				const float g = 0.003f + 0.005f * mess * r(k + 1), out = (0.010f + 0.020f * mess) * (r(k + 2) - 0.45f) * 2.0f - back;
				ash& s = put(V((xa + xb) * 0.5f, (ya + yb) * 0.5f, leaf ? zc - half + deep * 0.5f - out : zc + half - deep * 0.5f + out), V((xb - xa) * 0.5f - g, (yb - ya) * 0.5f - g, deep * 0.5f),
					(int)((h + k * 131u) & 0xffff), (0.7f + 3.0f * mess) * (r(k + 3) - 0.5f), (0.6f + 2.4f * mess) * (r(k + 4) - 0.5f), (0.5f + 3.2f * mess) * (r(k + 5) - 0.5f));
				s.show = leaf ? NZ : PZ; s.kl = ka; s.kr = kb; s.kt = 0.05f * mess * (r(k + 6) - 0.5f);
				return &s;
			};
			const float how = r(4), cutat = y0 + H * (0.40f + 0.22f * r(5));
			if (c > 1 && H > 0.22f && how < 0.24f && w > H * 1.1f) {                 // 两块薄的摞一起
				one(x, x + w, y0, cutat, lean, next, 10, 0);
				if (w > H * 1.9f) { float m = x + w * (0.36f + 0.28f * r(6)), k = 0.12f * (r(7) - 0.5f); one(x, m, cutat, y1, lean, k, 20, 0); one(m, x + w, cutat, y1, k, next, 30, 0); now.x[leaf].push_back(m); }
				else one(x, x + w, cutat, y1, lean, next, 20, 0);
			} else if (c > 1 && how < 0.24f + 0.26f * mess) {                         // 矮一截，上头塞几片石头垫平
				const float t = 0.030f + 0.024f * r(8);
				one(x, x + w, y0, y1 - t, lean, next, 10, 0);
				float a = x + 0.02f; int k = 40;
				while (a < x + w - 0.05f && k < 90) { float v = 0.07f + 0.13f * r(k); if (a + v > x + w) v = x + w - a; if (r(k + 7) < 0.82f) { ash* s = one(a, a + v, y1 - t, y1, 0, 0, k, 0.006f + 0.02f * r(k + 8)); s->wear = 0.005f; s->face = s->flake = 0; } a += v; k += 10; }
			} else one(x, x + w, y0, y1, lean, next, 10, 0);
			now.x[leaf].push_back(x + w);
			lean = next; x += w;
		}
	}
	below = now;
	return first;
}
// 两排石头当中的碎石：只在露得出来的地方撒（塌口、顶上）
static void hearting(float x0, float x1, float y0, float y1, float zc, float half, int n, int seed, float big = 0.085f) {
	for (int i = 0; i < n; i++) {
		float r = big * (0.55f + 0.75f * rnd1(i, seed + 5));
		lump(V(mix(x0, x1, rnd1(i, seed)), mix(y0, y1, rnd1(i, seed + 1)), zc + (half - r * 0.6f) * 2.0f * (rnd1(i, seed + 2) - 0.5f)), V(r * (1.0f + 0.5f * rnd1(i, seed + 3)), r * (0.62f + 0.3f * rnd1(i, seed + 4)), r), seed * 31 + i,
			360.0f * rnd1(i, seed + 6), 40.0f * (rnd1(i, seed + 7) - 0.5f), 40.0f * (rnd1(i, seed + 8) - 0.5f));
	}
}

// 裂开一道：line(y, z) 是裂缝在这个高度走到哪个 x。左边的不动，右边的整片绕着 pivot 歪 roll 度、再挪 by。
// 压在裂缝上的石头：一头短就跟着长的那头走（裂缝顺着砖缝绕），两头都长就从中间断开，断面对得上
template <class T> static void rift(size_t from, T line, v3 pivot, float roll, v3 by) {
	std::vector<ash> all(STONES.begin() + from, STONES.end()), out;
	for (ash s : all) {
		const float x = line(s.at.y, s.at.z) - s.at.x, hw = s.r.x;               // 裂缝在它正中往右多远
		auto right = [&](ash q) { swing(q, pivot, 0, 0, roll, by); out.push_back(q); };
		if (x > hw + 0.06f) { out.push_back(s); continue; }
		if (x < -hw - 0.06f) { right(s); continue; }
		const float l = x + hw, r = hw - x;
		if (s.kind == 4 || std::fmin(l, r) > std::fmax(0.17f, 0.36f * hw)) {
			const v3 n = norm(V(1.0f, 0.5f * (rnd1(s.seed, 941) - 0.35f), 0.35f * (rnd1(s.seed, 942) - 0.5f)));
			ash a = s, b = s;
			a.old = b.old = 0.75f;
			snap(a, n, x * n.x, 1.0f); snap(b, -n, -x * n.x, -1.0f);
			out.push_back(a); right(b);
		} else if (l > r) { s.show |= PX; out.push_back(s); }
		else { s.show |= NX; right(s); }
	}
	STONES.resize(from);
	STONES.insert(STONES.end(), out.begin(), out.end());
}

// ---------------- 一块石头离多远 ----------------

struct touch { int i = -1; float d = 9, mud = 9, cut = 9; v3 q{}; };          // 哪一块、离它多远、离泥多远、离断口多远、在它身上的位置

// 每一块自己的岩层：多数平着躺，七块里有一块是立着砌的。返回岩层里的高低
static inline float layer(const ash& s, v3 q) {
	const float lean = 0.24f * (rnd1(s.seed, 911) - 0.5f);
	if (s.along) return q.z + 0.05f * lean * q.y + 0.15f * lean * q.x + 1.9f * (rnd1(s.seed, 912) - 0.5f);
	if (s.r.y < 0.45f * std::fmin(s.r.x, s.r.z)) {                                // 石板：大面就是一层的面，挨着它的一两厘米算同一层，不然面上全是木纹一样的圈
		const float e = std::fmax(s.r.y - 0.022f, 0.3f * s.r.y);
		return clampf(q.y, -e, e) + 1.9f * (rnd1(s.seed, 912) - 0.5f);
	}
	return (rnd1(s.seed, 914) < 0.14f ? q.x + 0.3f * lean * q.y : q.y + lean * q.x - 0.5f * lean * q.z) + 1.9f * (rnd1(s.seed, 912) - 0.5f);
}
static inline v3 tint(const ash& s, v3 q) { return q + V((s.seed % 97) * 0.37f, (s.seed % 53) * 0.61f, (s.seed % 31) * 0.83f); }
static inline float broke(v3 u, float k) { return k * (0.050f * facets(u, 0.27f, 511) + 0.020f * facets(u, 0.105f, 512)) + 0.011f * chips(u, 0.060f, 513); }

// 这一件自己的磨痕（绳子勒的、碾砣碾的）：写之前 #define MARKS，自己给 marks()
// 自己另外断开的一刀（弯的、锯齿的），把离断口多远写进 TORN，断口才会上成新茬的颜色
static thread_local float TORN = 9.0f;
static float marks(const ash& s, v3 q, v3 u, float d);
#ifndef MARKS
static float marks(const ash&, v3, v3, float d) { return d; }
#endif
static float stone_d(const ash& s, v3 p, touch* t) {
	if (s.kind == 5) return 9.0f;
	v3 e = p - s.at;
	float far = len(e) - s.reach;
	if (far > 0.15f) return far;
	v3 q = V(dot(e, s.ax), dot(e, s.ay), dot(e, s.az));
	float a, b, c, rim = 0.0f;
	if (s.kind == 4) {
		float m = std::fmax(std::fabs(q.x) - s.r.x, std::fmax(std::fabs(q.y) - s.r.y, std::fabs(q.z) - s.r.z));
		if (m > -0.10f) m += 0.030f * gn(p * 3.3f, 525) + 0.012f * gn(p * 11.0f, 526);
		for (int i = 0; i < s.cuts; i++) m = std::fmax(m, dot(s.cut[i].n, q) - s.cut[i].d + 0.035f + 0.03f * gn(p * 5.0f, 527));
		if (t) { t->mud = m; t->q = q; }
		return 9.0f;
	}
	if (s.kind == 1) { float k = std::sqrt(q.x * q.x + q.z * q.z); a = k - mix(s.r.x, s.r.z, sat(q.y / (2 * s.r.y) + 0.5f)); if (s.bore > 0) a = std::fmax(a, s.bore - k); b = std::fabs(q.y) - s.r.y; c = -9.0f; }
	else if (s.kind == 2) { a = (std::fabs(q.x) - (q.y + s.R) * std::tan(s.arc)) * std::cos(s.arc) + 0.0035f; b = std::fabs(q.y) - s.r.y; c = std::fabs(q.z) - s.r.z; }
	else if (s.kind == 3) { const auto& H = HULLS[s.hull]; a = hull(q, H.data(), (int)H.size(), std::fmin(clampf(s.wear, 0.005f, 0.016f), std::fmax(0.002f, 0.13f * std::fmin(s.r.x, std::fmin(s.r.y, s.r.z)))), &rim); b = c = -9.0f; }      // 小石头少磨一点，不然磨成一个个球
	else {
		a = std::fmax(q.x - s.r.x - s.kr * q.y, -q.x - s.r.x + s.kl * q.y);
		b = std::fmax(q.y - s.r.y - s.kt * q.x, -q.y - s.r.y); c = std::fabs(q.z) - s.r.z;
	}
	float d = std::fmax(a, std::fmax(b, c));
	if (d > 0.13f) { if (t) t->q = q; return d; }                                 // 离得远就不细算
	v3 u = tint(s, q);
	// 泥：挨着邻居的面填出去，露在外头的面缩进去；有的地方让雨掏得深
	float m = 9.0f;
	if (s.mud > 0) {
		float g = s.mud + 0.007f * gn(p * 6.0f, 521), in = -0.024f - 0.016f * gn(p * 4.0f, 522) - 0.055f * step01(0.10f, 0.42f, gn(p * 1.7f, 523));
		auto side = [&](float x, float r, int hi, int lo) { return std::fmax(x - r - (s.show & hi ? in : g), -x - r - (s.show & lo ? in : g)); };
		if (s.kind == 1) m = std::fmax(a - in, side(q.y, s.r.y, PY, NY));
		else if (s.kind == 3) m = 9.0f;                                                // 乱石之间的泥要看两块离得多近，在 pile_d 里填
		else m = std::fmax(s.kind == 2 ? a - g : side(q.x, s.r.x, PX, NX), std::fmax(side(q.y, s.r.y, PY, NY), side(q.z, s.r.z, PZ, NZ)));
	}
	// 面不是尺子画的：大处鼓一点凹一点
	float und = 0.0065f * gn(u * 2.9f, 501) + 0.0030f * gn(u * 8.0f, 502);
	a += und; b += und; c += und;
	if (s.kind == 0 || s.kind == 2) {
		float in = std::fmin(-a, -b);                                              // 离这一面的边多远
		if (s.face > 0) c -= s.face * (0.55f + 0.75f * chips(u, 0.110f, 506)) * step01(0.004f, 0.050f, in);              // 没凿平的：当中鼓，一圈边低
		if (s.flake > 0) c += s.flake * step01(0.02f, 0.10f, gn(u * V(2.3f, 3.1f, 2.3f), 507) + 0.16f * gn(u * 13.0f, 508)) * (1.0f + 0.35f * chips(u, 0.05f, 509));   // 剥掉一层皮
	}
	d = std::fmax(a, std::fmax(b, c));
	// 棱：崩掉一溜一溜的口子，角崩得大
	if (s.kind != 3) {
		float ch = chips(u, 0.075f, 504), w = s.wear * (0.45f + 1.9f * sat(gn(u * 3.7f, 503) + 0.10f)) + 0.45f * s.wear * ch;
		uint32_t h = hsh(q.x > 0, q.y > 0, q.z > 0, s.seed);
		float corner = 2.4f * w + (rnd(h) < 0.30f ? 0.085f * rnd(mixh(h)) * std::fmin(1.0f, s.r.y / 0.16f) : 0.0f) + 0.012f * ch;
		const float R2 = 0.70710678f, R3 = 0.57735027f;
		float ed = (a + b) * R2 + w;
		if (c > -8.0f) { ed = std::fmax(ed, std::fmax((b + c) * R2 + w, (a + c) * R2 + w)); ed = std::fmax(ed, (a + b + c) * R3 + corner); }
		d = smax(d, ed, 0.006f);
	} else {                                                                      // 乱石：面是平的，断面的坎和崩口都挨着棱；有几块一层一层翘着，侧面一级一级
		const float size = std::fmin(1.0f, len(s.r) / 0.30f), near = step01(0.050f, 0.008f, rim), w = step01(-0.20f, 0.25f, gn(u * 3.1f, 503));
		d += size * near * w * (0.013f * facets(u, 0.13f, 505) + 0.007f * chips(u, 0.060f, 504)) + 0.0075f * size * facets(u, 0.31f, 506);
		const float leafy = rnd1(s.seed, 916);
		d -= size * (leafy > 0.66f ? 0.011f : 0.0035f) * strata(layer(s, q) + 0.011f * gn(u * 3.6f, 508) + 0.0035f * gn(u * 14.0f, 509), u, 0.062f, 507 + s.seed % 7, 0.40f);
	}
	TORN = 9.0f;
	d = marks(s, q, u, d);
	if (s.hole > 0) d = std::fmax(d, -std::fmax(std::fmax(std::fabs(q.x) - s.hole, std::fabs(q.z) - s.hole), s.r.y - 0.11f - std::fabs(q.y)));
	float k = TORN;
	if (s.cuts) {
		float f = broke(u, s.rough);
		float all = s.either ? 9.0f : -9.0f;
		for (int i = 0; i < s.cuts; i++) {
			float x = dot(s.cut[i].n, q) - s.cut[i].d + f * s.cut[i].sg;
			all = s.either ? std::fmin(all, x) : std::fmax(all, x); k = std::fmin(k, std::fabs(x));
		}
		d = smax(d, all, 0.004f);
		if (s.mud > 0) m = std::fmax(m, all + 0.012f);
	}
	if (t) { t->q = q; t->mud = m; t->cut = k; }
	return d;
}

// ---------------- 查得快一点：一格记着附近有哪几块 ----------------

static const float HOOD = 0.14f;
static struct { v3 o; float h = 0.20f; int nx = 0, ny = 0, nz = 0; std::vector<std::vector<uint16_t>> at; } NEAR;
static void index_stones() {
	for (ash& s : STONES) s.reach = s.kind == 1 ? std::hypot(std::fmax(s.r.x, s.r.z), s.r.y) + 0.01f : (s.kind == 2 ? len(V((s.R + s.r.y) * std::tan(s.arc), s.r.y, s.r.z)) : len(s.r)) + 0.02f;
	NEAR.o = BOX.lo; NEAR.nx = (int)std::ceil((BOX.hi.x - BOX.lo.x) / NEAR.h) + 1; NEAR.ny = (int)std::ceil((BOX.hi.y - BOX.lo.y) / NEAR.h) + 1; NEAR.nz = (int)std::ceil((BOX.hi.z - BOX.lo.z) / NEAR.h) + 1;
	NEAR.at.assign((size_t)NEAR.nx * NEAR.ny * NEAR.nz, {});
	for (size_t i = 0; i < STONES.size(); i++) {
		const ash& s = STONES[i];
		float rx = s.kind == 1 ? std::fmax(s.r.x, s.r.z) : (s.kind == 2 ? (s.R + s.r.y) * std::tan(s.arc) : s.r.x + std::fmax(std::fabs(s.kl), std::fabs(s.kr)) * s.r.y), rz = (s.kind == 1 ? rx : s.r.z) + s.face, H = HOOD + 0.01f;
		v3 x = V(std::fabs(s.ax.x) * rx + std::fabs(s.ay.x) * s.r.y + std::fabs(s.az.x) * rz, std::fabs(s.ax.y) * rx + std::fabs(s.ay.y) * s.r.y + std::fabs(s.az.y) * rz, std::fabs(s.ax.z) * rx + std::fabs(s.ay.z) * s.r.y + std::fabs(s.az.z) * rz);
		v3 lo = s.at - x - V(H, H, H) - NEAR.o, hi = s.at + x + V(H, H, H) - NEAR.o;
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
// 离最近那块石头多远；泥也算在里头。两块挨着的（叠着的也算）让开一道缝，不然磨一磨就化成一坨了。
// 叠着的：小的那块留整，大的那块让出它的坑来。两边对半让的话，叠得深的地方里头会空出一个洞
#ifndef GAP
#define GAP 0.0075f                  // 缝的一半（米）
#endif
static inline bool ahead(uint16_t a, uint16_t b) { const v3 p = STONES[a].r, q = STONES[b].r; const float x = p.x * p.y * p.z, y = q.x * q.y * q.z; return x != y ? x < y : a < b; }
static float pile_d(v3 p, touch* best = nullptr) {
	const auto* L = around_here(p);
	float d = HOOD, m = HOOD, j1 = HOOD, j2 = HOOD;
	struct { touch t; float x; uint16_t i; } c[24];
	int n = 0;
	if (L) for (uint16_t i : *L) {
		touch t;
		float x = stone_d(STONES[i], p, &t);
		m = std::fmin(m, t.mud);
		if (STONES[i].kind == 3 && STONES[i].mud > 0) { if (x < j1) { j2 = j1; j1 = x; } else if (x < j2) j2 = x; }
		if (x < 0.05f && n < 24) { c[n].t = t; c[n].x = x; c[n++].i = i; }
		else if (x < d) { d = x; if (best && x < best->d) { *best = t; best->i = i; best->d = x; } }
	}
	if (n) {
		const float g = n > 1 ? 2.0f * GAP * (1.0f + 0.5f * gn(p * 7.0f, 528)) : 0.0f;
		int who = 0; d = 9.0f;
		for (int a = 0; a < n; a++) {
			float v = c[a].x;
			for (int b = 0; b < n; b++) if (b != a && c[b].x < g && ahead(c[b].i, c[a].i)) v = std::fmax(v, g - c[b].x);
			if (v < d) { d = v; who = a; }
		}
		if (best) { *best = c[who].t; best->i = c[who].i; best->d = c[who].x; }
	}
	if (j2 < 0.06f) m = std::fmin(m, j2 - 0.030f * step01(-0.40f, 0.30f, gn(p * 2.6f, 524)) + 0.007f * gn(p * 13.0f, 529));      // 乱石缝里的泥：只在两块都挨得近的地方填一点，往里凹；有的缝里早冲空了
	if (best) best->mud = m;
	return std::fmin(d, m);
}

// 掉下来的石头：先放在半空，tumble.py 让它们真的落一遍、滚一遍，停在哪儿记进 settled/<名字>.inc，下回直接用
static int LOOSE = 0;
static ash& freed(ash& s) { s.loose = ++LOOSE; s.mud = 0; s.show = 63; s.wear *= 1.4f; return s; }
static ash& fall(v3 at, v3 r, int seed, float yaw = 0, float pitch = 0, float roll = 0) { return freed(put(at, r, seed, yaw, pitch, roll)); }
static ash& falling(v3 at, v3 r, int seed, float yaw = 0, float pitch = 0, float roll = 0) { return freed(lump(at, r, seed, yaw, pitch, roll)); }      // 乱石也一样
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

// 土堆：几个包并在一起。每个：x、z、左右多宽、前后多宽、多高。出了包就落到盒子底下去，不留一大片埋在地里的面
template <int N> static float mound(v3 p, const float (&B)[N][5], float under = 0.20f) {
	float h = 0.0f;
	const v3 w = p + V(0.22f * gn(V(p.x, 0, p.z) * 1.9f, 63) + 0.09f * gn(V(p.x, 0, p.z) * 5.3f, 69), 0, 0.22f * gn(V(p.x, 9, p.z) * 1.9f, 64) + 0.09f * gn(V(p.x, 9, p.z) * 5.3f, 70));      // 边上一伸一缩，不是一个圆饼
	for (const float* b : B) { float e = sqr((w.x - b[0]) / b[2]) + sqr((w.z - b[1]) / b[3]); h = -smin(-h, -(b[4] + under) * std::exp(-e * std::sqrt(e)), 0.05f); }
	h += (0.040f * gn(V(p.x, 0, p.z) * 3.1f, 61) + 0.014f * gn(V(p.x, 0, p.z) * 9.0f, 62)) * step01(0.0f, 0.15f, h) - under;
	return (p.y - h) * 0.80f;
}
static float soil_near(v3 p, float d) {                       // 石头压着的地方，泥挤出来一圈，有的地方漫上去一截
	float s = soil(p);
	if (s < 0.20f && d < 0.13f) s -= (0.030f + 0.075f * step01(0.05f, 0.45f, gn(p * V(2.3f, 0.3f, 2.3f), 68))) * std::exp(-sqr(std::fmax(d, 0.0f) / 0.055f)) * sat(0.75f + 0.9f * gn(p * V(5.0f, 0.5f, 5.0f), 65));
	return s;
}
// 这一件里还有木头的话（碾子的轴、断木架）：写之前 #define WOODY，自己给 woodwork(p)，细处和颜色用 timber.hpp
#ifdef WOODY
static float woodwork(v3 p);
#else
static inline float woodwork(v3) { return 9.0f; }
#endif
static float base(v3 p) {
	float d = pile_d(p), s = soil_near(p, d), w = woodwork(p);
	return std::fmin(s > 0.10f + d ? d : smin(d, s, 0.018f), w);
}
static const bool LAID = []() { lay(); index_stones(); return true; }();

// 冲断的渣子去掉。滚远了的石头是单独一块，要留下，所以不按大小的几成算，按多大一团算（立方米）
static void keep_parts(field& f, float least) {
	const size_t Y = f.nx, Z = (size_t)f.nx * f.ny, N = f.a.size(), few = (size_t)(least / (f.h * f.h * f.h));
	std::vector<uint8_t> seen(N, 0);
	std::vector<uint32_t> part;
	for (size_t s = 0; s < N; s++) {
		if (seen[s] || f.a[s] >= 0) continue;
		part.assign(1, (uint32_t)s); seen[s] = 1;
		for (size_t q = 0; q < part.size(); q++) {
			size_t i = part[q];
			int x = i % Y, y = (i / Y) % f.ny, z = i / Z;
			auto go = [&](bool ok, size_t j) { if (ok && !seen[j] && f.a[j] < 0) { seen[j] = 1; part.push_back((uint32_t)j); } };
			go(x > 0, i - 1); go(x < f.nx - 1, i + 1); go(y > 0, i - Y); go(y < f.ny - 1, i + Y); go(z > 0, i - Z); go(z < f.nz - 1, i + Z);
		}
		if (part.size() < few) for (uint32_t i : part) f.a[i] = 4 * f.h;
	}
}

// 敲掉一口。跟 erode.hpp 的 knock 一样，多两条：
// 一、敲哪块石头就只掉哪块的。刀是个大球，敲在小石头朝里的那面，会把背后挨着的大石头也挖掉一个坑
// 二、口子又大又平的时候不许歪着切进去，不然不是磕一口，是挖进去十来厘米
static std::vector<uint16_t> WHO;                             // 每一格挨着的是第几块石头（加一；0 = 离得远，没量）
template <class T> static int flake_off(field& f, int many, float lo, float hi, int seed, T where, bool mark, float flat) {
	const float h = f.h;
	const size_t Y = f.nx, Z = (size_t)f.nx * f.ny;
	std::vector<uint32_t> at;
	for (size_t i = 0; i < f.a.size(); i++) if (f.a[i] <= 0 && f.a[i] > -h) at.push_back((uint32_t)i);
	if (at.empty()) return 0;
	if (mark && SCAR.a.size() != f.a.size()) SCAR.like(f);
	int done = 0;
	for (int i = 0; i < many * 60 && done < many; i++) {
		uint32_t s = mixh((uint32_t)i * 7919u + (uint32_t)seed * 104729u);
		size_t c = at[(size_t)(((uint64_t)mixh(s + 1) * at.size()) >> 32)];
		v3 p = f.o + V((float)(c % Y), (float)((c / Y) % f.ny), (float)(c / Z)) * h;
		if (p.x < f.o.x + 6 * h || p.z < f.o.z + 6 * h || p.y < f.o.y + 6 * h) continue;
		const float r = lo * std::pow(hi / lo, std::pow(rnd(mixh(s + 2)), 2.2f));
		const v3 n = f.up(p, std::fmax(r * 0.7f, h)), t = norm(std::fabs(n.y) < 0.9f ? cross(n, V(0, 1, 0)) : cross(n, V(1, 0, 0))), b = cross(n, t);
		const float e = ((f.at(p + t * r) + f.at(p - t * r) + f.at(p + b * r) + f.at(p - b * r)) * 0.25f - f.at(p)) / r;       // 越凸越大
		if (rnd(mixh(s + 3)) >= sat((e - 0.10f) / 0.22f) * where(p, n)) continue;
		if (f.at(p - n * (r * 2.0f)) > -r * 0.9f) continue;                  // 后头是薄的就别敲了
		done++;
		const uint16_t me = WHO[c];
		const float deep = r * mix(0.22f, 0.50f, rnd(mixh(s + 4))), R = r * mix(1.6f, 4.5f, rnd(mixh(s + 5))) * flat, tilt = 1.4f * std::sqrt(deep / R);      // 歪多少看球多大：最深也就一口半
		const v3 d = norm(n + V(rnd(mixh(s + 6)) - 0.5f, rnd(mixh(s + 7)) - 0.5f, rnd(mixh(s + 8)) - 0.5f) * tilt), ball = p + d * (R - deep);
		const float wide = std::sqrt(2.0f * R * deep) * 1.25f + r * 0.35f, reach = wide + deep * 1.5f + 2 * h;
		int x0 = std::max(0, (int)((p.x - reach - f.o.x) / h)), x1 = std::min(f.nx - 1, (int)((p.x + reach - f.o.x) / h) + 1);
		int y0 = std::max(0, (int)((p.y - reach - f.o.y) / h)), y1 = std::min(f.ny - 1, (int)((p.y + reach - f.o.y) / h) + 1);
		int z0 = std::max(0, (int)((p.z - reach - f.o.z) / h)), z1 = std::min(f.nz - 1, (int)((p.z + reach - f.o.z) / h) + 1);
		#pragma omp parallel for schedule(static) if ((z1 - z0) > 24)
		for (int z = z0; z <= z1; z++) for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
			const v3 q = f.o + V((float)x, (float)y, (float)z) * h;
			float cut = R - len(q - ball) - std::fmax(len(q - p) - wide, 0.0f) * 1.5f;
			const size_t w = z * Z + y * Y + x;
			float& a = f.a[w];
			if (cut < a - deep || (me && WHO[w] && WHO[w] != me)) continue;
			cut += deep * 0.22f * gn(q * (2.6f / r), seed + 40);
			if (cut <= a) continue;
			a = cut;
			if (mark && std::fabs(cut) < 2.5f * h) SCAR.a[w] = 255;
		}
	}
	return done;
}

// 从大形到成品：先只有石头——去薄刺，棱上敲老磕碰，磨钝一点，细细淋一遍，再敲几处新的（记进 SCAR，颜色浅）；然后才把土和木头并进来，它们不挨敲。
// 不让雨冲沟：一块块散石头是翻着滚着落下来的，竖着的沟一道道冲下来就成蜡了
#ifndef DENT
#define DENT 1.8f                    // 乱石敲得多密
#endif
#ifndef NICKS
#define NICKS 0                      // 凿过的石头（碾盘、井圈）上敲几口，敲在哪儿看 nick_at
#endif
#ifndef NICK_AT
#define NICK_AT(s, q) 1.0f           // (哪块石头，在它身上的位置) 让不让敲
#endif
#ifndef WASH
#define WASH 0.45f                   // 细雨磨得多狠
#endif
// fill() 把离得远的一整块（六格见方）填成同一个数，是从正中量的，贴着边的地方就报多了：看雨淋不淋得着的那条线会一步跨过两三厘米厚的檐口，
// 石头上留下一条条笔直的竖印子。远处一律少报半块的对角线，宁可多走两步
static void humble(field& f) {
	const float near = 9.0f * f.h, half = 5.2f * f.h;
	#pragma omp parallel for schedule(static)
	for (size_t i = 0; i < f.a.size(); i++) if (f.a[i] > near) f.a[i] -= half;
}
extern "C" void prepare() {
	if (form_only(base)) { humble(G); return; }
	auto kind = [](v3 p) { touch t; pile_d(p, &t); return t.i < 0 ? -1 : STONES[t.i].kind; };
	const float area = (BOX.hi.x - BOX.lo.x) * (BOX.hi.z - BOX.lo.z), slack = std::fmin(2.0f, (HOOD - 0.014f) / (9.0f * CELL));
	if (WASH > 0) {
		float many = 0;
		for (const ash& s : STONES) if (s.kind == 3 && s.at.y > -0.1f) many += clampf(26.0f * len(s.r), 2.0f, 22.0f);
		G.size(BOX.lo, BOX.hi, CELL);
		WHO.assign(G.a.size(), 0);
		fill(G, BOX.lo, BOX.hi, CELL, [&](v3 p) {
			touch t; const float d = pile_d(p, &t);
			const v3 q = (p - G.o) * (1.0f / G.h);
			const int i = (int)std::lround(q.x), j = (int)std::lround(q.y), k = (int)std::lround(q.z);
			if (t.i >= 0 && i < G.nx && j < G.ny && k < G.nz) WHO[((size_t)k * G.ny + j) * G.nx + i] = (uint16_t)(t.i + 1);
			return d;
		}, slack);
		field core = G;
		no_fins(G, 0.0065f);
		flake_off(G, (int)(DENT * many), 0.009f, 0.036f, 5, [&](v3 p, v3 n) { return (n.y > -0.5f ? 1.0f : 0.5f) * step01(-0.04f, 0.05f, p.y) * (kind(p) == 3 ? 1.0f : 0.0f); }, false, 2.4f);
		if (NICKS) flake_off(G, NICKS, 0.010f, 0.032f, 7, [&](v3 p, v3 n) {
			touch t; pile_d(p, &t);
			return t.i < 0 || STONES[t.i].kind == 3 ? 0.0f : (n.y > -0.5f ? 1.0f : 0.5f) * step01(-0.02f, 0.05f, p.y) * NICK_AT(STONES[t.i], t.q);
		}, false, 2.0f);
		soften(G, 2, 0.45f, [](v3) { return 1.0f; });
		redistance(G, 3);
		erode(G, (int)(16000 * area), 160, 0.00006f * WASH, 0.011f, 0.14f, 0.45f, 2, [](v3 p, v3 n) { return (n.y > -0.3f ? 1.0f : 0.0f) * step01(0.02f, 0.20f, p.y + 0.05f) * step01(-0.10f, 0.35f, gn(p * 2.9f, 89)); });
		flake_off(G, (int)(0.7f * DENT * many), 0.007f, 0.022f, 6, [&](v3 p, v3 n) { return (n.y > -0.5f ? 1.0f : 0.4f) * step01(0.00f, 0.08f, p.y) * step01(-0.15f, 0.25f, gn(p * 2.4f, 88)) * (kind(p) == 3 ? 1.0f : 0.25f); }, true, 1.8f);
		// 小石头经不起敲，几口下去就剩一片弯皮。照原来的石头缩进去一圈垫回来：小的缩六七毫米，大的缩三厘米，敲得再狠也不进这一圈
		std::vector<float> lean(STONES.size() + 1, 0.030f);
		for (size_t i = 0; i < STONES.size(); i++) lean[i + 1] = clampf(0.20f * std::fmin(STONES[i].r.x, std::fmin(STONES[i].r.y, STONES[i].r.z)), 0.0065f, 0.030f);
		#pragma omp parallel for schedule(static)
		for (size_t i = 0; i < G.a.size(); i++) G.a[i] = std::fmin(G.a[i], core.a[i] + lean[WHO[i]]);
		core.a.clear(); core.a.shrink_to_fit();
		no_fins(G, 0.0060f);
		keep_parts(G, 0.00025f);
		redistance(G, 5);
		soften(G, 2, 0.45f, [](v3) { return 1.0f; });                          // 重新量过远近以后有一圈圈细纹，抹平
		field rock = G;
		fill(G, BOX.lo, BOX.hi, CELL, [&](v3 p) {
			const float d = rock.at(p), s = soil_near(p, d);
			return std::fmin(s > 0.10f + d ? d : smin(d, s, 0.016f), woodwork(p));
		}, slack);
	} else fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, slack);
	redistance(G, 3);
	soften(G, 1, 0.40f, [](v3) { return 1.0f; });
	humble(G);
}
// 给 tumble.py：每块石头在哪、怎么转着、会不会滚、往哪边倒（17 个数），再从正中往四面八方量出外皮上的点（滚的时候拿来当外形）
extern "C" int stones_out(float* pose, float* skin_pts, int dirs, int most) {
	int n = (int)STONES.size();
	#pragma omp parallel for schedule(dynamic, 4)
	for (int i = 0; i < std::min(n, most); i++) {
		const ash& s = STONES[i]; float* o = pose + i * 17;
		const float v[17] = {s.at.x, s.at.y, s.at.z, s.ax.x, s.ax.y, s.ax.z, s.ay.x, s.ay.y, s.ay.z, s.az.x, s.az.y, s.az.z, (float)s.loose, (float)s.kind, s.kick.x, s.kick.y, s.kick.z};
		std::memcpy(o, v, sizeof v);
		if (s.kind == 5) { for (int k = 0; k < dirs; k++) { float* w = skin_pts + ((size_t)i * dirs + k) * 3; w[0] = k & 1 ? s.r.x : -s.r.x; w[1] = k & 2 ? s.r.y : -s.r.y; w[2] = k & 4 ? s.r.z : -s.r.z; } continue; }
		v3 mid = V(0, 0, 0);                                                        // 断过的：正中往里挪，挪到还在石头里
		for (int k = 0; k < s.cuts; k++) mid = mid - s.cut[k].n * std::fmax(0.0f, 0.5f * (std::fmax(s.r.x, std::fmax(s.r.y, s.r.z)) - s.cut[k].d));
		for (int k = 0; k < dirs; k++) {
			float y = 1.0f - 2.0f * (k + 0.5f) / dirs, a = k * 2.39996f, l = std::sqrt(1 - y * y), lo = 0, hi = s.reach * 1.3f + 0.1f;
			v3 dir = V(l * std::cos(a), y, l * std::sin(a));
			auto d = [&](float t) { v3 q = mid + dir * t; return stone_d(s, s.at + s.ax * q.x + s.ay * q.y + s.az * q.z, nullptr); };
			for (int b = 0; b < 18; b++) { float m = (lo + hi) * 0.5f; (d(m) < 0 ? lo : hi) = m; }
			v3 q = mid + dir * lo; float* w = skin_pts + ((size_t)i * dirs + k) * 3; w[0] = q.x; w[1] = q.y; w[2] = q.z;
		}
	}
	return n;
}
