// 寄居巷第二家门口：住下过，又收拾好了，等着走。箱子都重新捆过，绳子是短的接的，封条早就裁开了。
// 当中空着一个位置：一块板搭在两头，日子久了坐得往下弯，毯子叠在上头，坐出两瓣窝；右手边的箱角让胳膊肘磨圆了。
#include "core.hpp"
static const box BOX{V(-1.30f, -0.03f, -0.42f), V(1.32f, 0.74f, 0.56f)};
static const float CELL = 0.0052f, LOW = 0.16f;
#define OWNED
#include "case.hpp"

// ---- 左边：四根方柱当腿的长箱，离地一截 ----
static const v3 R1 = V(0.400f, 0.128f, 0.198f);
static const seat S1{V(-0.832f, 0.196f, -0.020f), -0.30f, 0.0f, 0.012f};
static const float LID1 = 0.066f;
static void legged(v3 p, hit& h) {
	v3 l = in_(p, S1); float far = std::fmax(std::fmax(std::fabs(l.x) - R1.x, std::fabs(l.z) - R1.z), std::fmax(l.y - R1.y - 0.03f, -l.y - 0.215f)) - 0.02f; if (far > 0.10f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	bool f = l.z > 0, r = l.x > 0; const float TH = 0.0105f, yb = 0.5f * (LID1 - R1.y), hb = 0.5f * (LID1 + R1.y) - 0.001f;
	wall(h, f ? V(l.x, l.y - yb, l.z - R1.z + 0.010f) : V(-l.x, l.y - yb, -l.z - R1.z + 0.010f), R1.x - 0.026f, hb, 2, false, f ? 11 : 14, TH, 0.52f, 0.85f);
	wall(h, r ? V(-l.z, l.y - yb, l.x - R1.x + 0.010f) : V(l.z, l.y - yb, -l.x - R1.x + 0.010f), R1.z - 0.026f, hb, 2, false, r ? 17 : 20, TH, 0.52f, 0.80f);
	for (int i = 0; i < 4; i++) {                                         // 腿：方的，底下劈细了一点，外头比箱板凸出来
		float gx = i & 1 ? 1.0f : -1.0f, gz = i & 2 ? 1.0f : -1.0f; if (std::fabs(l.x * gx - R1.x) > 0.12f || std::fabs(l.z * gz - R1.z) > 0.12f) continue;
		hit k = board(l, {V(gx * (R1.x - 0.018f), 0.5f * (LID1 - 0.200f), gz * (R1.z - 0.018f)), V(0.5f * (LID1 + 0.200f), 0.0205f, 0.0205f), 0, 0, Q, 31 + i, false, 0.006f}); k.d += 0.05f * std::fmax(0.0f, -0.128f - l.y); k.deep = 0.75f; put(h, k);
	}
	put(h, board(l, {V(0, -R1.y + 0.012f, 0), V(R1.x - 0.03f, 0.0100f, R1.z - 0.03f), 0, 0, 0, 37, true, 0.004f}));
	// 盖子：两块厚板，右头前沿让手磨凹了一块
	float dish = 0.010f * bell(l.x + 0.10f, 0.095f) * step01(0.05f, 0.22f, l.z);
	for (int i = 0; i < 2; i++) { hit k = board(l, {V(0.003f * (i ? 1 : -1), LID1 + 0.034f + 0.001f * i, i ? 0.105f : -0.106f), V(R1.x + 0.016f, 0.0310f, i ? 0.1070f : 0.1030f), 0, 0, 0.002f * (i ? 1 : -1), 38 + i, true, 0.0085f, 0.002f, i ? 0.003f : -0.002f}); if (i) { k.d += dish; k.worn = std::fmin(1.0f, dish / 0.007f); } k.deep = 0.55f; put(h, k); }
	hit c; c.id = 9; c.tone = 0.2f; c.d = brick(l - V(0, yb, 0), V(R1.x - 0.030f, hb - 0.004f, R1.z - 0.030f), 0.002f); c.t = l.x; c.a = l.y; c.b = l.z; put(h, c);
}
// ---- 弯木片箍的圆盒，搁在长箱右头，手边 ----
static const seat SR{out_(V(0.226f, LID1 + 0.066f + 0.078f, -0.012f), S1), 0.5f, 0.0f, 0.0f};
static const float RR = 0.150f, HR = 0.077f;
static void round_(v3 p, hit& h) {
	v3 l = in_(p, SR); float rho = std::sqrt(l.x * l.x + l.z * l.z), far = std::fmax(rho - RR - 0.01f, std::fabs(l.y) - HR - 0.012f); if (far > 0.08f) { h.d = std::fmin(h.d, far - 0.01f); return; }
	float th = std::atan2(l.x, l.z), wob = 0.0022f * std::cos(2 * th + 0.7f) + 0.0014f * std::cos(3 * th); bool lid = l.y > 0.022f; float r0 = RR + wob - (lid ? 0.0f : 0.0065f), lap = lid ? step01(0.62f, 0.60f, th) * step01(-0.05f, -0.03f, th) : step01(1.02f, 1.00f, th) * step01(0.30f, 0.32f, th);
	hit s; s.id = lid ? 41 : 42; s.t = th * RR; s.a = l.y; s.b = rho - r0; s.L = 0.47f; s.W = lid ? 0.030f : 0.055f; s.deep = 0.32f; s.tone = lid ? 0.92f : 0.80f; s.worn = lid ? 0.35f : 0.1f; float in = 0.0f;
	s.d = smax(rho - r0 - 0.0024f * lap, std::fmax(l.y - HR, (lid ? 0.0235f : -HR) - l.y), 0.0040f); if (!lid) s.d = std::fmax(rho - r0 - 0.0024f * lap, std::fabs(l.y + 0.028f) - 0.049f); (void)in; put(h, s);
	{ hit t = board(l, {V(0, HR - 0.001f, 0), V(RR - 0.004f, 0.0045f, RR - 0.004f), 0.3f, 0, 0, 43, true, 0.003f}); t.d = std::fmax(t.d, rho - RR + 0.0040f - wob); t.deep = 0.4f; put(h, t); }
	for (int i = 0; i < 4; i++) { float y = lid ? 0.036f + 0.0105f * i : -0.064f + 0.022f * i, a0 = lid ? 0.585f : 0.985f; v3 c = V(std::sin(a0 - 0.045f) * (r0 + 0.0030f), y, std::cos(a0 - 0.045f) * (r0 + 0.0030f)); put(h, nail(l, c, V(c.x, 0, c.z), 0.0030f, 720 + i + (lid ? 0 : 4))); }      // 搭口拿小钉子铆住
}
// ---- 当中：一块板搭在两头，坐弯了；叠起来的毯子 ----
static const seat S3{V(0.022f, 0.236f, 0.014f), 0.035f, 0.0f, -0.010f};
static const float HALF = 0.455f, THICK = 0.0150f;
static float sag(float x) { return -0.044f * std::exp(-sqr((x + 0.01f) / 0.245f)); }                // 板往下弯多少
static float dent(float x, float z) { return bell(std::sqrt(sqr((x + 0.072f) / 0.082f) + sqr((z - 0.012f) / 0.125f)), 1.0f) + bell(std::sqrt(sqr((x - 0.070f) / 0.082f) + sqr((z - 0.006f) / 0.125f)), 1.0f); }      // 两瓣，坐出来的
static void sitting(v3 p, hit& h) {
	v3 l = in_(p, S3); float far = brick(l - V(0, 0.02f, 0.01f), V(HALF + 0.02f, 0.13f, 0.20f), 0.0f); if (far > 0.10f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	float s = sag(l.x); v3 q = V(l.x, l.y - s, l.z); { hit k = board(q, {V(0, 0, 0), V(HALF, THICK, 0.142f), 0, 0, 0, 44, true, 0.0085f, 0.0f, 0.002f}); k.d *= 0.93f; k.deep = 0.50f; k.worn = 0.85f * step01(0.36f, 0.20f, std::fabs(l.x + 0.01f)) * step01(-0.02f, 0.12f, l.z); k.tone = 0.96f;
		float crack_ = std::fabs(q.z + 0.052f + 0.010f * gn(V(q.x * 5.0f, 0.5f, 0), 767) + 0.002f * gn(V(q.x * 40.0f, 0.5f, 0), 768)) - 0.0022f * step01(0.10f, 0.44f, q.x); if (q.x > 0.08f) k.d = smax(k.d, -crack_, 0.0012f); put(h, k); }      // 右头裂了一道
	// 毯子：叠了四层，前沿是折过来的圆边，两头没对齐；坐的地方压得只剩两指厚
	const float Y0 = THICK - 0.001f; float D = sat(dent(l.x, l.z)), full = 0.080f + 0.007f * gn(V(l.x * 7.0f, 0.5f, l.z * 7.0f), 756), top = Y0 + mix(full, 0.022f, D) + 0.006f * bell(D - 0.35f, 0.25f), hx = 0.212f, hz = 0.158f + 0.006f * gn(V(l.x * 8.0f, 2.5f, 0), 758);
	float t = (q.y - Y0) / std::fmax(top - Y0, 0.004f), layer = std::floor(clampf(t * 4.0f, 0.0f, 3.99f)), f = t * 4.0f - layer - 0.5f; int L_ = (int)layer; float slip = 0.016f * (rnd1(L_, 759) - 0.5f), side = 0.030f * (rnd1(L_, 769) - 0.5f);
	hx += 0.008f * gn(V(l.z * 9.0f, 1.5f, layer * 3.0f), 757); float e = std::fmax(std::fabs(l.x + 0.002f + side) - hx + 0.010f * f * f, std::fabs(l.z - 0.010f) - hz - slip + 0.016f * f * f);
	float d = smax(e, std::fmax(q.y - top, Y0 - 0.004f - q.y), 0.016f); d += 0.0050f * step01(0.12f, 0.0f, std::fabs(std::fabs(f) - 0.5f)) * step01(-0.035f, -0.004f, e); d += 0.0024f * gn(V(l.x * 26.0f, l.y * 20.0f, l.z * 10.0f), 760) * (1.0f - 0.6f * D);
	hit k; k.mat = CLOTH; k.id = 63; k.d = d * 0.75f; bool up = q.y > top - 0.008f; k.t = l.x; k.a = up ? l.z : q.y + layer * 0.3f; k.tone = 0.66f + 0.24f * D; k.worn = D; put(h, k);
}
// 板的两头：左边三片石头摞着，右边一截锯剩的木墩
struct rock { v3 c, r; float yaw, roll; int id; };
static const rock RK[] = {{V(-0.372f, 0.026f, 0.000f), V(0.120f, 0.048f, 0.140f), 0.35f, 0.02f, 81}, {V(-0.384f, 0.098f, 0.008f), V(0.098f, 0.044f, 0.126f), -0.50f, -0.04f, 82}, {V(-0.366f, 0.174f, 0.000f), V(0.108f, 0.046f, 0.118f), 0.80f, 0.03f, 83}};
static hit stone(v3 p, const rock& k) {
	v3 l = into(p - k.c, k.yaw, 0.0f, k.roll); float far = len(l) - 0.22f; hit h; h.mat = STONE; h.id = k.id; h.t = l.x; h.a = l.y; h.b = l.z; h.tone = 0.78f; if (far > 0.05f) { h.d = far; return h; }
	plane f[11]; for (int i = 0; i < 9; i++) { float a = 0.698f * i + 0.5f * rnd1(k.id * 9 + i, 737), u = 0.35f * (rnd1(k.id * 9 + i, 738) - 0.5f); v3 n = norm(V(std::cos(a), u, std::sin(a))); f[i] = {n, len(n * k.r) * (0.84f + 0.18f * rnd1(k.id * 9 + i, 739))}; }
	f[9] = {norm(V(0.03f, 1, 0.05f)), k.r.y * 0.86f}; f[10] = {V(0, -1, 0), k.r.y * 0.90f}; h.d = hull(l, f, 11, 0.012f) + 0.0040f * fbm(l * V(9, 30, 9) + V(k.id, 0, 0), 3, 740); return h;
}
static const seat ST{V(0.378f, 0.106f, 0.004f), 0.7f, 0.02f, -0.015f};
static hit stump(v3 p) {
	v3 l = in_(p, ST); hit h; h.id = 45; h.L = 0.11f; h.W = 0.10f; h.deep = 0.9f; h.tone = 0.8f; float th = std::atan2(l.x, l.z), rho = std::sqrt(l.x * l.x + l.z * l.z), r = 0.096f + 0.008f * std::cos(2 * th + 0.5f) + 0.005f * std::cos(3 * th + 1.7f) + 0.012f * step01(0.02f, -0.11f, l.y) + 0.004f * gn(V(std::cos(th) * 2.0f, l.y * 4.0f, std::sin(th) * 2.0f), 770);
	h.t = l.y; h.a = l.x; h.b = l.z; h.d = smax(rho - r, std::fabs(l.y) - 0.106f, 0.006f) * 0.92f; return h;
}
// ---- 右边：两道铁箍的高箱，封条裁开了，左上角磨圆 ----
static const v3 R4 = V(0.255f, 0.218f, 0.212f);
static const seat S4{V(0.742f, 0.224f, -0.050f), 0.32f, 0.0f, 0.014f};
static const float LID4 = 0.118f;
static const outline LOCK = eye(0.0270f, 0.0380f, -0.0450f), KEY_ = eye(0.0060f, 0.0110f, -0.0155f, 8);
static float elbow(v3 l) { v3 c = V(l.x + R4.x, l.y - R4.y - 0.006f, l.z - 0.105f); return 0.030f * bell(c.z, 0.075f) * sat(1.0f - 0.0f) * step01(0.13f, 0.0f, len(V(c.x, c.y, 0))); }
static void hooped(v3 p, hit& h) {
	v3 l = in_(p, S4); float far = brick(l, R4 + V(0.02f, 0.02f, 0.02f), 0.0f); if (far > 0.10f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	const float TH = 0.0115f, G = 0.0065f, yb = 0.5f * (LID4 - R4.y), hb = 0.5f * (LID4 + R4.y) - 0.0012f, yl = 0.5f * (LID4 + R4.y), hl = 0.5f * (R4.y - LID4) - 0.0012f; bool f = l.z > 0, r = l.x > 0; hit w;
	{ v3 m = f ? V(l.x, l.y - yb, l.z - R4.z) : V(-l.x, l.y - yb, -l.z - R4.z), n = m; n.y = l.y - yl; n.z -= G; wall(w, m, R4.x, hb, 3, false, f ? 71 : 74, TH, 0.55f, 0.80f); wall(w, n, R4.x + G, hl, 1, false, f ? 77 : 78, TH, 0.52f, 0.92f); }
	{ v3 m = r ? V(-l.z, l.y - yb, l.x - R4.x) : V(l.z, l.y - yb, -l.x - R4.x), n = m; n.y = l.y - yl; n.z -= G; wall(w, m, R4.z - 0.020f, hb, 3, false, r ? 79 : 82, TH, 0.55f, 0.76f); wall(w, n, R4.z + G - 0.022f, hl, 1, false, r ? 85 : 86, TH, 0.52f, 0.90f); }
	wall(w, l.y > 0 ? V(l.x, -l.z, l.y - R4.y - 0.0060f) : V(l.x, l.z, -l.y - R4.y), R4.x + (l.y > 0 ? G + 0.003f : -0.02f), R4.z + (l.y > 0 ? G + 0.003f : -0.02f), 2, false, l.y > 0 ? 87 : 89, l.y > 0 ? 0.0100f : TH, 0.55f, 0.95f);
	float el = elbow(l), cx = l.x + R4.x + G, cy = R4.y + 0.006f - l.y; if (el > 0.001f) { float round = std::sqrt(sqr(std::fmax(el * 1.35f - cx, 0.0f)) + sqr(std::fmax(el * 1.35f - cy, 0.0f))) - el * 1.35f; w.d = std::fmax(w.d, cx < 0.05f && cy < 0.05f ? round : -9.0f); w.worn = std::fmax(w.worn, sat(el / 0.018f) * step01(0.05f, 0.02f, std::fmin(cx, cy))); }
	put(h, w); { hit c; c.id = 9; c.tone = 0.22f; c.d = brick(l, R4 - V(0.022f, 0.022f, 0.022f), 0.002f); c.t = l.x; c.a = l.y; c.b = l.z; put(h, c); }
	for (float g : {-1.0f, 1.0f}) {                                       // 两道铁箍：从后头翻过盖子，折到前脸，末了收成叶子尖
		float x = l.x - g * 0.150f; if (std::fabs(x) > 0.09f) continue; float yy = l.y - LID4, top = l.y - R4.y - 0.006f, fr = l.z - R4.z - G, s = std::fmax(top, fr), a = l.y > R4.y - 0.02f && top > fr ? 0.2f : LID4 - l.y, hw = 0.0165f * step01(0.128f, 0.090f, a); (void)yy;
		if (l.z > -R4.z) { put(h, iron(smax(std::fabs(s) - 0.0030f, std::fmax(std::fabs(x) - (a > 0.1f && a < 0.19f ? hw : 0.0165f), top < fr ? a - 0.126f : -9.0f), 0.0014f), V(l.y, x, s), 95 + (g > 0), 0.15f)); for (float y : {0.180f, 0.090f, 0.040f}) put(h, nail(l, V(g * 0.150f, y, R4.z + G + 0.0036f * (y > 0.1f ? 1 : 0)), V(0, 0, 1), 0.0056f, 730 + (int)(y * 100) + (g > 0 ? 40 : 0))); }
	}
	if (l.z > R4.z - 0.03f && std::fabs(l.x) < 0.09f && l.y > -0.03f) { v3 k = V(l.x, l.y - 0.060f, l.z - R4.z - 0.0008f); float lk = LOCK.at(k.x, k.y), d = smax(lk, std::fabs(k.z) - 0.0030f, 0.0014f); d = smax(d, -std::fmax(KEY_.at(k.x, k.y + 0.013f), 0.0005f - k.z), 0.001f); put(h, iron(d, k, 97, 0.6f)); put(h, iron(brick(V(k.x, l.y - 0.122f, k.z - 0.0085f), V(0.0120f, 0.0500f, 0.0030f), 0.0016f), k, 98, 0.6f)); }
	if (l.z > R4.z - 0.03f) {                                            // 封条：贴着盖缝拿刀裁开了，断口两边都翘着
		float gap = LID4 + 0.0f, dy = l.y - gap, curl = 0.0120f * sqr(step01(0.036f, 0.0f, std::fabs(dy))); v3 m = V(l.x, l.y, l.z - R4.z - G * step01(gap - 0.003f, gap + 0.001f, l.y) - curl);
		for (int i = 0; i < 2; i++) { hit k = seal(m - V(0, 0, 0.0012f * i), -0.078f + 0.004f * i, gap - 0.026f, i ? -0.82f : 0.76f, i ? 0.120f : 0.126f, 0.0140f, 51 + i); k.d = smax(k.d, 0.0030f - std::fabs(dy) , 0.0008f); put(h, k); }
	}
}
// ---- 高箱顶上：斜盖的小匣，一根皮提手 ----
static const seat S5{out_(V(0.040f, R4.y + 0.016f + 0.066f, -0.030f), S4), -0.42f, 0.0f, 0.0f};
static const v3 R5 = V(0.150f, 0.066f, 0.108f);
static const strand GRIP = lay({V(-0.062f, R5.y - 0.010f, -0.030f), V(-0.060f, R5.y + 0.016f, -0.030f), V(-0.038f, R5.y + 0.036f, -0.026f), V(0.0f, R5.y + 0.040f, -0.020f), V(0.040f, R5.y + 0.032f, -0.026f), V(0.062f, R5.y + 0.012f, -0.030f), V(0.064f, R5.y - 0.012f, -0.030f)}, 0.0078f, 65, 1.0f);
static void slope_(v3 p, hit& h) {
	v3 l = in_(p, S5); float far = brick(l, R5 + V(0.02f, 0.05f, 0.02f), 0.0f); if (far > 0.09f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	float cut_ = (l.y - R5.y + 0.30f * (l.z + 0.040f)) * 0.958f; hit w; crated(w, l, {R5, 0.0080f, 1, 1, 1, false, false, false, 141, 0.36f, 0.86f}); w.d = std::fmax(w.d, cut_ + 0.010f); put(h, w);
	{ v3 m = into(l - V(0, R5.y - 0.0005f, -0.040f), 0, 0.2915f, 0); hit k = board(m, {V(0, 0.0f, 0.072f), V(R5.x + 0.007f, 0.0068f, 0.0830f), 0, 0, 0, 180, true, 0.0045f}); k.deep = 0.34f; k.worn = 0.5f * bell(l.x, 0.07f); put(h, k); hit b = board(l, {V(0, R5.y - 0.0010f, -0.074f), V(R5.x + 0.007f, 0.0068f, 0.0400f), 0, 0, 0, 181, true, 0.0045f}); b.deep = 0.34f; put(h, b); }
	{ hit g = rope(l, GRIP); g.mat = OWN; g.id = 65; g.b = 0; put(h, g); } for (float x : {-0.062f, 0.063f}) put(h, iron(brick(l - V(x, R5.y + 0.007f, -0.030f), V(0.0110f, 0.0035f, 0.0090f), 0.0014f), l, 99, 0.4f));
}
// ---- 最右：拿布包着、十字捆着的一块扁的东西，靠在高箱上，没拆过 ----
static const v3 R6 = V(0.036f, 0.278f, 0.205f);
static const seat S6{V(1.136f, 0.264f, 0.000f), 0.36f, 0.0f, 0.320f};
static void wrapped_(v3 p, hit& h) {
	v3 l = in_(p, S6); float far = brick(l, R6 + V(0.02f, 0.02f, 0.02f), 0.0f); if (far > 0.09f) { h.d = std::fmin(h.d, far - 0.02f); return; }
	float cord = std::fmin(std::fabs(l.y - 0.010f), std::fabs(l.z + 0.006f)), ey = R6.y - std::fabs(l.y), ez = R6.z - std::fabs(l.z);
	float puff = 0.0050f * gn(l * V(3, 6, 6), 761) + 0.0026f * gn(l * V(3, 16, 16), 762) - 0.0070f * bell(cord, 0.020f) + 0.0035f * std::fabs(gn(V(0, (l.y + l.z) * 15.0f, (l.y - l.z) * 5.0f), 763)) * step01(0.16f, 0.03f, std::fmin(ey, ez));
	float d = brick(l, R6 + V(puff, 0.4f * puff, 0.4f * puff), 0.0120f);
	float fold = std::fabs(ey - ez * 0.92f - 0.010f), flap = step01(0.0045f, 0.0f, fold) * step01(0.15f, 0.12f, std::fmax(ey, ez)); d += 0.0032f * flap;       // 四角像包信封一样折进去
	float lap = l.z - 0.052f - 0.05f * l.y; if (l.x < 0) lap = -9; d -= 0.0032f * step01(-0.0015f, 0.0015f, lap) * step01(0.0f, 0.02f, ez); hit k; k.mat = CLOTH; k.id = 66; k.d = d * 0.85f; k.t = l.z; k.a = l.y + (std::fabs(l.x) > R6.x - 0.008f ? 0.0f : l.x); k.tone = 0.82f; k.wet = 0.35f * step01(0.10f, -0.20f, l.y + 0.05f * gn(l * V(3, 9, 9), 764)); put(h, k);
}

// ---- 绳：短的一截一截接起来，每圈都有结 ----
static const float R = 0.0078f, o = R * 0.9f;
static strand loop_(const seat& s, v3 r, float x, float lift, int id) { auto P = [&](float a, float y, float z) { return out_(V(a, y, z), s); }; return route({P(x, r.y + lift + o, r.z + o + 0.010f), P(x + 0.006f, r.y + lift + o, -r.z - o - 0.010f), P(x, -r.y - o, -r.z - o), P(x - 0.004f, -r.y - o, r.z + o)}, 0.014f, R, id, true, 0.0016f); }
static strand knot_(const seat& s, v3 c, v3 n, int id, float big = 0.021f) { return trefoil(out_(c, s), out_(n, s) - s.c, V(0.4f, 1, 0.1f), big, R, id, 1.0f, 0.62f, id * 0.9f); }
static strand tail_(const seat& s, v3 c, v3 a, int id) { v3 e = out_(c, s), g = out_(a, s) - s.c; return lay({e, e + g * 0.35f + V(0, -0.004f, 0.012f), e + g * 0.70f + V(0, -0.020f, 0.016f), e + g + V(0, -0.052f, 0.012f)}, R * 0.95f, id, 0.96f, 1.0f); }
static const strand L1 = loop_(S1, V(R1.x, 0.138f, R1.z), -0.215f, -0.007f, 101), L2 = loop_(S1, V(R1.x, 0.138f, R1.z), 0.030f, -0.007f, 102), L4 = loop_(S4, R4, 0.044f, 0.016f, 103);
static const strand GIRD = route({out_(V(-R4.x - o, -0.080f, R4.z + o), S4), out_(V(R4.x + o, -0.088f, R4.z + o), S4), out_(V(R4.x + o, -0.084f, -R4.z - o), S4), out_(V(-R4.x - o, -0.080f, -R4.z - o), S4)}, 0.014f, R, 104, true, 0.0014f);
static const strand X1 = route({out_(V(R6.x + 0.004f, 0.010f, R6.z + 0.004f), S6), out_(V(R6.x + 0.004f, 0.010f, -R6.z - 0.004f), S6), out_(V(-R6.x - 0.004f, 0.010f, -R6.z - 0.004f), S6), out_(V(-R6.x - 0.004f, 0.010f, R6.z + 0.004f), S6)}, 0.010f, 0.0052f, 105, true, 0.0010f), X2 = route({out_(V(R6.x + 0.004f, R6.y + 0.004f, -0.006f), S6), out_(V(R6.x + 0.004f, -R6.y - 0.004f, -0.006f), S6), out_(V(-R6.x - 0.004f, -R6.y - 0.004f, -0.006f), S6), out_(V(-R6.x - 0.004f, R6.y + 0.004f, -0.006f), S6)}, 0.010f, 0.0052f, 106, true, 0.0010f);
static const strand K[] = {knot_(S1, V(-0.215f, 0.020f, R1.z + 0.020f), V(0, 0, 1), 111), knot_(S1, V(-0.212f, 0.139f, 0.060f), V(0, 1, 0.1f), 112, 0.019f), knot_(S1, V(0.030f, -0.030f, R1.z + 0.020f), V(0, 0, 1), 113), knot_(S4, V(0.043f, -0.082f, R4.z + 0.020f), V(0, 0, 1), 114, 0.024f), knot_(S4, V(-0.150f, -0.083f, R4.z + 0.018f), V(0, 0, 1), 115, 0.018f),
	tail_(S1, V(-0.215f, 0.012f, R1.z + 0.026f), V(0.045f, -0.040f, 0.004f), 121), tail_(S1, V(-0.219f, 0.016f, R1.z + 0.026f), V(-0.036f, -0.030f, 0.004f), 122), tail_(S1, V(0.030f, -0.038f, R1.z + 0.026f), V(0.030f, -0.050f, 0.004f), 123), tail_(S4, V(0.046f, -0.090f, R4.z + 0.026f), V(0.040f, -0.050f, 0.004f), 124), tail_(S4, V(0.038f, -0.090f, R4.z + 0.026f), V(-0.034f, -0.036f, 0.004f), 125), tail_(S4, V(-0.150f, -0.088f, R4.z + 0.024f), V(-0.022f, -0.040f, 0.002f), 126),
	trefoil(out_(V(R6.x + 0.012f, 0.010f, -0.006f), S6), out_(V(1, 0, 0), S6) - S6.c, V(0, 1, 0.3f), 0.0150f, 0.0052f, 127, 1.0f, 0.60f, 0.3f)};
static bool sew() { for (const strand* k : {&L1, &L2, &L4, &GIRD, &X1, &X2}) THIN.push_back(thread(*k, 0.0022f, 5)); for (const strand& k : K) THIN.push_back(thread(k, 0.0020f, 5)); return true; }
static const bool SEWN_ = sew();
// 手边一只碗大的杯子，里头接了雨水
static const v3 CUP = out_(V(-0.022f, HR + 0.0025f, 0.062f), SR);
static void cup(v3 p, hit& h) {
	v3 e = p - CUP; float rho = std::sqrt(e.x * e.x + e.z * e.z); if (len(e) > 0.16f) { h.d = std::fmin(h.d, len(e) - 0.10f); return; }
	float y = e.y, r = mix(0.0270f, 0.0410f, std::pow(sat(y / 0.066f), 0.7f)) + 0.0008f * std::cos(3 * std::atan2(e.z, e.x)), chip_ = 0.0075f * bell(wrapped(std::atan2(e.z, e.x) - 0.35f), 0.20f), out = std::fmax(rho - r, std::fmax(-y, y - 0.066f + chip_)), in = std::fmax(rho - r + 0.0052f, 0.008f - y); hit k; k.mat = CLAY; k.id = 67; k.d = smax(out, -in, 0.0024f); k.t = e.x; k.a = y; k.b = e.z; k.tone = 0.95f; put(h, k);
	hit w; w.mat = WATER; w.id = 68; w.d = std::fmax(rho - r + 0.004f, y - 0.040f); put(h, w);
}
static float foot_away(v3 p, const seat& s, v3 r) { v3 l = in_(p, s); return len(V(std::fmax(std::fabs(l.x) - r.x, 0.0f), 0, std::fmax(std::fabs(l.z) - r.z, 0.0f))); }
static void build(v3 p, hit& h) {
	legged(p, h); round_(p, h); sitting(p, h); for (const rock& k : RK) put(h, stone(p, k)); put(h, stump(p)); hooped(p, h); slope_(p, h); wrapped_(p, h); cup(p, h);
	if (!NO_THIN) { for (const strand* k : {&L1, &L2, &L4, &GIRD, &X1, &X2}) put(h, rope(p, *k)); for (const strand& k : K) put(h, rope(p, k)); }
	if (p.y < 0.10f) {
		float a = std::fmin(foot_away(p, S4, R4), foot_away(p, S6, V(0.10f, 0, R6.z))); if (a < 0.14f) put(h, silt(p, a - 0.003f, 0.022f, 0.075f, 95));
		a = 9; for (int i = 0; i < 4; i++) { v3 c = out_(V((i & 1 ? 1 : -1) * (R1.x - 0.018f), 0, (i & 2 ? 1 : -1) * (R1.z - 0.018f)), S1); a = std::fmin(a, len(V(p.x - c.x, 0, p.z - c.z)) - 0.022f); } a = std::fmin(a, std::fmin(len(V(p.x - ST.c.x, 0, p.z - ST.c.z)) - 0.112f, len(V((p.x + 0.372f) / 0.96f, 0, p.z / 1.12f)) - 0.108f)); if (a < 0.10f) put(h, silt(p, a - 0.002f, 0.009f, 0.050f, 94));
	}
}
extern "C" void prepare() { cast_thin(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static float soak(v3 p) { v3 l = in_(p, S4); return 0.75f * step01(0.10f, -0.03f, p.y + 0.05f * gn(p * V(7, 4, 7), 818)) + 0.30f * step01(R4.x - 0.05f, R4.x + 0.01f, l.x) * step01(0.16f, 0.02f, p.y); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	v3 l = in_(p, S4), m = in_(p, S3);
	if (q.mat == WOOD && q.id >= 71 && q.id < 90 && l.z > R4.z - 0.012f) {
		for (float g : {-1.0f, 1.0f}) rust(c, l.x - g * 0.150f, -0.004f - l.y, 0.120f, 0.0115f, 0.80f, l + V(g, 0, 0));      // 两道铁箍的尖底下，锈水一直淌到地
		rust(c, l.x, 0.014f - l.y, 0.085f, 0.0085f, 0.65f, l);
		float ghost = std::fmin(std::fabs((l.x + 0.078f) * 0.76f - (l.y - LID4 + 0.026f) * 0.65f), std::fabs((l.x + 0.078f) * 0.73f + (l.y - LID4 + 0.026f) * 0.68f)); (void)ghost;
	}
	if (q.mat == WOOD && q.id == 44) { float in = step01(0.30f, 0.14f, std::fabs(m.x + 0.01f)) * step01(0.02f, 0.13f, m.z); c.rough = mix(c.rough, 0.42f, 0.7f * in); }                     // 坐板前沿，腿弯蹭得发亮
	if (q.mat == CLOTH && q.id == 63) { float hol = sat(dent(m.x, m.z)); c.alb = c.alb * mix(1.0f, 0.74f, hol) * mix(1.0f, 0.70f, step01(0.12f, 0.40f, gn(m * V(7, 9, 9), 837))); }          // 毯子坐出来的两瓣，深一点；两块陈年的印子
	if (q.mat == CLAY && p.y > CUP.y + 0.052f) c.alb = c.alb * mix(1.0f, 0.55f, bell(p.x - CUP.x + 0.030f, 0.012f) * step01(0.05f, 0.066f, p.y - CUP.y));                                // 杯沿上常喝的那一处
	if (q.mat == WOOD || q.mat == OWN || q.mat == STONE) splash(p, n, c, 0.17f, 0.7f);
}
#include "goods_end.hpp"
