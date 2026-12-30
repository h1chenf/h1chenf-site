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
#ifndef LAST_COAT
#define LAST_COAT(p, n, c) calm(p, n, c)
static void calm(v3 p, v3 n, Paint& c) {                              // 斜着冲右上的面正好把逆光照进镜头，湿着就晃成一块白：糙一点、干一点、深一点
	const float glare = step01(0.76f, 0.95f, dot(n, V(0.56f, 0.75f, 0.37f))) * step01(-0.03f, -0.08f, p.y);
	c.alb = c.alb * mix(1.0f, 0.74f, glare); c.rough = mix(c.rough, std::fmax(c.rough, 0.86f), glare); c.damp *= mix(1.0f, 0.25f, glare);
}
#endif
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < PAVE ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : AT.kind == 4 ? (p.y > -0.035f ? p.y : -0.5f) : p.y; }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		const v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), BOTTOM(p) - p.y);
	}
}
