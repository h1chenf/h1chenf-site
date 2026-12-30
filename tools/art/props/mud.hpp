// 泥路：没铺石板的路。路心踩实了，两边是车轮碾出来的两道辙，辙沿上挤起来一圈泥；朝镜头那一沿是带草根的土坎，底下让雨水往里啃。
// 几截泥路接得上：两道辙到了接缝那儿位置、深浅都是定死的，中间才晃。用它的 .cpp 先写 #define DIRT(x)，再包 way.hpp，再包这一份。
//   MUD_DEEP(x, k)   这儿的辙比平常深多少（米），k = 0 靠里那道，1 朝镜头那道。低的地方自己会积水
#pragma once
#ifndef MUD_DEEP
#define MUD_DEEP(x, k) 0.0f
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
	*edge = e;
	return d;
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
static float mud_top(v3 p) {
	float e, r = rut(p.x, p.z, &e), rim, f = prints(p.x, p.z, &rim);
	float y = -0.024f - 0.034f * p.z + 0.016f * bell(p.z - 0.04f, 0.26f) - r + e;
	y += 0.016f * gnl(V(p.x, 0, p.z * 0.7f), 1.1f, 706) + 0.007f * gnl(V(p.x, 0, p.z), 4.6f, 707);
	y += loose(p.x) * (0.006f * rim - 0.024f * f);
	y -= 0.045f * sqr(step01(0.78f, 1.02f, p.z));                                      // 路沿上塌下去一点
	return y + 0.045f * step01(-0.70f, -0.98f, p.z);
}
static float mud_lean(v3 p, float y) {
	float n = gnl(V(p.x, 0, 0), 2.1f, 721), out = 0.985f + 0.045f * n + 0.020f * gnl(V(p.x, 0, 0), 6.3f, 722);
	out += 0.030f * step01(-0.17f, -0.09f, y) * step01(-0.2f, 0.3f, gnl(V(p.x, 0, 0), 9.0f, 723));                 // 草根网着的那一层，一块一块探出来
	out -= (0.105f + 0.05f * gnl(V(p.x, 0, 0), 1.6f, 724)) * bell(y + 0.27f, 0.13f);                              // 底下让水往里啃
	return out + 0.30f * sqr(step01(-0.36f, -0.74f, y));
}
// 一层一层的土：上头一拃是黑的，草根多；往下是黄泥；当中夹着一道石子；底下是青灰的胶泥。0 到 3
static inline float ply_of(v3 p) { return -(p.y - ramp(p.x)) + 0.020f * gnl(V(p.x, 0, p.z), 1.7f, 731) + 0.010f * gnl(p, 7.0f, 732); }
static inline float gravel(v3 p) { float q = ply_of(p); return step01(0.255f, 0.285f, q) * step01(0.375f, 0.345f, q); }
