// 包袱：一条旧毯子兜住家当，脖子上扎几道麻绳。坐在雨里久了，塌下去一边，里头的箱角顶着布。
#include "core.hpp"
static const box BOX{V(-0.36f, -0.03f, -0.32f), V(0.38f, 0.50f, 0.36f)};
static const float CELL = 0.0032f, LOW = 0.15f;
#include "goods.hpp"

// 里头装的：一只小匣子、一个罐子、几件叠好的衣裳
static float inside(v3 p) {
	v3 a = into(p - V(-0.030f, 0.078f, 0.000f), 0.22f, 0.0f, 0.03f);
	float d = brick(a, V(0.128f, 0.064f, 0.088f), 0.010f);
	d = smin(d, len((p - V(0.070f, 0.150f, 0.030f)) * V(1.0f, 1.15f, 1.0f)) - 0.088f, 0.012f);
	d = smin(d, brick(into(p - V(-0.050f, 0.168f, -0.010f), -0.35f, 0.05f, -0.10f), V(0.085f, 0.030f, 0.064f), 0.022f), 0.020f);
	d = smin(d, brick(into(p - V(0.105f, 0.055f, 0.010f), 0.1f, 0.0f, 0.0f), V(0.062f, 0.040f, 0.080f), 0.028f), 0.020f);
	return d;
}
static const v3 NECK = V(0.040f, 0.290f, 0.004f);
static const int N = 130;
static const float SP = 0.0082f, HALF = (N - 1) * SP * 0.5f, RING = 0.432f;          // 布隔多远一个点、半边多长、离正中这么远的那一圈收到脖子上
// 布剪成什么样：离正中最远到哪儿。四个角长些，边不齐
static inline float reach_at(float u, float v) { float a = std::atan2(v, u); return RING + 0.100f + 0.036f * std::cos(4 * a + 0.6f) + 0.010f * std::cos(7 * a) + 0.004f * std::cos(17 * a + 1.0f); }
static void tie_up() {
	const float s = SP, half = HALF;
	sheet c; c.stiff = 0.22f; c.thick = 0.0072f; c.stretch = 0.6f;
	float a = 0.42f; v3 ex = V(std::cos(a), 0, std::sin(a)), ey = V(-std::sin(a), 0, std::cos(a));
	c.flat(N, N, s, V(0, 0.004f, 0) - ex * half - ey * half, ex, ey);
	std::vector<float> far(N * N), ang(N * N);
	for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { float u = i * s - half, v = j * s - half; far[c.id(i, j)] = std::sqrt(u * u + v * v); ang[c.id(i, j)] = std::atan2(v, u) + a; }
	const float ring = RING;
	for (int i = 0; i < N * N; i++) {
		float u = (i % N) * s - half, v = (i / N) * s - half;
		if (far[i] > reach_at(u, v) + s * 1.5f) c.hole[i] = 1;
		c.fat[i] = mix(1.0f, far[i] > ring ? 0.42f : 0.25f, step01(0.09f, 0.02f, far[i] > ring ? 0.0f : ring - far[i]));          // 脖子那儿布挤得紧
	}
	const int UP = 1700, SQUEEZE = 1100, REST = 1900;
	c.fall(UP + SQUEEZE + REST, inside, [&](int t) {
		float k = sat(t / (float)UP), up = k * k * (3 - 2 * k), z = sat((t - UP) / (float)SQUEEZE);
		#pragma omp parallel for schedule(static)
		for (int i = 0; i < N * N; i++) {
			float f = far[i];
						if (t < UP + SQUEEZE) {                                          // 四边提起来，往脖子上收：收成一褶一褶，上头撇开
				if (f < ring - 0.020f) continue;
				float past = std::fmax(f - ring, 0.0f), pleat = 0.56f + 0.44f * std::cos(12.0f * ang[i] + 1.3f * std::sin(2.0f * ang[i] + 0.7f));
				float rr = mix(f, mix(0.110f, 0.036f * pleat + past * (0.42f + 0.30f * std::cos(ang[i] - 0.6f)), z), up), hh = mix(0.004f, NECK.y + (f - ring) * mix(0.55f, 0.86f, z), up) + 0.10f * std::sin(3.14159f * k) * (1 - z);
				float th = ang[i] + 0.35f * z;
				v3 g = V(NECK.x * up + rr * std::cos(th), hh, NECK.z * up + rr * std::sin(th));
				c.x[i] = mix(c.x[i], g, f > ring + 0.03f ? 0.006f + 0.012f * up : 0.030f);
			}
		}
		if (t == UP + SQUEEZE) for (int i = 0; i < N * N; i++) if (std::fabs(far[i] - ring) < 0.017f) { c.w[i] = 0; c.q[i] = c.x[i]; }      // 扎住了
		if (t > UP + SQUEEZE && t < UP + SQUEEZE + 900) for (int i = 0; i < N * N; i++) if (c.w[i] == 0) { c.x[i].y -= 0.016f / 900; c.x[i].x += 0.010f / 900; }          // 坐久了塌一点，往一边歪
		if (t == UP + SQUEEZE) c.damp = 0.985f;
	});
	CLOTH_.add(c); CLOTH_.take(0.0024f, 0.0027f);
}
static const strand CORD = [] {                                        // 脖子上缠的麻绳
	strand k; k.r = 0.0074f; k.id = 41; k.tone = 0.96f;
	for (int i = 0; i <= 4 * 16; i++) { float a = i / 16.0f * 6.2831853f, r = 0.0445f + 0.0030f * gn(V(a * 0.7f, 0.5f, 0), 731); k.q.push_back(V(NECK.x + 0.010f + r * std::cos(a + 0.6f), NECK.y - 0.040f + i / 16.0f * 0.0118f + 0.0025f * gn(V(a * 0.8f, 4.5f, 0), 732), NECK.z + r * std::sin(a + 0.6f))); }
	return k.finish();
}();
static const strand KN = trefoil(NECK + V(0.012f, -0.016f, 0.057f), V(0.15f, 0.1f, 1), V(0.3f, 1, 0), 0.0205f, 0.0074f, 42, 1.0f, 0.6f, 0.5f);
static const strand E1 = lay({NECK + V(0.006f, -0.022f, 0.062f), NECK + V(-0.012f, -0.044f, 0.074f), NECK + V(-0.024f, -0.080f, 0.098f), NECK + V(-0.030f, -0.116f, 0.120f)}, 0.0072f, 43, 0.95f, 1.0f), E2 = lay({NECK + V(0.020f, -0.020f, 0.062f), NECK + V(0.038f, -0.040f, 0.074f), NECK + V(0.048f, -0.068f, 0.092f)}, 0.0072f, 44, 0.95f, 1.0f);

static void build(v3 p, hit& h) {
	hit c = cloth(p, CLOTH_, 1);
	if (std::fabs(c.d) < 0.0079f) { float u = c.t - HALF, v = c.a - HALF; cut(c, reach_at(u, v) - std::sqrt(u * u + v * v), 0.002f); }
	put(h, c);
	for (const strand* k : {&CORD, &KN, &E1, &E2}) put(h, rope(p, *k));
}
extern "C" void prepare() { tie_up(); cast(1.5f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return step01(0.13f, 0.02f, p.y + 0.045f * gn(p * 9.0f, 741)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
