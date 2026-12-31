// 井底：口小肚子大。脖子四米宽，离地六米往下往两边张开，歪着张，一边大一边小。石肩是岩层一层一层断出来的，一级大一级小（最宽的一级是最窄的三倍），太匀了就像楼梯。
// 十几米宽，一张贴图糊，分两件做：WHICH 0 带脖子、光落的那块地；WHICH 1 是张得大的那半个肚子。两件问的是同一份形状函数，接头照岩层走，一层搭得长一层搭得短，叠着的那点儿右边那件往里让三公分。
// 顶上的接头跟井壁那几截一样（well.hpp），原点在井底地面、井的正中。地面以下往下多带两米半的山。
// .cpp 里先写：WHICH、OFF、LIFTS、SILLS（一层一层的石头，见 sill）、ground_y(x, z)（地多高），再 include
#pragma once
#include "core.hpp"
#ifndef TOP_AT
#define TOP_AT 7.02f                                                                 // 整件多高：脖子底边离地六米二，往上留八十公分是脖子
#endif
#define BOTTOM -2.62f
#define OWN_INNER
#define OWN_SECTION
#define OWN_SHAPE
#define BEDS {9.0f, false, 0, 0, 0, 0, 0, 0}
#ifndef SEAM_X
#define SEAM_X 3.20f                                                                 // 两件在哪儿接
#endif
#ifndef WEST
#define WEST -6.05f
#define EAST 10.55f
#endif
static float ground_y(float x, float z);
static float not_hewn(v3 p);
#define GROWN(p) not_hewn(p)
#define GROWN_GRIT 0.80f
#define OVER_SKIN(p, old) old
#define OVER_PAINT(c, p, n, ao, edge) into_dark(c, p)
static void into_dark(struct Paint& c, v3 p);
#include "well.hpp"

// 一层石头：顶多高（岩层里的高低，右头比左头低三度）、软不软；肚子到这一层左边、右边、后头各敞到哪；朝镜头的断面左右各探出多少；左沿、右沿往上歪多少
struct sill { float hi; bool soft; float L, R, B, outL, outR, skewL, skewR; };
static const sill SILL[] = {SILLS, {TALL - JOIN, false, -2.04f, 2.05f, 2.36f, 0.10f, 0.12f, 0.0f, 0.0f}, {99.0f, false, -HALF, HALF, BACK, 0.06f, 0.06f, 0.0f, 0.0f}};
static const int SILL_N = sizeof(SILL) / sizeof(SILL[0]);
static inline float sill_mid(int i) { return 0.5f * ((i ? SILL[i - 1].hi : BOTTOM) + (i == SILL_N - 1 ? TALL : SILL[i].hi)); }
static inline float strat(v3 p) { return bed(p) + own(p.y) * 0.080f * facets(V(p.x, 0.25f * p.y, p.z), 0.95f, 97); }          // 石肩的底面是层面，一块一块掉得有深有浅
template <class S> static inline float heap_up(float b, S side) {
	int i = 0; while (i < SILL_N - 1 && b > SILL[i].hi) i++;
	float s = side(i);
	for (int k = -1; k <= 1; k += 2) {
		if (i + k < 0 || i + k >= SILL_N) continue;
		const float v = k < 0 ? b - SILL[i - 1].hi : SILL[i].hi - b;
		if (v > std::fabs(s)) continue;
		const float o = side(i + k);
		s = s > 0 ? std::fmin(s, std::hypot(std::fmax(o, 0.0f), v)) : std::fmax(s, -std::hypot(std::fmax(-o, 0.0f), v));
	}
	return s;
}
// 这一层的壁：离它多远（正的在石头里）
static float ring(v3 p, int i) {
	const sill& k = SILL[i]; const bool end = i == SILL_N - 1; const float w = own(p.y), cx = 0.5f * (k.L + k.R), big = sat((k.R - k.L - 4.2f) / 3.0f), side = p.x < cx ? -1.0f : 1.0f;
	const float x = std::fabs(p.x - cx), z = p.z + 0.05f, bump = (0.030f + 0.16f * big) * gn(V(p.x * mix(0.9f, 0.45f, big), p.y * 0.55f, p.z * mix(0.9f, 0.45f, big)), 305) * w;
	const float tilt = side < 0 ? -k.skewL : k.skewR, a = 0.5f * (k.R - k.L) + (end ? 0.0f : tilt * (bed(p) - sill_mid(i))), b = k.B, flat = 1.0f / std::sqrt(1.0f + tilt * tilt);
	if (z >= 0) return (x - a - bump) * flat + 0.40f * step01(0.34f, 0.80f, z);
	const float u = x / a, v = -z / b, n = mix(2.8f, 2.35f, big), q = std::pow(std::pow(u, n) + std::pow(v, n), 1.0f / n) + 1e-5f, r = std::hypot(x, z);
	return (r * (1.0f - 1.0f / q) * 0.93f - bump) * flat;
}
static spot inner(v3 p) {
	const float b = strat(p); int i = 0; while (i < SILL_N - 1 && b > SILL[i].hi) i++;
	const sill& k = SILL[i]; const float cx = 0.5f * (k.L + k.R), z = std::fmin(p.z, 0.0f) + k.B, s = (p.x < cx ? -1.0f : 1.0f) * (std::fabs(p.x - cx) + z + std::fmax(p.z, 0.0f));
	return {-heap_up(b, [&](int j) { return -ring(p, j); }), s, p.y};
}
// 山从这儿塌开的断面。lip_ 不是空的就只答断面，不管肚子的沿（地面底下用）
static float section(v3 p, float* lip_) {
	const float b = strat(p), a = std::fabs(p.x), ox = p.x + OFF * 5.0f;
	const shard k = shards(ox, b, WEST - 0.6f + OFF * 5.0f, BOTTOM - 0.8f, EAST + 0.6f + OFF * 5.0f, TALL + 0.6f, 8, 47 + (int)(OFF * 9.0f), 0.16f, 0.0f, [](float, float, float x, float y) { return step01(2.2f, 1.0f, std::fmin(x, y)) * 0.95f + 0.05f; });
	const float rough = 0.8f * shard_out(k, ox, b, 0.24f, 0.28f, 0.20f, 0.018f) + 0.05f * gn(V(ox * 0.7f, b * 0.9f, 2.0f), 92);
	const float same = 0.10f * gn(V(a * 0.9f, 1.1f, 0.6f), 341) + 0.05f * gn(V(a * 2.7f, 1.1f, 0.6f), 342);
	const float jag0 = 0.11f * facets(p * V(0.5f, 1, 1), 0.62f, 88) + 0.014f * facets(p, 0.21f, 89);
	return heap_up(b, [&](int i) {
		const sill& L = SILL[i]; const bool end = i == SILL_N - 1, left = p.x < 0.5f * (L.L + L.R);
		const float wide = 1.7f + 1.3f * rnd1(i, 81), q = (ox + (rnd1(i, 86) < 0.5f ? 0.55f : -0.65f) * (b - 2.5f) + 0.10f * gn(V(ox * 2.0f, b * 2.0f, 0.4f), 82)) / wide + 3.3f * i;
		auto edge = [&](int j) { return j + 0.62f * (rnd1(j, 83 + i * 7) - 0.5f); };
		int j = (int)std::floor(q); if (q < edge(j)) j--; else if (q >= edge(j + 1)) j++;
		const float piece = 0.34f * (rnd1(j, 84 + i * 7) - 0.5f) + 0.34f * (rnd1(j, 85 + i * 7) - 0.5f) * (q - j - 0.5f);
		const float out = end ? same : mix(L.outL, L.outR, step01(-2.0f, 3.0f, p.x)) + (L.soft ? 0.3f : 1.0f) * piece + rough;
		const float front = (p.z - FACE - out + 0.14f * step01(3.2f, 4.1f, a)) * 0.92f;
		if (lip_) return front;
		const float open = end ? 0.95f : mix(0.55f, 1.35f, rnd1(i, left ? 353 : 354)), jag = end ? 0.05f * gn(V(1.7f, 0.0f, p.z * 2.0f), 355) : 0.09f * gn(V(i * 3.1f, p.z * 1.7f, left ? 0.3f : 4.3f), 87) + jag0 + own(p.y) * 0.17f * gn(V(p.y * 1.25f, p.z * 0.8f, i * 2.3f + (left ? 0.0f : 5.0f)), 99);          // 肚子的沿一路有进有出，别是一条直竖线
		const float lo = i ? SILL[i - 1].hi : BOTTOM, thick = (end ? TALL : L.hi) - lo, t = (b - lo) / thick, skew = end ? 0.0f : left ? -L.skewL : L.skewR;
		const float bite = end ? 0.05f : 0.06f + 0.22f * rnd1(i, left ? 356 : 357) + (L.soft ? 0.0f : 0.75f * snub(t, thick, p, i, left ? 411 : 417));          // 沿上崩掉多少，一层一个样
		const float E = left ? -L.L : L.R, x = left ? -p.x : p.x, grow = step01(0.10f, 0.62f, p.z);
		const float lip = (E + skew * (b - sill_mid(i)) + (bite + jag) * grow - x + open * std::fmax(0.0f, p.z - LIP) - 2.0f * std::fmax(0.0f, -p.z)) / std::sqrt(1.0f + sqr(p.z > LIP ? open : 0.6f) + skew * skew);
		return std::fmax(front, lip);
	});
}
static inline float seam_at(v3 p) {                                                  // 两件接头：正的归右边那件。一层搭得长一层搭得短
	const float b = bed(p); int i = 0; while (i < SILL_N - 1 && b > SILL[i].hi) i++;
	return p.x - SEAM_X - 0.60f * (rnd1(i, 97) - 0.5f) - 0.05f * gn(V(0.4f, b * 2.0f, p.z * 2.0f), 98);
}
static float shape(v3 p) {
	const spot q = inner(p);
	float d = q.d < -1.1f ? std::fmin(-q.d - 0.30f, 3.0f) : smax(-q.d - (std::fabs(q.d) < 0.5f ? relief_in(q, p) : 0.0f), section(p, nullptr), 0.02f);
	if (p.y < 1.6f) {                                                                 // 地：从后墙一直铺到断面，前沿一路是崩开的
		float only = 0; const float f = section(p, &only), g = p.y - ground_y(p.x, p.z);
		d = smin(d, smax(g * 0.94f, f, 0.06f), 0.10f);
	}
	const float v = wave(p.x, p.z), y0 = p.y - v - BOTTOM, y1 = p.y - TALL - v;
	d += 0.050f * (y1 > 0 ? 1.0f : bell(y1, 0.028f)) * step01(0.2f, 0.5f, p.z);
	d = std::fmax(d, std::fmax(y1 - 0.055f, -y0));
	const float c = seam_at(p), rag = 0.05f * gn(V(p.y * 1.3f, 0.2f, p.z), 361);
#if WHICH == 0
	d = std::fmax(d, std::fmax(c - 0.12f, WEST - p.x + rag));
#elif WHICH == 1
	d += 0.035f * step01(0.24f, -0.02f, c);
	d = std::fmax(d, std::fmax(-c - 0.12f, p.x - EAST + rag));
#else
	d = std::fmax(d, std::fmax(WEST - p.x, p.x - EAST) + rag);                           // 只看大形的时候两件一起
#endif
	return std::fmax(d, -5.52f - p.z);
}
// 这儿的壁是不是侧着的（0 正对镜头，1 完全侧过去）
static float side_on(v3 p, int i) {
	const sill& k = SILL[i]; const float a = 0.5f * (k.R - k.L), big = sat((2.0f * a - 4.2f) / 3.0f), n = mix(2.8f, 2.35f, big), u = std::fabs(p.x - 0.5f * (k.L + k.R)) / a, v = std::fmax(-p.z - 0.05f, 0.0f) / k.B;
	const float x = std::pow(u, n - 1.0f) / a, z = std::pow(v, n - 1.0f) / k.B; return x / (std::hypot(x, z) + 1e-6f);
}
// 不是一凿一凿凿出来的地方：脚下的地；石肩的底面，那是顺着层面掉的
static float not_hewn(v3 p) {
	float d = p.y < 1.0f ? std::fabs(p.y - ground_y(p.x, p.z)) : 9.0f; const float b = strat(p);
	int at = 0; while (at < SILL_N - 1 && b > SILL[at].hi) at++;
	if (std::fabs(p.x < 0.5f * (SILL[at].L + SILL[at].R) ? SILL[at].skewL : SILL[at].skewR) > 0.80f) return 0.0f;          // 斜着压下来的那段顶也是石头自己断的：凿子印铺在上头会拉成一丝一丝，像木头
	// 侧着的两面墙，凿子印让镜头压成一丝一丝的竖线，像布纹，镜头一动就闪：只留一点
	d = std::fmin(d, mix(0.045f, 0.0180f, own(p.y) * step01(0.58f, 0.86f, side_on(p, at))));
	for (int i = 0; i < SILL_N - 2; i++) if (std::fabs(SILL[i].R - SILL[i + 1].R) + std::fabs(SILL[i].L - SILL[i + 1].L) > 0.30f) d = std::fmin(d, std::fabs(b - SILL[i].hi));
	return d;
}
// 朝镜头的断面离井边越远越黑，地底下的也是；不是一条齐的边，一层早一层晚
static void into_dark(Paint& c, v3 p) {
	const spot q = inner(p); const float b = bed(p); int i = 0; while (i < SILL_N - 1 && b > SILL[i].hi) i++;
	const float n = 0.55f * (rnd1(i, 403) - 0.5f) + 0.40f * gn(V(p.x * 0.6f, b * 0.5f, 0.3f), 404) + 0.10f * gn(V(p.x * 2.3f, b * 2.3f, 0.3f), 405);
	const float up = 1.6f * step01(5.2f, 6.6f, p.y), k = std::fmax(step01(0.55f + up, 2.10f + up, q.d + 0.6f * n), step01(-0.45f, -1.60f, p.y + 0.5f * n));          // 顶上接着井壁那几截，那儿先别暗
	c.alb = c.alb * mix(1.0f, 0.05f, std::pow(k, 0.70f)); c.rough = mix(c.rough, 1.0f, sat(1.6f * k)); c.damp *= 1.0f - sat(1.6f * k);
}
