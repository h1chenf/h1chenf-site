// 摞着的碗：四只碗，四户人家的，大小、料子都不一样，搁在一块石头上淋雨。最底下是粗陶的，上头一只木头旋的裂了一道，再上头一只打铁的锈穿了边，
// 顶上是一只带把的小杯，豁了口，接满了雨。旁边还有一只扣着的，摔掉了小半边。
#include "core.hpp"
static const box BOX{V(-0.27f, -0.03f, -0.20f), V(0.31f, 0.33f, 0.24f)};
static const float CELL = 0.0026f, LOW = 0.075f;
#include "goods.hpp"

struct bowl { v3 at; float yaw, pitch, roll, R, H, foot, wall, bulge; int mat, id; };          // 在哪（碗底正中）、怎么歪、口多大、多深、底多大、壁多厚（一半）、肚子鼓多少
static const float BASE = 0.066f;                                      // 垫着的石头多高
static const bowl B0{V(0.0f, BASE - 0.002f, 0.0f), 0.0f, 0.03f, 0.045f, 0.1180f, 0.080f, 0.052f, 0.0052f, 0.55f, CLAY, 1};
static const bowl B1{V(-0.006f, BASE + 0.036f, 0.004f), 0.9f, -0.05f, -0.070f, 0.0990f, 0.072f, 0.044f, 0.0048f, 0.75f, WOOD, 2};
static const bowl B2{V(0.010f, BASE + 0.069f, -0.003f), 2.1f, 0.04f, 0.085f, 0.0905f, 0.056f, 0.036f, 0.0026f, 0.60f, IRON, 3};
static const bowl B3{V(0.000f, BASE + 0.098f, 0.003f), 0.3f, -0.030f, -0.035f, 0.0690f, 0.072f, 0.046f, 0.0044f, 0.55f, CLAY, 4};
static const bowl B4{V(0.196f, 0.0600f, 0.070f), 0.7f, 3.14159f - 0.10f, 0.16f, 0.0840f, 0.060f, 0.034f, 0.0046f, 0.65f, CLAY, 5};          // 扣着的那只
static float prof(const bowl& b, float y) { float u = sat(y / b.H); return mix(b.foot, b.R, mix(u, std::pow(u, 0.60f), b.bulge)); }
static hit bowl_(v3 p, const bowl& b) {
	hit h; h.mat = b.mat; h.id = b.id; v3 q = into(p - b.at, b.yaw, b.pitch, b.roll); float rho = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x), c = std::cos(th), s = std::sin(th);
	float far = std::fmax(rho - b.R - (b.id == 4 ? 0.034f : 0.012f), std::fmax(-q.y - 0.004f, q.y - b.H - 0.012f)); if (far > 0.03f) { h.d = far - 0.004f; return h; }
	float wob = b.R * 0.022f * gn(V(c * 1.1f, q.y * 6.0f + b.id * 3.0f, s * 1.1f), 731), lip = b.H + b.R * 0.030f * gn(V(c * 1.4f, b.id * 5.0f, s * 1.4f), 732), r = prof(b, q.y) + wob;
	float slope_ = (prof(b, q.y + 0.004f) - prof(b, q.y - 0.004f)) / 0.008f, k = 1.0f / std::sqrt(1.0f + sqr(clampf(slope_, 0.0f, 2.2f))), wall = std::fabs(rho - r) * k - b.wall * (1.0f + 0.5f * step01(0.03f, 0.0f, q.y));
	float d = smax(wall, q.y - lip, b.wall * 0.8f); d = std::fmin(d, std::sqrt(sqr(rho - r) + sqr(q.y - lip + b.wall * 0.6f)) - b.wall * (b.mat == IRON ? 1.45f : 1.18f));          // 口沿圆一圈
	float bottom = std::fmax(rho - prof(b, 0.0f) - wob, std::fabs(q.y - b.wall) - b.wall); d = smin(d, bottom, 0.004f); if (b.mat != IRON) d = smin(d, std::sqrt(sqr(rho - b.foot * 0.86f) + sqr(q.y + 0.0015f)) - 0.0050f, 0.004f);          // 圈足
	d = std::fmax(d, -q.y - 0.0065f);
	h.t = th * b.R; h.a = q.y; h.b = rho - r; h.L = 1; h.W = 0.5f; h.tone = b.id == 1 ? 0.85f : b.id == 4 ? 1.25f : b.id == 5 ? 1.02f : 1.0f; h.deep = 0.30f; h.worn = b.mat == WOOD ? 0.55f : 0.0f;
	if (b.mat == WOOD) { h.t = q.x; h.a = q.z; h.b = q.y + 0.07f; float cr = std::fabs(wrapped(th - 1.35f - 0.10f * gn(V(q.y * 40.0f, 0.5f, 0), 733)) * rho); d = smax(d, 0.0026f * step01(0.012f, 0.070f, q.y) - cr, 0.0008f); }      // 木碗从口上裂下来一道
	if (b.id == 4) d = smax(d, -(len(V(wrapped(th - 0.95f) * b.R * 0.75f, (q.y - b.H - 0.002f) * 1.15f, 0)) - 0.0170f + 0.004f * gn(q * 120.0f, 734)), 0.0010f);
	if (b.id == 4) { v3 e = V(rho * std::cos(th - 2.75f) - b.R * 0.93f, q.y - 0.034f, rho * std::sin(th - 2.75f)); float ring = std::sqrt(sqr(std::sqrt(sqr(e.x * 1.10f) + sqr(e.y)) - 0.0205f) + sqr(e.z * 0.72f)) - 0.0052f; d = smin(d, std::fmax(ring, prof(b, q.y) + wob - rho - 0.001f), 0.004f); }      // 杯把
	if (b.id == 3) d = smax(d, 0.5f * (0.35f + gn(V(c * 4.0f, q.y * 60.0f, s * 4.0f), 735) - 1.05f * step01(b.H - 0.022f, b.H + 0.002f, q.y) + 0.45f * step01(0.6f, -0.2f, std::cos(th - 2.6f))) * 0.03f * -1.0f - 0.012f, 0.0008f) ;      // 铁碗的边锈穿了几处
	if (b.id == 5) d = smax(d, -(wrapped(th - 0.35f) * b.R * 0.8f > 0 ? 1.0f : 1.0f) * (std::fmax(std::fabs(wrapped(th - 0.55f)) * rho - 0.042f - 0.35f * q.y + 0.006f * gn(V(q.y * 60.0f, th * 6.0f, 0.5f), 736), 0.014f - q.y)), 0.0010f);          // 扣着的那只摔掉小半边
	h.d = d * 0.80f; return h;
}
static hit cobble(v3 p, v3 c, v3 r, float yaw, float roll, int id, float tone = 0.8f) {
	hit h; h.mat = STONE; h.id = id; h.tone = tone; v3 e = p - c; float far = len(e) - std::fmax(r.x, std::fmax(r.y, r.z)); if (far > 0.05f) { h.d = far - 0.015f; return h; }
	v3 q = into(e, yaw, 0.0f, roll); float m = std::fmin(r.x, std::fmin(r.y, r.z)); h.d = (len(V(q.x / r.x, q.y / r.y, q.z / r.z)) - 1.0f) * m * 0.9f; for (int i = 0; i < 7; i++) { v3 n = norm(V(rnd1(id * 7 + i, 751) - 0.5f, 0.6f * (rnd1(id * 7 + i, 752) - 0.4f), rnd1(id * 7 + i, 753) - 0.5f)); h.d = smax(h.d, dot(q, n) - 0.84f * len(V(n.x * r.x, n.y * r.y, n.z * r.z)), 0.06f * m); }
	h.t = q.x; h.a = q.y; h.b = q.z; h.d += 0.05f * m * gn(q * (2.2f / m), 754); return h;
}
static float rainy(v3 p, const bowl& b, float y) { v3 q = into(p - b.at, b.yaw, b.pitch, b.roll); return std::fmax(p.y - y, std::fmax(std::sqrt(q.x * q.x + q.z * q.z) - prof(b, q.y), 0.004f - q.y)); }
static void build(v3 p, hit& h) {
	for (const bowl* b : {&B0, &B1, &B2, &B3, &B4}) put(h, bowl_(p, *b));
	{ hit w; w.mat = WATER; w.id = 9; w.d = rainy(p, B3, B3.at.y + 0.0620f); put(h, w); w.d = rainy(p, B2, B2.at.y + 0.044f); if (p.y > B2.at.y) put(h, w); }
	// 垫着的石头：顶面削平了
	{ hit s = cobble(p, V(0.002f, 0.022f, 0.004f), V(0.162f, 0.060f, 0.135f), 0.35f, 0.03f, 61, 0.85f); s.d = smax(s.d, p.y - BASE - 0.002f * gn(p * 24.0f, 737), 0.008f); put(h, s); }
	if (p.y < 0.06f) {
		put(h, cobble(p, V(-0.196f, 0.010f, 0.090f), V(0.030f, 0.020f, 0.026f), 0.8f, 0.0f, 62));
		// 掉下来的两片
		for (int i = 0; i < 2; i++) { v3 c = i ? V(0.255f, 0.008f, 0.150f) : V(0.120f, 0.0085f, 0.172f); v3 q = into(p - c, i ? 1.1f : -0.5f, i ? 0.12f : -0.15f, i ? 0.10f : 0.2f); hit t; t.mat = CLAY; t.id = 6 + i; t.tone = 1.02f; t.t = q.x; t.a = q.z + 0.05f; t.b = q.y; float R = 0.075f, dome = len(q + V(0, R - 0.004f, 0)) - R, cut_ = 9.0f; (void)cut_; float e = -9.0f; int n = i ? 4 : 5; for (int j = 0; j < n; j++) { float g = j * 6.2831853f / n + 0.8f * rnd1(i * 9 + j, 738); e = std::fmax(e, q.x * std::cos(g) + q.z * std::sin(g) - (i ? 0.015f : 0.024f) * (0.75f + 0.5f * rnd1(i * 9 + j, 739)) + 0.002f * gn(V(q.x * 160.0f, q.z * 160.0f, j), 740)); } t.d = smax(std::fabs(dome) - 0.0044f, e, 0.0012f) * 0.9f; put(h, t); }
		float o = std::sqrt(sqr((p.x) / 1.2f) + sqr(p.z)) - 0.112f; if (o < 0.12f) put(h, silt(p, std::fmax(o, -0.03f), 0.018f, 0.070f, 95));
	}
}
extern "C" void prepare() { cast(1.5f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.55f * step01(0.10f, 0.03f, p.y); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat == CLAY && (q.id == 1 || q.id == 5 || q.id >= 6)) {           // 粗陶碗：里外上过一道灰釉，底下一圈没沾到
		float line = (q.id == 1 ? 0.030f : 0.020f) + 0.006f * gn(V(q.t * 20.0f, 0.5f, 0), 741), g = step01(line - 0.002f, line + 0.002f, q.a) * (1.0f - step01(0.18f, 0.28f, gn(p * 60.0f, 742))); c.alb = mix(c.alb, V(0.190f, 0.185f, 0.170f) * (1.0f + 0.25f * gn(p * 30.0f, 743)), 0.9f * g); c.rough = mix(c.rough, 0.40f + 0.10f * gn(p * 25.0f, 744), g);
		float band = q.id == 1 ? bell(q.a - 0.058f - 0.0015f * gn(V(q.t * 14.0f, 0.5f, 0), 745), 0.0030f) : 0.0f; c.alb = c.alb * mix(1.0f, 0.40f, band * step01(-0.35f, 0.0f, gn(V(q.t * 26.0f, q.a * 90.0f, 0.5f), 746)));      // 口沿下头拿笔转了一圈
	}
	if (q.mat == CLAY && q.id == 4) { float used = bell(q.a - 0.055f, 0.014f); c.alb = c.alb * mix(0.62f, 0.90f, used); c.rough = mix(c.rough, 0.46f, 0.6f * used); }      // 小杯没上釉，口沿让嘴磨滑了
	if (q.mat == WOOD) { c.alb = c.alb * 0.80f; c.rough = mix(c.rough, 0.60f, 0.5f); }
}
#include "goods_end.hpp"
