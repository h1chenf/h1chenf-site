// 泥路：没铺石板的路。路心踩实了，两边是车轮碾出来的两道辙，辙沿上挤起来一圈泥；朝镜头那一沿是带草根的土坎，底下让雨水往里啃。
// 几截泥路接得上：两道辙到了接缝那儿位置、深浅都是定死的，中间才晃。用它的 .cpp 先写 #define DIRT(x)，再包 way.hpp，再包这一份。
//   MUD_DEEP(x, k)   这儿的辙比平常深多少（米），k = 0 靠里那道，1 朝镜头那道。低的地方自己会积水
//   MUD_RUT(x)       这儿有没有车辙（0 没有，1 有）
//   MUD_LIP          路沿那层皮一块一块怎么塌的（见下）
//   MUD_BLACK(p)     1 = 这儿不管多深都是带草根的黑土（滑下去的草皮）
#pragma once
#ifndef MUD_DEEP
#define MUD_DEEP(x, k) 0.0f
#endif
#ifndef MUD_RUT
#define MUD_RUT(x) 1.0f
#endif
#ifndef MUD_LOW
#define MUD_LOW(x) 0.0f                                               // 路面在这儿低多少（垫脚石露出来的那一段）
#endif
#ifndef MUD_BLACK
#define MUD_BLACK(p) 0.0f
#endif
#ifndef MUD_MORE
#define MUD_MORE(x, z, y) (y)                                          // 路面再改一手：y 是算好的高低，答改过的（围一道矮泥埂把水兜住……）
#endif
static inline float loose(float x) { return step01(0.0f, 0.80f, x) * step01(LEN, LEN - 0.80f, x); }                   // 离接缝远了才许晃
static inline float rut_z(float x, int k) { return (k ? 0.500f : -0.430f) + loose(x) * (0.075f * gn(V(x * 0.85f, k * 3.1f, VAR * 1.7f), 701) + 0.018f * gn(V(x * 3.1f, k * 3.1f, VAR * 1.7f), 702)); }
static float rut(float x, float z, float* edge) {                                      // 往下压了多深；edge = 辙沿上挤起来的那一圈
	float d = 0.0f, e = 0.0f;
	for (int k = 0; k < 2; k++) {
		float w = 0.088f * (1.0f + 0.22f * loose(x) * gn(V(x * 1.9f, k * 5.3f, VAR * 2.3f), 703)), t = std::fabs(z - rut_z(x, k)) / w;
		float deep = 0.062f + loose(x) * (0.012f * gn(V(x * 1.3f, k * 7.7f, VAR * 1.1f), 704) + MUD_DEEP(x, k));
		d += deep * step01(1.18f, 0.52f, t);
		e += (0.020f + 0.012f * gn(V(x * 2.7f, k * 2.2f, z * 2.0f), 705) * loose(x)) * bell(t - 1.62f, 0.42f);
	}
	*edge = e * MUD_RUT(x);
	return d * MUD_RUT(x);
}
// 人踩出来的脚印：一左一右，一步六十厘米。返回往下陷了几成，边上一圈挤起来的
static float prints(float x, float z, float* rim) {
	*rim = 0.0f; float got = 0.0f;
	for (int i = 0; i < 6; i++) {
		if (rnd1(i, 711 + VAR) < 0.17f) continue;                                    // 有一步踩在硬地方，没留下
		float cx = 0.62f + 0.56f * i + 0.07f * (rnd1(i, 712) - 0.5f), cz = 0.045f + (i & 1 ? 0.085f : -0.085f) + 0.03f * (rnd1(i, 713) - 0.5f), a = (i & 1 ? 0.13f : -0.10f) + 0.16f * (rnd1(i, 714) - 0.5f);
		float u = std::cos(a) * (x - cx) + std::sin(a) * (z - cz), v = -std::sin(a) * (x - cx) + std::cos(a) * (z - cz);
		if (std::fabs(u) > 0.20f || std::fabs(v) > 0.12f) continue;
		float w = 0.040f + 0.007f * step01(-0.02f, 0.06f, u) - 0.007f * bell(u + 0.02f, 0.035f), l = u > 0 ? 0.122f : 0.118f, s = std::sqrt(sqr(u / l) + sqr(v / w));
		got = std::fmax(got, step01(1.12f, 0.80f, s) * (0.65f + 0.35f * step01(-0.02f, 0.09f, std::fabs(u + 0.01f))));
		*rim = std::fmax(*rim, bell(s - 1.32f, 0.16f));
	}
	return got;
}
#ifndef MUD_POOL
#define MUD_POOL {0.0f, 0.0f, 0.0f, 0.0f}                             // 路当中汪着的一大片水：中心左右、前后，半径左右、前后。镜头差不多是平着看过来的，车辙里的水看不见，要这么一片敞着的才照得见天
#endif
struct pool_t { float x, z, rx, rz; };
static const pool_t POOL = MUD_POOL;
static inline float pool_at(float x, float z) { if (POOL.rx <= 0) return 9.0f; return std::sqrt(sqr((x - POOL.x) / POOL.rx) + sqr((z - POOL.z) / POOL.rz)) + 0.16f * gn(V(x * 2.1f, 0.5f, z * 2.1f), 708) + 0.05f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 709); }
// 路沿：草根网着的那一层皮，一块一块裂开了。有的让车轮挤得拱起来，有的塌下去半拃，有的整块没了。镜头差不多平着看，沿口只有上下参差才看得出来，光往里啃是看不见的
//   MUD_LIP {{从哪儿起, 比路边低多少（负的是拱起来）, 往里缩多少, 皮有多厚}, …}，从左往右写，头一条从 0 起，末一条管到右头。往右下去的台阶朝着光，会亮
struct sod { float x, drop, back, hem; };
#ifndef MUD_LIP
#define MUD_LIP {{0.0f, 0.0f, 0.0f, 0.125f}, {9.0f, 0.0f, 0.0f, 0.125f}}
#endif
static const sod LIP[] = MUD_LIP;
static const int NLIP = sizeof(LIP) / sizeof(LIP[0]);
#ifndef MUD_EDGE
#define MUD_EDGE(x) 0.0f                                              // 沿口在这儿往里退了多少米（滑坡的地方：沿口就是弯口）
#endif
static inline float loose_lip(float x) { return step01(0.03f, 0.20f, x) * step01(LEN - 0.03f, LEN - 0.20f, x); }
static sod lip_at(v3 p) {
	const float x = p.x + loose_lip(p.x) * (0.030f * gn(V(p.y * 9.0f, p.z * 7.0f, 0.5f), 741) + 0.009f * gn(p * 30.0f, 742) - 0.05f * (p.z - 0.95f));
	int i = 0; while (i + 2 < NLIP && x > LIP[i + 1].x) i++;
	sod a = LIP[i];
	auto lean_to = [&](const sod& b, float t) { a.drop = mix(a.drop, b.drop, t); a.back = mix(a.back, b.back, t); a.hem = mix(a.hem, b.hem, t); };
	if (i + 1 < NLIP) lean_to(LIP[i + 1], 0.5f * step01(LIP[i + 1].x - 0.020f, LIP[i + 1].x, x));
	if (i > 0) lean_to(LIP[i - 1], 0.5f * step01(LIP[i].x + 0.020f, LIP[i].x, x));
	const float k = loose_lip(p.x); a.drop *= k; a.back *= k; a.hem = mix(0.125f, a.hem, k);
	return a;
}
static float mud_top(v3 p) {
	float e, r = rut(p.x, p.z, &e), rim, f = prints(p.x, p.z, &rim), q = pool_at(p.x, p.z), in = step01(1.45f, 1.05f, q);
	float y = -0.036f - 0.034f * p.z + 0.014f * bell(p.z - 0.04f, 0.26f) - MUD_LOW(p.x);
	y += (0.016f * gnl(V(p.x, 0, p.z * 0.7f), 1.1f, 706) + 0.007f * gnl(V(p.x, 0, p.z), 4.6f, 707)) * (1.0f - 0.75f * in);
	y = mix(y, -0.032f, 0.92f * in) - r * (1.0f - 0.55f * in) + e * (1.0f - 0.8f * step01(1.15f, 0.9f, q));
	y += 0.010f * bell(q - 1.12f, 0.16f) - 0.034f * step01(1.02f, 0.55f, q);
	y = MUD_MORE(p.x, p.z, y);
	y += loose(p.x) * (0.006f * rim - 0.024f * f);
	y -= 0.045f * sqr(step01(0.78f, 1.02f, p.z));                                      // 路沿上塌下去一点
	if (p.z + MUD_EDGE(p.x) > 0.44f) {                                                 // 沿口那几块皮：浅的是一块块的台阶；深的是水从车辙里漫出来冲的口子，慢慢往下斜，朝天敞着，照得亮
		const float z = p.z + MUD_EDGE(p.x), k = loose_lip(p.x), wob = k * (0.050f * gn(V(p.x * 4.3f, 0.5f, 0.5f), 743) + 0.020f * gn(V(p.x * 13.0f, 0.5f, 0.5f), 744));
		const sod m = lip_at(p); const float wash = step01(0.050f, 0.080f, m.drop), from = 0.680f - 1.25f * m.drop + 0.6f * wob;
		const float t = step01(0.0f, 0.045f, z - 0.785f - wob), w = sat((z - from) / (0.98f - from));
		y -= mix(t, w * (0.70f + 0.30f * w), wash) * m.drop;
		y += k * std::fmax(t, wash * step01(0.0f, 0.2f, w)) * (0.013f * facets(V(p.x, 0.5f, p.z), 0.082f, 745) + 0.014f * gn(V(p.x * 13.0f, 0.5f, p.z * 13.0f), 749) + 0.006f * gn(V(p.x * 31.0f, 0.5f, p.z * 31.0f), 750));
		y -= wash * step01(0.05f, 0.4f, w) * 0.030f * step01(0.10f, 0.55f, gn(V(p.x * 12.0f + 1.5f * gn(V(p.z * 5.0f, 0.5f, 0.5f), 756), 0.5f, p.z * 1.3f), 757));                  // 口子里一道一道的小沟
	}
	return y + 0.045f * step01(-0.70f, -0.98f, p.z);
}
#ifndef MUD_BITE
#define MUD_BITE(p, y) 0.0f                                           // 路肩在这儿多缺多少（塌过的地方），米
#endif
static float mud_lean(v3 p, float y) {
	const sod m = y > -0.42f ? lip_at(p) : sod{0, 0, 0, 0.125f};
	const float k = loose_lip(p.x), n = gnl(V(p.x, 0, 0), 2.1f, 721); float out = 0.965f + 0.060f * n + 0.024f * gnl(V(p.x, 0, 0), 6.3f, 722);
	const float hem = -0.050f - m.hem - 0.6f * m.drop + 0.028f * gnl(V(p.x, 0, 0), 9.5f, 726);                                             // 这层皮的底边，一缕长一缕短地耷拉着
	const float skin_ = step01(hem - 0.012f, hem + 0.020f, y);
	out += (0.052f - m.back + 0.026f * gnl(V(p.x, 0, 0), 8.3f, 727) + k * (0.020f * facets(p * V(1, 1.2f, 1), 0.088f, 728) + 0.014f * gn(p * 14.0f, 729))) * skin_;
	out -= (0.095f + 0.060f * gnl(V(p.x, 0, 0), 1.6f, 724)) * bell(y + 0.300f, 0.125f);                                                  // 皮底下让水往里啃
	return out + 0.32f * sqr(step01(-0.34f, -0.74f, y)) - MUD_BITE(p, y);
}
static float crumbs(v3 p) {                                                              // 沿口上再崩掉的碎口：里头是负的
	const float up = p.y - ramp(p.x); if (p.z < 0.74f || up < -0.30f || up > 0.08f) return 9.0f;
	float k = loose_lip(p.x); if (k < 0.2f) return 9.0f;
	cell c = worley(V(p.x + 0.02f * gn(p * 11.0f, 746), p.y * 1.25f, p.z) * 9.5f, 747 + VAR);
	return rnd(c.id) < 0.24f * k ? (c.f1 - 0.36f) * 0.075f + 0.010f * gn(p * 24.0f, 748) : 9.0f;
}
// 掉下来的摔在坎脚：沿上哪块没了，底下就有它的两三坨
static float fallen_mud(v3 p) {
	if (p.y - ramp(p.x) > -0.36f) return p.y - ramp(p.x) + 0.41f;
	float d = 0.3f;
	for (int i = 0; i + 1 < NLIP; i++) for (int k = 0; k < 3; k++) {
		const sod& m = LIP[i]; const int h = i * 7 + k; const float w = LIP[i + 1].x - m.x;
		if (m.drop < 0.055f + 0.025f * k || w > 0.6f) continue;
		float r = (0.034f + 0.32f * m.drop) * (k ? 0.70f : 1.0f) * (0.75f + 0.5f * rnd1(h, 751 + VAR)); v3 c = V(m.x + 0.5f * w + (k - 0.8f) * 0.15f + 0.12f * (rnd1(h, 752 + VAR) - 0.5f), ramp(m.x + 0.5f * w) - 0.655f + 0.45f * r, 1.24f + 0.10f * k + 0.12f * (rnd1(h, 753 + VAR) - 0.5f)), e = p - c;
		float l = len(e * V(1.0f, 1.30f, 1.0f)) - r;
		if (l > 0.08f) { d = std::fmin(d, l - 0.02f); continue; }
		d = std::fmin(d, l + 0.30f * r * facets(e + c * 3.0f, r * 0.9f, 754) + 0.12f * r * gn(p * 16.0f, 755));
	}
	return d;
}
// 一层一层的土：上头一拃是黑的，草根多；往下是黄泥；当中夹着一道石子；底下是青灰的胶泥。0 到 3
static inline float ply_of(v3 p) { return -(p.y - ramp(p.x)) + 0.050f * gnl(V(p.x, 0, p.z), 1.7f, 731) + 0.026f * gnl(V(p.x, 0, p.z), 4.7f, 733) + 0.010f * gnl(p, 7.0f, 732); }
static inline float gravel(v3 p) { float q = ply_of(p); return step01(0.255f, 0.285f, q) * step01(0.375f, 0.345f, q); }
