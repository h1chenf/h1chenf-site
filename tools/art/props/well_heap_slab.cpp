// 井底·乙左边那堆（板头底下的石头要垫实，空着一道口子涂黑了就是一只张嘴的兽）：石肩上整个塌下来的一大块板，两米九长，一头枕在大方石头上，底下漏着黑；断口一层一层的，当中裂了一道。
#include "core.hpp"
static const box BOX = {{-2.75f, -0.40f, -1.85f}, {2.55f, 1.75f, 1.30f}};
#define OFF 1.0f
static float slab_(v3 p);
static inline v3 slab_in(v3 p);
#define SLAB(p) slab_(p)
#define SLAB_IN(p) slab_in(p)
#define SLAB_YPR 0.22f, 0.10f, -0.33f
#define BLOCKS \
	{{-1.32f, 0.36f, -0.32f}, {0.74f, 0.52f, 0.62f},  0.30f,  0.05f, -0.10f, 41, 0.020f}, \
	{{ 0.86f, 0.15f,  0.24f}, {0.62f, 0.26f, 0.40f}, -0.30f,  0.06f,  0.10f, 42, 0.018f}, \
	{{ 1.58f, 0.18f, -0.46f}, {0.46f, 0.26f, 0.40f},  0.50f, -0.10f, -0.16f, 44, 0.018f}, \
	{{-0.20f, 0.20f, -1.10f}, {0.80f, 0.34f, 0.40f},  0.10f,  0.08f, -0.10f, 45, 0.018f}, \
	{{ 2.10f, 0.06f,  0.10f}, {0.26f, 0.14f, 0.20f}, -0.50f,  0.14f, -0.20f, 46, 0.014f}, \
	{{-2.10f, 0.02f,  0.16f}, {0.42f, 0.20f, 0.30f},  0.52f,  0.10f,  0.18f, 47, 0.016f}, \
	{{-0.42f, 0.06f,  0.66f}, {0.22f, 0.13f, 0.17f},  0.70f,  0.20f, -0.24f, 48, 0.013f}
#define HEWN {2, 0, -1.0f}, {1, 2, 1.0f}
static inline float heap(float x, float z);
#define WHERE(x, z) (step01(2.40f, 1.7f, std::fabs((x) + 0.1f)) * step01(1.10f, 0.70f, (z)) * step01(-1.65f, -1.35f, (z)) * (0.35f + 0.65f * step01(-0.12f, 0.20f, gn(V((x) * 1.3f, 0.4f, (z) * 1.3f), 66))))
#include "well_heap.hpp"
static const v3 AT = V(-0.10f, 0.74f, -0.34f);
static inline v3 slab_in(v3 p) { return into(p - AT, SLAB_YPR); }
static float slab_(v3 p) {
	if (len(p - AT) > 2.10f) return len(p - AT) - 1.85f;
	v3 q = slab_in(p); q = q + V(gn(q * 1.3f, 101), gn(q * 1.3f, 102), gn(q * 1.3f, 103)) * 0.07f;
	const float split = q.x - 0.34f - 0.22f * q.z + 0.05f * facets(q, 0.30f, 106); if (split > 0) q.y += 0.035f + 0.06f * split;          // 当中裂开，右边那半截往下沉了一点
	const float wide = 0.66f + 0.12f * gn(V(q.x * 1.2f, 0.2f, q.z > 0 ? 0.3f : 5.3f), 104) + 0.12f * facets(V(q.x, 0, q.z), 0.52f, 105) - 0.14f * step01(0.2f, 1.3f, q.x);
	const float hi = 0.235f - 0.040f * q.x + 0.034f * facets(q * V(1, 0.3f, 1), 0.60f, 107), lo = -0.245f + 0.030f * q.x + 0.07f * facets(q * V(1, 0.3f, 1), 0.48f, 108);
	const float e1 = dot(q - V(-1.34f, 0, 0), norm(V(-1.0f, 0.42f, 0.38f))) + 0.05f * facets(q, 0.26f, 112), e2 = dot(q - V(1.46f, 0, 0), norm(V(1.0f, 0.50f, -0.30f))) + 0.05f * facets(q, 0.24f, 113);
	const float side_ = std::fmax(std::fabs(q.z) - wide, std::fmax(e1, e2)) - 0.040f * strata(q.y, q, 0.130f, 109, 0.8f), top = std::fmax(q.y - hi, lo - q.y);
	const float all = smax(top, side_, 0.016f);
	return std::fmax(all, std::fmin(0.022f - std::fabs(split), all + 0.15f)) * 0.85f;          // 裂缝只裂进去十五公分，裂穿了会漏出一个亮点
}
static inline float heap(float x, float z) {
	const float r = std::hypot((x + 0.05f) / 2.25f, (z + 0.35f) / 1.30f) + 0.10f * gn(V(x * 1.1f, 0.3f, z * 1.1f), 67);
	return -0.12f + 0.20f * step01(1.02f, 0.45f, r) + 0.03f * gn(V(x * 1.9f, 0.2f, z * 1.9f), 68);
}
