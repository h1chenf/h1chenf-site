// 洞里的干地·水退干的：从前这儿是一片浅浅的水洼，大的小的一洼叠着一洼，每一洼的边上结着一圈石头坎；水早退了，剩下空的坎和洼底裂开的硬泥壳。
// 从后往前一洼一洼低下去：后头几洼高的，当中三大洼叫脚踩平了，坎只剩一两指高；前头落得陡，大的一米多宽，小的一只碗大，挤在大的边上。
// 有几洼的坎断了，缺着口。前沿不是一条线，最前头几洼探出去，底下掏空。四米一截，左右接得上。
#include "core.hpp"
static const box BOX = {{-2.14f, -1.00f, -1.32f}, {2.14f, 0.62f, 1.82f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.22f
#include "cave_scan.hpp"
static inline float ring_(float x, float f, float z, int s) { const float r = f * 0.6366f, a = 1.5707963f * x; return gn(V(std::cos(a) * r, z * f + s * 2.7f, std::sin(a) * r), s); }
static float bed(v3 p) { return p.y + 0.030f * p.x + 0.03f * gn(p * 0.7f, 71) + 0.010f * gn(p * 2.3f, 72); }
static inline float walk(float x) { return 0.0f; }
// ---------------- 一洼一洼 ----------------
struct pool { float x, z, rx, rz, y, lip; };                                        // 正中在哪、左右前后多宽、洼底多高、坎比洼底高多少。左右四米一轮回
static const pool POOL[] = {
	{-1.35f, -0.02f, 0.98f, 0.66f,  0.000f, 0.014f}, { 0.12f,  0.06f, 0.92f, 0.70f, -0.012f, 0.016f}, { 1.42f, -0.06f, 0.84f, 0.64f,  0.004f, 0.013f},          // 人走的
	{-0.60f,  0.56f, 0.56f, 0.36f, -0.075f, 0.036f}, { 0.98f,  0.58f, 0.50f, 0.30f, -0.058f, 0.030f}, {-1.86f,  0.60f, 0.42f, 0.30f, -0.095f, 0.034f},
	{-1.16f,  0.88f, 0.62f, 0.33f, -0.180f, 0.046f}, { 0.24f,  0.94f, 0.74f, 0.36f, -0.150f, 0.042f}, { 1.34f,  0.96f, 0.44f, 0.30f, -0.200f, 0.044f}, {-0.44f,  1.06f, 0.21f, 0.17f, -0.215f, 0.026f},
	{-1.70f,  1.18f, 0.46f, 0.30f, -0.300f, 0.048f}, {-0.74f,  1.30f, 0.54f, 0.27f, -0.340f, 0.050f}, { 0.66f,  1.30f, 0.38f, 0.25f, -0.290f, 0.042f}, { 1.66f,  1.34f, 0.44f, 0.25f, -0.370f, 0.046f}, { 0.10f,  1.42f, 0.27f, 0.20f, -0.400f, 0.030f},
	{-1.24f,  1.52f, 0.44f, 0.21f, -0.480f, 0.040f}, { 1.04f,  1.54f, 0.50f, 0.22f, -0.510f, 0.044f},
	{-1.58f, -0.92f, 0.62f, 0.30f,  0.080f, 0.034f}, {-0.26f, -1.00f, 0.84f, 0.36f,  0.064f, 0.040f}, { 1.02f, -0.94f, 0.52f, 0.33f,  0.105f, 0.034f}, { 1.86f, -1.00f, 0.38f, 0.34f,  0.052f, 0.030f},
	{-0.92f, -1.16f, 0.46f, 0.25f,  0.180f, 0.040f}, { 0.50f, -1.18f, 0.40f, 0.24f,  0.200f, 0.036f},
	{-0.06f,  0.70f, 0.150f, 0.115f, -0.050f, 0.022f}, { 0.40f,  0.63f, 0.115f, 0.090f, -0.095f, 0.018f}, {-1.27f,  0.62f, 0.140f, 0.110f, -0.048f, 0.020f}, { 1.40f,  0.67f, 0.120f, 0.095f, -0.110f, 0.018f},          // 一只碗大的，挤在大的边上
	{ 0.86f,  1.14f, 0.130f, 0.105f, -0.205f, 0.020f}, {-1.44f,  1.18f, 0.120f, 0.095f, -0.250f, 0.018f}, {-0.66f, -0.70f, 0.180f, 0.130f,  0.030f, 0.020f}, { 0.46f, -0.68f, 0.140f, 0.100f,  0.026f, 0.018f},
};
static const int POOLS = sizeof(POOL) / sizeof(POOL[0]);
static inline float wrap(float dx) { return dx - 4.0f * std::floor(dx / 4.0f + 0.5f); }
// 离第 k 洼的边多远：里头是负的。边不是圆的：鼓出来几段，碰头的地方往里收
static inline float inside(float x, float z, int k) {
	const pool& o = POOL[k]; const float ex = wrap(x - o.x), ez = z - o.z, small_ = std::fmin(o.rx, o.rz), ux = ex / o.rx, uz = ez / o.rz, r = std::sqrt(ux * ux + uz * uz);
	if (r > 1.6f) return (r - 1.3f) * small_;
	const float a = std::atan2(uz, ux), ca = std::cos(a), sa = std::sin(a), n = 3.0f + std::floor(5.0f * rnd1(k, 141) + 3.0f * sat(small_ - 0.2f)), w = a * n / 6.2831853f + 0.55f * gn(V(ca * 1.2f, k * 1.7f, sa * 1.2f), 142), f = w - std::floor(w);
	const float bulge = 0.13f * (std::sqrt(std::fmax(0.0f, 1.0f - sqr(2.0f * f - 1.0f) * 0.96f)) - 0.7f) + 0.16f * gn(V(ca * 1.5f, k * 1.7f, sa * 1.5f), 143) + 0.05f * gn(V(ca * 5.0f, k * 1.7f, sa * 5.0f), 144);
	return (r - 1.0f - bulge) * small_ * mix(1.0f, std::sqrt(sqr(ca * o.rz / small_) + sqr(sa * o.rx / small_)), 0.0f);
}
static inline float base_y(float x, float z) {                                        // 洼和洼当中露出来的底子：一片往前斜下去的老石头
	const float u = z + 0.10f * ring_(x, 1.0f, 0.3f, 145) + 0.03f * ring_(x, 4.0f, z, 146);
	return -0.034f + 0.42f * std::fmax(-0.62f - u, 0.0f) - 0.50f * std::fmax(u - 0.50f, 0.0f) - 0.9f * sqr(std::fmax(u - 1.25f, 0.0f)) + 0.012f * ring_(x, 5.0f, 2.0f * z, 147);
}
static float ledge(v3 p) {
	float d = (p.y - base_y(p.x, p.z)) * 0.85f;
	for (int k = 0; k < POOLS; k++) {
		const pool& o = POOL[k];
		if (std::fabs(p.z - o.z) > 1.5f * o.rz + 0.10f || std::fabs(wrap(p.x - o.x)) > 1.5f * o.rx + 0.10f) continue;
		const float under = o.y + o.lip - p.y; if (under < -0.12f) continue;
		const float e = inside(p.x, p.z, k) + 0.30f * clampf(under, 0.0f, 0.16f) + 0.012f * gn(V(p.x * 16.0f + 2.0f * gn(V(p.x * 2.0f, p.y * 3.0f, k * 1.0f), 56), p.y * 3.0f, p.z * 16.0f), 55) * step01(0.0f, 0.03f, under);          // 底下往里收；脸上水淌出来的一绺一绺
		if (e > 0.12f) continue;
		const bool path = k < 3; const float in = -e, wide = 0.012f + 0.55f * o.lip;
		const float ang = std::atan2(p.z - o.z, wrap(p.x - o.x)), gap = path ? 0.0f : step01(0.16f, 0.24f, gn(V(std::cos(ang) * 1.1f, k * 2.3f, std::sin(ang) * 1.1f), 148));                    // 断了的口子
		const float high = o.lip * (1.0f - 0.9f * gap) * (0.75f + 0.55f * (0.5f + gn(p * V(6.0f, 0.1f, 6.0f), 149)));
		const float floor_ = o.y + 0.005f * gn(V(p.x * 3.0f, 0.4f, p.z * 3.0f), 46) + 0.002f * gn(V(p.x * 11.0f, 0.4f, p.z * 11.0f), 47), top = floor_ + high * (in < wide ? 1.0f : std::exp(-sqr((in - wide) / (0.9f * wide + 0.010f))));
		d = std::fmin(d, smax(e * 0.80f, (p.y - top) * 0.88f, 0.008f));
	}
	return smax(d, (p.z - 1.60f - 0.16f * ring_(p.x, 1.1f, 0.2f, 48) - 0.05f * facets(p * V(1, 0.8f, 1), 0.24f, 49) - 0.03f * strata(p.y, p, 0.09f, 50, 0.7f) + 0.55f * std::fmax(-0.55f - p.y, 0.0f)) * 0.8f, 0.012f);
}
static inline float worn_(v3 p) { return step01(0.52f, 0.20f, std::fabs(p.z + 0.06f * ring_(p.x, 0.8f, 0.4f, 45))); }
// 后沿：没塌完的几层老石头，断成一段一段，一段高一段矮，段和段之间是断茬；当中矮下去一截，水就是从那儿漫过来的。两头都落到一拃高，旁边接哪一块都不露切面
struct rest_ { float x0, x1, h, z, tilt; };                                          // 从哪儿到哪儿、多高、前脸在哪、顶上斜多少
static const rest_ REST[] = {{-9.0f, 9.0f, 0.17f, -1.06f, 0.0f}, {-1.66f, -1.02f, 0.34f, -0.99f, 0.10f}, {-1.14f, -0.32f, 0.55f, -1.03f, -0.05f}, {-0.42f, 0.06f, 0.36f, -1.07f, -0.14f}, {0.72f, 1.26f, 0.34f, -1.01f, 0.09f}, {1.16f, 1.64f, 0.25f, -1.07f, -0.06f},
	{-9.0f, 9.0f, 0.11f, -0.94f, 0.0f}, {-1.38f, -0.46f, 0.25f, -0.82f, -0.05f}, {0.56f, 1.08f, 0.20f, -0.86f, 0.05f}};
static float rear(v3 p) {
	if (p.z > -0.35f) return 9.0f;
	const float st = strata(p.y + 0.05f * p.x, p, 0.075f, 74, 0.7f), fc = facets(p * V(1, 0.8f, 1), 0.28f, 75), sm = facets(p * V(1, 0.7f, 1), 0.11f, 76), wave = 0.10f * ring_(p.x, 0.8f, 0.6f, 58);
	float d = 9.0f;
	for (const rest_& r : REST) {
		if (p.y > r.h + 0.4f) continue;
		const float side = r.x1 > 5.0f ? -9.0f : std::fmax(r.x0 - p.x + 0.16f * (p.z + 1.1f), p.x - r.x1 + 0.12f * (p.z + 1.1f)) + 0.055f * fc + 0.022f * sm + 0.03f * st;          // 断头斜着，不是一刀切的
		const float top = p.y - r.h - (r.x1 > 5.0f ? 0.0f : r.tilt * (p.x - 0.5f * (r.x0 + r.x1))) + 0.03f * fc * (r.x1 > 5.0f ? 0.5f : 1.0f) - 0.012f * gn(V(p.x * 2.4f, r.h * 9.0f, p.z * 2.0f), 77);
		d = std::fmin(d, smax(smax(side * 0.85f, (p.z - r.z - 0.7f * wave + 0.035f * fc + 0.02f * sm + 0.025f * st) * 0.85f, 0.012f), top * 0.9f, 0.010f));
	}
	return d;
}
static float land(v3 p) {
	float d = std::fmin(ledge(p), rear(p));
	if (p.y < 0.45f) d = std::fmin(d, scree(p, 0.030f, 313, [](float x, float z) { return std::fabs(x) > 1.92f ? 0.0f : 0.40f * step01(-0.55f, -0.75f, z) + 0.22f * step01(0.50f, 0.70f, z) * step01(1.55f, 1.35f, z); }, [](float x, float z) { float y = base_y(x, z); for (int k = 0; k < POOLS; k++) if (inside(x, z, k) < -0.02f) y = std::fmax(y, POOL[k].y); return y; }));
	return d;
}
#define FALLS {{-1.00f, 0.34f, -0.90f}, {0.20f, 0.12f, 0.15f}, 0.4f, 0.16f, 0.20f, 41, 0.014f}, {{0.94f, 0.30f, -0.94f}, {0.17f, 0.10f, 0.13f}, -0.5f, 0.10f, -0.18f, 42, 0.012f}, {{0.42f, -0.10f, 0.98f}, {0.12f, 0.07f, 0.09f}, 0.8f, 0.14f, 0.12f, 43, 0.010f}, {{-1.62f, -0.24f, 1.12f}, {0.13f, 0.08f, 0.10f}, 0.2f, -0.10f, 0.22f, 44, 0.012f}
#define EDGY(p) (step01(0.03f, 0.10f, std::fabs(p.y)) + 0.25f)
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.55f, 0.70f, 6.0f, 2.1f, 4.4f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_2", 0.18f, 0.85f, 5.0f, 2.1f, 0.3f, 0.8f, 0.5f); return c; }
#define WORN(p) worn_(p)
static float grit(v3 p) { return 0.45f; }
#include "cavefloor.hpp"
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, 0.10f, -0.42f)), -1.20f, 0.05f, 0.6f, 151}};
static const seam SEAM[] = {{-9.0f, 0.012f, 0.014f, 171}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.10f + 0.35f * gn(p * V(1.6f, 1.0f, 1.6f), 222)); }
static float polish(v3 p) { return 0.5f * worn_(p); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 1.0f;
static const float PITS = 0.15f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
