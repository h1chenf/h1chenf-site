// 包在每件家什 .cpp 的最后：kernels.hpp 原样，只在建网格、看大形的时候让 body() 照原来的形状算（见 goods.hpp 的 EXACT）。
#pragma once
#define grid grid_
#define settle settle_
#define look look_
#include "kernels.hpp"
#undef grid
#undef settle
#undef look
#ifdef PART_ONLY                          // 这一份只建其中几样的网格（椅子），烘的时候还是照整件来，挨着的箱子照样挡光
extern "C" void grid(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) { hit h0; build(BOX.lo, h0); EXACT = NO_THIN = true; grid_(ox, oy, oz, h, nx, ny, nz, out); EXACT = NO_THIN = false; }
#else
extern "C" void grid(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) { EXACT = true; grid_(ox, oy, oz, h, nx, ny, nz, out); EXACT = false; }
#endif
#ifdef THIN_PARTS
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) { hit h0; build(BOX.lo, h0); NO_THIN = true; grid(ox, oy, oz, h, nx, ny, nz, out); NO_THIN = false; }       // 建粗的那截，细的不算（wisp.hpp）
#endif
extern "C" void settle(int n, float* p, float* nrm, float e, int rounds) { EXACT = true; settle_(n, p, nrm, e, rounds); EXACT = false; }
extern "C" void look(int w, int h, float cx, float cy, float cz, float view, float turn, float tilt, int fine, int samples, float* out) { EXACT = !fine; look_(w, h, cx, cy, cz, view, turn, tilt, fine, samples, out); EXACT = false; }
extern "C" void whereis(int n, const float* p, float* out) { for (int i = 0; i < n; i++) { hit h; build(V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]), h); float* o = out + i * 8; o[0] = h.d; o[1] = h.mat; o[2] = h.id; o[3] = h.t; o[4] = h.a; o[5] = h.b; o[6] = h.worn; o[7] = h.wet; } }       // 查一点是哪块料、落在那块料的哪儿
// 涂黑看外形：跟 look 同一只镜头，挡住天的地方是 1（black.py 用）
extern "C" void black(int w, int h, float cx, float cy, float cz, float view, float turn, float tilt, float* out) {
	EXACT = true;
	v3 fw = V(-std::sin(turn) * std::cos(tilt), -std::sin(tilt), -std::cos(turn) * std::cos(tilt)), rt = V(std::cos(turn), 0, -std::sin(turn)), up = cross(rt, fw), c = V(cx, cy, cz), eye = c - fw * (view * 0.5f / 0.17632698f), mid = (BOX.hi + BOX.lo) * 0.5f;
	const float dist = view * 0.5f / 0.17632698f, rad = len(BOX.hi - BOX.lo) * 0.5f;
	#pragma omp parallel for schedule(dynamic, 1)
	for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
		float acc = 0;
		for (int s = 0; s < 4; s++) {
			v3 d = norm(fw * dist + rt * ((x + 0.25f + 0.5f * (s & 1) - w * 0.5f) / h * view) + up * ((h * 0.5f - y - 0.25f - 0.5f * (s >> 1)) / h * view)), om = eye - mid; float b = dot(om, d), q = b * b - dot(om, om) + rad * rad; if (q <= 0) continue;
			q = std::sqrt(q); float t = march(eye, d, std::max(-b - q, 0.0f), -b + q, body, 0.0012f), tg = d.y < 0 ? (FLOOR_Y - eye.y) / d.y : -1; acc += t > 0 && (tg < 0 || t < tg) ? 0.25f : 0.0f;
		}
		out[(size_t)y * w + x] = acc;
	}
	EXACT = false;
}
#include "glow.hpp"
