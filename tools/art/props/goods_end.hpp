// 包在每件家什 .cpp 的最后：kernels.hpp 原样，只在建网格、看大形的时候让 body() 照原来的形状算（见 goods.hpp 的 EXACT）。
#pragma once
#define grid grid_
#define settle settle_
#define look look_
#include "kernels.hpp"
#undef grid
#undef settle
#undef look
extern "C" void grid(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) { EXACT = true; grid_(ox, oy, oz, h, nx, ny, nz, out); EXACT = false; }
#ifdef THIN_PARTS
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) { hit h0; build(BOX.lo, h0); NO_THIN = true; grid(ox, oy, oz, h, nx, ny, nz, out); NO_THIN = false; }       // 建粗的那截，细的不算（wisp.hpp）
#endif
extern "C" void settle(int n, float* p, float* nrm, float e, int rounds) { EXACT = true; settle_(n, p, nrm, e, rounds); EXACT = false; }
extern "C" void look(int w, int h, float cx, float cy, float cz, float view, float turn, float tilt, int fine, int samples, float* out) { EXACT = !fine; look_(w, h, cx, cy, cz, view, turn, tilt, fine, samples, out); EXACT = false; }
extern "C" void whereis(int n, const float* p, float* out) { for (int i = 0; i < n; i++) { hit h; build(V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]), h); float* o = out + i * 8; o[0] = h.d; o[1] = h.mat; o[2] = h.id; o[3] = h.t; o[4] = h.a; o[5] = h.b; o[6] = h.worn; o[7] = h.wet; } }       // 查一点是哪块料、落在那块料的哪儿
