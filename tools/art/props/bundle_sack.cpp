// 包袱：一条旧毯子兜住家当，脖子上扎几道麻绳。坐在雨里久了，塌下去一边，里头的箱角顶着布。
#include "core.hpp"
static const box BOX{V(-0.34f, -0.03f, -0.28f), V(0.42f, 0.50f, 0.38f)};
static const float CELL = 0.0032f, LOW = 0.05f;
#define SEWN
#include "goods.hpp"

static const v3 CASE = V(0.136f, 0.080f, 0.094f);
static inline v3 in_box(v3 p) { return into(p - V(-0.092f, 0.097f, 0.004f), 0.30f, 0.0f, 0.10f); }
// 里头装的：左边一只小匣子（角顶着布），右边一个罐子，上头几件叠好的衣裳
static float inside(v3 p) {
	float d = brick(in_box(p), CASE, 0.008f);
	d = smin(d, len((p - V(0.100f, 0.118f, 0.028f)) * V(1.0f, 1.10f, 1.0f)) - 0.096f, 0.012f);
	d = smin(d, brick(into(p - V(-0.036f, 0.205f, -0.008f), -0.35f, 0.05f, -0.16f), V(0.092f, 0.030f, 0.070f), 0.024f), 0.022f);
	d = smin(d, brick(into(p - V(0.142f, 0.050f, 0.000f), 0.1f, 0.0f, 0.0f), V(0.086f, 0.044f, 0.094f), 0.034f), 0.024f);
	return d;
}
static const v3 NECK = V(0.066f, 0.316f, 0.006f), TIP = norm(V(0.42f, 1.0f, 0.10f));    // 脖子在哪、往哪边歪
static const int N = 166;
static const float SP = 0.0092f, HALF = (N - 1) * SP * 0.5f, RING = 0.585f;          // 布隔多远一个点、半边多长、离正中这么远的那一圈收到脖子上
// 布剪成什么样：离正中最远到哪儿。四个角长些，边不齐
static inline float reach_at(float u, float v) { float a = std::atan2(v, u); return RING + 0.134f + 0.026f * std::cos(4 * a + 0.6f) + 0.010f * std::cos(7 * a) + 0.004f * std::cos(17 * a + 1.0f); }
static void tie_up() {
	const float s = SP, half = HALF;
	sheet c; c.stiff = 0.20f; c.thick = 0.0074f; c.stretch = 0.6f;
	float a = 0.42f; v3 ex = V(std::cos(a), 0, std::sin(a)), ey = V(-std::sin(a), 0, std::cos(a));
	c.flat(N, N, s, V(0.010f, 0.004f, 0) - ex * half - ey * half, ex, ey);
	std::vector<float> far(N * N), ang(N * N);
	for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { float u = i * s - half, v = j * s - half; far[c.id(i, j)] = std::sqrt(u * u + v * v); ang[c.id(i, j)] = std::atan2(v, u) + a; }
	const float ring = RING, COL = 0.080f;                               // 扎住的那一截多高
	for (int i = 0; i < N * N; i++) {
		float u = (i % N) * s - half, v = (i / N) * s - half;
		if (far[i] > reach_at(u, v) + s * 1.5f) c.hole[i] = 1;
		c.fat[i] = far[i] > ring + COL ? mix(0.24f, 1.15f, sat((far[i] - ring - COL) / 0.03f)) : mix(1.0f, 0.24f, step01(0.10f, 0.02f, std::fabs(far[i] - ring - 0.02f)));          // 脖子那儿布挤得紧
	}
	v3 sx = norm(cross(TIP, V(0, 0, 1))), sz = cross(sx, TIP);
	const int UP = 1500, SQUEEZE = 1200, REST = 1900;
	c.fall(UP + SQUEEZE + REST, inside, [&](int t) {
		float k = sat(t / (float)UP), up = k * k * (3 - 2 * k), z = sat((t - UP) / (float)SQUEEZE);
		#pragma omp parallel for schedule(static)
		for (int i = 0; i < N * N; i++) {
			float f = far[i];
			if (c.hole[i]) continue;
			if (t < UP + SQUEEZE) {                                          // 四边提起来，往脖子上收：收成一褶一褶，上头撇开
				if (f < ring - 0.012f) continue;
				float th = ang[i] + 0.45f * z, past = f - ring, open = std::fmax(past - COL, 0.0f);
				float pleat = 0.38f + 0.62f * std::fabs(std::cos(17.0f * ang[i] + 1.9f * std::sin(2.0f * ang[i] + 0.7f) + 1.1f * std::sin(5.0f * ang[i])));
				float rr = mix(0.150f + past * 0.2f, 0.044f * pleat + open * 0.42f, z), hh = past * mix(0.75f, 0.95f, z);
				v3 g = NECK + (sx * std::cos(th) + sz * std::sin(th)) * rr + TIP * hh;
				v3 flat = V(0.010f + f * std::cos(ang[i]), 0.004f, f * std::sin(ang[i]));
				g = mix(flat, g, up) + V(0, 0.10f * std::sin(3.14159f * k), 0);
				c.x[i] = mix(c.x[i], g, past > COL ? 0.004f + 0.012f * up : 0.030f);
			}
		}
		if (t == UP + SQUEEZE) for (int i = 0; i < N * N; i++) if (far[i] > ring - 0.008f && far[i] < ring + COL) { c.w[i] = 0; c.q[i] = c.x[i]; }      // 扎住了
		if (t > UP + SQUEEZE && t < UP + SQUEEZE + 900) for (int i = 0; i < N * N; i++) if (c.w[i] == 0) { c.x[i].y -= 0.018f / 900; c.x[i].x += 0.014f / 900; }          // 坐久了塌一点，往一边歪
		if (t == UP + SQUEEZE) c.damp = 0.985f;
	});
	CLOTH_.cork = {NECK + V(0.014f, -0.018f, 0) + TIP * 0.03f}; CLOTH_.cork_r = 0.040f;
	CLOTH_.add(c); CLOTH_.take(0.0033f, 0.0029f);
}
static const v3 TIED = NECK + V(0.014f, -0.018f, 0);                   // 塌完了脖子在这儿
static const strand CORD = [] {                                        // 脖子上缠的麻绳
	strand k; k.r = 0.0082f; k.id = 41; k.tone = 1.55f;
	v3 sx = norm(cross(TIP, V(0, 0, 1))), sz = cross(sx, TIP);
	for (int i = 0; i <= 4 * 16; i++) { float a = i / 16.0f * 6.2831853f, r = 0.0475f + 0.0025f * gn(V(a * 0.7f, 0.5f, 0), 731); k.q.push_back(TIED + (sx * std::cos(a + 0.6f) + sz * std::sin(a + 0.6f)) * r + TIP * (0.000f + i / 16.0f * 0.0118f + 0.0020f * gn(V(a * 0.8f, 4.5f, 0), 732))); }
	return k.finish();
}();
static const strand KN = trefoil(TIED + TIP * 0.022f + V(-0.004f, 0.0f, 0.060f), V(0.15f, 0.1f, 1), V(0.3f, 1, 0), 0.0230f, 0.0082f, 42, 1.55f, 0.6f, 0.5f);

// 绳尾：长的那根贴着布垂下来，拖在地上；短的一根翘在左边
static const strand E1 = lay({V(0.088f, 0.316f, 0.074f), V(0.093f, 0.300f, 0.100f), V(0.100f, 0.262f, 0.110f), V(0.112f, 0.222f, 0.130f), V(0.127f, 0.176f, 0.146f), V(0.138f, 0.130f, 0.155f), V(0.150f, 0.080f, 0.178f), V(0.166f, 0.034f, 0.194f), V(0.190f, 0.0092f, 0.214f), V(0.232f, 0.0080f, 0.230f), V(0.280f, 0.0082f, 0.214f), V(0.322f, 0.0084f, 0.232f), V(0.348f, 0.0082f, 0.264f)}, 0.0078f, 43, 1.45f, 1.0f);
static const strand E2 = lay({V(0.080f, 0.320f, 0.074f), V(0.064f, 0.322f, 0.094f), V(0.044f, 0.308f, 0.106f), V(0.032f, 0.282f, 0.110f), V(0.026f, 0.256f, 0.114f)}, 0.0078f, 44, 1.45f, 1.0f);

// 补丁：左前鼓出来的那片上，线脚粗。返回离补丁边多远，里头为负
static float patch(float t, float a, float* along) {
	float x = t - 0.612f, y = a - 1.040f, c = std::cos(0.22f), s = std::sin(0.22f), u = c * x + s * y, v = -s * x + c * y;
	u += 0.004f * gn(V(v * 26.0f, 0.5f, 0), 742); v += 0.004f * gn(V(u * 26.0f, 1.5f, 0), 743) + 0.10f * u;
	float dx = std::fabs(u) - 0.066f, dy = std::fabs(v) - 0.052f;
	*along = dx > dy ? v : u;
	return dx > 0 && dy > 0 ? std::sqrt(dx * dx + dy * dy) : std::fmax(dx, dy);
}
static inline float stitch(float d, float al) { float f = al / 0.0135f; f = std::fabs(f - std::floor(f) - 0.5f); return step01(0.0013f, 0.0006f, std::fabs(d + 0.0035f + (f - 0.25f) * 0.006f)) * step01(0.36f, 0.30f, f); }        // 一针一针，斜着
static float stitched(const hit& q) {
	float al, d = patch(q.t, q.a, &al);
	if (d > 0.02f) return 0.0f;
	return -0.0013f * step01(0.0006f, -0.0006f, d) + 0.0010f * bell(d + 0.0035f, 0.004f) - 0.0014f * stitch(d, al) - 0.0008f * bell(d - 0.007f, 0.005f) * std::sin(al * 470.0f);
}

static void build(v3 p, hit& h) {
	hit c = cloth(p, CLOTH_, 1);
	if (std::fabs(c.d) < 0.0079f && c.t + c.a > 0) {
		float u = c.t - HALF, v = c.a - HALF; cut(c, reach_at(u, v) - std::sqrt(u * u + v * v), 0.002f);
		// 箱角把布磨穿了
		v3 a = in_box(p); float e = len(V(a.x + CASE.x, a.y - CASE.y, a.z - CASE.z) * V(0.75f, 1.0f, 1.0f));
		if (e < 0.06f) {
			cut(c, e - 0.017f - 0.010f * gn(V(c.t * 90.0f, c.a * 90.0f, 0.5f), 744) - 0.004f * gn(V(c.t * 300.0f, c.a * 300.0f, 0.5f), 745), 0.0015f);
			c.worn = std::fmax(c.worn, step01(0.060f, 0.020f, e));
			hit k; k.mat = WOOD; k.id = 21; k.d = brick(a, CASE + V(0.0010f, 0.0010f, 0.0010f), 0.006f); k.t = a.x; k.a = a.y; k.b = a.z; k.L = CASE.x; k.W = CASE.y; k.worn = 0.35f; k.tone = 0.9f; k.deep = 0.4f; put(h, k);
		}
	}
	put(h, c);
	for (const strand* k : {&CORD, &KN, &E1, &E2}) put(h, rope(p, *k));
}
extern "C" void prepare() { tie_up(); cast(1.5f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return step01(0.115f, 0.035f, p.y + 0.050f * gn(p * V(8, 3, 8), 741) + 0.020f * gn(p * V(30, 9, 30), 746)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat != CLOTH) return;
	float al, d = patch(q.t, q.a, &al);
	if (d < 0.0f) { c.alb = c.alb * (0.52f + 0.12f * gn(V(q.t * 210.0f + q.a * 150.0f, q.a * 26.0f, 0.5f), 747)); }
	c.alb = c.alb * mix(1.0f, 0.42f, bell(d - 0.0006f, 0.0014f));
	c.alb = mix(c.alb, V(0.46f, 0.44f, 0.38f), 0.80f * stitch(d, al));
	c.alb = c.alb * mix(1.0f, 1.45f, q.worn * step01(-0.1f, 0.3f, gn(p * 60.0f, 748)));
	// 泡过的印子：湿的那截上沿一道深边
	float tide = p.y + 0.050f * gn(p * V(8, 3, 8), 741) + 0.020f * gn(p * V(30, 9, 30), 746) - 0.128f;
	c.alb = c.alb * mix(1.0f, 0.76f, bell(tide, 0.0038f) * step01(-0.15f, 0.30f, gn(p * V(16, 5, 16), 751)) + 0.40f * step01(0.0f, -0.03f, tide));
	// 朝天的那些面淋透了
	float up = step01(0.35f, 0.85f, n.y + 0.25f * gn(p * 26.0f, 749));
	c.alb = c.alb * mix(1.0f, 0.62f, up); c.damp = std::fmax(c.damp, 0.7f * up);
	// 溅上来的泥点
	cell w = worley(p * V(95, 80, 95), 750); float spot = step01(0.34f, 0.10f, w.f1 + 0.25f * rnd(w.id + 7)) * (rnd(w.id) < 0.75f * step01(0.10f, 0.01f, p.y) ? 1.0f : 0.0f);
	c.alb = mix(c.alb, V(0.100f, 0.082f, 0.062f), 0.8f * spot);
}
#include "goods_end.hpp"
