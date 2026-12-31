// 路前头的地：从路沿底下一直铺到画面底下。镜头差不多平着看过来，画面底下那两成全是它，空着就是一条死黑。
// 一块左右 8 米、往镜头这边铺到 10 米出头；两头的断面都一样（lie），哪块挨哪块都接得上。原点在路中线走的面上，左头 x = 0。
// 先照 LAND 捏出一张高低图，再下一场雨：雨点顺着坡往下淌，陡的地方冲出沟，平的地方淤一层细泥。沟和淤泥在哪儿，上色时照着来。
// 用它的 .cpp 按这个顺序写：
//   VAR、VERGE_TOP
//   #include "verge.hpp"，然后写线和点的表（trail）
//   float LAND(x, z, y)               这儿的地有多高；y 是没动过手脚的地
//   float WATER(x, z)                 自己定的水面有多高（沟、塘），没有就 -9；低洼的地方自己会积水，不用写
//   void STONES(std::vector<block>&)  石头一块一块放进去；set_on(x, z) 是地面多高
//   float SPARED(x, z)                哪儿雨少冲一点（0 不冲）
//   mixes TILT(x, z)                  哪儿多一点草皮、碎石、枯叶（都是往上加的数，0 = 照地势自己来）
//   float extra(v3 p, int* k)、extra_skin、extra_paint
//   #include "verge_skin.hpp"
#pragma once
#ifndef FLOOR_Y
#define FLOOR_Y -1.30f
#endif
#include "core.hpp"
#include "block.hpp"
#ifndef VERGE_LEN                                                    // 小块的（路沿底下水边上那几件，brink.hpp）自己写多大、底子在哪、两头要不要接
#define VERGE_LEN 8.0f
#define VERGE_BOX {{-0.05f, -1.34f, 0.92f}, {VERGE_LEN + 0.05f, VERGE_TOP, 10.34f}}
#endif
static const float LEN = VERGE_LEN;
static const box BOX = VERGE_BOX;
#include "erode.hpp"
#include <initializer_list>
#include <mutex>
#ifndef CELL
#define CELL 0.0105f
#endif

struct mixes { float sod, grit, litter, bar = 0; };                   // bar = 水里淤出来的泥埂：细，平，没有石子
static float LAND(float x, float z, float y);
static float WATER(float x, float z);
static float SPARED(float x, float z);
static mixes TILT(float x, float z);
static void STONES(std::vector<block>& q);
static float extra(v3 p, int* k);

// 没动过手脚的地：贴着路沿 -0.60，往镜头这边慢慢低下去；左右一样，所以两头都接得上
#ifdef VERGE_ALONE
static inline float lie(float) { return VERGE_ALONE; }                  // 单独一块，不用跟谁接：底子是平的，压在水底下
static inline float loose(float) { return 1.0f; }
#else
static inline float lie(float z) {
	static const float K[][2] = {{0.80f, -0.590f}, {1.5f, -0.628f}, {2.4f, -0.690f}, {4.0f, -0.742f}, {6.0f, -0.782f}, {8.0f, -0.818f}, {10.5f, -0.868f}};
	int i = 0; while (i < 5 && z > K[i + 1][0]) i++;
	return mix(K[i][1], K[i + 1][1], (z - K[i][0]) / (K[i + 1][0] - K[i][0])) + 0.020f * gn(V(0.3f, 0.5f, z * 0.8f), 2001) + 0.008f * gn(V(0.3f, 0.5f, z * 2.6f), 2002);
}
static inline float loose(float x) { return step01(0.06f, 1.0f, x) * step01(LEN - 0.06f, LEN - 1.0f, x); }          // 离两头远了才许动
#endif

// 一条弯弯的线：给几个点，当中自己顺成弯。y 里可以带一个数，也跟着顺出来
struct trail {
	std::vector<v3> q; std::vector<float> s;
	trail(std::initializer_list<v3> c) {
		std::vector<v3> p(c); const int n = (int)p.size(), K = 10;
		for (int i = 0; i + 1 < n; i++) {
			const v3 a = p[std::max(i - 1, 0)], b = p[i], d = p[i + 1], e = p[std::min(i + 2, n - 1)];
			for (int k = 0; k < K; k++) { const float t = k / (float)K, t2 = t * t, t3 = t2 * t; q.push_back((b * 2.0f + (d - a) * t + (a * 2.0f - b * 5.0f + d * 4.0f - e) * t2 + (b * 3.0f - a - d * 3.0f + e) * t3) * 0.5f); }
		}
		q.push_back(p[n - 1]); s.assign(1, 0.0f);
		for (size_t i = 1; i < q.size(); i++) s.push_back(s.back() + std::hypot(q[i].x - q[i - 1].x, q[i].z - q[i - 1].z));
	}
	// 离线多远，朝镜头走的时候右手边是正的；along 顺着走了多远；val 那儿带的数
	float at(float x, float z, float* along = nullptr, float* val = nullptr) const {
		float best = 1e9f, side = 1.0f, S = 0, Y = 0;
		for (size_t i = 0; i + 1 < q.size(); i++) {
			const float dx = q[i + 1].x - q[i].x, dz = q[i + 1].z - q[i].z, l2 = dx * dx + dz * dz, ox = x - q[i].x, oz = z - q[i].z, t = sat((ox * dx + oz * dz) / l2);
			const float ex = ox - dx * t, ez = oz - dz * t, d2 = ex * ex + ez * ez;
			if (d2 < best) { best = d2; side = dz * ex - dx * ez >= 0 ? 1.0f : -1.0f; S = mix(s[i], s[i + 1], t); Y = mix(q[i].y, q[i + 1].y, t); }
		}
		if (along) *along = S;
		if (val) *val = Y;
		return side * std::sqrt(best);
	}
	v3 pos(float a) const { size_t i = 0; while (i + 2 < q.size() && s[i + 1] < a) i++; const float t = sat((a - s[i]) / (s[i + 1] - s[i])); return mix(q[i], q[i + 1], t); }
	float yaw(float a) const { const v3 b = pos(a + 0.12f), c = pos(a - 0.12f); return std::atan2(b.z - c.z, b.x - c.x); }                       // 顺着线的方向，给石头的 yaw 用（石头的长边跟着线走）
	float end() const { return s.back(); }
};

// ---------------- 高低图和那场雨 ----------------
struct plain {
	float x0 = 0, z0 = 0, h = 0.010f; int nx = 0, nz = 0;
	std::vector<float> y, k, run, silt, low;
	inline float at(const std::vector<float>& f, float x, float z) const {
		const float u = clampf((x - x0) / h, 0.0f, nx - 1.001f), w = clampf((z - z0) / h, 0.0f, nz - 1.001f); const int i = (int)u, j = (int)w; const float a = u - i, b = w - j;
		const float* q = &f[(size_t)j * nx + i];
		return mix(mix(q[0], q[1], a), mix(q[nx], q[nx + 1], a), b);
	}
};
#ifndef LIE
#define LIE(x, z) lie(z)                                              // 两头收在哪个断面上；路里头那半边自己写（inner.hpp）
#endif
static plain MAP;
static std::once_flag MAP_ONCE;
static void blur(std::vector<float>& f, int nx, int nz, int r) {                          // 揉平：左右、前后各抹一遍，抹两回
	std::vector<float> t(f.size());
	for (int pass = 0; pass < 2; pass++) {
		#pragma omp parallel for schedule(static)
		for (int j = 0; j < nz; j++) { double a = 0; auto c = [&](int i) { return f[(size_t)j * nx + std::min(std::max(i, 0), nx - 1)]; }; for (int i = -r; i <= r; i++) a += c(i); for (int i = 0; i < nx; i++) { t[(size_t)j * nx + i] = (float)(a / (2 * r + 1)); a += c(i + r + 1) - c(i - r); } }
		#pragma omp parallel for schedule(static)
		for (int i = 0; i < nx; i++) { double a = 0; auto c = [&](int j) { return t[(size_t)std::min(std::max(j, 0), nz - 1) * nx + i]; }; for (int j = -r; j <= r; j++) a += c(j); for (int j = 0; j < nz; j++) { f[(size_t)j * nx + i] = (float)(a / (2 * r + 1)); a += c(j + r + 1) - c(j - r); } }
	}
}
#ifndef VERGE_DROPS
#define VERGE_DROPS 170000
#endif
static void grow() {
	plain& M = MAP;
	M.x0 = BOX.lo.x - 0.05f; M.z0 = BOX.lo.z - 0.05f; M.nx = (int)((BOX.hi.x + 0.05f - M.x0) / M.h) + 1; M.nz = (int)((BOX.hi.z + 0.05f - M.z0) / M.h) + 1;
	const int nx = M.nx, nz = M.nz; const size_t n = (size_t)nx * nz;
	std::vector<float> y(n), keep(n);
	#pragma omp parallel for schedule(dynamic, 8)
	for (int j = 0; j < nz; j++) for (int i = 0; i < nx; i++) {
		const float x = M.x0 + i * M.h, z = M.z0 + j * M.h, a = LIE(x, z), w = loose(x);
		y[(size_t)j * nx + i] = w > 0 ? mix(a, LAND(x, z, a), w) : a;
		keep[(size_t)j * nx + i] = w * SPARED(x, z);
#ifdef VERGE_ALONE                                                     // 水边上的小件：水面底下雨冲不着，不许有沟。不然水低的房间里坡脚一道一道竖棱，看着像爪子
		keep[(size_t)j * nx + i] *= step01(SEA - 0.045f, SEA + 0.035f, y[(size_t)j * nx + i]);
#endif
	}
	// 雨：高低按格子算（坡 1 = 四十五度）
	std::vector<float> H(n), run(n, 0.0f), silt(n, 0.0f);
	for (size_t c = 0; c < n; c++) H[c] = y[c] / M.h;
	const int R = 4; std::vector<std::pair<int, float>> brush; float all = 0;
	for (int b = -R; b <= R; b++) for (int a = -R; a <= R; a++) { const float w = 1.0f - std::sqrt((float)(a * a + b * b)) / (R + 0.5f); if (w > 0) { brush.push_back({b * nx + a, w}); all += w; } }
	for (int q = 0; q < VERGE_DROPS; q++) {
		uint32_t s = mixh((uint32_t)q * 7919u + (uint32_t)VAR * 104729u);
		float px = R + 1 + rnd(s) * (nx - 2 * R - 3), pz = R + 1 + rnd(mixh(s + 1)) * (nz - 2 * R - 3), dx = 0, dz = 0, speed = 1, water = 1, load = 0;
		for (int t = 0; t < 70; t++) {
			const int i = (int)px, j = (int)pz; const float u = px - i, w = pz - j; const size_t c = (size_t)j * nx + i;
			const float a = H[c], b = H[c + 1], d = H[c + nx], e = H[c + nx + 1], gx = (b - a) * (1 - w) + (e - d) * w, gz = (d - a) * (1 - u) + (e - b) * u, h0 = mix(mix(a, b, u), mix(d, e, u), w);
			dx = dx * 0.30f - gx * 0.70f; dz = dz * 0.30f - gz * 0.70f; const float l = std::hypot(dx, dz); if (l < 1e-5f) break; dx /= l; dz /= l;
			const float qx = px + dx, qz = pz + dz; if (qx < R + 1 || qz < R + 1 || qx > nx - R - 3 || qz > nz - R - 3) break;
			const int i2 = (int)qx, j2 = (int)qz; const float u2 = qx - i2, w2 = qz - j2; const size_t c2 = (size_t)j2 * nx + i2;
			const float h1 = mix(mix(H[c2], H[c2 + 1], u2), mix(H[c2 + nx], H[c2 + nx + 1], u2), w2), dh = h1 - h0;
			run[c] += water;
			const float cap = std::fmax(-dh, 0.006f) * speed * water * 2.4f, k = keep[c];
			if (dh > 0 || load > cap) {
				const float drop = dh > 0 ? std::fmin(dh, load) : (load - cap) * 0.25f; load -= drop;
				H[c] += drop * (1 - u) * (1 - w); H[c + 1] += drop * u * (1 - w); H[c + nx] += drop * (1 - u) * w; H[c + nx + 1] += drop * u * w; silt[c] += drop;
			} else {
				const float bite = std::fmin((cap - load) * 0.13f, -dh) * k;
				for (auto& f : brush) H[c + f.first] -= bite * f.second / all;
				load += bite; silt[c] -= bite * 0.5f;
			}
			speed = std::sqrt(std::fmax(speed * speed - dh * 3.0f, 0.02f)); water *= 0.985f; px = qx; pz = qz;
		}
	}
	for (size_t c = 0; c < n; c++) y[c] = H[c] * M.h;
	M.low = y; blur(M.low, nx, nz, 11);
	for (size_t c = 0; c < n; c++) M.low[c] -= y[c];                                          // 正的 = 比四周低
	blur(run, nx, nz, 1); blur(silt, nx, nz, 2);
	float top = 0; std::vector<float> f(run); std::nth_element(f.begin(), f.begin() + (size_t)(n * 0.985), f.end()); top = f[(size_t)(n * 0.985)];
	for (size_t c = 0; c < n; c++) { run[c] = sat(run[c] / top); silt[c] = std::fmax(silt[c], 0.0f) * M.h; }
	M.y.swap(y); M.run.swap(run); M.silt.swap(silt);
	M.k.assign(n, 1.0f);
	#pragma omp parallel for schedule(static)
	for (int j = 1; j < nz - 1; j++) for (int i = 1; i < nx - 1; i++) { const size_t c = (size_t)j * nx + i; const float gx = (M.y[c + 1] - M.y[c - 1]) / (2 * M.h), gz = (M.y[c + nx] - M.y[c - nx]) / (2 * M.h); M.k[c] = 1.0f / std::sqrt(1.0f + gx * gx + gz * gz); }
}
static inline const plain& map_() { std::call_once(MAP_ONCE, grow); return MAP; }
static inline float set_on(float x, float z) { const plain& M = map_(); return M.at(M.y, x, z); }          // 这儿的地面多高
static float land(v3 p) {
	const plain& M = map_(); const float d = p.y - M.at(M.y, p.x, p.z);
	return d > 0.4f || d < -0.4f ? d * 0.6f : d * M.at(M.k, p.x, p.z);
}
// 石头按表放：半埋着的毛石。deep = 埋进去几成
static inline void drop_stone(std::vector<block>& q, float x, float z, v3 half, float yaw, float pitch, float roll, int seed, float deep, float tone = 0.8f, float rough = 1.0f, int broken = 2, float ply = 0.012f, float split = 0.0f, float dish = 0.0f) {
	q.push_back({V(x, set_on(x, z) + half.y * (1.0f - 2.0f * deep), z), half, yaw, pitch, roll, seed, rough, broken, 0.0f, tone, dish, 0.0f, ply, split});
}
#ifndef PLAN_Z
#define PLAN_Z(k) (1.0f + (k) * 9.3f)                                // 小图从上到下是前后哪一段
#endif
// 从正上头看的一张小图，先看走向：高低、水走的道、淤泥
extern "C" void plan(int nx, int nz, float* out) {
	const plain& M = map_();
	#pragma omp parallel for
	for (int j = 0; j < nz; j++) for (int i = 0; i < nx; i++) { const float x = (i + 0.5f) / nx * LEN, z = PLAN_Z((j + 0.5f) / nz); float* o = out + 4 * ((size_t)j * nx + i); o[0] = M.at(M.y, x, z); o[1] = M.at(M.run, x, z); o[2] = M.at(M.silt, x, z); const float w = WATER(x, z); o[3] = w > o[0] ? w : -9.0f; }
}
