// 铺盖卷：被子卷在里头，外面裹一条旧毯子，两道绳勒进去。右头松了，毯子的一角耷拉到地上；背在肩上的那根绳垂在前面。
#include "core.hpp"
static const box BOX{V(-0.50f, -0.03f, -0.26f), V(0.60f, 0.40f, 0.46f)};
static const float CELL = 0.0034f, LOW = 0.06f;
#define SEWN
#include "goods.hpp"

static const float TIE[2] = {-0.185f, 0.150f}, CY = 0.128f, CZ = 0.0f;                   // 两道绳在哪、卷子的轴心多高
static const float YAW = 0.16f;
static inline v3 local(v3 p) { return into(p, YAW, 0, 0); }
static float girth(float x) { return 0.128f + 0.010f * bell(x + 0.02f, 0.12f) + 0.012f * step01(0.24f, 0.36f, x) - 0.024f * bell(x - TIE[0], 0.050f) - 0.024f * bell(x - TIE[1], 0.050f); }
// 里头那卷被子：两头看得见一圈一圈的，每圈伸出来的长短不一；坐在地上，底下压平了
static float roll(v3 q, float* turn = nullptr) {
	float y = q.y - CY, z = q.z - CZ, rho = std::sqrt(y * y * 1.06f + z * z), th = std::atan2(y, z), R = girth(q.x) * (1.0f + 0.035f * std::cos(2 * th + 0.5f));
	const float P = 0.0225f;                                                         // 一层多厚
	float n = rho * (0.128f / R) / P - th / 6.2831853f + 0.10f * gn(V(std::cos(th) * 1.7f, std::sin(th) * 1.7f, rho * 14.0f), 751), i = std::floor(n), f = std::fabs(n - i - 0.5f) * 2.0f;
	float w = (i + th / 6.2831853f), endR = 0.335f + 0.022f * gn(V(w * 0.9f, 0.5f, th * 0.5f), 752) + 0.016f * step01(1.5f, 5.5f, w) - 0.030f * step01(1.6f, 0.4f, w), endL = 0.340f + 0.018f * gn(V(w * 0.9f, 7.5f, th * 0.5f), 753) - 0.020f * step01(1.6f, 0.4f, w);
	if (turn) *turn = w;
	float cap = std::fmax(q.x - endR, -endL - q.x) + 0.016f * std::pow(f, 5.0f);              // 每圈的边是圆的，圈和圈之间是缝
	return smax(rho - R, cap, 0.010f) * 0.8f;
}
static float inside(v3 q) { return std::fmax(roll(q), -q.y); }

static const int NX = 86, NY = 146;
static const float SP = 0.0088f;
static float hem_x(float a) { return 0.004f * gn(V(a * 9.0f, 0.5f, 0), 754); }
static void wrap_up() {
	sheet c; c.stiff = 0.30f; c.thick = 0.0078f; c.stretch = 0.6f; c.rub = 0.6f;
	c.flat(NX, NY, SP, V(0, 0, 0), V(1, 0, 0), V(0, 0, 1));
	const float R0 = 0.146f, x0 = -(NX - 1) * SP * 0.5f + 0.004f, T0 = 2.35f;                    // 从后上方起头，往后、往下、往前裹
	std::vector<float> ang(NY);
	for (int j = 0; j < NY; j++) ang[j] = T0 + j * SP / (R0 + 0.006f);
	for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) {
		float x = x0 + i * SP, th = ang[j], r = R0 + 0.010f * (th - T0) / 6.2831853f;
		c.x[c.id(i, j)] = V(x, CY + 0.010f + r * std::sin(th), CZ + r * std::cos(th));
	}
	c.q = c.x;
	const int PULL = 900, REST = 1500;
	c.fall(PULL + REST, inside, [&](int t) {
		float k = sat(t / (float)PULL); k = k * k * (3 - 2 * k);
		#pragma omp parallel for schedule(static)
		for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) {
			int m = c.id(i, j); float x = x0 + i * SP; v3& p = c.x[m];
			for (int e = 0; e < 2; e++) if (std::fabs(x - TIE[e]) < 0.0125f) {                    // 绳子勒：往里收到这么粗，左右不许跑
				float y = p.y - CY, z = p.z - CZ, r = std::sqrt(y * y + z * z), R = mix(0.150f, girth(TIE[e]) + 0.0085f + (j > NY * 0.74f ? 0.007f : 0.0f), k);
				if (r > R) { p.y = CY + y * R / r; p.z = CZ + z * R / r; }
				p.x = mix(p.x, x, 0.2f);
				if (p.y < 0.0045f) p.y = 0.0045f;
			}
			// 右头松开的那一角：往前往下拽一把，再撒手
			if (t < PULL + 260 && x > TIE[1] + 0.03f && j > NY * 0.80f) { float u = sat((x - TIE[1] - 0.03f) / 0.14f) * sat((j - NY * 0.80f) / (NY * 0.20f)); p = p + V(0.00035f, -0.00010f, 0.00100f) * (u * k); }
		}
		if (t == PULL) c.damp = 0.988f;
	});
	CLOTH_.add(c); CLOTH_.take(0.0034f, 0.0029f);
}
// 绳：每道绕两圈，前面打结；中间垂下来一根背绳
static strand hoop(float x, int id) {
	std::vector<v3> p; const int n = 26;
	for (int i = 0; i <= n * 2; i++) { float a = 0.9f + i * 6.2831853f / n, r = girth(x) + 0.0205f + 0.0015f * gn(V(a, id, 0), 755); p.push_back(V(x - 0.0095f + 0.019f * i / (n * 2.0f) + 0.002f * gn(V(a * 1.3f, id, 4.5f), 756), std::fmax(CY + r * std::sin(a), 0.0090f), CZ + r * std::cos(a) * 1.01f)); }
	return lay(p, 0.0082f, id, 1.45f, 0.0f, false, 3);
}
static const strand H1 = hoop(TIE[0], 201), H2 = hoop(TIE[1], 202);
static const v3 K1 = V(TIE[0], CY + 0.094f, CZ + 0.098f), K2 = V(TIE[1], CY + 0.090f, CZ + 0.100f);
static const strand N1 = trefoil(K1 + V(0, 0.010f, 0.012f), V(0.1f, 0.8f, 1.0f), V(0.4f, 1, -0.6f), 0.0235f, 0.0082f, 203, 1.45f, 0.6f, 0.3f), N2 = trefoil(K2 + V(0, 0.010f, 0.012f), V(-0.1f, 0.7f, 1.0f), V(0.2f, 1, -0.6f), 0.0235f, 0.0082f, 204, 1.45f, 0.6f, 1.2f);
static const strand SLING = lay({K1 + V(0.010f, 0.008f, 0.022f), V(-0.160f, 0.208f, 0.132f), V(-0.142f, 0.160f, 0.160f), V(-0.128f, 0.100f, 0.172f), V(-0.116f, 0.040f, 0.182f), V(-0.100f, 0.0095f, 0.206f), V(-0.060f, 0.0095f, 0.238f), V(0.004f, 0.0095f, 0.242f), V(0.052f, 0.0098f, 0.214f), V(0.076f, 0.034f, 0.184f), V(0.092f, 0.092f, 0.172f), V(0.112f, 0.156f, 0.158f), V(0.132f, 0.204f, 0.132f), K2 + V(-0.006f, 0.010f, 0.022f)}, 0.0098f, 205, 1.35f);
static const strand E1 = lay({K1 + V(-0.012f, 0.006f, 0.022f), K1 + V(-0.034f, 0.004f, 0.036f), K1 + V(-0.050f, -0.024f, 0.052f), K1 + V(-0.054f, -0.058f, 0.060f)}, 0.0078f, 206, 1.35f, 1.0f), E2 = lay({K2 + V(0.012f, 0.006f, 0.022f), K2 + V(0.036f, 0.004f, 0.034f), K2 + V(0.050f, -0.024f, 0.050f)}, 0.0078f, 207, 1.35f, 1.0f);

static float stitched(const hit& q) {                                    // 毯子边上锁了一圈线
	if (q.id != 1) return 0.0f;
	float e = std::fmin(std::fmin(q.t, (NX - 1) * SP - q.t), std::fmin(q.a, (NY - 1) * SP - q.a)), al = q.t + q.a, f = al / 0.011f; f = std::fabs(f - std::floor(f) - 0.5f);
	return -0.0008f * step01(0.013f, 0.011f, e) - 0.0010f * step01(0.012f, 0.010f, e) * step01(0.26f, 0.18f, f);
}
static void build(v3 p, hit& h) {
	v3 q = local(p);
	hit c = cloth(q, CLOTH_, 1, 0.70f);
	if (std::fabs(c.d) < 0.0079f && c.t + c.a > 0) {                         // 边上磨毛了，缺一块
		cut(c, std::fmin(c.t, (NX - 1) * SP - c.t) - 0.004f - hem_x(c.a), 0.002f); cut(c, (NY - 1) * SP - c.a - 0.004f - hem_x(c.t + 3.0f), 0.002f);
	}
	put(h, c);
	float w; hit r; r.mat = CLOTH; r.id = 2; r.d = roll(q, &w); r.tone = 1.05f + 0.10f * std::sin(w * 2.0f); r.t = std::atan2(q.y - CY, q.z - CZ) * 0.10f + 3.0f; r.a = std::fabs(q.x) > 0.29f ? w * 0.0225f + 5.0f : q.x + 1.0f; put(h, r);
	for (const strand* k : {&H1, &H2, &N1, &N2, &SLING, &E1, &E2}) put(h, rope(q, *k));
}
extern "C" void prepare() { wrap_up(); cast(1.5f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return step01(0.085f, 0.020f, p.y + 0.035f * gn(p * V(9, 3, 9), 761) + 0.015f * gn(p * V(30, 9, 30), 762)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat != CLOTH) return;
	if (q.id == 1) {                                                         // 毯子两头织了几道浅的
		float x = std::fmin(q.t, (NX - 1) * SP - q.t);
		for (float at : {0.055f, 0.074f, 0.118f}) c.alb = c.alb * mix(1.0f, 1.75f, step01(0.0060f, 0.0045f, std::fabs(x - at + 0.0012f * gn(V(q.a * 30.0f, at * 90.0f, 0), 763))));
	}
	float up = step01(0.35f, 0.85f, n.y + 0.25f * gn(p * 26.0f, 764));
	c.alb = c.alb * mix(1.0f, 0.62f, up); c.damp = std::fmax(c.damp, 0.7f * up);
	cell w = worley(p * V(95, 80, 95), 765); float spot = step01(0.34f, 0.10f, w.f1 + 0.25f * rnd(w.id + 7)) * (rnd(w.id) < 0.75f * step01(0.09f, 0.01f, p.y) ? 1.0f : 0.0f);
	c.alb = mix(c.alb, V(0.100f, 0.082f, 0.062f), 0.8f * spot);
}
#include "goods_end.hpp"
