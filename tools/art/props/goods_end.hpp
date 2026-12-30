// 包在每件家什 .cpp 的最后：kernels.hpp 原样，只在建网格、看大形的时候让 body() 照原来的形状算（见 goods.hpp 的 EXACT）。
#pragma once
#define grid grid_
#define settle settle_
#define look look_
#define bake bake_
#include "kernels.hpp"
#undef grid
#undef settle
#undef look
#undef bake
extern "C" void grid(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) { EXACT = true; grid_(ox, oy, oz, h, nx, ny, nz, out); EXACT = false; }
#ifdef THIN_PARTS
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) { hit h0; build(BOX.lo, h0); NO_THIN = true; grid(ox, oy, oz, h, nx, ny, nz, out); NO_THIN = false; }       // 建粗的那截，细的不算（thin.hpp）
#endif
extern "C" void settle(int n, float* p, float* nrm, float e, int rounds) { EXACT = true; settle_(n, p, nrm, e, rounds); EXACT = false; }
extern "C" void look(int w, int h, float cx, float cy, float cz, float view, float turn, float tilt, int fine, int samples, float* out) { EXACT = !fine; look_(w, h, cx, cy, cz, view, turn, tilt, fine, samples, out); EXACT = false; }
extern "C" void whereis(int n, const float* p, float* out) { for (int i = 0; i < n; i++) { hit h; build(V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]), h); float* o = out + i * 8; o[0] = h.d; o[1] = h.mat; o[2] = h.id; o[3] = h.t; o[4] = h.a; o[5] = h.b; o[6] = h.worn; o[7] = h.wet; } }       // 查一点是哪块料、落在那块料的哪儿
// 烘贴图：跟 kernels.hpp 的 bake 一样，只多一步。木纹的深浅跟着厚薄走，往里迈的步子会跨过头，停在面底下一两毫米，烘出来是一块块黑斑；
// 这里跨过去以后在里外两步之间对半找回来。
extern "C" void bake(int n, const float* p, const float* nn, float reach, float eps, int rays, float ao_reach, float* out) {
	#pragma omp parallel for schedule(dynamic, 256)
	for (int i = 0; i < n; i++) {
		v3 a = V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]), d = norm(V(nn[i * 3], nn[i * 3 + 1], nn[i * 3 + 2]));
		float t = reach, last = reach; bool hit = false;
		for (int s = 0; s < 40; s++) { float h = skin(a + d * t); if (h < eps * 0.25f) { hit = true; break; } last = t; t -= std::max(h * 0.8f, eps * 0.4f); if (t < -reach) break; }
		if (!hit) t = -clampf(body(a), -reach, reach);
		else if (last > t) { float in = t, o = last; for (int s = 0; s < 7; s++) { float m = 0.5f * (in + o); (skin(a + d * m) < 0 ? in : o) = m; } t = o; }
		v3 q = a + d * t, g = slope(skin, q, eps);
		if (dot(g, d) < 0.05f) { v3 c = g + d * (0.05f - dot(g, d)); g = norm(c); }
		float ao = open_sky(q + g * (eps + std::max(0.0f, 0.002f - body(q))), g, rays, ao_reach, mixh(i), body, 0.006f), cave, edge; relief(q, g, cave, edge);      // 坑底先抬到大形外头再看天
		float flow = FLOW.at(q + g * (FLOW.h * 0.3f));
		Paint c = paint(q, g, flow, ao, cave, edge);
		float* o = out + (size_t)i * 12;
		o[0] = t; o[1] = g.x; o[2] = g.y; o[3] = g.z; o[4] = sat(ao * mix(1.0f, 0.45f, cave)); o[5] = c.alb.x; o[6] = c.alb.y; o[7] = c.alb.z; o[8] = c.rough; o[9] = c.damp; o[10] = flow; o[11] = cave;
	}
}
