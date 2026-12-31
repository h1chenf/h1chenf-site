// 泥路（安静的那种）共用的尾巴，跟 pave.hpp 一个道理：四米一截，两头收在 zc_dirt_rut 那个断面上，一截一个样。
// 用它的 .cpp 先写好 way.hpp、dirt.hpp 要的那几样（BOX、VAR、CELL、DIRT、S[]、BLOCK[]、NB、dig、cut、extra、MUD_*），再加：
//   TOPS         BLOCK 里头几块是人踩的
// 想改哪样就先 #define：WORN(p) 脚磨得多厉害，BOTTOM(p) 埋在底下多深的不要，OTHER_SKIN 是 extra 自己的细处和颜色（kind 2 的泥、kind 4 的石头不用管），OTHER_WALK 是它们算不算走的面
// 滑下来的泥团：前头 `static float fallen_mud(v3 p);`，extra 里照 CLODS(p, d, k) 收一下
#pragma once
#include "way.hpp"
#include "dirt.hpp"
#ifndef WORN
#define WORN(p) bell((p).z - 0.05f, 0.24f)
#endif
#ifndef TOPS
#define TOPS 0
#endif
#ifndef BOTTOM
#define BOTTOM(p) (-0.25f - 0.154f * ((p).z + 1.1f))
#endif
#ifndef OTHER_WALK
#define OTHER_WALK(p) -0.5f
#endif
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return WORN(p); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#ifndef OTHER_SKIN
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#endif
#include "dirtskin.hpp"
#define POND_ENDS(x) ((x) < 0.03f || (x) > LEN - 0.03f)
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < TOPS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : AT.kind >= 4 ? OTHER_WALK(p) : p.y - ramp(p.x) - mud_top(p); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		const v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) + BOTTOM(p) - p.y);
	}
}
