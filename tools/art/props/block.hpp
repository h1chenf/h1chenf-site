// 一块一块敲出来的石料：石阶、桥墩、桥面的条石、拱石都从这儿来。写一张表，一行一块，没有两块一样。
// 一块石头是这么来的：方料，六个面各歪各的；边弯一点、抖一点；棱上一路磕掉小片，磕得深浅不匀；有的角整个崩掉，断口是一片一片的。
// 细处（block_skin）再加：剁平时留下的一道道斜凿痕，手脚磨过的地方凿痕没了。
// 用法：BLOCK[] 写好以后叫一次 lay()（装进来的时候就叫，见 way.hpp 的 AWAKE），再用 blocks(BLOCK, p, &哪一块, &在那块自己坐标里的位置)。
#pragma once
#include "core.hpp"
#include <cstdio>
#ifndef SAG
#define SAG 1.0f                                                       // 压裂了的那一截沉下去多少，放大几倍
#endif

struct block {
	v3 at, half;                    // 正中在哪；半长、半高、半厚
	float yaw, pitch, roll;         // 左右转、前后倒、左右歪（弧度）
	int seed;                       // 每块一个号，不许重
	float rough;                    // 敲得多糙：0 剁得平，1 毛石
	int broken;                     // 崩掉几个角（0 到 4）
	float taper;                    // 往上越来越宽多少（拱石用，每米）
	float tone;                     // 比别的石头深还是浅（1 = 一样）
	float dish;                     // 面上让脚踩出多深的洼（米）
	float snap;                     // 朝镜头那一头是崩断的茬，深浅差多少（米），0 = 剁平的
	float ply;                      // 岩层：软的那几层让水掏进去多深（米），0 = 不分层
	float split;                    // 压裂成两截：缝在左右哪儿（半长的几成，-1 到 1），0 = 没裂
};
struct scar { v3 c; float r; };        // 一个崩口：棱上让硬东西磕掉一大片，断面是往里凹的贝壳样
struct laid { float tilt[6][2]; plane brk[4]; int n; v3 X, Y, Z, lo, hi; scar bite[5]; int nb; plane crk; float sunk; };
static std::vector<laid> LAID;
static std::vector<std::vector<uint16_t>> BIN;                      // 每一小格附近有哪几块，问的时候只算这几块
static v3 BIN_O; static int BIN_N[3];
static const float BIN_H = 0.12f, NEAR = 0.11f;                    // 离得比 NEAR 远就不细算了

// 块里的方向转到世界里。左右歪是正的 = 右头翘起来，前后倒是正的 = 朝镜头那边低下去
static inline v3 out_of(v3 q, float yaw, float pitch, float roll) {
	float c = std::cos(roll), s = std::sin(roll); q = V(c * q.x - s * q.y, s * q.x + c * q.y, q.z);
	c = std::cos(pitch); s = std::sin(pitch); q = V(q.x, c * q.y - s * q.z, s * q.y + c * q.z);
	return roty(q, -yaw);
}
static inline v3 to_block(v3 p, const block& b, const laid& q) { v3 d = p - b.at; return V(dot(d, q.X), dot(d, q.Y), dot(d, q.Z)); }

// 岩层：一层一层厚薄不一，软的凹进去，层和层之间是一道利落的台子；同一层顺着走也有进有出。0 = 齐着面，1 = 掏得最深
static inline float layers(v3 e, const block& b, v3 o) {
	float lean = 0.10f * (rnd1(b.seed, 961) - 0.5f), y = e.y + lean * e.x + 0.35f * lean * e.z + 0.011f * gn(V(e.x * 2.6f, 0.3f, e.z * 2.6f) + o, 962) + 0.003f * gn(V(e.x * 14.0f, 0.3f, e.z * 14.0f) + o, 963);
	float t = y / 0.050f + 0.65f * gn(V(0.3f, y * 7.0f, 0.7f) + o, 964) + b.seed * 0.618f;
	int i = (int)std::floor(t); float g = t - i;
	auto deep = [&](int k) { float a = rnd1(k * 31 + b.seed, 965); return a * a * 1.15f * step01(-0.42f, 0.18f, gn(V(e.x * 2.3f, k * 3.7f, e.z * 2.3f) + o, 966) + 0.10f * gn(V(e.x * 11.0f, k * 3.7f, e.z * 11.0f) + o, 967)); };
	return mix(deep(i), deep(i + 1), step01(0.84f, 1.0f, g));
}
// 压裂的那道缝：离缝多远（带正负，正的那一截沉下去了）
static inline float split_at(v3 e, const block& b, const laid& q, v3 o) { return dot(q.crk.n, e) - q.crk.d + 0.016f * gn(e * 5.0f + o, 971) + 0.006f * gn(e * 17.0f + o, 972) + 0.002f * gn(e * 55.0f + o, 973); }

static float block_d(v3 e, const block& b, const laid& q) {
	const v3 r = b.half;
	const v3 o = V(b.seed * 3.17f, b.seed * 1.31f, b.seed * 5.71f);
	// 离得远先随便答一个
	v3 a = V(std::fabs(e.x) - r.x, std::fabs(e.y) - r.y, std::fabs(e.z) - r.z);
	float rude = std::fmax(a.x, std::fmax(a.y, a.z));
	if (rude > NEAR || rude < -NEAR) return rude > 0 ? rude - 0.03f : rude + 0.03f;
	// 边不直：慢慢弯，再抖一点
	const float big = 0.013f + 0.017f * b.rough, tiny = 0.0035f + 0.0050f * b.rough;
	v3 m = e * 1.9f + o, k = e * 7.3f + o;
	v3 u = e + V(gn(m, 901), gn(m, 902), gn(m, 903)) * big + V(gn(k, 904), gn(k, 905), gn(k, 906)) * tiny;
	if (b.taper) u.x /= 1.0f + b.taper * u.y;
	float gap = 9.0f;
	if (b.split) { gap = split_at(e, b, q, o); if (gap > 0.0f) { u.y += q.sunk * (0.35f + std::fmin(gap / 0.5f, 1.0f)); u.z -= 0.35f * q.sunk; } }
	float f[3];
	const float w[3] = {u.x, u.y, u.z}, h[3] = {r.x, r.y, r.z};
	for (int i = 0; i < 3; i++) {
		int s = (i + 1) % 3, t = (i + 2) % 3;
		f[i] = std::fmax(w[i] - h[i] + q.tilt[i * 2][0] * w[s] + q.tilt[i * 2][1] * w[t], -w[i] - h[i] + q.tilt[i * 2 + 1][0] * w[s] + q.tilt[i * 2 + 1][1] * w[t]);
	}
	if (b.ply) { float l = b.ply * layers(e, b, o); f[2] += l; f[0] += 0.7f * l; }
	if (b.dish) f[1] = std::fmax(f[1], w[1] - h[1] + b.dish * bell(e.z + b.at.z - 0.12f, 0.46f) * bell(e.x + 0.06f * gn(o, 9), r.x * 0.75f) + b.dish * 0.35f * gn(e * 5.0f + o, 913));
	if (b.snap > 0.0f && w[2] > h[2] - b.snap * 1.9f) {
		float c = b.snap * std::fmax(0.62f * chips(V(e.x, e.y * 0.75f, 0.31f * b.seed + 0.2f * e.z), 0.21f, 914) + 0.40f, 0.0f) + b.snap * 0.32f * chips(V(e.x, e.y, 0.17f * b.seed + 0.4f * e.z), 0.080f, 915);
		f[2] = std::fmax(f[2], w[2] - h[2] + q.tilt[4][0] * w[0] + q.tilt[4][1] * w[1] + c);
	}
	// 棱磨圆：有的地方圆、有的地方还利
	float round = 0.007f + 0.020f * step01(-0.25f, 0.35f, gn(e * 4.1f + o, 907)) + 0.010f * b.rough;
	float d = smax(smax(f[0], f[1], round), f[2], round);
	// 第二近的那个面：越靠近棱越大。棱上磕掉的小片
	float hi = std::fmax(f[0], std::fmax(f[1], f[2])), lo = std::fmin(f[0], std::fmin(f[1], f[2])), mid = f[0] + f[1] + f[2] - hi - lo;
	float rim = step01(-0.070f, -0.006f, mid);
	if (rim > 0.0f) {
		d += rim * (0.010f + 0.012f * b.rough) * gn(e * 8.5f + o, 916);
		float some = step01(-0.20f, 0.30f, gn(e * 3.3f + o, 908));                 // 磕得多的一段、少的一段
		d += rim * (0.040f + 0.030f * b.rough) * mix(0.25f, 1.0f, some) * std::fmax(chips(e + o, 0.105f, 909) - 0.02f, 0.0f);
		d += rim * 0.012f * std::fmax(chips(e + o, 0.040f, 910) - 0.05f, 0.0f);
	}
	// 大崩口：贝壳样凹进去，断面上有一圈圈浅纹
	for (int i = 0; i < q.nb; i++) {
		float l = len(e - q.bite[i].c), c = q.bite[i].r - l;
		if (c < -0.05f) continue;
		v3 w = e - (q.bite[i].c - norm(q.bite[i].c) * q.bite[i].r);
		c += 0.0016f * std::sin(len(w) * 150.0f + 3.0f * gn(e * 9.0f + o, 975 + i)) + 0.009f * gn(e * 9.0f + o, 980 + i) + 0.006f * chips(e + o, 0.055f, 985 + i);
		d = smax(d, c, 0.006f);
	}
	if (b.split) d = smax(d, 0.0042f - std::fabs(gap) + 0.012f * std::fmax(chips(e + o, 0.045f, 974), 0.0f) * step01(-0.05f, 0.0f, d), 0.005f);
	// 毛石：整个面是一片一片敲开的
	if (b.rough > 0.25f) d += (b.rough - 0.25f) * 0.024f * facets(e + o, 0.150f, 911);
	// 崩掉的角
	for (int i = 0; i < q.n; i++) {
		float c = dot(q.brk[i].n, e) - q.brk[i].d;
		if (c < -0.06f) continue;
		c += 0.020f * chips(e + o, 0.085f, 912 + i) + 0.007f * chips(e + o, 0.030f, 920 + i) + 0.014f * gn(e * 6.0f + o, 930 + i);
		d = smax(d, c, 0.005f);
	}
	return d;
}

// 给每块石头定下面怎么歪、哪几个角崩了，记下谁在哪一格
static void lay(const block* B, int n, const box& room) {
	if (!LAID.empty()) return;
	LAID.resize(n);
	BIN_O = room.lo;
	for (int k = 0; k < 3; k++) BIN_N[k] = std::max(1, (int)std::ceil(((k == 0 ? room.hi.x - room.lo.x : k == 1 ? room.hi.y - room.lo.y : room.hi.z - room.lo.z)) / BIN_H));
	BIN.assign((size_t)BIN_N[0] * BIN_N[1] * BIN_N[2], {});
	for (int i = 0; i < n; i++) {
		const block& b = B[i];
		laid& q = LAID[i];
		q.X = out_of(V(1, 0, 0), b.yaw, b.pitch, b.roll); q.Y = out_of(V(0, 1, 0), b.yaw, b.pitch, b.roll); q.Z = out_of(V(0, 0, 1), b.yaw, b.pitch, b.roll);
		uint32_t h = mixh(b.seed * 7919u + 13u);
		for (int f = 0; f < 6; f++) for (int j = 0; j < 2; j++) q.tilt[f][j] = (rnd(mixh(h + f * 2 + j)) - 0.5f) * (0.075f + 0.17f * b.rough);
		q.n = std::min(b.broken, 4);
		for (int c = 0; c < q.n; c++) {
			auto R = [&](int z) { return rnd(mixh(h + 100 + c * 10 + z)); };
			v3 dir = V(R(0) < 0.5f ? -1.0f : 1.0f, R(1) < 0.60f ? 1.0f : -1.0f, R(2) < 0.82f ? 1.0f : -1.0f);      // 多半崩在朝镜头、朝上的角
			v3 nn = norm(V(dir.x * (0.25f + R(3)), dir.y * (0.15f + R(4)), dir.z * (0.35f + R(5))));
			float far = std::fabs(nn.x) * b.half.x + std::fabs(nn.y) * b.half.y + std::fabs(nn.z) * b.half.z, least = std::fmin(b.half.x, std::fmin(b.half.y, b.half.z));
			q.brk[c] = {nn, far - least * (0.30f + 0.65f * R(6))};
		}
		// 磕掉的大片：多半在朝镜头的上沿，也有下沿和两头的
		auto S = [&](int z) { return rnd(mixh(h + 300 + z)); };
		q.nb = b.rough < 0.6f ? 2 + (int)(2.99f * S(0)) : (int)(1.99f * S(0));
		for (int c = 0; c < q.nb; c++) {
			auto R = [&](int z) { return rnd(mixh(h + 320 + c * 12 + z)); };
			float u = R(0), x = mix(-0.92f, 0.92f, (c + R(1)) / q.nb) * b.half.x, hy = std::fmin(b.half.y, 0.16f);
			v3 at, dir;
			if (u < 0.66f) { at = V(x, b.half.y, b.half.z); dir = V(0.5f * (R(2) - 0.5f), 0.45f + 0.6f * R(3), 0.55f + 0.5f * R(4)); }
			else if (u < 0.82f) { at = V(x, -b.half.y, b.half.z); dir = V(0.5f * (R(2) - 0.5f), -0.45f - 0.6f * R(3), 0.7f + 0.5f * R(4)); }
			else { float s = R(2) < 0.5f ? -1.0f : 1.0f; at = V(s * b.half.x, mix(-0.5f, 0.8f, R(3)) * b.half.y, b.half.z); dir = V(s * (0.6f + 0.4f * R(4)), 0.4f * R(5), 0.7f); }
			float r = hy * (0.75f + 1.9f * R(6) * std::sqrt(R(7))), deep = std::fmin(0.012f + 0.046f * R(8), hy * 0.60f);
			q.bite[c] = {at + norm(dir) * (r - deep), r};
		}
		q.crk = {norm(V(1.0f, 0.5f * (S(1) - 0.5f), 0.7f * (S(2) - 0.5f))), 0.0f}; q.crk.d = q.crk.n.x * b.split * b.half.x; q.sunk = SAG * (0.008f + 0.010f * S(3));
		// 占多大地方
		q.lo = V(9e9f, 9e9f, 9e9f); q.hi = V(-9e9f, -9e9f, -9e9f);
		for (int c = 0; c < 8; c++) {
			float g = 1.0f + std::fabs(b.taper) * b.half.y;
			v3 w = b.at + out_of(V((c & 1 ? 1 : -1) * b.half.x * g, (c & 2 ? 1 : -1) * b.half.y, (c & 4 ? 1 : -1) * b.half.z), b.yaw, b.pitch, b.roll);
			q.lo = V(std::fmin(q.lo.x, w.x), std::fmin(q.lo.y, w.y), std::fmin(q.lo.z, w.z)); q.hi = V(std::fmax(q.hi.x, w.x), std::fmax(q.hi.y, w.y), std::fmax(q.hi.z, w.z));
		}
		const float pad = NEAR + 0.05f;
		int a[3], z[3];
		const float L[3] = {q.lo.x - BIN_O.x, q.lo.y - BIN_O.y, q.lo.z - BIN_O.z}, H[3] = {q.hi.x - BIN_O.x, q.hi.y - BIN_O.y, q.hi.z - BIN_O.z};
		for (int k = 0; k < 3; k++) { a[k] = std::max(0, (int)std::floor((L[k] - pad) / BIN_H)); z[k] = std::min(BIN_N[k] - 1, (int)std::floor((H[k] + pad) / BIN_H)); }
		for (int kz = a[2]; kz <= z[2]; kz++) for (int ky = a[1]; ky <= z[1]; ky++) for (int kx = a[0]; kx <= z[0]; kx++) {
			// 斜着的长料只记真挨着的格子
			v3 c = BIN_O + V(kx + 0.5f, ky + 0.5f, kz + 0.5f) * BIN_H, e = to_block(c, b, q);
			float g = 1.0f + std::fabs(b.taper) * b.half.y;
			v3 o = V(std::fmax(std::fabs(e.x) - b.half.x * g, 0.0f), std::fmax(std::fabs(e.y) - b.half.y, 0.0f), std::fmax(std::fabs(e.z) - b.half.z, 0.0f));
			if (len(o) < pad + BIN_H * 0.87f) BIN[((size_t)kz * BIN_N[1] + ky) * BIN_N[0] + kx].push_back((uint16_t)i);
		}
	}
	size_t most = 0; for (auto& x : BIN) most = std::max(most, x.size());
	std::fprintf(stderr, "    %d 块石头，一格最多 %d 块\n", n, (int)most);
}

// 离最近的石头多远；which 是哪一块（-1 = 附近没有），local 是在那一块自己坐标里的位置
static float blocks(const block* B, v3 p, int* which, v3* local) {
	if (which) *which = -1;
	int x = (int)std::floor((p.x - BIN_O.x) / BIN_H), y = (int)std::floor((p.y - BIN_O.y) / BIN_H), z = (int)std::floor((p.z - BIN_O.z) / BIN_H);
	x = std::max(0, std::min(BIN_N[0] - 1, x)); y = std::max(0, std::min(BIN_N[1] - 1, y)); z = std::max(0, std::min(BIN_N[2] - 1, z));
	float d = NEAR;
	for (uint16_t i : BIN[((size_t)z * BIN_N[1] + y) * BIN_N[0] + x]) {
		v3 e = to_block(p, B[i], LAID[i]);
		float v = block_d(e, B[i], LAID[i]);
		if (v < d) { d = v; if (which) *which = i; if (local) *local = e; }
	}
	return d;
}

// 剁平时留下的凿痕：一面一个斜向，一道一道断断续续；磨过的地方没有。返回往里凹多少米
static float chisel(v3 e, const block& b, v3 n_local, float worn) {
	const v3 o = V(b.seed * 3.17f, b.seed * 1.31f, b.seed * 5.71f);
	int f = std::fabs(n_local.x) > std::fabs(n_local.y) ? (std::fabs(n_local.x) > std::fabs(n_local.z) ? 0 : 2) : (std::fabs(n_local.y) > std::fabs(n_local.z) ? 1 : 2);
	float s = f == 0 ? e.z : e.x, t = f == 1 ? e.z : e.y;
	uint32_t h = mixh(b.seed * 131u + f * 17u + 5u);
	float a = (rnd(h) < 0.5f ? -1.0f : 1.0f) * mix(0.55f, 1.15f, rnd(mixh(h + 1))), c = std::cos(a), z = std::sin(a);
	float along = s * c + t * z, across = -s * z + t * c;
	across += 0.006f * gn(V(along * 7.0f, across * 9.0f, 0.5f) + o, 941) + 0.012f * gn(V(along * 2.1f, across * 2.5f, 1.5f) + o, 942);
	float pitch = mix(0.021f, 0.032f, rnd(mixh(h + 2))), q = across / pitch;
	int i = (int)std::floor(q);
	float g = q - i, stroke = gn(V(along * 8.0f + rnd1(i, 943) * 40.0f, i * 0.7f, 2.5f) + o, 944);                     // 一凿子十来厘米，断开
	float deep = step01(-0.25f, 0.20f, stroke) * (0.55f + 0.9f * rnd1(i, 945));
	float patch = step01(-0.22f, 0.22f, gn(e * 3.0f + o, 946) - worn * 0.9f);
	return 0.0034f * std::pow(std::fmax(std::sin(3.14159265f * g), 0.0f), 1.3f) * deep * patch * (1.0f - 0.6f * b.rough);
}
