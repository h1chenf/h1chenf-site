// core.hpp 的三样噪声换个快的算法：八个角（二十七个格子）一起算。数跟原来的一样，差在小数点后第六位。
// 每件的 .cpp 头一行写它，别写 core.hpp；没有 AVX2 的机器上自动用回原来的。
#pragma once
#include <immintrin.h>
#ifdef __AVX2__
#define gn gn_core
#define fbm fbm_core
#define worley worley_core
#endif
#include "core.hpp"
#ifdef __AVX2__
#undef gn
#undef fbm
#undef worley
static inline __m256i mixh8(__m256i h) {
	h = _mm256_xor_si256(h, _mm256_srli_epi32(h, 16)); h = _mm256_mullo_epi32(h, _mm256_set1_epi32(0x7feb352d));
	h = _mm256_xor_si256(h, _mm256_srli_epi32(h, 15)); h = _mm256_mullo_epi32(h, _mm256_set1_epi32((int)0x846ca68bU));
	return _mm256_xor_si256(h, _mm256_srli_epi32(h, 16));
}
static inline __m256 rnd8(__m256i h) { return _mm256_mul_ps(_mm256_cvtepi32_ps(_mm256_and_si256(h, _mm256_set1_epi32(0xffffff))), _mm256_set1_ps(1.0f / 16777216.0f)); }
static inline float gn(v3 p, int s) {
	const float fx = std::floor(p.x), fy = std::floor(p.y), fz = std::floor(p.z), x = p.x - fx, y = p.y - fy, z = p.z - fz;
	const uint32_t A = 0x8da6b343U, B = 0xd8163841U, C = 0xcb1ab31fU, S = (uint32_t)s * 0x165667b1U, a = (uint32_t)(int)fx * A, b = (uint32_t)(int)fy * B, c = ((uint32_t)(int)fz * C) ^ S, e = (((uint32_t)(int)fz + 1U) * C) ^ S;
	const __m256i h = mixh8(_mm256_xor_si256(_mm256_xor_si256(_mm256_setr_epi32(a, a + A, a, a + A, a, a + A, a, a + A), _mm256_setr_epi32(b, b, b + B, b + B, b, b, b + B, b + B)), _mm256_setr_epi32(c, c, c, c, e, e, e, e)));
	const __m256 X = _mm256_setr_ps(x, x - 1, x, x - 1, x, x - 1, x, x - 1), Y = _mm256_setr_ps(y, y, y - 1, y - 1, y, y, y - 1, y - 1), Z = _mm256_setr_ps(z, z, z, z, z - 1, z - 1, z - 1, z - 1);
	const __m256i n = _mm256_and_si256(h, _mm256_set1_epi32(15));
	const __m256 lt8 = _mm256_castsi256_ps(_mm256_cmpgt_epi32(_mm256_set1_epi32(8), n)), lt4 = _mm256_castsi256_ps(_mm256_cmpgt_epi32(_mm256_set1_epi32(4), n)), odd = _mm256_castsi256_ps(_mm256_cmpeq_epi32(_mm256_and_si256(n, _mm256_set1_epi32(13)), _mm256_set1_epi32(12)));
	const __m256 u = _mm256_xor_ps(_mm256_blendv_ps(Y, X, lt8), _mm256_castsi256_ps(_mm256_slli_epi32(h, 31))), v = _mm256_xor_ps(_mm256_blendv_ps(_mm256_blendv_ps(Z, X, odd), Y, lt4), _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_srli_epi32(h, 1), 31)));
	const __m256 g = _mm256_add_ps(u, v);
	const float U = x * x * x * (x * (x * 6 - 15) + 10), W = y * y * y * (y * (y * 6 - 15) + 10), Q = z * z * z * (z * (z * 6 - 15) + 10);
	__m128 l = _mm256_castps256_ps128(g); l = _mm_add_ps(l, _mm_mul_ps(_mm_set1_ps(Q), _mm_sub_ps(_mm256_extractf128_ps(g, 1), l)));
	l = _mm_add_ps(l, _mm_mul_ps(_mm_set1_ps(W), _mm_sub_ps(_mm_movehl_ps(l, l), l)));
	const float p0 = _mm_cvtss_f32(l), p1 = _mm_cvtss_f32(_mm_shuffle_ps(l, l, 1));
	return p0 + (p1 - p0) * U;
}
static inline float fbm(v3 p, int oct, int s, float gain = 0.5f) {
	float a = 1.0f, r = 0.0f, n = 0.0f;
	for (int i = 0; i < oct; i++) { r += a * gn(p, s + i * 101); n += a; a *= gain; p = p * 2.03f + V(13.7f, 7.1f, 3.3f); }
	return r / n;
}
// 身边二十七个格子里的点：离这儿多远（平方）、在哪、几号。后头五个是凑数的，放得很远
struct crowd { alignas(32) float d[32], x[32], y[32], z[32]; alignas(32) uint32_t id[32]; };
alignas(32) static const int NI[32] = {-1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, -1, 0, 1, 99, 99, 99, 99, 99}, NJ[32] = {-1, -1, -1, 0, 0, 0, 1, 1, 1, -1, -1, -1, 0, 0, 0, 1, 1, 1, -1, -1, -1, 0, 0, 0, 1, 1, 1, 99, 99, 99, 99, 99}, NK[32] = {-1, -1, -1, -1, -1, -1, -1, -1, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 99, 99, 99, 99, 99};
static inline void gather(v3 p, int s, float jit, crowd& c) {
	const int ix = (int)std::floor(p.x), iy = (int)std::floor(p.y), iz = (int)std::floor(p.z);
	const __m256i S = _mm256_set1_epi32((int)((uint32_t)s * 0x165667b1U)), A = _mm256_set1_epi32((int)0x8da6b343U), B = _mm256_set1_epi32((int)0xd8163841U), C = _mm256_set1_epi32((int)0xcb1ab31fU);
	const __m256 J = _mm256_set1_ps(jit), H = _mm256_set1_ps(0.5f), one = _mm256_set1_ps(1.0f); (void)one;
	for (int b = 0; b < 32; b += 8) {
		const __m256i i = _mm256_add_epi32(_mm256_set1_epi32(ix), _mm256_load_si256((const __m256i*)(NI + b))), j = _mm256_add_epi32(_mm256_set1_epi32(iy), _mm256_load_si256((const __m256i*)(NJ + b))), k = _mm256_add_epi32(_mm256_set1_epi32(iz), _mm256_load_si256((const __m256i*)(NK + b)));
		const __m256i h = mixh8(_mm256_xor_si256(_mm256_xor_si256(_mm256_mullo_epi32(i, A), _mm256_mullo_epi32(j, B)), _mm256_xor_si256(_mm256_mullo_epi32(k, C), S)));
		const __m256 x = _mm256_add_ps(_mm256_add_ps(_mm256_cvtepi32_ps(i), H), _mm256_mul_ps(_mm256_sub_ps(rnd8(h), H), J));
		const __m256 y = _mm256_add_ps(_mm256_add_ps(_mm256_cvtepi32_ps(j), H), _mm256_mul_ps(_mm256_sub_ps(rnd8(mixh8(_mm256_add_epi32(h, _mm256_set1_epi32(1)))), H), J));
		const __m256 z = _mm256_add_ps(_mm256_add_ps(_mm256_cvtepi32_ps(k), H), _mm256_mul_ps(_mm256_sub_ps(rnd8(mixh8(_mm256_add_epi32(h, _mm256_set1_epi32(2)))), H), J));
		const __m256 ex = _mm256_sub_ps(x, _mm256_set1_ps(p.x)), ey = _mm256_sub_ps(y, _mm256_set1_ps(p.y)), ez = _mm256_sub_ps(z, _mm256_set1_ps(p.z));
		_mm256_store_ps(c.d + b, _mm256_add_ps(_mm256_add_ps(_mm256_mul_ps(ex, ex), _mm256_mul_ps(ey, ey)), _mm256_mul_ps(ez, ez)));
		_mm256_store_ps(c.x + b, x); _mm256_store_ps(c.y + b, y); _mm256_store_ps(c.z + b, z); _mm256_store_si256((__m256i*)(c.id + b), h);
	}
}
static inline cell worley(v3 p, int s, float jitter = 1.0f) {
	crowd q; gather(p, s, jitter, q);
	cell c{81.0f, 81.0f, 0, p}; int b = 0; float f1 = 9.0f, f2 = 9.0f;
	for (int i = 0; i < 27; i++) { const float d = q.d[i]; const bool a = d < f1; f2 = a ? f1 : std::min(f2, d); b = a ? i : b; f1 = a ? d : f1; }
	c.f1 = std::sqrt(f1); c.f2 = std::sqrt(f2); c.id = q.id[b]; c.at = V(q.x[b], q.y[b], q.z[b]);
	return c;
}
#define HAVE_CROWD
#endif
