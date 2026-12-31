// 井壁·往旁边开了条道的一截：右边墙脚凿穿了，从木台子上一步跨进去，一直走到隔壁的洞里。净高两米四，前后一米六。
// 上沿是一层硬石头平平压着，不是拱；下沿比台子高半步，叫脚踩出一道凹。道里头也是一下一下凿的。出口那头是石头自己崩开的，一层长一层短。
// 右边不放实心断面，接隔壁的洞：道的地面走到 x 5.4，顶上那两层石头伸到 5.3，给洞顶搭上来。
#include "core.hpp"
static const box BOX = {{-4.20f, -0.16f, -3.30f}, {5.60f, 5.80f, 1.95f}};
#define OFF 5.0f
#define LIFTS 0.0f, 0.88f, 1.70f, 2.66f, 3.60f, 4.58f
#define BEDS {0.96f, false, 0.28f, 0.10f, 0.16f, 0.12f, 0.10f, 0.0f}, {1.04f, true, 0.00f, 0.22f, 0.0f, 0.02f, 0.10f, 0.0f}, {2.74f, false, 0.16f, 0.40f, -0.24f, 0.10f, 0.10f, 0.0f}, {2.82f, true, -0.04f, 0.26f, 0.0f, -0.02f, 0.20f, 0.0f}, \
	{3.36f, false, 0.34f, -0.18f, 0.10f, 0.34f, -0.08f, 0.0f}, {3.43f, true, -0.02f, 0.24f, 0.0f, 0.02f, 0.26f, 0.0f}, {4.52f, false, 0.12f, 0.34f, 0.30f, 0.16f, 0.26f, -0.22f}, {9.0f, false, 0.30f, -0.08f, 0.0f, 0.28f, 0.06f, 0.0f}
#define WIDE(y, side) (side < 0 ? 0.26f * step01(2.70f, 2.78f, y) * step01(4.10f, 3.50f, y) : 0.0f)
#define CRACKS {norm(V(0.90f, -0.30f, 0.2f)), -2.30f, 0.06f, 0.9f, 161}, {norm(V(0.93f, 0.30f, 0.1f)), 3.74f, 0.05f, 0.8f, 162}
static float past(v3 p, float b, int i);
#define KEEP(p, b, i) past(p, b, i)
#define ENDS(p) std::fmax(-4.06f - p.x, p.x - 5.44f) + 0.05f * gn(V(p.y * 1.3f, 0.2f, p.z), 361)
static float in_lane(v3 p);
#define GROWN(p) in_lane(p)
#define GROWN_GRIT 0.75f
#define OWN_INNER
#include "well.hpp"
// 出口那头每一层断在哪；断面往里斜着，朝着镜头
static const float CUT[] = {99.0f, 4.62f, 4.40f, 4.66f, 4.44f, 4.84f, 4.42f, 4.60f, 5.34f, 99.0f}, LEAN[] = {0, 0.10f, 0, -0.18f, 0, 0.30f, 0, -0.34f, 0.10f, 0};
static float past(v3 p, float b, int i) {
	if (i <= 0 || i >= BED_N - 1) return -9.0f;
	const float jag = 0.12f * facets(p * V(0.6f, 1, 1), 0.70f, 391) + 0.05f * gn(V(i * 3.1f, p.z * 1.9f, 0.7f), 392) + 0.018f * facets(p, 0.24f, 393);
	return (p.x - CUT[i] + 0.40f * (p.z + 0.2f) + LEAN[i] * (b - bed_mid(i)) + jag) / std::sqrt(1.0f + sqr(0.40f) + sqr(LEAN[i]));
}
// 脚下：门槛最高，当中踩凹了；往里高高低低，靠墙脚积着点碎石
static inline float lane_lo(float x, float z) {
	return 0.150f + 0.060f * bell(x - 2.16f, 0.26f) - 0.095f * bell(z - 0.06f - 0.05f * std::sin(1.7f * x), 0.36f) * step01(4.2f, 2.4f, x) + 0.022f * gn(V(x * 1.3f, 0.3f, z * 1.5f), 502) + 0.014f * facets(V(x, 0.2f, z), 0.60f, 503) + 0.10f * step01(-0.62f, -1.02f, z);
}
static inline float lane_hi(v3 p) { return 2.82f + 0.035f * facets(V(p.x, 0.2f, p.z), 0.75f, 504) + 0.10f * step01(0.75f, 1.25f, p.z) - bed(p); }          // 离顶上那层硬石头的底面还有多远：底面就是层面，平的
static float lane_(v3 p) {                                                           // 在道里头多深（正的是空的）
	const float back = 1.06f + 0.10f * gn(V(p.x * 0.8f, p.y * 0.7f, 0.4f), 505) + 0.10f * step01(3.6f, 4.6f, p.x);
	return -smax(smax(lane_lo(p.x, p.z) - p.y, -p.z - back, 0.10f), std::fmax(-lane_hi(p), 1.10f - p.x), 0.05f);
}
static spot inner(v3 p) {
	spot q = shaft_in(p);
	if (p.x > 0.7f && p.y < 3.6f) { const float d = -lane_(p); if (d < q.d) q = {d, 6.0f + p.x, p.y}; }
	return q;
}
static float in_lane(v3 p) { return p.x < 1.75f || p.y > 3.4f ? 9.0f : std::fmin(std::fabs(p.y - lane_lo(p.x, p.z)), std::fabs(lane_hi(p))); }          // 顶和脚下不是凿出来的面
