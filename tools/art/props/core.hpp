// 烛城资产的底子：向量、噪声、把形状拼起来的几样小工具。
// 每件东西的形状都是一个函数：给一个点，答它离表面多远（里头是负的）。
// 网格直接照这个函数落到游戏里跑的面数；裂纹、坑、细沟不进网格，烘贴图的时候一个像素一个像素去问同一个函数。
// 单位米，y 朝上，z 朝镜头。
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#ifdef __AVX2__
#include <immintrin.h>
#endif

struct v3 { float x, y, z; };
static inline v3 V(float x, float y, float z) { return {x, y, z}; }
static inline v3 operator+(v3 a, v3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline v3 operator-(v3 a, v3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline v3 operator*(v3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static inline v3 operator*(v3 a, v3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static inline v3 operator-(v3 a) { return {-a.x, -a.y, -a.z}; }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline v3 cross(v3 a, v3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline float len(v3 a) { return std::sqrt(dot(a, a)); }
static inline v3 norm(v3 a) { float l = len(a); return l > 1e-12f ? a * (1.0f / l) : V(0, 1, 0); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float sqr(float x) { return x * x; }
static inline float sat(float x) { return clampf(x, 0.0f, 1.0f); }
static inline float mix(float a, float b, float t) { return a + (b - a) * t; }
static inline v3 mix(v3 a, v3 b, float t) { return a + (b - a) * t; }
static inline float step01(float a, float b, float x) {      // 从 a 到 b 平滑地由 0 到 1；a > b 就反着来
	float t = sat((x - a) / (b - a));
	return t * t * (3.0f - 2.0f * t);
}
static inline float bell(float x, float w) { float t = x / w; return std::exp(-t * t); }
static inline float smin(float a, float b, float k) {        // 并起来，接缝揉 k 米
	float h = std::max(k - std::fabs(a - b), 0.0f) / k;
	return std::min(a, b) - h * h * k * 0.25f;
}
static inline float smax(float a, float b, float k) { return -smin(-a, -b, k); }
static inline v3 roty(v3 p, float a) { float c = std::cos(a), s = std::sin(a); return {c * p.x + s * p.z, p.y, -s * p.x + c * p.z}; }

// ---------------- 随机数、噪声 ----------------

static inline uint32_t mixh(uint32_t h) { h ^= h >> 16; h *= 0x7feb352dU; h ^= h >> 15; h *= 0x846ca68bU; h ^= h >> 16; return h; }
static inline uint32_t hsh(int x, int y, int z, int s) { return mixh((uint32_t)x * 0x8da6b343U ^ (uint32_t)y * 0xd8163841U ^ (uint32_t)z * 0xcb1ab31fU ^ (uint32_t)s * 0x165667b1U); }
static inline float rnd(uint32_t h) { return (h & 0xffffff) * (1.0f / 16777216.0f); }
static inline float rnd1(int i, int s) { return rnd(hsh(i, 17, 5, s)); }

static inline float grad(uint32_t h, float x, float y, float z) {
	h &= 15;
	float u = h < 8 ? x : y, v = h < 4 ? y : (h == 12 || h == 14 ? x : z);
	return ((h & 1) ? -u : u) + ((h & 2) ? -v : v);
}
// 梯度噪声，-1 到 1 上下。烘图的时间一大半花在这儿：有 AVX2 就八个角一起算，一次十几纳秒，比一个角一个角算快十倍，数差不过千万分之三
#ifdef __AVX2__
static inline __m256i mixh8(__m256i h) {
	h = _mm256_xor_si256(h, _mm256_srli_epi32(h, 16)); h = _mm256_mullo_epi32(h, _mm256_set1_epi32((int)0x7feb352dU));
	h = _mm256_xor_si256(h, _mm256_srli_epi32(h, 15)); h = _mm256_mullo_epi32(h, _mm256_set1_epi32((int)0x846ca68bU));
	return _mm256_xor_si256(h, _mm256_srli_epi32(h, 16));
}
static inline float gn(v3 p, int s) {
	const float fx = std::floor(p.x), fy = std::floor(p.y), fz = std::floor(p.z);
	const uint32_t A = 0x8da6b343U, B = 0xd8163841U, C = 0xcb1ab31fU, D = 0x165667b1U, ax = (uint32_t)(int)fx * A, by = (uint32_t)(int)fy * B, cz = (uint32_t)(int)fz * C;
	const float x = p.x - fx, y = p.y - fy, z = p.z - fz;
	const float u = x * x * x * (x * (x * 6 - 15) + 10), v = y * y * y * (y * (y * 6 - 15) + 10), w = z * z * z * (z * (z * 6 - 15) + 10);
	const __m256i X = _mm256_setr_epi32((int)ax, (int)(ax + A), (int)ax, (int)(ax + A), (int)ax, (int)(ax + A), (int)ax, (int)(ax + A)), Y = _mm256_setr_epi32((int)by, (int)by, (int)(by + B), (int)(by + B), (int)by, (int)by, (int)(by + B), (int)(by + B)), Z = _mm256_setr_epi32((int)cz, (int)cz, (int)cz, (int)cz, (int)(cz + C), (int)(cz + C), (int)(cz + C), (int)(cz + C));
	const __m256i h = _mm256_and_si256(mixh8(_mm256_xor_si256(_mm256_xor_si256(X, Y), _mm256_xor_si256(Z, _mm256_set1_epi32((int)((uint32_t)s * D))))), _mm256_set1_epi32(15));
	const __m256 px = _mm256_add_ps(_mm256_set1_ps(x), _mm256_setr_ps(0, -1, 0, -1, 0, -1, 0, -1)), py = _mm256_add_ps(_mm256_set1_ps(y), _mm256_setr_ps(0, 0, -1, -1, 0, 0, -1, -1)), pz = _mm256_add_ps(_mm256_set1_ps(z), _mm256_setr_ps(0, 0, 0, 0, -1, -1, -1, -1));
	const __m256 m8 = _mm256_castsi256_ps(_mm256_cmpgt_epi32(_mm256_set1_epi32(8), h)), m4 = _mm256_castsi256_ps(_mm256_cmpgt_epi32(_mm256_set1_epi32(4), h)), mc = _mm256_castsi256_ps(_mm256_cmpeq_epi32(_mm256_and_si256(h, _mm256_set1_epi32(13)), _mm256_set1_epi32(12)));
	const __m256 a = _mm256_xor_ps(_mm256_blendv_ps(py, px, m8), _mm256_castsi256_ps(_mm256_slli_epi32(h, 31))), b = _mm256_xor_ps(_mm256_blendv_ps(_mm256_blendv_ps(pz, px, mc), py, m4), _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_srli_epi32(h, 1), 31)));
	const __m256 g = _mm256_add_ps(a, b);
	const __m128 lo = _mm256_castps256_ps128(g), hi = _mm256_extractf128_ps(g, 1);                      // z 两层
	const __m128 q = _mm_add_ps(lo, _mm_mul_ps(_mm_sub_ps(hi, lo), _mm_set1_ps(w)));                       // 先并 z：四个角 00 10 01 11
	const __m128 r = _mm_add_ps(q, _mm_mul_ps(_mm_sub_ps(_mm_movehl_ps(q, q), q), _mm_set1_ps(v)));        // 再并 y
	const float r0 = _mm_cvtss_f32(r), r1 = _mm_cvtss_f32(_mm_movehdup_ps(r));
	return r0 + (r1 - r0) * u;
}
#else
static inline float gn(v3 p, int s) {
	float fx = std::floor(p.x), fy = std::floor(p.y), fz = std::floor(p.z);
	int ix = (int)fx, iy = (int)fy, iz = (int)fz;
	float x = p.x - fx, y = p.y - fy, z = p.z - fz;
	float u = x * x * x * (x * (x * 6 - 15) + 10), v = y * y * y * (y * (y * 6 - 15) + 10), w = z * z * z * (z * (z * 6 - 15) + 10);
	float a = mix(grad(hsh(ix, iy, iz, s), x, y, z), grad(hsh(ix + 1, iy, iz, s), x - 1, y, z), u);
	float b = mix(grad(hsh(ix, iy + 1, iz, s), x, y - 1, z), grad(hsh(ix + 1, iy + 1, iz, s), x - 1, y - 1, z), u);
	float c = mix(grad(hsh(ix, iy, iz + 1, s), x, y, z - 1), grad(hsh(ix + 1, iy, iz + 1, s), x - 1, y, z - 1), u);
	float d = mix(grad(hsh(ix, iy + 1, iz + 1, s), x, y - 1, z - 1), grad(hsh(ix + 1, iy + 1, iz + 1, s), x - 1, y - 1, z - 1), u);
	return mix(mix(a, b, v), mix(c, d, v), w);
}
#endif
static inline float fbm(v3 p, int oct, int s, float gain = 0.5f) {
	float a = 1.0f, r = 0.0f, n = 0.0f;
	for (int i = 0; i < oct; i++) { r += a * gn(p, s + i * 101); n += a; a *= gain; p = p * 2.03f + V(13.7f, 7.1f, 3.3f); }
	return r / n;
}
// 一道道脊：1 在脊上
static inline float ridge(v3 p, int oct, int s) {
	float a = 1.0f, r = 0.0f, n = 0.0f;
	for (int i = 0; i < oct; i++) { float q = 1.0f - std::fabs(gn(p, s + i * 101)) * 1.6f; r += a * q * q; n += a; a *= 0.5f; p = p * 2.07f + V(5.3f, 1.7f, 9.1f); }
	return r / n;
}
// 碎块：f1、f2 是到最近两个点的远近，id 是最近那一块的号，at 是它的正中
struct cell { float f1, f2; uint32_t id; v3 at; };
#ifdef __AVX2__
// 二十七格分四趟，一趟八格
static inline cell worley(v3 p, int s, float jitter = 1.0f) {
	const int ix = (int)std::floor(p.x), iy = (int)std::floor(p.y), iz = (int)std::floor(p.z);
	const uint32_t A = 0x8da6b343U, B = 0xd8163841U, C = 0xcb1ab31fU, D = 0x165667b1U;
	alignas(32) static const int OX[32] = {-1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, 0, 0, 0, 0, 0}, OY[32] = {-1, -1, -1, 0, 0, 0, 1, 1, 1, -1, -1, -1, 0, 0, 0, 1, 1, 1, -1, -1, -1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0}, OZ[32] = {-1, -1, -1, -1, -1, -1, -1, -1, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0};
	alignas(32) float dd[32]; alignas(32) uint32_t hh[32];
	const __m256i base = _mm256_set1_epi32((int)((uint32_t)s * D)), low = _mm256_set1_epi32(0xffffff); const __m256 half = _mm256_set1_ps(0.5f), jit = _mm256_set1_ps(jitter), un = _mm256_set1_ps(1.0f / 16777216.0f);
	const __m256 rx = _mm256_set1_ps(ix + 0.5f - p.x), ry = _mm256_set1_ps(iy + 0.5f - p.y), rz = _mm256_set1_ps(iz + 0.5f - p.z);
	for (int k = 0; k < 32; k += 8) {
		const __m256i ox = _mm256_load_si256((const __m256i*)(OX + k)), oy = _mm256_load_si256((const __m256i*)(OY + k)), oz = _mm256_load_si256((const __m256i*)(OZ + k));
		const __m256i X = _mm256_mullo_epi32(_mm256_add_epi32(ox, _mm256_set1_epi32(ix)), _mm256_set1_epi32((int)A)), Y = _mm256_mullo_epi32(_mm256_add_epi32(oy, _mm256_set1_epi32(iy)), _mm256_set1_epi32((int)B)), Z = _mm256_mullo_epi32(_mm256_add_epi32(oz, _mm256_set1_epi32(iz)), _mm256_set1_epi32((int)C));
		const __m256i h = mixh8(_mm256_xor_si256(_mm256_xor_si256(X, Y), _mm256_xor_si256(Z, base))), h1 = mixh8(_mm256_add_epi32(h, _mm256_set1_epi32(1))), h2 = mixh8(_mm256_add_epi32(h, _mm256_set1_epi32(2)));
		auto off = [&](__m256i q) { return _mm256_mul_ps(_mm256_sub_ps(_mm256_mul_ps(_mm256_cvtepi32_ps(_mm256_and_si256(q, low)), un), half), jit); };
		const __m256 ex = _mm256_add_ps(_mm256_add_ps(_mm256_cvtepi32_ps(ox), rx), off(h)), ey = _mm256_add_ps(_mm256_add_ps(_mm256_cvtepi32_ps(oy), ry), off(h1)), ez = _mm256_add_ps(_mm256_add_ps(_mm256_cvtepi32_ps(oz), rz), off(h2));
		_mm256_store_ps(dd + k, _mm256_fmadd_ps(ex, ex, _mm256_fmadd_ps(ey, ey, _mm256_mul_ps(ez, ez)))); _mm256_store_si256((__m256i*)(hh + k), h);
	}
	float f1 = 9.0f, f2 = 9.0f; int w = -1;
	for (int i = 0; i < 27; i++) { const float d = dd[i]; if (d < f1) { f2 = f1; f1 = d; w = i; } else if (d < f2) f2 = d; }
	cell c{std::sqrt(f1), std::sqrt(f2), 0, p};
	if (w >= 0) { const uint32_t h = hh[w]; c.id = h; c.at = V(ix + OX[w] + 0.5f + (rnd(h) - 0.5f) * jitter, iy + OY[w] + 0.5f + (rnd(mixh(h + 1)) - 0.5f) * jitter, iz + OZ[w] + 0.5f + (rnd(mixh(h + 2)) - 0.5f) * jitter); }
	return c;
}
#else
static inline cell worley(v3 p, int s, float jitter = 1.0f) {
	int ix = (int)std::floor(p.x), iy = (int)std::floor(p.y), iz = (int)std::floor(p.z);
	cell c{9.0f, 9.0f, 0, p};
	for (int k = -1; k <= 1; k++) for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
		uint32_t h = hsh(ix + i, iy + j, iz + k, s);
		v3 q = V(ix + i + 0.5f + (rnd(h) - 0.5f) * jitter, iy + j + 0.5f + (rnd(mixh(h + 1)) - 0.5f) * jitter, iz + k + 0.5f + (rnd(mixh(h + 2)) - 0.5f) * jitter);
		v3 e = q - p;
		float d = dot(e, e);
		if (d < c.f1) { c.f2 = c.f1; c.f1 = d; c.id = h; c.at = q; } else if (d < c.f2) c.f2 = d;
	}
	c.f1 = std::sqrt(c.f1); c.f2 = std::sqrt(c.f2);
	return c;
}
#endif

// ---------------- 拼形状 ----------------

struct plane { v3 n; float d; };
// 一圈平面围出来的块：每个面都是敲开的断面，平的；k = 棱揉圆多少
static inline float hull(v3 p, const plane* q, int n, float k) {
	float r = -1e9f;
	for (int i = 0; i < n; i++) r = i ? smax(r, dot(q[i].n, p) - q[i].d, k) : dot(q[i].n, p) - q[i].d;
	return r;
}
// 同上，顺便告诉你离最近那条大棱多远（米）：掉角、磕碰只该在棱边上，不该在一片平面当中挖个方框
static inline float hull(v3 p, const plane* q, int n, float k, float* edge) {
	float r = -1e9f, m = -1e9f, m2 = -1e9f;
	for (int i = 0; i < n; i++) {
		float d = dot(q[i].n, p) - q[i].d;
		r = i ? smax(r, d, k) : d;
		if (d > m) { m2 = m; m = d; } else if (d > m2) m2 = d;
	}
	*edge = m - m2;
	return r;
}
static inline plane face(float az_deg, float up, float d) {  // 朝哪边（0 = 右，90 = 朝镜头）、往上仰多少（tan）、离轴心多远
	float a = az_deg * 0.01745329f;
	v3 n = V(std::cos(a), up, std::sin(a));
	float l = len(n);
	return {n * (1.0f / l), d / l};
}
static inline plane side(float x, float y, float z, float d) { return {norm(V(x, y, z)), d}; }      // 朝哪边、离正中多远
static inline float seg(v3 p, v3 a, v3 b, float ra, float rb, float* t_out = nullptr) {
	v3 pa = p - a, ba = b - a;
	float t = sat(dot(pa, ba) / dot(ba, ba));
	if (t_out) *t_out = t;
	return len(pa - ba * t) - mix(ra, rb, t);
}

struct box { v3 lo, hi; };
struct Paint { v3 alb; float rough, damp; };                 // 本色（线性的）、多糙、多湿

// 雨水流过多少，记在格子里（kernels.hpp 的 rain 来填）
struct flowgrid {
	v3 o; float h; int nx = 0, ny = 0, nz = 0;
	std::vector<float> a;
	float at(v3 p) const {
		if (!nx) return 0.0f;
		float x = (p.x - o.x) / h - 0.5f, y = (p.y - o.y) / h - 0.5f, z = (p.z - o.z) / h - 0.5f;
		int i = (int)std::floor(x), j = (int)std::floor(y), k = (int)std::floor(z);
		if (i < 0 || j < 0 || k < 0 || i + 1 >= nx || j + 1 >= ny || k + 1 >= nz) return 0.0f;
		float u = x - i, v = y - j, w = z - k;
		auto g = [&](int a_, int b_, int c_) { return a[((size_t)c_ * ny + b_) * nx + a_]; };
		return mix(mix(mix(g(i, j, k), g(i + 1, j, k), u), mix(g(i, j + 1, k), g(i + 1, j + 1, k), u), v),
			mix(mix(g(i, j, k + 1), g(i + 1, j, k + 1), u), mix(g(i, j + 1, k + 1), g(i + 1, j + 1, k + 1), u), v), w);
	}
};
static flowgrid FLOW;
// 烘的时候挨着的几个像素共用一次“淋不淋得着”（limestone.hpp 的 rained）：上回在哪儿问的、答多少；-1 = 还没问
static thread_local float RAINED = -1;
// 这一点的朝向往镜头这边歪几成，paint 里写。平视着看，毛糙的地露给镜头的是一坨坨朝前的小面，照不着逆光；光靠贴图里的凹凸做不出这个，整片会泛天光。
// 镜头一直正侧着，歪一点就跟真的一样；要亮的地方（水、踩光的面）别写。0 就是不歪
static thread_local float LEANING = 0;
// 同一个办法，往右歪几成：光从右后上方来，磨得滑的面稍稍朝右就亮。只给要它亮成一条的地方（脚磨出来的槽）写
static thread_local float ASLANT = 0;
static inline v3 leant(v3 n) { return LEANING > 0 || ASLANT > 0 ? norm(n + V(ASLANT, 0, LEANING)) : n; }
// 水贴着岸的那一线，朝向是从平的一点点斜到岸上去的，水又滑，逆光里会亮成一圈白边，像拿笔描的。paint 里写这一点有几成是水边上的，烘的时候凡是没放平的就弄糙。0 就是不管
static thread_local float WATERY = 0;
// 这一点别照见天：0 照常，1 完全照不见（烘进遮蔽那张图里）。水边用：先不照天，再变糙、再歪过来，中间那一两个像素就亮不起来
static thread_local float DIMMED = 0;
static thread_local v3 RAINED_AT;
static float body(v3 p);                                     // 大形，各个 .cpp 自己写
// 雨淋不淋得着：迎着雨来的方向看出去有没有东西挡着。1 敞着，0 躲在檐底下
#ifndef SHELTER
#define SHELTER 1.0f                     // 头上有东西挡着就干几成。细东西（一根节疤、一根棍）底下会晒出一道笔直的白印子，嫌假就在 include 前面把它定小
#endif
static float rained(v3 p, v3 n) {
	if (RAINED >= 0 && len(p - RAINED_AT) < 0.004f) return RAINED;
	float open = 0;
	const float sx = 0.30f * gn(p * 6.0f, 241) + 0.16f * gn(p * 21.0f, 243), sz = 0.30f * gn(p * 6.0f, 242);      // 雨是斜着飘的，淋着淋不着的边是毛的，不是一条直线
	for (int k = 0; k < 4; k++) {
		v3 d = norm(V(0.17f + 0.30f * ((k & 1) - 0.5f) + sx, 1.0f, 0.30f * ((k >> 1) - 0.5f) + sz)), o = p + n * std::fmax(0.010f, 0.006f - body(p));
		float s = 0.006f; bool hit = false;
		while (s < 0.9f) { float h = body(o + d * s); if (h < 0.0015f) { hit = true; break; } s += std::fmax(h * 0.9f, 0.007f); }
		open += hit ? 0.0f : 0.25f;
	}
	RAINED_AT = p;
	return RAINED = 1.0f - SHELTER * (1.0f - open);
}

// ---------------- 地面上常用的（ground.hpp 用） ----------------

struct slab { float x0, x1, z0, z1, thick, up, roll, pitch, sl, sr; };     // 一块石板：从哪儿到哪儿、多厚、比平地高多少、往哪边歪、左右两条缝斜多少
struct chunk { float x, y, z, hx, hy, hz, yaw, pitch, roll; };             // 掉下去的一块：在哪、半宽半高半厚、怎么歪着

// ---------------- 木头上常用的（timber.hpp 用） ----------------

struct tim { float t, a, b; };                               // 在这根木头里的位置：顺着长、横着两个方向
struct knot { float t, ang, size; };                         // 节疤：多高、朝哪边（度）、多大
struct split { float ang, t0, t1, wide, deep; int seed; };   // 干裂的长缝：朝哪边、从哪到哪、多宽、多深

// ---------------- 石头上常用的 ----------------

// 敲开的断面：一格一格各自歪着，格和格交界是一道坎。big = 一面多大（米）；返回 -1 到 1 上下
static inline float facets(v3 p, float big, int s) {
	cell c = worley(p * (1.0f / big), s, 0.95f);
	v3 t = V(rnd(mixh(c.id + 11)) - 0.5f, rnd(mixh(c.id + 12)) - 0.5f, rnd(mixh(c.id + 13)) - 0.5f) * 2.0f;
	return dot(t, p * (1.0f / big) - c.at) * 1.1f + (rnd(mixh(c.id + 14)) - 0.5f) * 0.7f;
}
// 崩出来的棱面：和上面一样是一格一格的斜面，但面和面是接着的，交界是一道棱，不是一道坎（细的地方用这个，不然像龟裂的泥）
#ifdef __AVX2__
static inline float chips(v3 p, float big, int s) {
	const v3 q = p * (1.0f / big); const float fx = std::floor(q.x), fy = std::floor(q.y), fz = std::floor(q.z);
	const uint32_t A = 0x8da6b343U, B = 0xd8163841U, C = 0xcb1ab31fU, D = 0x165667b1U;
	alignas(32) static const int OX[32] = {-1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, 0, 0, 0, 0, 0}, OY[32] = {-1, -1, -1, 0, 0, 0, 1, 1, 1, -1, -1, -1, 0, 0, 0, 1, 1, 1, -1, -1, -1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0}, OZ[32] = {-1, -1, -1, -1, -1, -1, -1, -1, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0};          // 多出来的五格重算一遍当中那格，取最小的，不碍事
	const __m256i base = _mm256_set1_epi32((int)((uint32_t)(int)fx * A)), by = _mm256_set1_epi32((int)((uint32_t)(int)fy * B)), bz = _mm256_set1_epi32((int)((uint32_t)(int)fz * C)), bs = _mm256_set1_epi32((int)((uint32_t)s * D)), low = _mm256_set1_epi32(0xffffff);
	const __m256 un = _mm256_set1_ps(1.0f / 16777216.0f), gx = _mm256_set1_ps(q.x - fx), gy = _mm256_set1_ps(q.y - fy), gz = _mm256_set1_ps(q.z - fz), wide = _mm256_set1_ps(1.6f), mid = _mm256_set1_ps(-0.8f);
	auto to01 = [&](__m256i h) { return _mm256_mul_ps(_mm256_cvtepi32_ps(_mm256_and_si256(h, low)), un); };
	auto next = [&](__m256i h, int k) { return to01(mixh8(_mm256_add_epi32(h, _mm256_set1_epi32(k)))); };
	__m256 r = _mm256_set1_ps(9.0f);
	for (int k = 0; k < 32; k += 8) {
		const __m256i ox = _mm256_load_si256((const __m256i*)(OX + k)), oy = _mm256_load_si256((const __m256i*)(OY + k)), oz = _mm256_load_si256((const __m256i*)(OZ + k));
		const __m256i X = _mm256_add_epi32(base, _mm256_mullo_epi32(ox, _mm256_set1_epi32((int)A))), Y = _mm256_add_epi32(by, _mm256_mullo_epi32(oy, _mm256_set1_epi32((int)B))), Z = _mm256_add_epi32(bz, _mm256_mullo_epi32(oz, _mm256_set1_epi32((int)C)));
		const __m256i h = mixh8(_mm256_xor_si256(_mm256_xor_si256(X, Y), _mm256_xor_si256(Z, bs)));
		const __m256 ex = _mm256_sub_ps(_mm256_sub_ps(gx, _mm256_cvtepi32_ps(ox)), to01(h)), ey = _mm256_sub_ps(_mm256_sub_ps(gy, _mm256_cvtepi32_ps(oy)), next(h, 1)), ez = _mm256_sub_ps(_mm256_sub_ps(gz, _mm256_cvtepi32_ps(oz)), next(h, 2));
		const __m256 tx = _mm256_fmadd_ps(next(h, 11), wide, mid), ty = _mm256_fmadd_ps(next(h, 12), wide, mid), tz = _mm256_fmadd_ps(next(h, 13), wide, mid);
		const __m256 k9 = _mm256_set1_ps(0.9f);                                                      // t·e + 0.9 e·e = e·(t + 0.9 e)
		__m256 v = _mm256_mul_ps(ex, _mm256_fmadd_ps(k9, ex, tx)); v = _mm256_fmadd_ps(ey, _mm256_fmadd_ps(k9, ey, ty), v); v = _mm256_fmadd_ps(ez, _mm256_fmadd_ps(k9, ez, tz), v);
		r = _mm256_min_ps(r, _mm256_fmadd_ps(next(h, 14), _mm256_set1_ps(0.35f), v));
	}
	const __m128 a = _mm_min_ps(_mm256_castps256_ps128(r), _mm256_extractf128_ps(r, 1)), b = _mm_min_ps(a, _mm_movehl_ps(a, a));
	return _mm_cvtss_f32(_mm_min_ss(b, _mm_movehdup_ps(b))) * 1.6f - 0.6f;
}
#else
static inline float chips(v3 p, float big, int s) {
	v3 q = p * (1.0f / big);
	int ix = (int)std::floor(q.x), iy = (int)std::floor(q.y), iz = (int)std::floor(q.z);
	float r = 9.0f;
	for (int k = -1; k <= 1; k++) for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
		uint32_t h = hsh(ix + i, iy + j, iz + k, s);
		v3 e = q - V(ix + i + rnd(h), iy + j + rnd(mixh(h + 1)), iz + k + rnd(mixh(h + 2)));
		v3 t = V(rnd(mixh(h + 11)) - 0.5f, rnd(mixh(h + 12)) - 0.5f, rnd(mixh(h + 13)) - 0.5f) * 1.6f;
		r = std::fmin(r, dot(t, e) + 0.9f * dot(e, e) + 0.35f * rnd(mixh(h + 14)));
	}
	return r * 1.6f - 0.6f;
}
#endif
// 岩层：一层一层厚薄不一，各自伸出来多少不一样；层和层交界是一道坎，上沿利、底下往里收。
// y 岩层里的高低，thick 平均一层多厚，run 顺着层走多远变一回；返回 -1（缩进去）到 1（伸出来）。拿它乘上几厘米加到形状上，坎是真的，逆光里每一级的沿口都亮一道
static inline float strata(float y, v3 p, float thick, int s, float run = 0.5f, float lip = 0.12f) {
	float q = y / thick;
	int i = (int)std::floor(q);
	auto edge = [&](int k) { return k + 0.70f * (rnd1(k, s) - 0.5f); };
	if (q < edge(i)) i--; else if (q >= edge(i + 1)) i++;
	float a = edge(i), b = edge(i + 1), t = (q - a) / (b - a);
	auto out = [&](int k) { return clampf(1.35f * (rnd1(k, s + 3) - 0.5f) + 1.15f * gn(V(p.x / run, k * 5.3f, p.z / run), s + 5), -1.0f, 1.0f); };
	float v = out(i), under = 0.30f;
	v -= under * sqr(sqr(1.0f - t));
	return t > 1.0f - lip ? mix(v, out(i + 1) - under, step01(1.0f - lip, 1.0f, t)) : v;
}
// 节理切出来的块：顺着岩层分层，每层里再裂成一截一截，上下层的缝错开。返回这一截的随机数（0 到 1），*seam 离最近那道缝多远（米）
static inline float blocks(v3 q, v3 big, int s, float* seam = nullptr) {
	float far = 9.0f;
	auto pick = [&](float x, float size, int salt) {
		float u = x / size;
		int i = (int)std::floor(u);
		auto edge = [&](int k) { return k + 0.62f * (rnd1(k, salt) - 0.5f); };
		if (u < edge(i)) i--; else if (u >= edge(i + 1)) i++;
		far = std::fmin(far, std::fmin(u - edge(i), edge(i + 1) - u) * size);
		return i;
	};
	int j = pick(q.y, big.y, s);
	int i = pick(q.x + big.x * 9.7f * rnd1(j, s + 1), big.x, s + 11 + (j & 1023) * 31);
	int k = pick(q.z + big.z * 9.7f * rnd1(j, s + 2), big.z, s + 17 + (j & 1023) * 37 + (i & 1023) * 41);
	if (seam) *seam = far;
	return rnd(hsh(i, j, k, s + 23));
}
// 一片石刃：立着的薄板，两面近乎平，头上斜着断开，一边高一边低
struct blade { float x, z, ang, w, t, h, lx, lz, cut, off; };       // 在哪、转多少度、半宽、半厚、多高、往哪边歪、斜口多陡（度，正 = 右边低）、斜口最高处偏哪儿
static inline float blade_d(v3 p, const blade& b, v3* local = nullptr, float* below = nullptr) {
	v3 q = roty(p - V(b.x, 0, b.z), b.ang * 0.01745329f);
	q.x -= b.lx * p.y; q.z -= b.lz * p.y;
	if (local) *local = q;
	float y = sat(p.y / b.h);
	float d = smax(std::fabs(q.x) - b.w * mix(1.10f, 0.86f, y), std::fabs(q.z) - b.t * mix(1.18f, 0.62f, y), 0.02f);
	float c = std::cos(b.cut * 0.01745329f), s = std::sin(b.cut * 0.01745329f);
	float hi = (q.x - b.off * b.w) * s + (q.y - b.h) * c;                       // 主斜口
	float lo = -(q.x - b.off * b.w) * 0.94f * (s > 0 ? 1.0f : -1.0f) + (q.y - b.h) * 0.34f;       // 高的那一边也削掉一点，成尖
	if (below) *below = -std::max(hi, lo);                                         // 离刃口多远
	return smax(d, std::max(hi, lo), 0.012f);
}

// 雨水从刃口冲下来的一簇竖沟：沟底圆、沟和沟之间是尖脊；宽窄、深浅、多长都不一样。
// u 是横着走到哪儿，s 是离刃口多远（往下），返回往里凹多少米；一簇之外是 0，平的面还是平的
struct rills { float from, to; int n; float deep, run; int seed; };
static inline float rill_d(float u, float s, const rills& r) {
	float x = (u - r.from) / (r.to - r.from) * r.n + 0.32f * gn(V(s * 3.4f, u * 5.0f, (float)r.seed), 301) + 0.10f * gn(V(s * 11.0f, u * 9.0f, (float)r.seed), 302);
	if (x <= 0 || x >= r.n) return 0.0f;
	auto edge = [&](int i) { return i <= 0 ? 0.0f : (i >= r.n ? (float)r.n : i + 0.62f * (rnd1(i, r.seed) - 0.5f)); };
	int i = (int)x;
	if (x < edge(i)) i--; else if (x >= edge(i + 1)) i++;
	float a = edge(i), b = edge(i + 1), f = sat((x - a) / (b - a));
	float big = 0.35f + 0.95f * rnd1(i, r.seed + 7), far = r.run * (0.40f + 0.95f * rnd1(i, r.seed + 13));
	float fade = 1.0f - step01(far * 0.45f, far, s);
	return r.deep * big * (b - a) * std::pow(std::fmax(std::sin(3.14159265f * f), 0.0f), 0.72f) * fade * step01(-0.10f, 0.0f, s);
}
// 转过来转过去：左右转、前后倒、左右歪（弧度），给点换到那块东西自己的坐标里
static inline v3 into(v3 p, float yaw, float pitch, float roll) {
	p = roty(p, yaw);
	float c = std::cos(pitch), s = std::sin(pitch); p = V(p.x, c * p.y + s * p.z, -s * p.y + c * p.z);
	c = std::cos(roll); s = std::sin(roll); return V(c * p.x + s * p.y, -s * p.x + c * p.y, p.z);
}
static inline float brick(v3 p, v3 r, float k) {            // 方块，棱揉圆 k
	v3 q = V(std::fabs(p.x) - r.x + k, std::fabs(p.y) - r.y + k, std::fabs(p.z) - r.z + k);
	return len(V(std::fmax(q.x, 0), std::fmax(q.y, 0), std::fmax(q.z, 0))) + std::fmin(std::fmax(q.x, std::fmax(q.y, q.z)), 0.0f) - k;
}
struct crack { v3 n; float at, wob, open; int seed; };       // 一道大裂缝：朝哪、离原点多远、多歪、开多大
struct seam { float y, tall, wide; int seed; };              // 一道缝合线：在哪一层、齿多高、多宽
// 一道黑水痕：在哪一面（1 朝镜头，-1 朝后）、横着在哪儿、多宽、从多高到多高。一块石头就那么几道，粗细长短都不一样
struct inkline { float side, x, wide, top, bot; int seed; };
static inline float ink_d(v3 p, v3 n, const inkline& k) {
	if (k.wide <= 0 || p.y > k.top + 0.05f || p.y < k.bot - 0.02f) return 0.0f;
	float t = sat((k.top - p.y) / (k.top - k.bot));                             // 0 在头上，1 在尾
	float c = k.x + 0.038f * gn(V(p.y * 2.1f, 0.5f, (float)k.seed), 401) + 0.012f * gn(V(p.y * 7.0f, 0.5f, (float)k.seed), 402);
	float w = k.wide * mix(1.25f, 0.8f, t) * (1.0f + 0.45f * gn(V(p.y * 3.0f, 3.5f, (float)k.seed), 403));
	float rag = fbm(p * V(34.0f, 8.0f, 34.0f), 3, 405, 0.6f);
	float u = std::fabs(p.x - c + 0.25f * w * rag) / w;
	// 是好几股细水并着淌的，粗细深浅各不一样，走着走着断一股
	float strand = 0.62f + 0.75f * gn(V(p.x * 46.0f + 0.5f * p.y, p.y * 1.1f, (float)k.seed), 404) + 0.45f * gn(V(p.x * 120.0f, p.y * 2.6f, (float)k.seed), 406);
	float body = step01(1.15f, 0.35f, u + 0.75f * sqr(step01(0.35f, 1.0f, t)) + 0.20f * rag);
	return sat(body * (0.45f + 0.75f * strand)) * step01(k.top + 0.05f, k.top - 0.10f, p.y + 0.06f * rag) * step01(0.05f, 0.35f, k.side * n.z);
}
// 裂开的节理：一道大致平的面，走一段断一段。返回离缝多远，how 是这一段张开几成
static inline float joint(v3 p, v3 n, float c, float wob, int s, float* how) {
	float d = dot(n, p) - c + wob * gn(p * 3.1f, s) + wob * 0.35f * gn(p * 11.0f, s + 1) + wob * 0.10f * gn(p * 37.0f, s + 2);
	*how = step01(-0.12f, 0.28f, gn(p * 1.9f + V(0, 0, (float)s), s + 3));
	return std::fabs(d);
}
// 缝合线：石灰岩里天生的锯齿缝。齿有高有矮有宽有窄，有几段几乎是平的。返回离那条线多远（带正负）
static inline float suture(float y, v3 p, float tall, float wide, int s) {
	float q = (p.x + 0.6f * p.z) / wide + 2.6f * gn(p * 7.0f, s) + 0.7f * gn(p * 31.0f, s + 9);
	int i = (int)std::floor(q);
	float f = q - i, a = rnd(hsh(i, 3, 1, s)), b = rnd(hsh(i + 1, 3, 1, s));
	float lively = step01(-0.25f, 0.35f, gn(p * 5.5f, s + 7));
	a *= a; b *= b;                                                          // 多数齿矮，偶尔一根高的
	float t = sat((f - 0.5f) * 3.2f + 0.5f);                                 // 齿是方头的，两边陡
	return y - mix(a, b, t) * tall * mix(0.12f, 1.0f, lively) - 0.30f * tall * gn(p * 19.0f, s + 5);
}
