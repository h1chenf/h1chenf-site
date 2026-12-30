// 烂空的老树桩：芯子早烂没了，只剩厚厚一圈壳，站在六条根上。前头两条根中间塌出一个歪的豁口，后头也空了，人从前头看过去，
// 一大团黑里头透着一块亮。上沿让雨泡圆了、一条条竖筋高低不齐，左后边还撑着高的一片，往右一路矮下去；皮只剩外头底下几大块。
#include "quick.hpp"
static const box BOX = {{-1.62f, -0.24f, -1.10f}, {1.55f, 2.12f, 1.22f}};
#include "grow.hpp"
// 壳的上沿有多高（离地）：从正左后头 -180 度起，30 度一个（0 右，90 朝镜头，-90 朝后）
static const float RIM[12] = {1.72f, 1.52f, 1.16f, 1.00f, 1.14f, 1.32f, 1.26f, 1.10f, 1.16f, 1.26f, 1.38f, 1.62f};
static float rim_at(float th, float l) {                            // l 在几成深：壳的里头那边先烂下去
	float u = (th * 57.29578f + 180.0f) / 30.0f; int i = (int)std::floor(u); float f = u - i; f = f * f * (3 - 2 * f); const float c = std::cos(th), s = std::sin(th);
	const float h = mix(RIM[((i % 12) + 12) % 12], RIM[(((i + 1) % 12) + 12) % 12], f), a = gn(V(c * 2.6f, 0.3f, s * 2.6f), 957), w = 0.10f * gn(V(c * 5.0f, l * 2.0f, s * 5.0f), 960);
	cell e = worley(V(c * 3.6f + w, l * 1.3f, s * 3.6f), 958, 0.95f), g = worley(V(c * 10.0f, l * 4.0f, s * 10.0f + w), 959, 0.95f);      // 一片一片的，高低错开，不是一排锯齿
	return h + 0.14f * a + 0.15f - 0.26f * sqr(rnd(e.id)) - 0.12f * e.f1 - 0.10f * rnd(g.id) - 0.07f * g.f1 - 0.50f * sat(1.0f - l);
}
struct gap_ { float az, wide, tall, lean; int seed; };             // 壳上的豁口：朝哪边、底下半边多宽、多高、往上歪多少
static const gap_ GAPS[] = {{96, 0.300f, 0.80f, 0.16f, 1}, {44, 0.110f, 0.34f, -0.05f, 2}, {-100, 0.430f, 0.96f, 0.0f, 3}, {-160, 0.120f, 0.36f, 0.0f, 4}, {-34, 0.170f, 0.46f, 0.0f, 5}};
static int plant(int sd) {
	thread({{0.04f, -0.20f, 0.00f, 0.540f}, {0.03f, 0.12f, 0.00f, 0.490f}, {0.00f, 0.50f, 0.00f, 0.452f}, {-0.04f, 0.95f, 0.00f, 0.430f}, {-0.10f, 1.45f, -0.01f, 0.414f}, {-0.18f, 2.35f, -0.02f, 0.400f}}, 541, {0.026f, 0.2f, false, 0.0f, 0.30f, 0, 1.10f});
	bend r{0.030f, 0.2f, false, 0.0f, 0.5f, 1, 1.0f};
	thread({{0.40f, 0.76f, 0.15f, 0.085f}, {0.50f, 0.40f, 0.19f, 0.118f}, {0.70f, 0.13f, 0.27f, 0.108f}, {1.02f, 0.03f, 0.27f, 0.070f}, {1.34f, -0.15f, 0.36f, 0.044f}}, 551, r);
	thread({{0.33f, 0.72f, -0.26f, 0.085f}, {0.46f, 0.36f, -0.36f, 0.112f}, {0.72f, 0.08f, -0.54f, 0.092f}, {1.00f, -0.14f, -0.72f, 0.054f}}, 552, r);
	thread({{0.08f, 0.70f, 0.41f, 0.078f}, {0.12f, 0.34f, 0.49f, 0.102f}, {0.07f, 0.09f, 0.72f, 0.088f}, {0.17f, -0.14f, 1.04f, 0.050f}}, 553, r);
	thread({{-0.37f, 0.80f, 0.22f, 0.088f}, {-0.50f, 0.40f, 0.30f, 0.122f}, {-0.74f, 0.12f, 0.46f, 0.104f}, {-0.98f, 0.00f, 0.62f, 0.070f}, {-1.20f, -0.15f, 0.84f, 0.044f}}, 554, r);
	thread({{-0.43f, 0.74f, -0.08f, 0.090f}, {-0.58f, 0.36f, -0.12f, 0.120f}, {-0.86f, 0.10f, -0.10f, 0.100f}, {-1.18f, 0.02f, -0.18f, 0.066f}, {-1.44f, -0.15f, -0.14f, 0.042f}}, 555, r);
	thread({{-0.35f, 0.66f, -0.27f, 0.080f}, {-0.46f, 0.30f, -0.36f, 0.104f}, {-0.64f, 0.05f, -0.58f, 0.080f}, {-0.80f, -0.14f, -0.80f, 0.050f}}, 556, r);
	// 沿上支棱着几根没烂掉的木刺，多半在左边那片高的上头
	dice d(sd + 700); const strand q = T[0];
	for (int i = 0; i < 9; i++) {
		float th = (i < 6 ? d(145.0f, 215.0f) : d(-45.0f, 10.0f)) * 0.01745329f, r2, x = d(), l = d(0.88f, 0.95f); v3 k; float y = rim_at(std::remainder(th, 6.2831853f), l); v3 c = along(q, (y + 0.20f) / 2.55f, &r2, &k);
		v3 N = q.n[4], B = cross(q.k[4], N), o = N * std::cos(th) - B * std::sin(th);      // B 朝后，所以朝镜头是减
		sliver(c + o * (l * r2) - k * 0.16f, norm(k + o * d(-0.05f, 0.08f)), 0.12f + mix(0.03f, 0.15f, x * x), d(0.011f, 0.018f), 900 + i, 0);
	}
	return (int)T.size();
}
static const int PLANTED = plant(3);
static inline float wall_at(float th, float y) {                    // 壳多厚：底下厚、上头薄，里头那面一条条鼓着筋
	float c = std::cos(th), s = std::sin(th);
	return mix(0.135f, 0.070f, step01(0.10f, 1.35f, y)) * (1.0f + 0.80f * gn(V(c * 3.2f, y * 0.75f, s * 3.2f), 951) + 0.60f * gn(V(c * 8.5f, y * 1.1f, s * 8.5f), 952));
}
static float shell(v3 p, float a, float b, float r, float d, float& end) {
	if (d > 0.4f) return d;
	const float y = p.y, th = std::atan2(b, a), l = std::sqrt(a * a + b * b), w = std::max(wall_at(th, y), 0.040f) * 0.86f, d0 = d, top = rim_at(th, sat(1.0f + d0 / (0.86f * r)));
	d = smax(d, (y - top) * 0.42f, 0.020f); end = std::fmax(top - y, 0.0f) + 0.02f;
	const float floor_ = 0.03f + 0.05f * gn(V(p.x * 3.0f, 0.7f, p.z * 3.0f), 953);
	d = smax(d, std::fmin(-(d0 + w), y - floor_), 0.016f);
	if (l > 0.45f * r && y > -0.05f) for (const gap_& g : GAPS) {
		if (y > g.tall * 1.25f) continue;
		float x = std::remainder(th * 57.29578f - g.az, 360.0f) * 0.01745329f * r; if (std::fabs(x) > 0.60f) continue;
		x += -g.lean * y + 0.05f * gn(V(y * 2.4f, g.seed * 3.1f, 0.0f), 954);
		float u = y / g.tall, f = u < 0 ? 1.0f : std::sqrt(sat(1.0f - u)) * (1.0f - 0.25f * u), side = x > 0 ? 0.0f : 4.0f;      // 底下宽、往上收成一个歪的尖
		float open = (g.wide + 0.055f * gn(V(y * 4.5f, g.seed * 1.7f, side), 955) + 0.030f * gn(V(y * 12.0f, g.seed * 2.7f, side), 956)) * f - 0.05f * sat((u - 0.97f) * 8.0f);
		d = smax(d, (open - std::fabs(x)) * 0.75f, 0.022f); if (open - std::fabs(x) > -0.05f) end = std::fmin(end, 0.16f);
	}
	if (-d0 > 0.42f * w) end = std::fmin(end, 0.05f + 0.10f * sat(y));      // 里头那面：没皮，烂旧了
	return d;
}
#define TRIM(t, p, a, b, r, d, end) ((t) == 0 ? shell(p, a, -(b), r, d, end) : (d))      // 朝镜头那边算正的
#define MOSS(p, up) (0.60f * (up) + 1.00f * step01(0.55f, 0.02f, (p).y) + 0.25f * step01(0.0f, -0.5f, (p).x) - 0.95f)
#include "deadwood.hpp"
const hide HIDE = {0.052f, 0.19f, 0.024f, 0.014f, 0.45f, 0.8f};
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || T[h.t].role == 3) return -1.0f;
	if (T[h.t].role == 1) return 0.30f + 0.7f * gn(q * V(3.4f, 3.0f, 3.4f), 721);
	if (h.end < 0.17f) return -1.0f;
	return std::fmin(0.42f, 1.8f * (h.end < 9.0f ? h.end - 0.20f : 0.5f)) + 0.75f * gn(q * V(2.6f, 1.5f, 2.6f), 721) + 0.2f * gn(q * 9.0f, 722) - 0.25f * step01(0.5f, 1.0f, q.y);
}
static const bool HASHED = (SOIL = {{0.02f, 0.02f, 0.74f, 0.66f, 0.09f}, {0.82f, 0.24f, 0.42f, 0.30f, 0.05f}, {-0.84f, 0.18f, 0.44f, 0.36f, 0.05f}}, hash_all(BOX), true);
