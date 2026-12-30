// 洞口和地底的石头共用的：一层一层的大岩壁、贝壳窝、老水位的横槽、塌下来的大块、钟乳石、断口的一圈圈纹。
// 石头还是 limestone.hpp 那一种。跟蜡分开靠三样：棱是利的、窝是往里凹的、断口看得见一层层的纹；没有一处是圆头光面。
// 大件（四米到八米）的大形存在粗格子里（1.2 到 1.6 厘米一格），再细的坑和纹烘贴图时现算。
#pragma once
#include "core.hpp"

// ---------------- 岩层 ----------------

// 一层岩石：底和顶在岩层坐标里的高度、往外探多少、竖缝大约隔多远一道、几成的块掉了、种子
struct stratum { float lo, hi, out, wide, lost; int seed; };
// 这一层在 x 处的前沿往外多少米：竖缝切成一块一块，每块各自探出、各自歪一点；掉了的那块缩进去
static inline float front_of(float x, const stratum& s, float rough, bool* gone = nullptr) {
	float q = x / s.wide + 0.37f * s.seed;
	auto edge = [&](int i) { return i + 0.62f * (rnd1(i, s.seed) - 0.5f); };
	int i = (int)std::floor(q);
	if (q < edge(i)) i--; else if (q >= edge(i + 1)) i++;
	float a = edge(i), b = edge(i + 1), u = q - 0.5f * (a + b);
	float off = (rnd1(i, s.seed + 5) - 0.5f) * 0.9f, yaw = (rnd1(i, s.seed + 9) - 0.5f) * 1.3f;
	bool lost = rnd1(i, s.seed + 13) < s.lost;
	if (gone) *gone = lost;
	return s.out + rough * (off + yaw * u * s.wide) - (lost ? 0.16f + 0.22f * rnd1(i, s.seed + 17) : 0.0f);
}

// ---------------- 水磨出来的 ----------------

// 贝壳窝：水贴着石壁流，磨出一窝挨一窝的浅碗，窝底圆、窝和窝之间是利棱；迎水那边陡，背水那边缓，看得出水往哪边流。
// u 是顺水、w 是横着（都是米），big 是一窝多长；返回 0（棱上）到 1（窝底）
static inline float scoop(float u, float w, float big, int s) {
	float x = u / big, y = w / (big * 0.72f);
	x += 0.35f * gn(V(x * 0.7f, y * 0.7f, (float)s), 501); y += 0.35f * gn(V(x * 0.7f + 9, y * 0.7f, (float)s), 502);
	int ix = (int)std::floor(x), iy = (int)std::floor(y);
	float r = 9.0f;
	for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
		uint32_t h = hsh(ix + i, iy + j, 3, s);
		float ex = x - (ix + i + 0.5f + 0.80f * (rnd(h) - 0.5f)), ey = y - (iy + j + 0.5f + 0.80f * (rnd(mixh(h + 1)) - 0.5f));
		ex = ex < 0 ? ex * 1.55f : ex * 0.80f;                                    // 迎水陡
		float q = (ex * ex + ey * ey) * (0.75f + 0.6f * rnd(mixh(h + 2))) + 0.10f * rnd(mixh(h + 3));
		r = std::fmin(r, q);
	}
	return 1.0f - sat(r * 1.25f);
}
// 老水位咬进去的横槽：顶上平、底下斜着出来。y 是高低，返回往里凹几成（0 到 1）
static inline float notch(float y, float tall) {
	float t = y / tall;                                                             // 0 在槽顶，往下是正
	return t < -0.10f ? 0.0f : (t < 0.22f ? step01(-0.10f, 0.22f, t) : sqr(sat(1.0f - (t - 0.22f) / 0.95f)));
}

// ---------------- 塌下来的大块 ----------------

struct fallen { v3 at, r; float yaw, pitch, roll; int seed; float sharp; };          // 在哪、半宽半高半厚、怎么歪着、棱揉多圆（米）
static inline float fallen_d(v3 p, const fallen& f) {
	v3 q = into(p - f.at, f.yaw, f.pitch, f.roll);
	float big = f.r.x + f.r.y + f.r.z, d = brick(q, f.r, f.sharp);
	if (d > 0.35f * big) return d;
	for (int i = 0; i < 6; i++) {
		uint32_t h = hsh(i, 3, 9, f.seed);
		v3 n = norm(V((rnd(h) - 0.5f) * 2.0f, (rnd(mixh(h + 1)) - 0.5f) * 2.0f, (rnd(mixh(h + 2)) - 0.5f) * 2.0f));
		float far = std::fabs(n.x) * f.r.x + std::fabs(n.y) * f.r.y + std::fabs(n.z) * f.r.z;
		d = smax(d, dot(q, n) - far * (0.60f + 0.22f * rnd(mixh(h + 3))), f.sharp);
	}
	return d + 0.05f * f.r.y * facets(q + V(f.seed * 1.7f, 0, 0), 0.55f * f.r.x, 511 + f.seed);
}
