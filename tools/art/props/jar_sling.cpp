// 绳兜着的坛子：矮胖小口，木塞子还塞着，没打开过。外头一张打了结的绳网兜着，是背着走远路用的；背绳断了一根，搁在这儿就再没人来背。
// 一边陷进泥里，斜着，左下头垫过一块石头。坛身没上釉，下半截满是绳子压出来的印子，背火的那面烧黑了。
#include "core.hpp"
static const box BOX{V(-0.36f, -0.03f, -0.30f), V(0.44f, 0.47f, 0.40f)};
static const float CELL = 0.0032f, LOW = 0.12f;
#include "goods.hpp"

static const v3 AT = V(-0.060f, 0.022f, 0.0f); static const float YAW = 0.25f, PIT = 0.10f, ROL = -0.52f;
static inline v3 local(v3 p) { return into(p - AT, YAW, PIT, ROL); }
static v3 world(v3 l) { float c = std::cos(ROL), n = std::sin(ROL); v3 a = V(c * l.x - n * l.y, n * l.x + c * l.y, l.z); c = std::cos(PIT); n = std::sin(PIT); a = V(a.x, c * a.y - n * a.z, n * a.y + c * a.z); return roty(a, -YAW) + AT; }
static outline turned() {
	const v3 k[] = {V(0, 0, 0), V(0.080f, 0.000f, 0), V(0.104f, 0.010f, 0), V(0.152f, 0.066f, 0), V(0.186f, 0.132f, 0), V(0.194f, 0.182f, 0), V(0.180f, 0.236f, 0), V(0.138f, 0.284f, 0), V(0.088f, 0.311f, 0), V(0.061f, 0.327f, 0), V(0.055f, 0.345f, 0), V(0.060f, 0.359f, 0), V(0.074f, 0.367f, 0), V(0.078f, 0.379f, 0), V(0.070f, 0.389f, 0), V(0.054f, 0.389f, 0), V(0.047f, 0.378f, 0), V(0.047f, 0.350f, 0), V(0.0f, 0.350f, 0)};
	const int n = sizeof k / sizeof k[0]; outline o; for (int i = 0; i < n - 1; i++) { bool line = i == 0 || i >= n - 3; for (int j = 0; j < (line ? 1 : 4); j++) o.q.push_back(line ? k[i] : bend(k[std::max(i - 1, 1)], k[i], k[i + 1], k[std::min(i + 2, n - 2)], j / 4.0f)); } o.q.push_back(k[n - 1]); return o;
}
static const outline SIDE = turned();
static float radius(float y) { float a = 0; for (float r = 0.03f; r < 0.21f; r += 0.0005f) if (SIDE.at(r, y) < 0) a = r; return a; }
static float hump(float th, float y) { return 0.0060f * gn(V(std::cos(th) * 1.2f, y * 5.0f, std::sin(th) * 1.2f), 731) - 0.0090f * std::exp(-sqr(wrapped(th - 1.15f) / 0.45f) - sqr((y - 0.215f) / 0.05f)); }      // 手盘的不圆；肩上让什么磕瘪过一块
// ---- 绳网：八股从脖子上分下来，一左一右斜着走，碰头的地方打个结 ----
static const float LV[] = {0.318f, 0.262f, 0.186f, 0.110f, 0.040f, -0.004f};
static v3 on(float th, float y, float up) { float r = radius(std::fmax(y, 0.004f)) + hump(th, y) + up; if (y < 0.004f) r = 0.086f; return V(std::cos(th) * r, y, std::sin(th) * r); }
static const float ST = 0.3926991f;                                    // 二十二度半
static strand web(int i, float dir) {                                  // 一股：从脖子一直绕到底
	std::vector<v3> k; const float r = 0.0046f; for (int l = 0; l < 5; l++) for (int j = 0; j < (l == 4 ? 2 : 4); j++) { float u = j / 4.0f, y = mix(LV[l], LV[l + 1], u), th = i * 2 * ST + dir * ST * (l + u) + 0.05f * gn(V(i * 3.1f, l + u, dir), 732); k.push_back(on(th, y, r * 0.85f + 0.0030f * bell(u - (u > 0.5f ? 1.0f : 0.0f), 0.22f))); }
	return lay(k, r, 40 + i + (dir > 0 ? 0 : 8), 0.95f, 0, false, 3);
}
static std::vector<strand> webs() { std::vector<strand> w; for (int i = 0; i < 8; i++) { w.push_back(web(i, 1.0f)); w.push_back(web(i, -1.0f)); } return w; }
static const std::vector<strand> WEB = webs();
static std::vector<strand> tied() {                                     // 结：正对着看的打真结，背后的鼓个包就行
	std::vector<strand> k; for (int l = 1; l < 5; l++) for (int i = 0; i < 8; i++) { float th = i * 2 * ST + ST * l; v3 c = on(th, LV[l], 0.0062f), n = V(std::cos(th), l == 1 ? 0.7f : l == 4 ? -0.6f : 0.1f, std::sin(th)); k.push_back(trefoil(c, n, V(0, 1, 0), 0.0098f, 0.0044f, 60 + l * 8 + i, 0.98f, 0.45f, 0.8f * rnd1(l * 8 + i, 733))); } return k;
}
static const std::vector<strand> KN = tied();
static strand ring(float y, float R, float turns, float r, int id) { std::vector<v3> k; int n = (int)(turns * 14); for (int i = 0; i <= n; i++) { float a = i / (float)n * turns * 6.2831853f, u = i / (float)n; k.push_back(V(std::cos(a) * R, y + 0.0086f * (u - 0.5f) * turns + 0.0012f * std::sin(a * 3.0f), std::sin(a) * R)); } return lay(k, r, id, 0.95f, 0, false, 2); }
static const strand NECK = ring(0.332f, 0.0665f, 2.6f, 0.0050f, 30);
// 两根背绳都从脖子上来。一根好的，绕到前头耷拉着；一根断了，断头散在地上（世界里的坐标）
static const strand LOOP = lay({world(V(-0.030f, 0.336f, 0.062f)), world(V(-0.050f, 0.350f, 0.090f)), world(V(-0.085f, 0.330f, 0.135f)), V(-0.090f, 0.268f, 0.205f), V(-0.120f, 0.170f, 0.240f), V(-0.112f, 0.070f, 0.262f), V(-0.060f, 0.013f, 0.290f), V(0.020f, 0.0105f, 0.318f), V(0.110f, 0.0105f, 0.300f), V(0.165f, 0.030f, 0.248f), V(0.190f, 0.130f, 0.200f), V(0.195f, 0.240f, 0.140f), world(V(0.040f, 0.345f, 0.088f)), world(V(0.036f, 0.334f, 0.060f))}, 0.0074f, 31, 0.9f);
static const strand SNAP = lay({world(V(0.058f, 0.334f, -0.034f)), world(V(0.085f, 0.352f, -0.045f)), world(V(0.108f, 0.340f, -0.030f)), V(0.262f, 0.170f, 0.020f), V(0.284f, 0.085f, 0.060f), V(0.300f, 0.018f, 0.092f), V(0.335f, 0.0115f, 0.120f), V(0.372f, 0.0125f, 0.118f)}, 0.0074f, 32, 0.9f, 1.1f);
static hit cobble(v3 p, v3 c, v3 r, float yaw, float roll, int id, float tone = 0.8f) {
	hit h; h.mat = STONE; h.id = id; h.tone = tone; v3 e = p - c; float far = len(e) - std::fmax(r.x, std::fmax(r.y, r.z)); if (far > 0.05f) { h.d = far - 0.015f; return h; }
	v3 q = into(e, yaw, 0.0f, roll); float m = std::fmin(r.x, std::fmin(r.y, r.z)); h.d = (len(V(q.x / r.x, q.y / r.y, q.z / r.z)) - 1.0f) * m * 0.9f; for (int i = 0; i < 5; i++) { v3 n = norm(V(rnd1(id * 7 + i, 751) - 0.5f, rnd1(id * 7 + i, 752) - 0.35f, rnd1(id * 7 + i, 753) - 0.5f)); h.d = smax(h.d, dot(q, n) - 0.86f * len(V(n.x * r.x, n.y * r.y, n.z * r.z)), 0.10f * m); }
	h.t = q.x; h.a = q.y; h.b = q.z; h.d += 0.05f * m * gn(q * (2.2f / m), 754); return h;
}
static void build(v3 p, hit& h) {
	v3 q = local(p); float rho = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x);
	hit k; k.mat = CLAY; k.id = 1; k.t = th; k.a = q.y; k.b = rho; k.tone = 0.92f; k.d = SIDE.at(std::fmax(rho - hump(th, q.y) * step01(0.0f, 0.06f, rho), 0.0f), q.y); if (std::fabs(k.d) < 0.03f && q.y > 0.36f) k.d = smax(k.d, -(len(V((wrapped(th - 0.75f)) * 0.075f, (q.y - 0.393f) * 1.2f, 0)) - 0.0155f + 0.004f * gn(q * 110.0f, 734)), 0.0015f);          // 口上磕掉一小块
	put(h, k);
	{ hit c; c.id = 6; c.tone = 0.95f; c.deep = 0.8f; c.t = q.y - 0.39f; c.a = q.x; c.b = q.z; c.L = 0.05f; c.W = 0.040f; float R = 0.0470f + 0.0055f * sat((q.y - 0.386f) / 0.05f), d = -9.0f; for (int i = 0; i < 9; i++) { float g = i * 0.6981317f + 0.2f; d = std::fmax(d, q.x * std::cos(g) + q.z * std::sin(g) - R * (0.965f + 0.05f * rnd1(i, 735))); } c.d = smax(smax(d, q.y - 0.4360f - 0.003f * gn(V(q.x * 60.0f, 0.5f, q.z * 60.0f), 736) - 0.10f * q.x, 0.0040f), 0.340f - q.y, 0.002f); put(h, c); }       // 木塞子：一圈刀削的面，敲进去的
	if (rho < 0.24f && q.y > -0.03f && q.y < 0.36f) { for (const strand& s : WEB) put(h, rope(q, s)); for (const strand& s : KN) put(h, rope(q, s)); put(h, rope(q, NECK)); } else { hit f; f.d = 0.022f; f.mat = ROPE; f.W = 0.0046f; if (rho < 0.27f && q.y > -0.06f && q.y < 0.39f) put(h, f); }
	put(h, rope(p, LOOP)); put(h, rope(p, SNAP));
	if (p.y < 0.13f) {
		put(h, cobble(p, V(-0.170f, 0.030f, 0.030f), V(0.062f, 0.046f, 0.070f), 0.5f, 0.15f, 61)); put(h, cobble(p, V(-0.235f, 0.012f, 0.120f), V(0.034f, 0.024f, 0.030f), 0.1f, 0.0f, 62));
		v3 c = V(0.075f, 0, 0.0f); float o = std::sqrt(sqr((p.x - c.x) / 1.25f) + sqr(p.z - c.z)) - 0.115f; if (o < 0.16f) put(h, silt(p, std::fmax(o, -0.03f), 0.050f + 0.012f * step01(-0.05f, 0.1f, p.x), 0.105f, 95));
	}
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.0f; }
static float corded(const hit& q, float* on_) {                        // 拿缠了绳的板子一下一下拍出来的印子：一片一片，方向各差一点
	cell w = worley(V(q.t * 2.6f, q.a * 13.0f, 0.5f), 741); float lean = 0.7f + 0.55f * (rnd(w.id) - 0.5f), u = q.t * 0.17f * std::cos(lean) + q.a * std::sin(lean), v = -q.t * 0.17f * std::sin(lean) + q.a * std::cos(lean), g = 0.5f + 0.5f * std::cos(u * 6.2831853f / 0.0062f);
	*on_ = step01(0.262f, 0.225f, q.a + 0.012f * gn(V(q.t * 5.0f, 0.5f, 0), 742)) * step01(0.10f, 0.22f, w.f2 - w.f1) * step01(-0.42f, -0.12f, gn(V(q.t * 3.0f, q.a * 12.0f, 3.5f), 743)); return g * (0.75f + 0.25f * std::cos(v * 6.2831853f / 0.0045f + u * 700.0f));
}
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat != CLAY) return;
	float on_, g = corded(q, &on_), burnt = step01(-0.25f, 0.45f, std::cos(q.t - 2.4f) + 0.6f * gn(V(std::cos(q.t) * 2.0f, q.a * 9.0f, std::sin(q.t) * 2.0f), 744)); c.alb = c.alb * mix(1.0f, 0.60f + 0.55f * g, on_ * 0.9f) * mix(1.10f, 0.50f, burnt); c.rough = std::fmin(0.92f, c.rough + 0.12f);
	float salt = step01(0.18f, 0.42f, gn(V(q.t * 5.0f, q.a * 16.0f, 0.5f), 745) + 0.3f * gn(p * 70.0f, 746)) * step01(0.22f, 0.10f, q.a); c.alb = mix(c.alb, V(0.44f, 0.43f, 0.40f), 0.35f * salt);          // 里头的咸水往外返，结了一层白霜
}
#include "goods_end.hpp"
