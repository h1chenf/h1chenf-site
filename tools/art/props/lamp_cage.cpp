// 吊着的铁笼灯：一只铁盘托着，四根扁铁粗细不一、排得不匀，鼓着肚子；雨帽是一只旧铁漏斗倒扣过来，右前方让什么砸塌过一块；漏斗管里穿上来一根铁钎，头上是一只针眼，绳子从眼里穿过去。
// 盘子里坐着一只捏出嘴的泥盏，灯芯搭在嘴上，芯头在 (0, 1, 0)。罩子（牛角片）不在这儿，lamp_horn.py 另出；绳子在 lamp_cord.cpp。
#include "core.hpp"
static const box BOX{V(-0.180f, 0.850f, -0.180f), V(0.180f, 1.500f, 0.180f)};
static const float CELL = 0.0024f, LOW = 0.02f;
#include "goods.hpp"

static const float PAN = 0.940f, EAVE = 1.176f, RP = 0.092f;             // 盘沿多高、帽檐多高、盘子多大（半径）
struct strap { float at, wide, thick, bow, sway, lean; };               // 朝哪面（弧度，0 朝右，往镜头这边转）、多宽、多厚、当中往外鼓多少、当中往旁边歪多少、上头偏过去多少
static const strap BAR[] = {
	{0.10f, 0.0180f, 0.0064f, 0.0105f, 0.02f, -0.06f},
	{1.10f, 0.0130f, 0.0056f, 0.0260f, 0.13f, 0.10f},                      // 磕过一下，鼓出来了
	{2.22f, 0.0200f, 0.0064f, 0.0110f, -0.05f, -0.08f},
	{3.85f, 0.0145f, 0.0056f, 0.0100f, 0.05f, 0.04f}};
static const float RC = 0.128f;                                          // 雨帽：一张铁皮卷成的漏斗，搭缝铆了三颗钉
static const float TX = 0.045f, TZ = -0.055f;                            // 帽子戴歪了一点
static const v3 HAT = V(0.003f, EAVE, 0.0f);
static inline v3 capped(v3 p) { return into(p - HAT, 0.0f, TX, TZ); }
static inline float cap_r(float th) { return RC * (1.0f + 0.030f * gn(V(1.2f * std::cos(th), 1.2f * std::sin(th), 0.5f), 821)) - 0.0060f * bell(wrapped(th - 2.75f), 0.30f); }
static inline float cap_h(float u, float th) {
	float h = 0.094f * (1.0f - u) + 0.010f * u * (1.0f - u) - 0.004f * step01(0.86f, 1.0f, u);
	h += -0.0230f * bell(wrapped(th - 0.62f), 0.50f) * step01(0.34f, 1.0f, u) + 0.0050f * bell(wrapped(th - 1.42f), 0.20f) * step01(0.50f, 0.9f, u) - 0.0060f * bell(wrapped(th - 3.6f), 0.7f) * step01(0.5f, 1.0f, u);
	return h + 0.0030f * gn(V(u * 3.2f * std::cos(th), u * 3.2f * std::sin(th), 2.5f), 822) * step01(0.1f, 0.5f, u);
}
static inline float below_cap(v3 p) { v3 q = capped(p); float r = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x); return q.y - cap_h(std::fmin(r / cap_r(th), 1.0f), th); }      // 离帽子的面多高，负的在底下

static inline float bar_u(float y) { return sat((y - PAN) / (EAVE - PAN)); }
static inline float bar_r(const strap& k, float y) { return RP + 0.0052f + k.bow * std::pow(std::fmax(std::sin(3.14159f * std::pow(bar_u(y), 0.80f)), 0.0f), 1.2f); }
static inline float bar_th(const strap& k, float y) { float u = (y - PAN) / (EAVE - PAN); return k.at + k.lean * u + k.sway * bell(u - 0.52f, 0.28f); }
static hit bar(v3 p, const strap& k, int id) {
	float r = std::sqrt(p.x * p.x + p.z * p.z), y = p.y, R = bar_r(k, y), s = wrapped(std::atan2(p.z, p.x) - bar_th(k, y)) * std::fmax(r, 0.05f), e = r - R;
	float w = k.wide * 0.5f * (1.0f + 0.12f * gn(V(y * 26.0f, id * 7.0f, 0.5f), 811)), t = k.thick * 0.5f * (1.0f + 0.14f * gn(V(y * 34.0f, id * 7.0f, 3.5f), 812)), kr = 0.0016f;
	float a = std::fabs(s) - w + kr, b = std::fabs(e) - t + kr, d = std::sqrt(sqr(std::fmax(a, 0.0f)) + sqr(std::fmax(b, 0.0f))) + std::fmin(std::fmax(a, b), 0.0f) - kr;
	d = std::fmax(d, std::fmax(PAN - 0.0230f - y + 0.004f * std::fabs(s) / w, below_cap(p) * 0.85f));
	return iron(d * 0.88f, V(s, y, e), id, 0.10f, 0.92f);
}
static const float SEAM = 1.98f;
static hit cap(v3 p) {
	v3 q = capped(p); float r = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x), R = cap_r(th), u = r / R, h = cap_h(std::fmin(u, 1.0f), th);
	float s = wrapped(th - SEAM) * r, lap = step01(-0.0020f, 0.0f, s) * step01(0.0220f, 0.0190f, s);                 // 搭过来的那一条高出一层
	float d = std::fmax((std::fabs(q.y - h - 0.0016f * lap) - 0.0026f - 0.0016f * lap) * 0.82f, r - R);
	const float SKIRT = 0.0170f; float hem = cap_h(1.0f, th) - SKIRT - 0.0016f * gn(V(1.8f * std::cos(th), 1.8f * std::sin(th), 6.5f), 824);        // 漏斗口底下还有一圈直着往下的边，边口卷了一道
	float wall = std::fmax(std::fabs(r - R + 0.0012f) - 0.0027f, std::fmax(q.y - cap_h(1.0f, th), hem - q.y));
	float e = std::sqrt(sqr(r - R + 0.0010f) + sqr(q.y - hem)) - 0.0046f * (1.0f + 0.18f * gn(V(th * 5.0f, 0.5f, 0.5f), 823));
	d = std::fmin(smin(d, wall, 0.0050f), e);
	{ float t = sat((q.y - 0.078f) / 0.044f), ro = mix(0.0190f, 0.0136f, t), top = 0.1210f + 0.16f * q.x, tube = std::fmax((r - ro) * 0.98f, std::fmax(q.y - top, 0.060f - q.y)), lip = std::sqrt(sqr(r - 0.0138f) + sqr(q.y - top + 0.0010f)) - 0.0024f; d = std::fmin(smin(d, tube, 0.0060f), lip); }     // 漏斗的管子，斜着剪断的，铁钎从里头穿上去
	return iron(d * 0.86f, q, 61, 0.06f);
}
static v3 on_cap(float u, float th, float up) {                         // 帽子上一点在哪儿
	float R = cap_r(th), h = cap_h(u, th) + up; v3 q = V(u * R * std::cos(th), h, u * R * std::sin(th)), a;
	float c = std::cos(TZ), n = std::sin(TZ); a = V(c * q.x - n * q.y, n * q.x + c * q.y, q.z); c = std::cos(TX); n = std::sin(TX); return V(a.x, c * a.y - n * a.z, n * a.y + c * a.z) + HAT;
}
// 针眼：一根铁从中间劈开、撑成一只长眼，两头又收成一股；底下留着一道槽，跟真针一样
static const float E0 = 1.312f, E1 = 1.476f;                            // 眼的底和顶（走线）
static inline float eye_w(float v) { return 0.0300f * std::pow(std::fmax(1.0f - std::pow(std::fabs(v), 2.3f), 0.0f), 0.62f) * (1.0f - 0.10f * v); }          // 眼半宽，v 从 -1 到 1
static std::vector<v3> eye_path() { std::vector<v3> q; for (int i = 0; i < 40; i++) { float a = i / 40.0f * 6.2831853f, v = std::sin(a), y = mix(E0, E1, 0.5f + 0.5f * v); q.push_back(V((std::cos(a) < 0 ? -1.0f : 1.0f) * eye_w(v) + 0.045f * (y - 1.39f) + 0.0015f, y, 0.0f)); } return q; }
static const strand EYE = lay(eye_path(), 0.0f, 62, 1.0f, 0.0f, true, 3);
static hit eye(v3 p) {
	float far = rope_far(p, EYE); if (far > 0.05f && p.y > 1.33f) return iron(far - 0.012f, p, 62);
	float best = 1e9f; for (const auto& b : EYE.pk) { if (off_box(p, b.lo, b.hi) > best) continue; for (int i = b.a; i < b.b; i++) { v3 ba = EYE.q[i + 1] - EYE.q[i], pa = p - EYE.q[i]; float t = sat((pa.x * ba.x + pa.y * ba.y) / std::fmax(dot(ba, ba), 1e-12f)); best = std::fmin(best, sqr(pa.x - ba.x * t) + sqr(pa.y - ba.y * t)); } }
	float top = step01(1.440f, 1.476f, p.y), low = step01(1.345f, 1.312f, p.y), a = 0.0080f + 0.0020f * top + 0.0014f * low + 0.0006f * gn(p * 60.0f, 831), k = 0.0034f, u = std::sqrt(best) - a + k, w = std::fabs(p.z) - 0.0064f - 0.0012f * low + k;
	float d = std::sqrt(sqr(std::fmax(u, 0.0f)) + sqr(std::fmax(w, 0.0f))) + std::fmin(std::fmax(u, w), 0.0f) - k;
	d = smin(d, seg(p, V(0.0030f, 1.225f, 0.0f), V(-0.0015f, 1.3160f, 0.0f), 0.0076f, 0.0088f), 0.0100f);
	d = smax(d, -(std::sqrt(sqr(p.x + 0.0012f) + sqr(std::fabs(p.z) - 0.0118f)) - 0.0044f + 0.35f * std::fmax(std::fabs(p.y - 1.296f) - 0.016f, 0.0f)), 0.0016f);          // 眼底下那道槽
	return iron(d * 0.90f, p, 62, 0.45f * top);
}
static hit tray(v3 p) {                                                 // 托盘：锅底一样兜着，沿口卷了一圈；底下伸出一截铆死的钉尾，水就从那儿滴
	float r = std::sqrt(p.x * p.x + p.z * p.z), th = std::atan2(p.z, p.x), R = RP * (1.0f + 0.022f * gn(V(std::cos(th), std::sin(th), 4.5f), 841)), u = std::fmin(r / R, 1.0f), top = PAN + 0.0022f * gn(V(1.4f * std::cos(th), 1.4f * std::sin(th), 7.5f), 842);
	float yb = PAN - 0.0360f + 0.0160f * u * u + 0.0012f * gn(V(p.x * 30.0f, 0.5f, p.z * 30.0f), 843), floor_ = std::fmax(std::fabs(p.y - yb) - 0.0027f, r - R);
	float wall = std::fmax(std::fabs(r - R) - 0.0026f, std::fmax(p.y - top, PAN - 0.0200f - p.y)), rim = std::sqrt(sqr(r - R - 0.0018f) + sqr(p.y - top)) - 0.0056f;
	float d = std::fmin(smin(floor_, wall, 0.0060f), rim); d = smin(d, seg(p, V(0, PAN - 0.034f, 0), V(0.0025f, PAN - 0.068f, 0.001f), 0.0125f, 0.0046f), 0.0050f);
	return iron(d * 0.90f, p, 63, 0.05f);
}
// 泥盏：一只浅碟，捏出一个嘴，灯芯从油里爬出来搭在嘴上
static hit dish(v3 p) {
	hit h; h.mat = CLAY; h.id = 64; h.tone = 0.62f; h.t = p.x; h.a = p.y; h.b = p.z; const float cx = -0.0360f; float x = p.x - cx, z = p.z - 0.002f, r = std::sqrt(x * x + z * z), th = std::atan2(z, x), lip = 0.0110f * bell(th, 0.36f);
	if (r > 0.09f) { h.d = r - 0.075f; return h; }
	float R = 0.0410f + lip, y = p.y - 0.9110f, prof = 0.0170f + (R - 0.0170f) * std::pow(sat(y / 0.074f), 0.62f), out = std::fmax(r - prof, std::fmax(-y, y - 0.0740f + 0.0045f * bell(th, 0.30f))), in = std::fmax(r - prof + 0.0055f, 0.030f - y);
	h.d = smax(out * 0.85f, -in * 0.85f, 0.0022f) * 0.92f;
	hit o; o.mat = WATER; o.id = 65; o.t = p.x; o.a = p.y; o.b = p.z; o.d = std::fmax(std::fabs(p.y - 0.9660f) - 0.0060f, r - prof + 0.0030f) * 0.9f; put(h, o);
	hit w; w.mat = CLOTH; w.id = 66; w.tone = 0.10f; w.t = p.x; w.a = p.y; w.b = p.z; w.d = std::fmin(seg(p, V(-0.034f, 0.9700f, 0.004f), V(-0.006f, 0.9850f, 0.002f), 0.0044f, 0.0046f), seg(p, V(-0.006f, 0.9850f, 0.002f), V(0.0010f, 0.9990f, 0), 0.0046f, 0.0036f)); put(h, w);
	return h;
}
static void build(v3 p, hit& h) {
	put(h, tray(p)); put(h, cap(p)); put(h, eye(p)); put(h, dish(p));
	for (int i = 0; i < 4; i++) {
		put(h, bar(p, BAR[i], 51 + i)); float th = BAR[i].at, R = RP + 0.0090f; put(h, nail(p, V(R * std::cos(th), PAN - 0.0125f, R * std::sin(th)), V(std::cos(th), 0, std::sin(th)), 0.0062f, 71 + i));
	}
	{ float r = std::sqrt(p.x * p.x + p.z * p.z); put(h, iron((std::sqrt(sqr(r - 0.0905f) + sqr(p.y - 1.1580f)) - 0.0040f) * 0.95f, p, 67, 0.05f)); }                        // 上头那道细箍，卡着牛角片
	for (float u : {0.40f, 0.64f, 0.88f}) { v3 c = on_cap(u, SEAM + 0.0095f / (u * RC), 0.0050f); put(h, nail(p, c, V(-0.20f, 1.0f, 0.46f), 0.0060f, 81 + (int)(u * 10))); }
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat == WATER) { c.alb = V(0.012f, 0.011f, 0.009f); c.rough = 0.08f; return; }
	if (q.mat != IRON) return;
	float under = step01(0.10f, -0.35f, n.y) * step01(EAVE - 0.03f, EAVE, p.y) * step01(1.26f, 1.24f, p.y); c.alb = c.alb * mix(1.0f, 0.25f, under); c.rough = mix(c.rough, 0.95f, under); c.damp = mix(c.damp, 0.0f, under);        // 帽子底下全是烟熏的黑
}
#include "goods_end.hpp"
