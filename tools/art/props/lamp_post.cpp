// 路边立着的灯杆：一根弯的旧木头，往右歪着，头上断了，留一截毛茬；断茬底下打穿一根方铁当钩，只弯一下。
// 当中裂过一回，贴了一根木条拿绳子绑上。脚下几块乱石压住。灯头另外一件（lamp_bask.cpp），针眼挂在铁钩弯的地方。
#include "core.hpp"
static const box BOX{V(-0.62f, -0.10f, -0.42f), V(0.90f, 3.16f, 0.44f)};
static const float CELL = 0.0062f, LOW = 0.16f;
#include "goods.hpp"
#include "rods.hpp"

// 杆子走哪儿、多粗
static const limb POLE = grow({V(-0.045f, -0.30f, -0.02f), V(0.0f, 0.02f, 0.0f), V(0.050f, 0.46f, 0.030f), V(0.150f, 1.02f, 0.060f), V(0.292f, 1.60f, 0.075f), V(0.372f, 2.12f, 0.100f), V(0.415f, 2.58f, 0.120f), V(0.468f, 2.90f, 0.135f), V(0.505f, 3.16f, 0.145f)},
	{0.066f, 0.064f, 0.060f, 0.057f, 0.056f, 0.052f, 0.049f, 0.046f, 0.044f}, 5, 0.92f, 10);
static v3 pole_at(float y) { const auto& q = POLE.k.q; for (size_t i = 1; i < q.size(); i++) if (q[i].y >= y) return mix(q[i - 1], q[i], sat((y - q[i - 1].y) / std::fmax(q[i].y - q[i - 1].y, 1e-6f))); return q.back(); }
static hit pole(v3 p) {
	hit h = branch(p, POLE, 1.25f); if (h.d > 0.05f) return h;
	h.deep = 1.15f; h.W = 0.055f; float t = h.t + h.L, L = 2.0f * h.L;                        // t 从埋在地里的那头量
	// 头上：撕断的，一边低一边高，几片长茬子
	float al = std::atan2(h.b, h.a), f1 = gn(V(h.a * 46.0f, h.b * 46.0f, 0.5f), 861), f2 = gn(V(h.a * 120.0f, h.b * 120.0f, 3.5f), 862), u = p.x - pole_at(std::fmin(p.y, 3.10f)).x;
	float hi = 0.150f - 1.5f * (u + 0.050f), lo = 0.045f + 1.1f * (u - 0.010f), split = 0.110f * step01(0.0085f, 0.0010f, std::fabs(u - 0.006f - 0.10f * (t - L + 0.30f) + 0.003f * f1));       // 左边一大片斜茬，右边一小片矮的，当中劈开一道缝
	float top = L - 0.330f + mix(hi, lo, step01(-0.002f, 0.004f, u - 0.006f)) - split + 0.026f * f1 + 0.016f * f2; (void)al;
	h.d = smax(h.d, (t - top) * 0.32f, 0.0012f);
	h.worn = 0.7f * bell(t - 1.42f, 0.16f);                                                  // 齐胸那一段，过路的人都扶一把
	return h;
}
// 铁钩：方铁从左边打进去，右边出来往下斜着走，弯起来一小截
static const v3 A0 = pole_at(2.612f);
static const v3 IR[] = {A0 + V(-0.085f, 0.022f, -0.004f), A0 + V(0.315f, -0.036f, 0.010f), A0 + V(0.356f, 0.062f, 0.012f)};
static hit hook(v3 p) {
	float s, d = 9; v3 a = IR[0], b = IR[1], c = IR[2]; 
	auto bar = [&](v3 a, v3 b, float ra, float rb) { v3 ab = b - a, u = norm(ab), e = p - a; float L = len(ab), t = dot(e, u); v3 z = norm(cross(u, V(0, 0, 1))), x = cross(z, u); float g = mix(ra, rb, sat(t / L)); return smax(smax(std::fabs(dot(e, x)), std::fabs(dot(e, z)), 0.0050f) - g, std::fmax(-t, t - L), 0.0030f); };
	(void)s; d = smin(bar(a, b, 0.0118f, 0.0090f), bar(b + V(-0.002f, -0.006f, 0), c, 0.0090f, 0.0064f), 0.0060f);
	d = std::fmin(d, brick(into(p - (A0 + V(-0.082f, 0.021f, -0.004f)), 0, 0, 0.16f), V(0.0085f, 0.0220f, 0.0200f), 0.0040f));          // 左边敲扁了的头，抽不出来
	return iron(d * 0.88f, p, 41, 0.25f * step01(A0.x + 0.22f, A0.x + 0.31f, p.x));
}
// 绑着的木条
static const v3 S0 = pole_at(0.90f) + V(-0.050f, 0, 0.040f), S1 = pole_at(1.72f) + V(-0.046f, 0, 0.042f);
static strand wrap(float y, float turns, int id) {
	std::vector<v3> q; v3 c = pole_at(y), u = norm(pole_at(y + 0.05f) - pole_at(y - 0.05f)), x = norm(cross(u, V(0, 0, 1))), z = cross(x, u); int n = (int)(turns * 12);
	for (int i = 0; i <= n; i++) { float a = i * 0.5235988f + 0.6f, k = i / (float)n; float ex = std::cos(a), ez = std::sin(a); float r = 0.0680f + 0.0190f * sat(-0.75f * ex + 0.66f * ez) * 1.35f; q.push_back(c + x * (r * ex) + z * (r * ez) + u * ((k - 0.5f) * turns * 0.0195f + 0.004f * std::sin(a + 1.0f))); }
	v3 e = q.back(); q.push_back(e + V(0.020f, -0.020f, 0.024f)); q.push_back(e + V(0.024f, -0.060f, 0.030f)); q.push_back(e + V(0.028f, -0.105f, 0.026f));
	return lay(q, 0.0092f, id, 0.85f, 0.8f, false, 3);
}
static const strand TIE[] = {wrap(1.02f, 4.2f, 71), wrap(1.58f, 5.3f, 72)};
// 脚下的石头：一块一个样
struct rock_ { v3 c, r; float yaw, roll; int id; };
static const rock_ PILE[] = {
	{V(0.205f, 0.115f, 0.020f), V(0.150f, 0.185f, 0.140f), 0.5f, 0.38f, 11}, {V(-0.175f, 0.040f, 0.050f), V(0.165f, 0.085f, 0.120f), -0.2f, -0.08f, 12},
	{V(0.020f, 0.030f, 0.215f), V(0.125f, 0.075f, 0.090f), 1.1f, 0.05f, 13}, {V(0.010f, 0.050f, -0.180f), V(0.150f, 0.115f, 0.100f), 0.2f, 0.10f, 14}, {V(-0.470f, 0.020f, 0.110f), V(0.090f, 0.062f, 0.080f), 2.0f, 0.16f, 17}};
static hit stone(v3 p, const rock_& k) {
	hit h; h.mat = STONE; h.id = k.id; h.tone = 0.80f; v3 q = into(p - k.c, k.yaw, 0.06f * (k.id % 3 - 1), k.roll); float R = std::fmax(k.r.x, std::fmax(k.r.y, k.r.z)), far = len(q) - R * 1.5f; h.t = q.x; h.a = q.y; h.b = q.z;
	if (far > 0.05f) { h.d = far; return h; }
	v3 g = V(q.x / k.r.x, q.y / k.r.y, q.z / k.r.z); float d = -9.0f, m = std::fmin(k.r.x, std::fmin(k.r.y, k.r.z));
	for (int i = 0; i < 13; i++) { float a = 6.2831853f * rnd1(k.id * 31 + i, 871), y = 1.9f * rnd1(k.id * 31 + i, 872) - 0.95f, c = std::sqrt(1.0f - y * y); d = smax(d, g.x * c * std::cos(a) + g.y * y + g.z * c * std::sin(a) - (0.74f + 0.20f * rnd1(k.id * 31 + i, 873)), 0.045f); }
	h.d = d * m * 0.80f + 0.0050f * gn(p * 11.0f + V(k.id, 0, 0), 874); return h;
}
static void build(v3 p, hit& h) {
	put(h, pole(p)); put(h, hook(p));
	if (p.y > 0.80f && p.y < 1.86f) { hit s = stick(p, S0, S1, 0.0200f, 0.0165f, 21, 1.12f, 0.030f, 0.018f); s.deep = 0.7f; put(h, s); for (const strand& k : TIE) put(h, rope(p, k)); }
	if (p.y < 0.40f) { for (const rock_& k : PILE) put(h, stone(p, k)); float o = 9; for (const rock_& k : PILE) o = std::fmin(o, std::sqrt(sqr((p.x - k.c.x) / k.r.x) + sqr((p.z - k.c.z) / k.r.z)) * std::fmin(k.r.x, k.r.z) - std::fmin(k.r.x, k.r.z)); if (o < 0.10f) put(h, silt(p, std::fmax(o, -0.03f), 0.018f, 0.045f, 95)); }
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {}
#include "goods_end.hpp"
