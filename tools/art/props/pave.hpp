// 平路（安静的那种）共用的尾巴：四米一截，走的面一直是平的，两头收在 zc_road 的断面上。镜头比路高不了多少，路面压成一条缝，看得见的是朝镜头那面的路基，所以一截一个样，样子都变在路基上。
// 用它的 .cpp 先写好 way.hpp 要的那几样（BOX、VAR、S[]、N、FRONT、BLOCK[]、NB、dig、cut、extra），再加：
//   PAVE        BLOCK 里头几块是人踩的（朝上那一面当路面上料子），别的都是路基里的
//   INK[]       哪儿挂着水痕
// 想改哪样就先 #define：WORN(p) 脚磨得多厉害，NEW(p) 哪儿是新崩开的茬，BOTTOM(p) 埋在底下多深的不要，OTHER_SKIN / OTHER_PAINT 是 extra 自己的细处和颜色（写成 kind 4 的石头不用管）
#pragma once
#include "way.hpp"
#ifndef WORN
#define WORN(p) bell((p).z - 0.12f, 0.55f)
#endif
#ifndef NEW
#define NEW(p) 0.0f
#endif
#ifndef BOTTOM
#define BOTTOM(p) (-0.25f - 0.154f * ((p).z + 1.1f))
#endif
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) {
	const float w = hand(p.x);
	return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w);
}
static float walk(v3 p);
static float foot_worn(v3 p) { return WORN(p); }
static float FRESH(v3 p) { return NEW(p); }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
#ifndef OTHER_SKIN
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#endif
static void trodden(v3 p, v3 n, Paint& c);
#ifndef TINT
#define TINT(p, n, c)                                                 // 石头本身有别的颜色（一道白石脉……），在这儿上
#endif
#ifndef LAST_COAT
#define LAST_COAT(p, n, c) calm(p, n, c)
static void calm(v3 p, v3 n, Paint& c) {                              // 斜着冲右上的面正好把逆光照进镜头，湿着就晃成一块白：糙一点、干一点、深一点
	const float glare = step01(0.76f, 0.95f, dot(n, V(0.56f, 0.75f, 0.37f))) * step01(-0.03f, -0.08f, p.y);
	c.alb = c.alb * mix(1.0f, 0.74f, glare); c.rough = mix(c.rough, std::fmax(c.rough, 0.86f), glare); c.damp *= mix(1.0f, 0.25f, glare);
	TINT(p, n, c);
	trodden(p, n, c);
}
#endif
#define POND_ENDS(x) ((x) < 0.03f || (x) > LEN - 0.03f)
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < PAVE ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : AT.kind == 4 ? (p.y > -0.035f ? p.y : -0.5f) : p.y; }
// 走的那一面压到跟资产库的 zc_road 一样亮，人走过去才不会一截亮一截暗：旧路七成的面上糊着一层干泥，又黑又糙，只有脚常踩到的地方露着磨滑的石头。
// 光从右后上来，又是差不多平着看，亮不亮多半看糙不糙，光把本色压深没有用
static void trodden(v3 p, v3 n, Paint& c) {
	if (AT.kind == 2 || c.rough < 0.24f) return;
	const float up = walk(p), top = step01(0.80f, 0.93f, n.y) * step01(-0.055f, -0.035f, up);
	if (top <= 0.0f) return;
	const float w = step01(0.02f, 0.30f, p.x) * step01(LEN - 0.02f, LEN - 0.30f, p.x);                     // 两头都归成一个样，哪截挨哪截都接得上
	const float m = w * (0.62f * gn(V(p.x * 0.9f, 0.5f, p.z * 1.7f), 3901 + VAR) + 0.24f * gn(V(p.x * 3.6f, 0.5f, p.z * 6.0f), 3902) + 0.08f * gn(V(p.x * 15.0f, 0.5f, p.z * 24.0f), 3903) + (AT.kind == 3 ? 0.20f * (rnd1(BLOCK[AT.id].seed, 3904) - 0.5f) : 0.0f));      // 一片要有半米大：再碎，平时的镜头里糙的滑的搅匀了，整条路跟着发白
	const float mud = step01(-0.07f, 0.07f, m + 0.255f - 0.12f * sat(WORN(p)));
	c.alb = c.alb * mix(1.0f, mix(1.10f, 0.47f, mud), top); c.rough = mix(c.rough, mix(0.42f, 0.93f, mud), top); c.damp = mix(c.damp, mix(0.32f, 0.18f, mud), top);
}
extern "C" void retread(int n, const float* P, const float* N, float* C) {                                 // 已经烘好的，只重上走的那一面
	#pragma omp parallel for schedule(dynamic, 4096)
	for (int i = 0; i < n; i++) { const v3 p = V(P[3 * i], P[3 * i + 1], P[3 * i + 2]), q = V(N[3 * i], N[3 * i + 1], N[3 * i + 2]); float* o = C + 5 * i; Paint c{V(o[0], o[1], o[2]), o[3], o[4]}; AT = nearest(p); trodden(p, q, c); o[0] = c.alb.x; o[1] = c.alb.y; o[2] = c.alb.z; o[3] = c.rough; o[4] = c.damp; }
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		const v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), BOTTOM(p) - p.y);
	}
}
