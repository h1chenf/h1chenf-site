// 路灯的灯头：上窄下宽的一只矮铁笼，像只倒扣的篓子；雨帽是一口旧铁锅倒扣过来，锅底钻了眼，锅比笼子大一圈，戴得歪歪的，边上还剩一只锅耳朵。
// 顶上照样一只针眼。灯芯的头在 (0, 1, 0)。罩子（牛角片）在 lamp_horn.py。
#include "core.hpp"
static const box BOX{V(-0.215f, 0.840f, -0.180f), V(0.180f, 1.500f, 0.180f)};
static const float CELL = 0.0024f, LOW = 0.02f;
#include "goods.hpp"
#include "wisp.hpp"

static const float PAN = 0.944f, EAVE = 1.150f, RL = 0.1080f, RT = 0.0700f;      // 盘沿、帽檐多高，底下和上头多大
struct strap { float at, wide, thick, bow, sway, lean, from, to; };             // 最后两个：从多高到多高（断了的那根只剩两截）
static const strap BAR[] = {
	{-0.22f, 0.0165f, 0.0062f, 0.0030f, 0.05f, 0.05f, 0, 9},
	{1.34f, 0.0190f, 0.0064f, 0.0020f, -0.06f, 0.10f, 0, 9},
	{2.62f, 0.0135f, 0.0058f, 0.0060f, 0.06f, -0.05f, 0, 9},
	{4.40f, 0.0170f, 0.0060f, 0.0000f, 0.00f, 0.06f, 0, 9}};
static const float RC = 0.150f, TX = -0.050f, TZ = 0.155f;                        // 锅多大，歪多少
static const v3 HAT = V(0.004f, EAVE, 0.0f);
static inline v3 capped(v3 p) { return into(p - HAT, 0.0f, TX, TZ); }
static inline float cap_h(float u, float th) { float h = 0.0700f * (1.0f - std::pow(u, 2.35f)) - 0.0060f * bell(u - 0.0f, 0.22f); return h - 0.0100f * bell(wrapped(th - 0.95f), 0.55f) * bell(u - 0.72f, 0.24f) + 0.0016f * gn(V(u * 3.0f * std::cos(th), u * 3.0f * std::sin(th), 5.5f), 852); }
static inline float cap_r(float th) { return RC * (1.0f + 0.016f * gn(V(1.1f * std::cos(th), 1.1f * std::sin(th), 3.5f), 851)); }
static inline float below_cap(v3 p) { v3 q = capped(p); float r = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x); return q.y - cap_h(std::fmin(r / cap_r(th), 1.0f), th); }
static inline float bar_u(float y) { return sat((y - PAN) / (EAVE - PAN)); }
static inline float bar_r(const strap& k, float y) { float u = bar_u(y); return mix(RL, RT, 0.45f * u + 0.55f * u * u) + 0.0050f + k.bow * std::sin(3.14159f * u); }
static inline float bar_th(const strap& k, float y) { float u = (y - PAN) / (EAVE - PAN); return k.at + k.lean * u + k.sway * bell(u - 0.45f, 0.28f); }
static hit bar(v3 p, const strap& k, int id) {
	float r = std::sqrt(p.x * p.x + p.z * p.z), y = p.y, R = bar_r(k, y), s = wrapped(std::atan2(p.z, p.x) - bar_th(k, y)) * std::fmax(r, 0.04f), e = r - R;
	float w = k.wide * 0.5f * (1.0f + 0.12f * gn(V(y * 26.0f, id * 7.0f, 0.5f), 811)), t = k.thick * 0.5f * (1.0f + 0.14f * gn(V(y * 34.0f, id * 7.0f, 3.5f), 812)), kr = 0.0016f;
	float a = std::fabs(s) - w + kr, b = std::fabs(e) - t + kr, d = std::sqrt(sqr(std::fmax(a, 0.0f)) + sqr(std::fmax(b, 0.0f))) + std::fmin(std::fmax(a, b), 0.0f) - kr;
	d = std::fmax(d, std::fmax(PAN - 0.0200f - y + 0.004f * std::fabs(s) / w, below_cap(p) * 0.85f));
	return iron(d * 0.86f, V(s, y, e), id, 0.10f, 0.92f);
}
static hit cap(v3 p) {                                                  // 旧锅：浅，沿口有一道棱；左边剩一只锅耳朵，右边那只掉了，留着两个铆钉眼
	v3 q = capped(p); float r = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x), R = cap_r(th), u = r / R, h = cap_h(std::fmin(u, 1.0f), th);
	float d = std::fmax((std::fabs(q.y - h) - 0.0030f) * mix(0.95f, 0.62f, sat(u)), r - R), e = std::sqrt(sqr(r - R + 0.0010f) + sqr(q.y - cap_h(1.0f, th) - 0.0010f)) - 0.0054f;
	d = std::fmin(d, e);
	v3 g = q - V(-RC - 0.0060f, 0.0060f, 0.0f); float ring = std::sqrt(sqr(std::sqrt(sqr(g.x * 0.92f) + sqr(g.z)) - 0.0270f) + sqr(g.y - 0.12f * g.x)) - 0.0058f; d = std::fmin(d, std::fmax(ring, g.x - 0.010f));
	return iron(d * 0.88f, q, 61, 0.06f);
}
static const float E0 = 1.292f, E1 = 1.448f;
static inline float eye_w(float v) { return 0.0365f * std::pow(std::fmax(1.0f - std::pow(std::fabs(v), v > 0 ? 3.0f : 2.2f), 0.0f), v > 0 ? 0.52f : 0.66f); }
static std::vector<v3> eye_path() { std::vector<v3> q; for (int i = 0; i < 40; i++) { float a = i / 40.0f * 6.2831853f, v = std::sin(a), y = mix(E0, E1, 0.5f + 0.5f * v); q.push_back(V((std::cos(a) < 0 ? -1.0f : 1.0f) * eye_w(v) * (std::cos(a) < 0 ? 1.05f : 0.96f) - 0.040f * (y - 1.29f), y, 0.0f)); } return q; }
static const strand EYE = lay(eye_path(), 0.0f, 62, 1.0f, 0.0f, true, 3);
static hit eye(v3 p) {                                                  // 眼不正对着人，斜着四十五度：铁钩是横着从眼里穿过去的
	p = roty(p, 0.785f);
	float far = rope_far(p, EYE); if (far > 0.05f && p.y > 1.31f) return iron(far - 0.012f, p, 62);
	float best = 1e9f; for (const auto& b : EYE.pk) { if (off_box(p, b.lo, b.hi) > best) continue; for (int i = b.a; i < b.b; i++) { v3 ba = EYE.q[i + 1] - EYE.q[i], pa = p - EYE.q[i]; float t = sat((pa.x * ba.x + pa.y * ba.y) / std::fmax(dot(ba, ba), 1e-12f)); best = std::fmin(best, sqr(pa.x - ba.x * t) + sqr(pa.y - ba.y * t)); } }
	float top = step01(1.415f, 1.448f, p.y), low = step01(1.325f, 1.292f, p.y), a = 0.0072f + 0.0016f * top + 0.0016f * low + 0.0006f * gn(p * 60.0f, 833), k = 0.0034f, u = std::sqrt(best) - a + k, w = std::fabs(p.z) - 0.0068f - 0.0012f * low + k;
	float d = std::sqrt(sqr(std::fmax(u, 0.0f)) + sqr(std::fmax(w, 0.0f))) + std::fmin(std::fmax(u, w), 0.0f) - k;
	d = smin(d, seg(p, V(0.0000f, 1.215f, 0.0f), V(0.0000f, 1.2960f, 0.0f), 0.0170f, 0.0095f), 0.0110f);
	d = smax(d, -(std::sqrt(sqr(p.x) + sqr(std::fabs(p.z) - 0.0122f)) - 0.0044f + 0.35f * std::fmax(std::fabs(p.y - 1.277f) - 0.016f, 0.0f)), 0.0016f);
	return iron(d * 0.90f, p, 62, 0.45f * top);
}
static hit tray(v3 p) {                                                 // 托盘：深，圆底，像只小铁碗；角片的下沿坐在碗里头，不露出来
	float r = std::sqrt(p.x * p.x + p.z * p.z), th = std::atan2(p.z, p.x), R = (RL + 0.0010f) * (1.0f + 0.016f * gn(V(std::cos(th), std::sin(th), 9.5f), 841)), y = p.y - PAN; const float H = 0.0500f;
	float k0 = std::sqrt(sqr(r / R) + sqr(y / H)), k1 = std::sqrt(sqr(r / (R * R)) + sqr(y / (H * H))), bowl = std::fmax(std::fabs(k0 * (k0 - 1.0f) / std::fmax(k1, 1e-4f)) - 0.0031f, y);
	float rim = std::sqrt(sqr(r - R - 0.0010f) + sqr(y)) - 0.0058f, foot = seg(p, V(0, PAN - H + 0.002f, 0), V(-0.0015f, PAN - H - 0.0230f, 0.001f), 0.0150f, 0.0056f);
	return iron(smin(std::fmin(bowl, rim), foot, 0.0050f) * 0.86f, p, 63, 0.05f);
}
static hit dish(v3 p) {                                                 // 油盏：半截粗瓷碗脚，灯芯从边上搭出来
	hit h; h.mat = CLAY; h.id = 64; h.tone = 0.58f; h.t = p.x; h.a = p.y; h.b = p.z; const float cx = 0.0290f; float x = p.x - cx, z = p.z + 0.003f, r = std::sqrt(x * x + z * z), th = std::atan2(z, -x), y = p.y - 0.9020f;
	if (r > 0.09f) { h.d = r - 0.065f; return h; }
	float R = 0.0355f + 0.0085f * bell(th, 0.40f), prof = 0.0180f + (R - 0.0180f) * std::pow(sat(y / 0.0780f), 0.55f), out = std::fmax(r - prof, std::fmax(-y, y - 0.0770f + 0.0040f * bell(th, 0.30f))), in = std::fmax(r - prof + 0.0055f, 0.034f - y);
	h.d = smax(out * 0.85f, -in * 0.85f, 0.0022f) * 0.92f;
	hit o; o.mat = WATER; o.id = 65; o.t = p.x; o.a = p.y; o.b = p.z; o.d = std::fmax(std::fabs(p.y - 0.9690f) - 0.0060f, r - prof + 0.0030f) * 0.9f; put(h, o);
	hit w; w.mat = CLOTH; w.id = 66; w.tone = 0.10f; w.t = p.x; w.a = p.y; w.b = p.z; w.d = std::fmin(seg(p, V(0.027f, 0.9720f, -0.004f), V(0.006f, 0.9860f, -0.002f), 0.0044f, 0.0046f), seg(p, V(0.006f, 0.9860f, -0.002f), V(-0.0010f, 0.9990f, 0), 0.0046f, 0.0036f)); put(h, w);
	return h;
}
static void build(v3 p, hit& h) {
	put(h, tray(p)); put(h, cap(p)); put(h, eye(p)); put(h, dish(p));
	for (int i = 0; i < 4; i++) { put(h, bar(p, BAR[i], 51 + i)); float th = BAR[i].at, R = RL + 0.0085f; put(h, nail(p, V(R * std::cos(th), PAN - 0.0105f, R * std::sin(th)), V(std::cos(th), 0, std::sin(th)), 0.0060f, 71 + i)); }
	{ float r = std::sqrt(p.x * p.x + p.z * p.z); put(h, iron((std::sqrt(sqr(r - 0.0725f) + sqr(p.y - 1.1420f)) - 0.0040f) * 0.95f, p, 67, 0.05f)); }
	put(h, iron(seg(p, V(0.0f, EAVE + 0.058f, 0.0f), V(0.0f, EAVE + 0.074f, 0.0f), 0.0260f, 0.0200f) * 0.9f, p, 68, 0.05f));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat == WATER) { c.alb = V(0.012f, 0.011f, 0.009f); c.rough = 0.08f; return; }
	if (q.mat != IRON) return;
	float under = step01(0.10f, -0.35f, n.y) * step01(EAVE - 0.03f, EAVE, p.y) * step01(1.25f, 1.23f, p.y); c.alb = c.alb * mix(1.0f, 0.25f, under); c.rough = mix(c.rough, 0.95f, under); c.damp = mix(c.damp, 0.0f, under);
}
#include "goods_end.hpp"
