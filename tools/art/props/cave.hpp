// 洞口和地底的石头共用的：节理把石头切成块、一整块一整块的大石头、贝壳窝、老水位的横槽、塌下来的块。
// 石头还是 limestone.hpp 那一种。跟蜡分开靠三样：棱是利的、窝是往里凹的、断口看得见一层层的纹；没有一处是圆头光面。
// 大件（四米到八米）的大形存在粗格子里（1.2 到 1.6 厘米一格），再细的坑和纹烘贴图时现算。
#pragma once
#include "core.hpp"
#include <cstdlib>
static const bool QUICK = std::getenv("QUICK") != nullptr;      // 先看一眼用的粗格子：QUICK=1 TAPER_PROPS=/tmp/tp-quick …，别和细的混着存
static const bool DRY = std::getenv("DRY") != nullptr;          // 只看大形，不淋雨

// ---------------- 一整块大石头：几个面围出来的 ----------------

static inline plane through(float nx, float ny, float nz, float px, float py, float pz) { v3 n = norm(V(nx, ny, nz)); return {n, dot(n, V(px, py, pz))}; }
// 头一个面是朝镜头的那一面，push = 那一面在这一点往外鼓多少；top = 第二个面（顶）往下啃多少
template <int N> static inline float mass(v3 p, const plane (&q)[N], float push, float top, float k) {
	float r = dot(q[0].n, p) - q[0].d - push;
	r = smax(r, dot(q[1].n, p) - q[1].d + top, k);
	for (int i = 2; i < N; i++) r = smax(r, dot(q[i].n, p) - q[i].d, k);
	return r;
}

// ---------------- 节理：大的先裂，小的裂到大缝上就停，留下丁字口。不像干泥，也不像砌的墙 ----------------

struct shard { uint32_t id; float edge, w, h, cx, cy; int deep; };         // 哪一块、离最近的缝多远（米）、这一块多大、正中在哪、那条缝是第几回裂的
// (x, y) 在一面石头上的位置，lo hi 这一面多大；most 最多裂几回；lean 竖缝往右歪多少，dip 横缝往右沉多少；
// calm(cx, cy, w, h) 答这一块裂到这儿就算了的可能（0 到 1）：安静的大面给大些，碎的地方给小些
template <class T> static inline shard shards(float x, float y, float x0, float y0, float x1, float y1, int most, int seed, float lean, float dip, T calm) {
	shard s{mixh(seed * 7919u + 13u), 9.0f, x1 - x0, y1 - y0, 0, 0, 0};
	const float wx = 0.085f * gn(V(x * 0.9f, y * 1.1f, seed * 0.37f), 611) + 0.030f * gn(V(x * 3.1f, y * 3.1f, seed * 0.37f), 615) + 0.012f * gn(V(x * 9.0f, y * 9.0f, seed * 0.37f), 612);
	const float wy = 0.070f * gn(V(x * 0.8f, y * 1.3f, seed * 0.37f + 5), 613) + 0.026f * gn(V(x * 2.7f, y * 3.9f, seed * 0.37f + 5), 616) + 0.011f * gn(V(x * 8.0f, y * 10.0f, seed * 0.37f + 5), 614);
	for (int i = 0; i < most; i++) {
		float w = x1 - x0, h = y1 - y0, mx = 0.5f * (x0 + x1), my = 0.5f * (y0 + y1);
		if (i > 0 && rnd(mixh(s.id + 1)) < calm(mx, my, w, h)) break;
		float t = mix(0.28f, 0.72f, rnd(mixh(s.id + 3))), q, slant = rnd(mixh(s.id + 5));
		// 多数缝顺着岩层或者竖着；三条里一条是斜着崩开的
		float skew = i > 0 && slant < 0.34f ? (slant < 0.17f ? 0.75f : -0.75f) * (0.6f + 0.7f * rnd(mixh(s.id + 6))) : 0.0f;
		if (w * mix(0.75f, 1.35f, rnd(mixh(s.id + 2))) > h) {
			float at = mix(x0, x1, t), k = lean + skew + 0.30f * (rnd(mixh(s.id + 4)) - 0.5f);
			q = (x + wx - at - k * (y - my)) / std::sqrt(1 + k * k);
			if (q < 0) x1 = at; else x0 = at;
		} else {
			float at = mix(y0, y1, t), k = -dip + 0.6f * skew + 0.14f * (rnd(mixh(s.id + 4)) - 0.5f);
			q = (y + wy - at - k * (x - mx)) / std::sqrt(1 + k * k);
			if (q < 0) y1 = at; else y0 = at;
		}
		s.id = mixh(s.id * 2u + (q > 0 ? 1u : 0u) + 77u);
		if (std::fabs(q) < s.edge) { s.edge = std::fabs(q); s.deep = i; }
	}
	s.w = x1 - x0; s.h = y1 - y0; s.cx = 0.5f * (x0 + x1); s.cy = 0.5f * (y0 + y1);
	return s;
}
// 这一块比旁边凸多少。石头崩开多半是一头翘起来，一两边有坎、另两边是平着接上的；四边都有坎的看着像窗框。
// amp 翘多高，lost 几成的块崩掉了一片（一头深一头浅，最深 pit 米），gap 缝口收进去多深
static inline float shard_out(const shard& s, float x, float y, float amp, float lost, float pit, float gap) {
	float big = std::fmin(1.0f, 0.30f + 0.45f * std::sqrt(s.w * s.h));
	float a = rnd(mixh(s.id + 21)) - 0.5f, g = 6.2831853f * rnd(mixh(s.id + 22)), u = (std::cos(g) * (x - s.cx) + std::sin(g) * (y - s.cy)) / (0.5f * std::sqrt(s.w * s.w + s.h * s.h));
	float r = amp * big * (0.55f * a + 0.75f * clampf(u, -1.0f, 1.0f));
	if (rnd(mixh(s.id + 24)) < lost) { float e = 6.2831853f * rnd(mixh(s.id + 26)); r -= pit * step01(-0.75f, 0.55f, (std::cos(e) * (x - s.cx) + std::sin(e) * (y - s.cy)) / (0.5f * std::fmin(s.w, s.h))); }
	return r - gap * mix(1.0f, 0.45f, sat(s.deep * 0.18f)) * bell(s.edge, 0.022f + 0.010f * std::fmax(0.0f, 3.0f - s.deep));
}

// 夹在两层厚石头中间的一摞薄层：软，风雨掏得深，一片一片伸出来的长短不一。b 岩层里的高低，返回往里凹多少米
static inline float thin_beds(float b, float x, float lo, float hi, float deep, int s) {
	float t = (b - lo) / (hi - lo);
	if (t < -0.15f || t > 1.15f) return 0.0f;
	float q = t * 5.0f + 0.35f * gn(V(x * 0.8f, 0.5f, (float)s), 621), f = q - std::floor(q);
	int i = (int)std::floor(q);
	float u = x * mix(0.8f, 1.7f, rnd1(i, s)) + 7.0f * rnd1(i, s + 3);                // 每一片自己断成几截，断口错开
	float out = 0.55f * rnd(hsh((int)std::floor(u + 0.16f * gn(V(x * 7, b * 7, 0.3f), 622)), i, 2, s));
	return deep * step01(-0.10f, 0.08f, t) * step01(1.10f, 0.92f, t) * (1.0f - out * step01(0.02f, 0.16f, f) * step01(0.98f, 0.80f, f));
}
// 崩开的断面：一片一片各自斜着的平面，片和片之间接得上，不是坑。返回 -1 到 1 上下
static inline float flakes(v3 p, float big, int s) {
	cell c = worley(p * (1.0f / big), s, 0.95f);
	v3 t = V(rnd(mixh(c.id + 11)) - 0.5f, rnd(mixh(c.id + 12)) - 0.5f, rnd(mixh(c.id + 13)) - 0.5f) * 2.4f;
	return clampf(dot(t, p * (1.0f / big) - c.at) + 0.35f * (rnd(mixh(c.id + 14)) - 0.5f), -0.8f, 0.8f) * step01(0.0f, 0.22f, c.f2 - c.f1);
}
// 棱上磕碰：凸出来的边一块一块地崩掉一点，平的面不动。field 是已经存好的大形；返回往里啃多少米
template <class FD> static inline float nicks(const FD& g, v3 p, float d, float r, float bite, int s) {
	float m = (g.at(p + V(r, 0, 0)) + g.at(p - V(r, 0, 0)) + g.at(p + V(0, r, 0)) + g.at(p - V(0, r, 0)) + g.at(p + V(0, 0, r)) + g.at(p - V(0, 0, r))) / 6.0f - d;
	float edge = step01(0.05f, 0.20f, m / r);
	if (edge <= 0) return 0.0f;
	return edge * bite * (0.25f + std::fmax(0.0f, 0.55f + 0.9f * facets(p, r * 2.1f, s)) + 0.35f * std::fmax(0.0f, facets(p, r * 0.9f, s + 1)));
}

// ---------------- 水磨出来的 ----------------

// 贝壳窝：水贴着石壁流，磨出一窝挨一窝的浅碗，窝底圆、窝和窝之间是利棱；迎水那边陡，背水那边缓，看得出水往哪边流。
// u 是顺水、w 是横着（都是米），big 是一窝多长；返回 0（棱上）到 1（窝底）
static inline float scoop(float u, float w, float big, int s) {
	// 水斜着淌，窝就不跟画面的横竖对齐；一个窝一个大小，大的深小的浅，没轮到的地方还是平的
	float x = (0.93f * u + 0.37f * w) / big, y = (-0.37f * u + 0.93f * w) / (big * 0.82f);
	const float wx = x + 0.34f * gn(V(x * 0.8f, y * 0.8f, (float)s), 501) + 0.30f * gn(V(x * 2.1f, y * 2.1f, (float)s), 503) + 0.10f * gn(V(x * 5.3f, y * 5.3f, (float)s), 505);          // 棱要弯，直的一段一段像敲出来的
	const float wy = y + 0.34f * gn(V(x * 0.8f + 9, y * 0.8f, (float)s), 502) + 0.30f * gn(V(x * 2.1f + 9, y * 2.1f, (float)s), 504) + 0.10f * gn(V(x * 5.3f + 9, y * 5.3f, (float)s), 506);
	const int ix = (int)std::floor(wx), iy = (int)std::floor(wy);
	float r = 0.0f;
	for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
		uint32_t h = hsh(ix + i, iy + j, 3, s);
		const float size = mix(0.50f, 1.45f, sqr(rnd(mixh(h + 2)))), ey = (wy - (iy + j + rnd(mixh(h + 1)))) / size;
		float ex = (wx - (ix + i + rnd(h))) / size + 0.10f;
		ex *= ex < 0 ? 1.45f : 0.86f;                                                // 迎水陡，背水缓
		r = std::fmax(r, (0.45f + 0.40f * size) * (1.0f - (ex * ex + ey * ey) * 1.25f));
	}
	return sat(r);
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

// ---------------- 岩层：硬的厚、软的薄，软的缩进去；每一层的头断在不一样的地方 ----------------

struct layer { float hi; bool soft; };                       // 这一层的顶有多高（岩层里的高低）、是不是软的。从下往上排
// 一摞岩层：side(i) 答第 i 层的四面离这一点多远（只管前后左右，不管上下）。上头一层缩进去就露出台面，伸出来就露出檐底，远近都算得对
template <int N, class S> static inline float pile(float b, const layer (&L)[N], S side) {
	int i = 0;
	while (i < N - 1 && b > L[i].hi) i++;
	float s = side(i);
	for (int k = -1; k <= 1; k += 2) {
		if (i + k < 0 || i + k >= N) continue;
		float v = k < 0 ? b - L[i - 1].hi : L[i].hi - b;
		if (v > std::fabs(s)) continue;
		float o = side(i + k);
		s = s > 0 ? std::fmin(s, std::hypot(std::fmax(o, 0.0f), v)) : std::fmax(s, -std::hypot(std::fmax(-o, 0.0f), v));
	}
	return s;
}
// 断开的石头头别是方的，像切下来的面包：上角、下角各崩掉一块，一大一小，斜度深浅一层一个样，当中留三四成是立着的（全削没了就成了尖嘴）。t 这一点在这一层里多高（0 底 1 顶），thick 这一层多厚（米）；返回断头往里缩多少米
static inline float snub(float t, float thick, v3 p, int i, int s) {
	const bool low = rnd1(i, s) < 0.5f;                                              // 大的那一刀在下角还是上角
	const float u = sat(low ? t : 1.0f - t), big = mix(0.36f, 0.64f, rnd1(i, s + 1)), small_ = mix(0.12f, 0.28f, rnd1(i, s + 2)), h = std::fmin(thick, 0.95f), wob = 0.10f * gn(p * 1.9f + V(0, 0, i * 3.1f), s + 3);
	return h * (mix(0.55f, 0.95f, rnd1(i, s + 4)) * std::fmax(0.0f, big + wob - u) + mix(0.5f, 1.2f, rnd1(i, s + 5)) * std::fmax(0.0f, small_ + wob - (1.0f - u)));
}
static inline int layer_of(float b, const layer* L, int n) { int i = 0; while (i < n - 1 && b > L[i].hi) i++; return i; }
// 几个面围出来的一块，另外答 *rim：离最近那条大棱多远（米）。push[i] 是第 i 个面往外鼓多少
template <int N> static inline float hewn(v3 p, const plane (&q)[N], const float* push, float k, float* rim) {
	float r = -1e9f, m = -1e9f, m2 = -1e9f;
	for (int i = 0; i < N; i++) {
		float d = dot(q[i].n, p) - q[i].d - (push ? push[i] : 0.0f);
		r = i ? smax(r, d, k) : d;
		if (d > m) { m2 = m; m = d; } else if (d > m2) m2 = d;
	}
	*rim = m - m2;
	return r;
}
// 挨着大棱的地方顺着节理掉了几块：只掉靠边的，当中的面不动。big 一块多大，reach 离棱多远以内才掉，lost 掉几成，deep 最深多少米
static inline float shed(v3 q, float rim, v3 big, int s, float reach, float lost, float deep) {
	if (rim > reach) return 0.0f;
	float e = blocks(q, big, s);
	return step01(1.0f - lost, 1.0f - lost + 0.015f, e) * step01(reach, reach * 0.45f, rim + 0.04f * gn(q * 3.3f, s + 5)) * deep * (0.35f + 0.65f * (e - 1.0f + lost) / lost);
}

// ---------------- 脚下的碎石：大的少小的多，一颗一个样，半埋着 ----------------

// where(x, z) 答这儿有多少（0 到 1）；ground(x, z) 地多高；big 最大的有多大（半宽，米）
template <class W, class H> static inline float scree(v3 p, float big, int s, W where, H ground) {
	const float cell_ = big * 2.4f;
	float d = 9.0f;
	int ix = (int)std::floor(p.x / cell_), iz = (int)std::floor(p.z / cell_);
	for (int k = -1; k <= 1; k++) for (int i = -1; i <= 1; i++) {
		uint32_t h = hsh(ix + i, 7, iz + k, s);
		float cx = (ix + i + 0.5f + 0.8f * (rnd(h) - 0.5f)) * cell_, cz = (iz + k + 0.5f + 0.8f * (rnd(mixh(h + 1)) - 0.5f)) * cell_;
		if (rnd(mixh(h + 2)) > where(cx, cz)) continue;
		float r = big * mix(0.22f, 1.0f, sqr(sqr(rnd(mixh(h + 3))) * 1.0f + 0.0f));
		v3 q = p - V(cx, ground(cx, cz) + r * mix(-0.10f, 0.35f, rnd(mixh(h + 4))), cz);
		float far = len(q);
		if (far > r * 2.2f) { d = std::fmin(d, far - r * 1.4f); continue; }
		q = into(q, 6.28f * rnd(mixh(h + 5)), 0.9f * (rnd(mixh(h + 6)) - 0.5f), 0.9f * (rnd(mixh(h + 7)) - 0.5f));
		float e = brick(q, V(r, r * mix(0.45f, 0.75f, rnd(mixh(h + 8))), r * mix(0.6f, 0.9f, rnd(mixh(h + 9)))), r * 0.10f);
		for (int a = 0; a < 5; a++) {
			uint32_t g = mixh(h + 20 + a * 3);
			v3 n = norm(V((rnd(g) - 0.5f) * 2, (rnd(mixh(g + 1)) - 0.5f) * 2, (rnd(mixh(g + 2)) - 0.5f) * 2));
			e = smax(e, dot(q, n) - r * (0.62f + 0.22f * rnd(mixh(g + 3))), r * 0.10f);
		}
		d = std::fmin(d, e);
	}
	return d;
}
