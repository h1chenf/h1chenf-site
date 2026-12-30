// 刚到的箱：木架子外头绷一张整皮，四边拿黑绳一针一针绕着缝死，搁在两块垫脚石上，底下还是干净的。
// 两道皮带扣得紧紧的，背带搭在一边，看样子没打算久留。右下角补过一块别的皮。
#include "core.hpp"
static const box BOX{V(-0.47f, -0.03f, -0.25f), V(0.53f, 0.68f, 0.30f)};
static const float CELL = 0.0036f, LOW = 0.05f;
#define OWNED
#include "goods.hpp"

static const float RX = 0.370f, RY = 0.238f, RZ = 0.104f, RC = 0.052f, XB[2] = {-0.182f, 0.196f};
static const v3 SIT = V(0.0f, 0.066f + RY, 0.0f);
static inline v3 local(v3 p) { return into(p - SIT, 0.27f, 0.030f, -0.034f); }
static inline float tilt_of(int i, float y) { return XB[i] + (i ? 0.022f : -0.016f) * y; }
static float rim(float x, float y) {                                    // 从前头看的轮廓：圆角方块，上沿让两道皮带勒下去一点
	y += (y > 0 ? 1.0f : 0.5f) * (0.0060f * (bell(x - XB[0], 0.040f) + bell(x - XB[1], 0.040f)) - 0.0050f * (1.0f - sqr(x / RX))) * step01(0.05f, 0.16f, std::fabs(y)) * (y > 0 ? 1.0f : -1.0f);
	x += (x > 0 ? -0.0070f : 0.0045f) * (1.0f - sqr(clampf(y / RY, -1.0f, 1.0f))) + 0.0022f * gn(V(x * 3.0f, y * 11.0f, 0.5f), 744);       // 两边鼓得不一样
	y += 0.0022f * gn(V(x * 11.0f, y * 3.0f, 4.5f), 745);
	float R = y > 0 ? (x > 0 ? 0.066f : 0.056f) : 0.036f, a = std::fabs(x) - RX + R, b = std::fabs(y) - RY + R;
	return std::sqrt(sqr(std::fmax(a, 0.0f)) + sqr(std::fmax(b, 0.0f))) + std::fmin(std::fmax(a, b), 0.0f) - R;
}
static float front_of(float x, float y, float side) {                      // 前后两面塞得鼓出来，皮带底下勒进去，几处顶出里头东西的硬角
	float u = sat(1.0f - sqr(x / RX)), v = sat(1.0f - sqr(y / RY));
	float pack = side > 0 ? 0.0085f * bell(std::fmax(std::fabs(x + 0.030f) - 0.060f, 0.0f), 0.022f) * bell(std::fmax(std::fabs(y + 0.075f) - 0.045f, 0.0f), 0.020f) : 0.0f;
	return RZ + 0.017f * std::sqrt(u * v) + pack + 0.0035f * gn(V(x * 6.0f, y * 6.0f, side * 3.5f), 731) * u * v - 0.0085f * (bell(x - tilt_of(0, y), 0.034f) + bell(x - tilt_of(1, y), 0.034f)) * std::sqrt(v);
}
static float shell_of(v3 q, float* e2_ = nullptr) {
	float e = rim(q.x, q.y), z = std::fabs(q.z) - front_of(q.x, q.y, q.z > 0 ? 1.0f : -1.0f);
	if (e2_) *e2_ = z;
	float welt = std::sqrt(sqr(e + 0.0045f) + sqr(std::fabs(q.z) - RZ + 0.0035f)) - 0.0082f;                       // 前后两片跟中间那圈缝在一处，缝口外翻成一道棱
	return smin(smax(e, z, 0.014f), welt, 0.0035f);
}
static inline hit hide(float d, float t, float a, float b, int id, float tone) { hit h; h.mat = OWN; h.d = d; h.t = t; h.a = a; h.b = b; h.id = id; h.tone = tone; return h; }
static inline float slab(float x, float y, float rx, float ry, float k) { float a = std::fabs(x) - rx + k, b = std::fabs(y) - ry + k; return std::sqrt(sqr(std::fmax(a, 0.0f)) + sqr(std::fmax(b, 0.0f))) + std::fmin(std::fmax(a, b), 0.0f) - k; }
// 一根扁带子顺着一条弯线走：宽的那边平时朝前后，垂下来的那一圈自己拧过来，宽面朝人
static hit strap(v3 q, const strand& k, float w, float th, float tone) {
	hit h; h.mat = OWN; h.id = k.id; h.tone = tone; h.L = k.s.back(); h.W = w; float far = std::sqrt(off_box(q, k.lo, k.hi)); if (far > 0.05f) { h.d = far - w; return h; }
	float best = 1e9f, tt = 0; int at = 0;
	for (size_t i = 0; i + 1 < k.q.size(); i++) { v3 ba = k.q[i + 1] - k.q[i], pa = q - k.q[i]; float t = sat(dot(pa, ba) / std::fmax(dot(ba, ba), 1e-12f)); v3 g = pa - ba * t; float d = dot(g, g); if (d < best) { best = d; at = (int)i; tt = t; } }
	v3 dir = norm(k.q[at + 1] - k.q[at]), e = q - mix(k.q[at], k.q[at + 1], tt), z = norm(V(0, 0, 1) - dir * dir.z), y = cross(dir, z);
	h.t = mix(k.s[at], k.s[at + 1], tt); float tw = 1.15f * bell(h.t - 1.08f, 0.17f), c = std::cos(tw), n = std::sin(tw), over = dot(e, dir);
	h.a = dot(e, z) * c + dot(e, y) * n; h.b = dot(e, y) * c - dot(e, z) * n;
	h.d = std::fmax(slab(h.a, h.b, w * (1.0f + 0.05f * gn(V(h.t * 9.0f, 0.5f, 0), 746)), th, 0.0016f), std::fabs(over) - 0.004f); return h;
}
static outline eye(float w, float top, float bot, int n = 14) {              // 针眼的样子：上头圆，往下收成尖
	outline o;
	for (int i = 0; i <= n; i++) { float a = 3.14159265f * i / n; o.q.push_back(V(w * std::cos(a), top - w + w * std::sin(a), 0)); }
	for (int i = 1; i < n; i++) { float t = i / (float)n; o.q.push_back(V(-w * std::pow(1 - t, 0.62f), mix(top - w, bot, t), 0)); }
	o.q.push_back(V(0, bot, 0));
	for (int i = n - 1; i > 0; i--) { float t = i / (float)n; o.q.push_back(V(w * std::pow(1 - t, 0.62f), mix(top - w, bot, t), 0)); }
	return o;
}
static const outline RING = eye(0.0300f, 0.0360f, -0.0500f);
static const float YB = 0.098f;                                       // 扣子在多高
static outline poly(std::initializer_list<v3> k) { outline o; o.q = k; return o; }
static const outline PATCH = poly({V(0.232f, -0.052f, 0), V(0.300f, -0.034f, 0), V(0.352f, -0.060f, 0), V(0.358f, -0.142f, 0), V(0.336f, -0.206f, 0), V(0.262f, -0.212f, 0), V(0.226f, -0.170f, 0), V(0.238f, -0.110f, 0)});
static const strand GRIP = lay({V(-0.0860f, RY + 0.010f, 0.0f), V(-0.0800f, RY + 0.040f, 0.002f), V(-0.0500f, RY + 0.0660f, 0.004f), V(0.0f, RY + 0.0740f, 0.005f), V(0.0500f, RY + 0.0650f, 0.004f), V(0.0790f, RY + 0.038f, 0.002f), V(0.0850f, RY + 0.010f, 0.0f)}, 0.0130f, 6, 1.0f);
static const strand SLING = lay({V(-RX - 0.010f, 0.130f, 0.000f), V(-RX - 0.013f, 0.185f, -0.006f), V(-RX + 0.006f, 0.228f, -0.018f), V(-RX + 0.070f, RY + 0.012f, -0.036f), V(-0.200f, RY + 0.010f, -0.050f), V(0.0f, RY + 0.012f, -0.058f), V(0.196f, RY + 0.011f, -0.050f), V(RX - 0.060f, RY + 0.013f, -0.034f),
	V(RX - 0.002f, RY + 0.004f, -0.020f), V(RX + 0.054f, RY - 0.062f, -0.004f), V(RX + 0.092f, 0.060f, 0.012f), V(RX + 0.098f, -0.050f, 0.020f), V(RX + 0.082f, -0.140f, 0.022f), V(RX + 0.050f, -0.176f, 0.018f), V(RX + 0.022f, -0.136f, 0.012f), V(RX + 0.012f, -0.040f, 0.006f), V(RX + 0.011f, 0.060f, 0.0f), V(RX + 0.010f, 0.130f, 0.0f)}, 0.0100f, 7, 1.0f);
struct rock { v3 c, r; float yaw; int id; };
static const rock RK[] = {{V(-0.225f, 0.026f, 0.010f), V(0.150f, 0.050f, 0.128f), 0.30f, 81}, {V(0.215f, 0.010f, 0.000f), V(0.118f, 0.050f, 0.140f), -0.45f, 82}};
static hit stone(v3 p, const rock& k) {
	v3 l = into(p - k.c, k.yaw, 0.0f, k.id == 81 ? -0.05f : 0.03f); float far = len(l) - 0.24f; hit h; h.mat = STONE; h.id = k.id; h.t = l.x; h.a = l.y; h.b = l.z; h.tone = 0.80f; if (far > 0.05f) { h.d = far; return h; }
	plane f[11]; for (int i = 0; i < 9; i++) { float a = 0.698f * i + 0.5f * rnd1(k.id * 9 + i, 737), u = 0.35f * (rnd1(k.id * 9 + i, 738) - 0.5f); v3 n = norm(V(std::cos(a), u, std::sin(a))); f[i] = {n, len(n * k.r) * (0.88f + 0.14f * rnd1(k.id * 9 + i, 739))}; }
	f[9] = {norm(V(0.03f, 1, 0.05f)), k.r.y * 0.86f}; f[10] = {V(0, -1, 0), k.r.y};
	h.d = hull(l, f, 11, 0.014f) + 0.0045f * fbm(l * V(9, 30, 9) + V(k.id, 0, 0), 3, 740); return h;
}
static void build(v3 p, hit& h) {
	v3 q = local(p);
	float z, s = shell_of(q, &z), e = rim(q.x, q.y), side = q.z > 0 ? 1.0f : -1.0f;
	if (s > 0.12f) { h.d = s - 0.09f; h.mat = OWN; h.id = 1; }
	else {
		bool flat = z > e - 0.002f;                                      // 前后的大面；不然就是中间那一圈
		put(h, hide(s, flat ? q.x : (std::fabs(q.y) - RY > std::fabs(q.x) - RX ? q.x : q.y), flat ? q.y : q.z, flat ? q.z : (std::fabs(q.y) - RY > std::fabs(q.x) - RX ? q.y : q.x), flat ? 1 : 2, 1.0f));
		// 右下补过一块别的皮，边剪得不齐
		if (q.z > 0.05f && q.x > 0.12f && q.y < 0.02f) put(h, hide(smax(s - 0.0032f, PATCH.at(q.x, q.y) + 0.0020f * gn(V(q.x * 34.0f, q.y * 34.0f, 0.5f), 741), 0.0016f), q.x, q.y, q.z, 8, 0.62f));
		for (int i = 0; i < 2; i++) {
			float x = q.x - tilt_of(i, q.y) - 0.0012f * gn(V(q.y * 9.0f, i, side), 742);
			if (std::fabs(x) > 0.08f) continue;
			bool band = std::fabs(q.y) - RY > z;                          // 走到顶上、底下的那段，顺着前后走
			put(h, hide(smax(std::fabs(s - 0.0040f) - 0.0030f, std::fabs(x) - 0.0190f, 0.0016f), band ? q.z : q.y, x, s, 4 + i, 1.45f));
			if (q.z < 0.05f) continue;
			float lift = i ? 0.034f * sqr(step01(-0.010f, -0.140f, q.y)) : 0.010f * sqr(step01(-0.02f, -0.10f, q.y)), end = i ? -0.128f : -0.092f, tip = std::fmax(0.0f, end + 0.024f - q.y), over = s - 0.0110f - lift;      // 穿过扣子剩下的那截，压在上头，右边那根头翘着
			if (q.y < YB + 0.030f) {
				hit t = hide(smax(std::fabs(over) - 0.0030f, std::fmax(std::fabs(x) - 0.0185f + 0.0090f * sqr(tip / 0.024f), std::fmax(end - q.y, q.y - YB - 0.026f)), 0.0016f), q.y, x, over, 14 + i, 1.55f);
				for (int j = 0; j < 5; j++) { float o = 0.0034f - std::sqrt(sqr(x) + sqr(q.y - YB + 0.020f + 0.026f * j)); t.d = smax(t.d, o, 0.0010f); }
				put(h, t);
				put(h, hide(smax(std::fabs(s - 0.0155f + 0.002f * sqr(x / 0.02f)) - 0.0026f, std::fmax(std::fabs(x) - 0.0235f, std::fabs(q.y - YB + 0.072f - 0.1f * x * (i ? 1 : -1)) - 0.0085f), 0.0018f), x, q.y, s, 24 + i, 1.35f));       // 压住带头的皮圈
			}
			float in = RING.at(x, q.y - YB), ring = std::sqrt(sqr(in + 0.0022f) + sqr(s - 0.0150f - 0.0016f * gn(V(q.y * 30.0f, i, 0), 743))) - 0.0056f;                      // 针眼样的扣子
			put(h, iron(ring, V(x, q.y, s), 71 + i, 0.75f));
			put(h, iron(std::sqrt(sqr(x - 0.0015f) + sqr(s - 0.0185f + 0.10f * std::fmax(q.y - YB, 0.0f))) - 0.0036f < 0.05f ? smax(std::sqrt(sqr(x - 0.0015f) + sqr(s - 0.0185f)) - 0.0036f, std::fabs(q.y - YB + 0.004f) - 0.0370f, 0.001f) : 0.05f, V(x, q.y, s), 73 + i, 0.75f));
		}
		// 提手：两片皮舌头从顶上搭到前后，各两颗铆钉，套着铁圈
		for (float g : {-1.0f, 1.0f}) {
			float x = q.x - g * 0.0855f; if (std::fabs(x) > 0.08f || q.y < 0.10f) continue;
			put(h, hide(smax(std::fabs(s - 0.0032f) - 0.0032f, std::fmax(std::fabs(x) - 0.0175f + 0.45f * std::fmax(RY - 0.056f - q.y, 0.0f), RY - 0.076f - q.y), 0.0016f), q.y, x, s, 34 + (g > 0), 0.85f));
			v3 l = V(x, q.y - RY - 0.0150f, q.z); float R = 0.0165f;
			put(h, iron(std::sqrt(sqr(std::sqrt(sqr(l.x) + sqr(l.y)) - R) + sqr(l.z)) - 0.0042f, l, 77 + (g > 0), 0.75f));
			for (int j = 0; j < 2; j++) if (q.z > 0) put(h, nail(q, V(g * 0.0855f, RY - 0.030f - 0.024f * j, front_of(g * 0.0855f, RY - 0.030f - 0.024f * j, 1.0f) + 0.0062f), V(0, 0, 1), 0.0062f, 790 + j + (g > 0 ? 2 : 0)));
		}
		// 两头的背带环
		for (float g : {-1.0f, 1.0f}) {
			v3 l = V(q.x * g - RX - 0.0100f, q.y - 0.138f, q.z); if (len(l) > 0.10f) continue;
			put(h, iron(std::sqrt(sqr(std::sqrt(sqr(l.y) + sqr(l.z)) - 0.0185f) + sqr(l.x)) - 0.0040f, l, 87 + (g > 0), 0.75f));
			put(h, hide(smax(std::fabs(s - 0.0032f) - 0.0032f, std::fmax(std::fabs(q.z) - 0.0165f, std::fabs(q.y - 0.105f) - 0.032f), 0.0016f), q.y, q.z, s, 44 + (g > 0), 0.85f));
		}
	}
	{ hit k = rope(q, GRIP); k.mat = OWN; k.tone = 0.9f; put(h, k); }
	put(h, strap(q, SLING, 0.0150f, 0.0026f, 1.25f));
	for (const rock& k : RK) { put(h, stone(p, k)); if (p.y < 0.06f) { float a = std::sqrt(sqr((p.x - k.c.x) / k.r.x) + sqr((p.z - k.c.z) / k.r.z)); if (a < 1.9f) put(h, silt(p, (a - 0.93f) * 0.12f, 0.016f, 0.050f, 95)); } }
}
extern "C" void prepare() { cast(1.7f, false); }
// ==== 往下只管细处和颜色 ====
static float sew(float off, float along, float gap = 0.0155f) {         // 一行针脚：粗线一截一截鼓着，两头扎进皮里。往里凹多少米
	float f = along / gap; f = std::fabs(f - std::floor(f) - 0.5f) * gap;
	return 0.0012f * bell(off, 0.0042f) - 0.0026f * bell(off, 0.0021f) * step01(gap * 0.40f, gap * 0.30f, f) + 0.0022f * bell(off, 0.0020f) * bell(f - gap * 0.44f, 0.0016f);
}
static float thread_on(float off, float along, float gap = 0.0155f) { float f = along / gap; f = std::fabs(f - std::floor(f) - 0.5f) * gap; return step01(0.0026f, 0.0014f, std::fabs(off)) * step01(gap * 0.42f, gap * 0.34f, f); }
static float seam_of(const hit& q, float* along) {                      // 这块皮上最近的那行针脚离多远
	*along = q.t;
	switch (q.id) {
	case 8: *along = 0.10f * std::atan2(q.a + 0.125f, q.t - 0.295f); return PATCH.at(q.t, q.a) + 0.0100f;
	case 34: case 35: case 44: case 45: return std::fabs(q.a) - 0.0115f;
	default: return 9.0f;
	}
}
// 四边绕着缝的黑绳：从大面上的眼穿出来，斜着翻过缝口那道棱，扎进旁边那圈皮里。答往里凹多少米，*on 是绳在不在
static float laced(v3 l, float* on) {
	*on = 0; float e = rim(l.x, l.y), c = std::fmax(-e, 0.0f) - std::fmax(RZ - std::fabs(l.z), 0.0f); if (std::fabs(c) > 0.024f || (std::fabs(l.z) < RZ - 0.024f)) return 0.0f;
	float a = std::fabs(l.x) - RX + RC, b = std::fabs(l.y) - RY + RC, s = a < 0 ? std::fabs(l.x) : (b > 0 ? RX - RC + (1.5707963f - std::atan2(b, a)) * RC : RX - RC + 1.5707963f * RC + RY - RC - std::fabs(l.y));
	const float P_ = 0.0225f, TO = 0.0150f; float k = (s - 0.42f * c + 0.0016f * gn(V(s * 40.0f, l.x > 0 ? 1.5f : 4.5f, l.y > 0 ? 1.5f : 4.5f), 815)) / P_; int n = (int)std::floor(k); float u = (k - n - 0.5f) * P_ * 0.92f, tight = 0.7f + 0.6f * rnd1(n + (l.x > 0 ? 100 : 0) + (l.y > 0 ? 1000 : 0) + (l.z > 0 ? 5000 : 0), 816);
	float in = step01(TO + 0.0010f, TO - 0.0014f, std::fabs(c)); *on = in * step01(0.0030f, 0.0022f, std::fabs(u));
	return -0.0032f * in * std::sqrt(sat(1.0f - sqr(u / 0.0030f))) + 0.0016f * tight * bell(u, 0.0062f) * bell(c, 0.014f) + 0.0045f * bell(len(V(u, std::fabs(c) - TO, 0)), 0.0026f) - 0.0012f * bell(std::fabs(u) - 0.0100f, 0.0040f) * bell(c, 0.010f);
}
static float scuff(v3 p, const hit& q) { return step01(0.12f, 0.42f, gn(p * V(13, 9, 13) + V(q.id, 0, 0), 801) + 0.5f * gn(p * V(60, 30, 60), 802) - 0.10f); }
static float own_in(v3 p, const hit& q) {
	v3 g = V(q.t, q.a, q.b); float along, off = seam_of(q, &along), d = 0;
	cell w = worley(g * 190.0f + V(q.id, 0, 0), 803); d += 0.00030f * step01(0.16f, 0.02f, w.f2 - w.f1);                            // 皮上的粒
	float crease = std::fabs(gn(V(g.x * 7.0f + 0.6f * gn(g * 11.0f, 804), g.y * 24.0f, g.z * 7.0f + q.id), 805)); d += 0.0011f * step01(0.055f, 0.0f, crease) * step01(-0.05f, 0.25f, gn(g * 6.0f + V(q.id, 3, 0), 806));     // 折过的皱
	float cut_ = std::fabs(gn(V(g.x * 5.0f + g.y * 21.0f, g.y * 5.0f - g.x * 9.0f, q.id), 807)); d += 0.0007f * step01(0.012f, 0.0f, cut_) * step01(0.15f, 0.35f, gn(g * 5.0f + V(7, q.id, 0), 808));                       // 划痕
	d += 0.0012f * gn(g * 26.0f + V(0, 0, q.id), 809);
	if (off < 0.02f) d += sew(off, along, q.id == 8 ? 0.0210f : 0.0155f);
	if (q.id == 1 || q.id == 2) {
		v3 l = local(p); float on; d += laced(l, &on);
		// 四个角上皮子收不平，挤出几道折
		float a = std::fabs(l.x) - RX + 0.075f, b = std::fabs(l.y) - RY + 0.075f; if (a > 0 && b > 0) { float r = std::sqrt(a * a + b * b), th = std::atan2(b, a); d += 0.0030f * std::pow(std::fabs(std::sin(th * 5.0f + 0.8f * gn(V(l.x * 9.0f, l.y * 9.0f, l.z * 9.0f), 817))), 3.0f) * step01(0.012f, 0.045f, r) * step01(0.0f, 0.3f, std::sin(2.0f * th)); }
	}
	return d;
}
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	v3 g = V(q.t, q.a, q.b); float along, off = seam_of(q, &along), sc = scuff(p, q), up = step01(0.25f, 0.85f, n.y);
	float t = 0.190f * q.tone * (1.0f + 0.30f * fbm(g * 7.0f + V(q.id, 0, 0), 3, 811) + 0.16f * gn(g * 60.0f, 812)) * mix(1.0f, 0.35f, cave);
	t *= 1.0f + 0.9f * edge + 0.75f * sc * (0.4f + 0.6f * step01(0.0f, 0.4f, edge));
	a = V(1.12f, 1.0f, 0.84f) * t;
	if (q.id == 1 || q.id == 2) { float on; laced(local(p), &on); a = mix(a, V(0.040f, 0.040f, 0.041f) * (1.0f + 1.2f * edge), on); }
	if (off < 0.02f) a = mix(a, V(0.055f, 0.055f, 0.056f), thread_on(off, along, q.id == 8 ? 0.0210f : 0.0155f));                                                          // 线是黑的
	a = a * mix(1.0f, 0.60f, std::fmax(up, 0.8f * sat(flow))); rough = mix(0.60f + 0.10f * gn(g * 30.0f, 813), 0.82f, sc); rough = mix(rough, 0.50f + 0.14f * gn(p * 24.0f, 814), up);
	damp = 0.10f + 0.45f * up + 0.4f * sat(flow) + 0.4f * wet;
}
static float soak(v3) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat != OWN && q.mat != IRON) return;
	// 路上溅的泥点：底下密，往上稀，全是干了的
	float up = p.y - 0.05f, most = step01(0.30f, 0.0f, up); cell w = worley(p * V(58, 46, 58) + V(0.8f * gn(p * 30.0f, 821), 0, 0), 822);
	float dot_ = step01(0.36f, 0.26f, w.f1 * (1.0f + 1.6f * rnd(w.id))) * step01(1.0f - 0.72f * most, 1.02f - 0.72f * most, rnd(w.id + 17) + 0.25f * gn(p * 8.0f, 823)), film = 0.55f * step01(0.16f, 0.0f, up + 0.05f * gn(p * 9.0f, 824));
	float m = std::fmax(dot_ * 0.85f, film) * step01(-0.6f, 0.0f, n.y + 0.3f); c.alb = mix(c.alb, mud_tone(p, 0.2f, 0.0f) * 1.5f, m); c.rough = mix(c.rough, 0.92f, m); c.damp = mix(c.damp, 0.15f, m);
}
#include "goods_end.hpp"
