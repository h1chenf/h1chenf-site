// 洞里的干地·往下一段：四米里头降一米二。大石头当中夹着一条泥坡：洞顶塌下来的大石头把泥兜住了，泥干了，叫人踩成一道槽。
// 槽是弯的，绕着石头走：先往前头拐，过了当中那块大石头再贴回后头去。槽里踩得又硬又亮，一窝一窝都是脚印叠着脚印；陡的地方滑过，留着一道一道往下拖的印子。
// 后头的石头高过膝盖，前头的低，不挡脚。前沿的泥塌下去一块，露出底下垫着的碎石。左右两头各留半米平的。原点在左头走的面上：左头高 0，右头低 1.2。
#include "core.hpp"
#include <vector>
static const box BOX = {{-2.14f, -2.22f, -1.40f}, {2.14f, 0.98f, 1.92f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_crag.hpp"
#define OWN_TURN
#define SQUASH 0.22f
#include "cave_scan.hpp"
static inline float ring_(float x, float f, float z, int s) { const float r = f * 0.6366f, a = 1.5707963f * x; return gn(V(std::cos(a) * r, z * f + s * 2.7f, std::sin(a) * r), s); }
static float bed(v3 p) { return p.y + 0.030f * p.x + 0.03f * gn(p * 0.7f, 71) + 0.010f * gn(p * 2.3f, 72); }
static const float DOWN = 1.2f;
static inline float walk(float x) { return -DOWN * sat((x + 1.5f) / 3.0f); }               // 人的脚走的那条线
static inline float slope_(float x) { return x > -1.5f && x < 1.5f ? 1.077f : 1.0f; }
static inline float path_z(float x) { return 0.06f - 0.24f * std::sin(1.7f * x - 0.4f) * step01(2.0f, 1.2f, std::fabs(x)) + 0.05f * gn(V(x * 1.4f, 0.3f, 2.7f), 45); }
static inline float worn_xz(float x, float z) { return step01(0.50f, 0.24f, std::fabs(z - path_z(x))); }
// ---------------- 泥 ----------------
static float tread(float x, float z) {                                                // 脚印叠着脚印：一个个歪着的浅窝，顺着槽走
	float d = 0.0f;
	for (int i = -7; i <= 7; i++) {
		const float cx = 0.295f * i + 0.10f * (rnd1(i + 20, 81) - 0.5f), side = (i & 1) ? 0.085f : -0.085f, cz = path_z(cx) + side + 0.09f * (rnd1(i + 20, 82) - 0.5f), a = 0.35f * (rnd1(i + 20, 83) - 0.5f);
		const float u = (x - cx) * std::cos(a) + (z - cz) * std::sin(a), v = (z - cz) * std::cos(a) - (x - cx) * std::sin(a), q = sqr(u / 0.135f) + sqr(v / (0.050f + 0.012f * step01(-0.05f, 0.08f, u)));
		if (q < 2.2f) d += (0.55f + 0.65f * rnd1(i + 20, 84)) * (q < 1.0f ? -0.013f * (1.0f - 0.35f * q) : 0.0055f * bell(std::sqrt(q) - 1.16f, 0.16f));
	}
	return d;
}
static inline float slump_z(float x) { return 0.80f + 0.09f * gn(V(x * 1.7f, 0.5f, 0.3f), 60) + 0.030f * gn(V(x * 7.0f, 0.5f, 0.3f), 61) - 0.34f * bell(x - 0.42f, 0.36f) + 0.10f * bell(x + 1.2f, 0.4f); }          // 前沿的泥从这儿塌下去，当中塌得最多
// 塌掉的一口：边是碎的，一口咬进去
static inline float bite(float x, float z, float cx, float cz, float rx, float rz, int s) {
	const float q = std::hypot((x - cx) / rx, (z - cz) / rz) + 0.24f * gn(V(x * 3.2f, s * 1.7f, z * 3.2f), 92) + 0.09f * gn(V(x * 10.0f, s * 1.7f, z * 10.0f), 93);
	return step01(1.02f, 0.88f, q);
}
// 塌下来的干泥疙瘩：大的有拳头大
static inline float clods(float x, float z) {
	const float wx = x + 0.03f * gn(V(x * 7.0f, 0.3f, z * 7.0f), 94), wz = z + 0.03f * gn(V(x * 7.0f, 4.3f, z * 7.0f), 95);
	const cell c = worley(V(wx * 4.9f, 0.5f, wz * 5.6f), 96, 0.95f), e = worley(V(wx * 15.0f, 0.5f, wz * 16.0f), 97, 0.95f);
	const float r1 = rnd(mixh(c.id + 3)), r2 = rnd(mixh(e.id + 3));
	return (r1 > 0.30f ? 0.070f * (r1 - 0.1f) * std::sqrt(std::fmax(0.0f, 1.0f - sqr(1.8f * c.f1))) : 0.0f) + (r2 > 0.40f ? 0.020f * r2 * std::sqrt(std::fmax(0.0f, 1.0f - sqr(1.8f * e.f1))) : 0.0f);
}
static float mud_raw(float x, float z) {
	const float w = walk(x), ends = step01(1.98f, 1.55f, std::fabs(x)), back_ = step01(-0.1f, -0.5f, z), sd = z < path_z(x) ? 1.3f : 6.1f;
	const float a = std::fabs(z - path_z(x)) / (0.44f + ends * (0.110f * gn(V(x * 1.9f, sd, 0.4f), 46) + 0.055f * gn(V(x * 5.3f, sd, 0.4f), 47)));                 // 两条边一会儿宽一会儿窄，不然像滑梯
	float y = w - 0.014f + 0.045f * a * a + mix(0.30f, 0.66f, back_) * std::pow(std::fmax(a - 0.72f, 0.0f), 1.4f) * ends;                    // 槽：底是踩平的，两边圆着上来，后头高前头低
	y = std::fmin(y, w + mix(0.115f, 0.25f, back_) + 0.05f * gn(V(x * 1.6f, 0.4f, z * 1.6f), 58));
	// 边上塌了两处：后头那处塌进槽里来，前头那处把边整个塌没了，往外头淌
	const float f1 = std::fmin(y, w + 0.008f + 0.10f * step01(-0.40f, -1.00f, z)), f2 = std::fmin(y, w - 0.030f - 0.42f * std::fmax(z - 0.32f, 0.0f)), m1 = bite(x, z, 0.30f, -0.62f, 0.50f, 0.36f, 3), m2 = bite(x, z, -0.72f, 0.60f, 0.42f, 0.29f, 5);
	y = mix(mix(y, f1, m1), f2, m2) + 1.55f * clods(x, z) * std::fmax(bell(std::hypot((x - 0.32f) / 0.50f, (z + 0.44f) / 0.26f), 0.80f), 0.9f * bell(std::hypot((x + 0.72f) / 0.38f, (z - 0.62f) / 0.20f), 0.8f));
	y += tread(x, z) * (1.0f - 0.8f * m1) + 0.012f * gn(V(x * 2.6f, 0.3f, z * 2.6f), 57) * step01(0.6f, 1.2f, a) + 0.004f * gn(V(x * 9.0f, 0.3f, z * 9.0f), 59);
	y -= 0.007f * step01(0.10f, 0.30f, gn(V(x * 1.7f, 3.0f, z * 13.0f), 85)) * step01(0.9f, 0.4f, a) * step01(-0.75f, -0.3f, x) * step01(1.2f, 0.6f, x);                       // 滑下去拖的印子
	const float s = z - slump_z(x), k = 0.35f + 0.65f * step01(-0.25f, 0.25f, gn(V(x * 1.3f, 0.5f, 1.3f), 62));
	y -= 0.045f * k * step01(0.016f, 0.004f, std::fabs(s + 0.075f + 0.02f * gn(V(x * 6.0f, 0.2f, 0.5f), 63))) + 0.030f * k * step01(0.012f, 0.003f, std::fabs(s + 0.17f + 0.03f * gn(V(x * 4.0f, 0.2f, 1.5f), 64)));          // 塌口后头跟着裂的两道缝
	if (s > 0.0f) y -= 0.15f * k * step01(0.0f, 0.045f, s) + 0.46f * s + 0.55f * sqr(std::fmax(s - 0.30f, 0.0f)) - 0.05f * gn(V(x * 3.4f, 0.3f, z * 3.4f), 65);              // 底下是塌下来的泥疙瘩和碎石
	if (s > 0.02f) {                                                                  // 塌下来的泥是一疙瘩一疙瘩的，大的跟脑袋一样大
		const float wx = x + 0.05f * gn(V(x * 4.0f, 0.3f, z * 4.0f), 66), wz = z + 0.05f * gn(V(x * 4.0f, 4.3f, z * 4.0f), 67);
		const cell c = worley(V(wx * 3.6f, 0.5f, wz * 4.4f), 68, 0.95f), e = worley(V(wx * 9.0f, 0.5f, wz * 10.0f), 69, 0.95f);
		const float r1 = rnd(mixh(c.id + 3)), r2 = rnd(mixh(e.id + 3));
		y += step01(0.02f, 0.14f, s) * ((r1 > 0.35f ? 0.105f * (r1 - 0.2f) * std::sqrt(std::fmax(0.0f, 1.0f - sqr(1.75f * c.f1))) : 0.0f) + (r2 > 0.45f ? 0.030f * r2 * std::sqrt(std::fmax(0.0f, 1.0f - sqr(1.8f * e.f1))) : 0.0f));
	}
	return y + 0.10f * std::fmax(-0.62f - z, 0.0f);
}
// 泥面上的花样多，一点一点现算太慢：先照四毫米一格算好一张，用的时候查
static const float MX = -2.30f, MZ = -1.50f, MH = 0.004f;
static const int MW = 1151, MD = 876;
static float mud_y(float x, float z) {
	static const std::vector<float> M = [] {
		std::vector<float> m(MW * MD);
#pragma omp parallel for schedule(dynamic, 8)
		for (int j = 0; j < MD; j++) for (int i = 0; i < MW; i++) m[j * MW + i] = mud_raw(MX + i * MH, MZ + j * MH);
		return m;
	}();
	const float u = clampf((x - MX) / MH, 0.0f, MW - 1.001f), v = clampf((z - MZ) / MH, 0.0f, MD - 1.001f); const int i = (int)u, j = (int)v; const float a = u - i, b = v - j;
	const float* q = &M[j * MW + i];
	return (q[0] * (1 - a) + q[1] * a) * (1 - b) + (q[MW] * (1 - a) + q[MW + 1] * a) * b;
}
// ---------------- 兜着泥的大石头：后头的高，前头的低。一大一小地挨着，没有两块一样高 ----------------
static const fallen R[] = {
	{{-1.62f, 0.00f, -1.10f}, {0.30f, 0.22f, 0.26f},  0.20f,  0.10f,  0.10f, 11, 0.020f}, {{-0.92f, -0.02f, -1.02f}, {0.62f, 0.52f, 0.44f}, -0.36f,  0.16f, -0.26f, 12, 0.026f},          // 最大的一块，路绕着它拐
	{{-0.10f, -0.50f, -0.92f}, {0.34f, 0.27f, 0.28f},  0.50f, -0.10f,  0.18f, 13, 0.018f}, {{ 0.62f, -0.74f, -1.12f}, {0.50f, 0.46f, 0.32f}, -0.24f,  0.22f,  0.20f, 14, 0.024f},
	{{ 1.18f, -1.04f, -0.90f}, {0.24f, 0.17f, 0.20f},  0.70f,  0.10f, -0.24f, 16, 0.014f}, {{ 1.50f, -1.08f, -1.10f}, {0.40f, 0.30f, 0.30f},  0.30f,  0.08f, -0.14f, 15, 0.022f},
	{{-1.40f, -0.30f,  1.12f}, {0.48f, 0.30f, 0.36f},  0.26f,  0.16f,  0.12f, 21, 0.022f}, {{-0.74f, -0.50f,  1.22f}, {0.30f, 0.24f, 0.24f}, -0.54f,  0.20f, -0.26f, 22, 0.018f},          // 前头的，顶都不高过路面
	{{-0.16f, -0.86f,  1.20f}, {0.46f, 0.36f, 0.30f},  0.36f,  0.26f,  0.16f, 23, 0.024f}, {{ 0.90f, -1.24f,  1.02f}, {0.38f, 0.25f, 0.32f}, -0.20f,  0.14f, -0.16f, 24, 0.020f}, {{ 1.50f, -1.50f,  1.22f}, {0.40f, 0.30f, 0.30f},  0.40f,  0.12f,  0.14f, 25, 0.022f},
	{{-1.24f, -0.86f,  1.48f}, {0.46f, 0.34f, 0.26f},  0.10f,  0.14f,  0.24f, 26, 0.022f}, {{-0.42f, -1.34f,  1.52f}, {0.42f, 0.28f, 0.24f}, -0.24f,  0.20f, -0.20f, 27, 0.020f}, {{ 0.70f, -1.74f,  1.44f}, {0.48f, 0.30f, 0.28f},  0.30f,  0.16f,  0.14f, 28, 0.022f},
	{{-0.20f, -0.565f, 0.08f}, {0.30f, 0.170f, 0.23f},  0.40f,  0.02f, -0.34f, 31, 0.012f}, {{ 0.90f, -1.010f, 0.05f}, {0.21f, 0.130f, 0.16f}, -0.50f,  0.04f, -0.34f, 33, 0.010f},          // 槽底露出来的两块石头顶，脚磨过的
};
static float rocks(v3 p) { float d = 9.0f; for (const fallen& f : R) d = std::fmin(d, crag(p, f)); return d; }
static float land(v3 p) {
	const float m = (p.y - mud_y(p.x, p.z)) / (slope_(p.x) * (p.z > 0.5f ? 1.30f : 1.12f)), r = rocks(p);
	float d = smin(m, r, 0.022f);                                                       // 泥糊在石头根上
	if (p.y < walk(p.x) + 0.35f) {
		d = std::fmin(d, scree(p, 0.032f, 313, [](float x, float z) { return std::fabs(x) > 1.92f ? 0.0f : 0.10f + 0.55f * step01(0.62f, 0.85f, z) + 0.45f * step01(-0.50f, -0.66f, z) - 0.4f * worn_xz(x, z); }, [](float x, float z) { return mud_y(x, z); }));
		d = std::fmin(d, scree(p, 0.075f, 317, [](float x, float z) { return std::fabs(x) > 1.88f ? 0.0f : 0.80f * step01(0.02f, 0.14f, z - slump_z(x)); }, [](float x, float z) { return mud_y(x, z) - 0.02f; }));
		d = std::fmin(d, scree(p, 0.130f, 319, [](float x, float z) { return std::fabs(x) > 1.80f ? 0.0f : 0.45f * step01(0.20f, 0.36f, z - slump_z(x)); }, [](float x, float z) { return mud_y(x, z) - 0.05f; }));
	}
	return smax(d, (p.z - 1.72f - 0.10f * gn(V(p.x * 1.2f, 0.4f, 0.2f), 48) - 0.05f * facets(p * V(1, 0.8f, 1), 0.24f, 49) + 0.40f * std::fmax(walk(p.x) - 0.66f - p.y, 0.0f)) * 0.85f, 0.014f);
}
#define FALLS {{-0.42f, -0.36f, -0.60f}, {0.12f, 0.07f, 0.09f}, 0.4f, 0.16f, -0.30f, 41, 0.012f}, {{1.30f, -1.10f, -0.60f}, {0.15f, 0.09f, 0.11f}, -0.5f, 0.10f, -0.18f, 42, 0.012f}
#define EDGY(p) (step01(0.02f, 0.05f, p.y - mud_y(p.x, p.z)))
static inline float worn_(v3 p) { return worn_xz(p.x, p.z) * step01(0.08f, 0.03f, std::fabs(p.y - mud_y(p.x, p.z))); }
#define WORN(p) worn_(p)
#define OWN_BLOCK
static bool own_turn(v3& p, v3& n) { float best = 0.03f; int k = -1; for (int i = 0; i < (int)(sizeof(R) / sizeof(R[0])); i++) { const float e = crag(p, R[i]); if (e < best) { best = e; k = i; } } if (k < 0) return false; const fallen& f = R[k]; p = into(p - f.at, f.yaw, f.pitch, f.roll) + V(1.9f * k, 0.7f * k, 0); n = into(n, f.yaw, f.pitch, f.roll); return true; }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.55f, 0.70f, 16.0f, 3.4f, 5.4f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_2", 0.18f, 0.85f, 7.0f, 0.4f, 4.3f, 0.8f, 0.5f); return c; }
static float muddy(v3 p) { return step01(0.030f, 0.006f, p.y - mud_y(p.x, p.z)); }                          // 盖着泥的地方
#define MUD(p) muddy(p)
static float grit(v3 p) { return mix(0.65f, 0.16f, muddy(p)); }
#include "cavefloor.hpp"
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, 0.10f, -0.42f)), -9.0f, 0.05f, 0.0f, 151}};
static const seam SEAM[] = {{-9.0f, 0.012f, 0.014f, 171}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.14f + 0.35f * gn(p * V(1.6f, 1.0f, 1.6f), 222) + 0.30f * muddy(p)); }
static float polish(v3 p) { return 0.55f * worn_(p); }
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
