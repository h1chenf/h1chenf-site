// 刚搁下的箱：一只扁木箱，盖子像盒盖一样整个套在外头，两道皮条勒死，搁在路边随手垫的石头上，底下还是干净的。
// 皮条从箱底绕上来，穿过铁环折回来，拦腰缠一道掖住，剩下的头耷拉着；背带甩在盖子上，另一头垂在右边，看样子没打算久留。
// 箱板是拆旧门的：前头底下那块还留着一条长铰链的印子，钉眼空着。盖子右前角磕掉了一块。
#include "core.hpp"
static const box BOX{V(-0.53f, -0.03f, -0.29f), V(0.60f, 0.47f, 0.34f)};
static const float CELL = 0.0038f, LOW = 0.05f;
#define OWNED
#include "goods.hpp"

static const float HX = 0.425f, HY = 0.132f, HZ = 0.198f, TH = 0.021f, LAP = 0.012f, LIDY = 0.066f, TOPY = HY + 0.019f, XB[2] = {-0.212f, 0.226f};      // 箱身半长、半高、半厚，板厚；盖子比箱身大一圈，盖沿到哪儿，盖面多高；两道皮条在哪
static const v3 SIT = V(0.0f, 0.080f + HY, 0.0f);
static inline v3 local(v3 p) { return into(p - SIT, 0.24f, 0.022f, -0.030f); }
static inline float tilt_of(int i, float y) { return XB[i] + (i ? 0.050f : -0.036f) * y; }
static const float Q = 1.5707963f;

// ---- 木头 ----
static const plank BODY[] = {
	{V(0, -0.0700f, HZ - TH / 2), V(HX, 0.0615f, TH / 2), 0, 0, 0, 11, false, 0.0045f}, {V(0, 0.0340f, HZ - TH / 2), V(HX - 0.001f, 0.0410f, TH / 2), 0, 0, 0.002f, 12, false, 0.0045f},
	{V(0, -0.0290f, -HZ + TH / 2), V(HX, 0.1030f, TH / 2), 0, 0, 0, 13, false, 0.0045f},
	{V(HX - TH / 2 - 0.001f, -0.0580f, 0), V(HZ - TH, 0.0735f, TH / 2), Q, 0, 0, 15, false, 0.004f}, {V(HX - TH / 2 - 0.002f, 0.0460f, 0), V(HZ - TH, 0.0290f, TH / 2), Q, 0, 0, 16, false, 0.004f},
	{V(-HX + TH / 2 + 0.001f, -0.0800f, 0), V(HZ - TH, 0.0515f, TH / 2), Q, 0, 0, 17, false, 0.004f}, {V(-HX + TH / 2 + 0.002f, 0.0240f, 0), V(HZ - TH, 0.0510f, TH / 2), Q, 0, 0, 18, false, 0.004f},
	{V(0, -HY + 0.010f, 0), V(HX - TH, 0.0095f, HZ - TH), 0, 0, 0, 19, true, 0.003f}};
static const float LY = 0.5f * (LIDY + HY + 0.002f), LH = 0.5f * (HY + 0.002f - LIDY);
static const plank LID[] = {
	{V(0, LY, HZ + LAP - 0.0075f), V(HX + LAP, LH, 0.0075f), 0, 0, 0.0015f, 21, false, 0.0045f}, {V(0, LY, -HZ - LAP + 0.0075f), V(HX + LAP, LH, 0.0075f), 0, 0, 0, 22, false, 0.0045f},
	{V(HX + LAP - 0.0080f, LY, 0), V(HZ + LAP - 0.0150f, LH, 0.0075f), Q, 0, 0, 23, false, 0.004f}, {V(-HX - LAP + 0.0080f, LY, 0), V(HZ + LAP - 0.0150f, LH, 0.0075f), Q, 0, 0, 24, false, 0.004f},
	{V(0.001f, HY + 0.0095f, 0.0725f), V(HX + LAP + 0.003f, 0.0095f, 0.1400f), 0, 0.004f, 0, 25, true, 0.0055f, 0.002f, 0.0025f}, {V(-0.001f, HY + 0.0090f, -0.1400f), V(HX + LAP + 0.001f, 0.0090f, 0.0715f), 0, -0.006f, 0.001f, 26, true, 0.0055f, 0.001f, -0.002f}};
struct peg_ { v3 c, n; int id; };
static std::vector<peg_> pegs() {                                          // 木钉，不用铁的：箱身四角、盖子四角各几颗
	std::vector<peg_> v; int id = 101;
	for (float g : {-1.0f, 1.0f}) { for (float y : {-0.104f, -0.044f, 0.030f}) v.push_back({V(g * (HX - 0.0125f), y + 0.004f * (rnd1(id, 751) - 0.5f), HZ), V(0, 0, 1), id++}); v.push_back({V(g * (HX + LAP - 0.0100f), LY + 0.006f * (rnd1(id, 752) - 0.5f), HZ + LAP), V(0, 0, 1), id++}); }
	for (float x : {-0.400f, -0.090f, 0.068f, 0.398f}) for (float z : {HZ + LAP - 0.0095f, -HZ - LAP + 0.0095f}) v.push_back({V(x + 0.01f * (rnd1(id, 753) - 0.5f), TOPY, z), V(0, 1, 0), id++});
	for (float z : {-0.115f, 0.030f, 0.150f}) for (float g : {-1.0f, 1.0f}) v.push_back({V(g * (HX + LAP - 0.0090f), TOPY, z + 0.006f * (rnd1(id, 754) - 0.5f)), V(0, 1, 0), id++});
	return v;
}
static const std::vector<peg_> PEG = pegs();
// 旧门上那条长铰链的印子：宽的一头在板子锯断的地方，往左收细，末了一片叶子尖。里头是负的
static const float GY = -0.0640f, HOLE[4] = {0.0590f, 0.1350f, 0.2900f, 0.3820f};
static float ghost(v3 q) {
	float x = q.x, y = q.y - GY - 0.0030f * (x - 0.2f), leaf = 0.0155f * std::sqrt(sat((x - 0.026f) / 0.030f)) * step01(0.112f, 0.052f, x), half = std::fmax(leaf, mix(0.0070f, 0.0205f, step01(0.090f, 0.330f, x))) + 0.0006f * gn(V(x * 60.0f, 3, y > 0), 757);
	return std::fmax(std::fabs(y) - half, 0.0265f - x);
}
static float holes(v3 q) { float d = 9; for (int i = 0; i < 4; i++) d = std::fmin(d, std::sqrt(sqr(q.x - HOLE[i]) + sqr(q.y - GY - (i == 2 ? 0.006f : i == 3 ? -0.007f : 0.0f)))); return d; }
// 盖子右前角磕掉的那一块：顺着木纹撕下来的，斜着
static float bite(v3 q) {
	v3 c = q - V(HX + LAP, LIDY, HZ + LAP); float n = 0.0035f * gn(V(q.x * 20.0f, q.y * 95.0f, q.z * 60.0f), 758) + 0.0016f * gn(V(q.x * 40.0f, q.y * 260.0f, q.z * 190.0f), 759);
	return (c.x * -0.30f + c.y * 0.905f + c.z * -0.30f) - 0.0290f + n;
}
static hit wood(v3 q) {
	hit w; float g = q.z > HZ - 0.03f ? ghost(q) : 9.0f;
	for (const plank& b : BODY) {
		hit k = board(q, b); k.deep = 0.42f; k.tone *= 0.72f;
		if (b.id == 11 && g < 0.01f) { float in = step01(0.0010f, -0.0010f, g); k.d -= 0.0012f * in; k.worn = 0.55f * in; k.tone *= 1.0f + 0.30f * in; k.d = smax(k.d, 0.0030f - holes(q) + 0.35f * std::fmax(HZ - 0.008f - q.z, 0.0f), 0.0008f); }      // 铰链底下那条没风化，比旁边高一点、光一点
		put(w, k);
	}
	for (const plank& b : LID) { hit k = board(q, b); k.deep = 0.46f; k.tone *= 0.84f; k.worn = std::fmax(0.55f * bell(q.x - 0.01f, 0.075f) * step01(HZ - 0.03f, HZ + LAP, q.z), 0.35f * bell(q.y - LIDY, 0.010f)); k.d = smax(k.d, -bite(q), 0.0015f); put(w, k); }      // 掀盖子的地方、盖沿，手摸光了
	for (const peg_& k : PEG) {
		v3 e = q - k.c; if (dot(e, e) > sqr(0.03f)) continue; float along = dot(e, k.n), r = len(e - k.n * along), R = 0.0054f * (0.9f + 0.25f * rnd1(k.id, 755));
		hit g; g.mat = WOOD; g.id = k.id; g.t = along; g.a = k.n.z > 0 ? e.x : e.z; g.b = k.n.z > 0 ? e.y : e.x; g.L = 0.02f; g.W = R; g.deep = 0.5f; g.tone = 0.60f; g.d = smax(r - R, std::fabs(along) - 0.0012f - 0.0012f * rnd1(k.id, 756), 0.0010f);
		w.d = smax(w.d, 0.0013f - std::fabs(r - R - 0.0006f) - 0.6f * std::fabs(along) * 0.0f, 0.0008f) > w.d + 0.004f ? w.d : w.d; put(w, g);
	}
	return w;
}

// ---- 皮 ----
static inline hit hide(float d, float t, float a, float b, int id, float tone) { hit h; h.mat = OWN; h.d = d; h.t = t; h.a = a; h.b = b; h.id = id; h.tone = tone; return h; }
static inline float slab(float x, float y, float rx, float ry, float k) { float a = std::fabs(x) - rx + k, b = std::fabs(y) - ry + k; return std::sqrt(sqr(std::fmax(a, 0.0f)) + sqr(std::fmax(b, 0.0f))) + std::fmin(std::fmax(a, b), 0.0f) - k; }
// 皮条绷着走的那层外皮：盖子那圈大，箱身那圈小，当中是悬空拉直的
static inline float hull_(v3 q) { return brick(q - V(0, 0.5f * (TOPY - HY), 0), V(9.0f, 0.5f * (TOPY + HY), HZ + LAP * step01(-0.085f, LIDY - 0.004f, q.y)), 0.009f); }
// 一根扁带子顺着弯线走。side 是宽的那边朝哪儿，turn 是在 at 那一带自己拧过去多少
static hit band(v3 q, const strand& k, v3 side, float w, float th, float tone, float at_ = 0.0f, float turn = 0.0f, float wide = 0.15f) {
	hit h; h.mat = OWN; h.id = k.id; h.tone = tone; h.L = k.s.back(); h.W = w; float far = std::sqrt(off_box(q, k.lo, k.hi)); if (far > 0.05f) { h.d = far - w * 0.9f; return h; }
	float best = 1e9f, tt = 0; int at = 0;
	for (size_t i = 0; i + 1 < k.q.size(); i++) { v3 ba = k.q[i + 1] - k.q[i], pa = q - k.q[i]; float t = sat(dot(pa, ba) / std::fmax(dot(ba, ba), 1e-12f)); v3 g = pa - ba * t; float d = dot(g, g); if (d < best) { best = d; at = (int)i; tt = t; } }
	v3 dir = norm(k.q[at + 1] - k.q[at]), e = q - mix(k.q[at], k.q[at + 1], tt), z = norm(side - dir * dot(side, dir)), y = cross(dir, z);
	h.t = mix(k.s[at], k.s[at + 1], tt); float tw = turn * bell(h.t - at_, wide), c = std::cos(tw), n = std::sin(tw), over = dot(e, dir), end = std::fmin(h.t, h.L - h.t);
	h.a = dot(e, z) * c + dot(e, y) * n; h.b = dot(e, y) * c - dot(e, z) * n;
	float ww = w * (1.0f + 0.05f * gn(V(h.t * 9.0f, k.id, 0), 746)) - 0.35f * std::fmax(0.012f - (h.L - h.t) - 0.4f * h.a, 0.0f);                                                          // 头是斜着割断的
	h.d = std::fmax(slab(h.a, h.b - 0.0012f * sqr(h.a / w), ww, th, 0.0016f), std::fabs(over) - (end < 1e-4f ? 0.0010f : 0.004f)); return h;
}
static outline drop(float w, float top, float bot, int n = 14) {             // 铁环：底下圆的，往上收成尖，像倒着的针眼
	outline o;
	for (int i = 0; i <= n; i++) { float a = 3.14159265f * (1.0f + i / (float)n); o.q.push_back(V(w * std::cos(a), bot + w + w * std::sin(a), 0)); }
	for (int i = 1; i < n; i++) { float t = i / (float)n; o.q.push_back(V(w * std::pow(1 - t, 0.60f), mix(bot + w, top, t), 0)); }
	o.q.push_back(V(0, top, 0));
	for (int i = n - 1; i > 0; i--) { float t = i / (float)n; o.q.push_back(V(-w * std::pow(1 - t, 0.60f), mix(bot + w, top, t), 0)); }
	return o;
}
static const outline RING = drop(0.0315f, 0.0480f, -0.0300f);
static const float YB[2] = {0.030f, 0.012f}, WB = 0.0205f;                  // 铁环在多高，皮条半宽
static const float ZF = HZ + 0.012f;
static const strand TAIL[2] = {                                             // 耷拉下来的皮条头：左边长，垂过箱底；右边短，翘着
	lay({V(tilt_of(0, 0.0f) + 0.001f, YB[0] - 0.020f, ZF + 0.0070f), V(tilt_of(0, -0.03f), YB[0] - 0.052f, ZF + 0.0060f), V(tilt_of(0, -0.06f) - 0.002f, YB[0] - 0.086f, ZF + 0.0030f), V(tilt_of(0, -0.09f) - 0.007f, -0.095f, ZF + 0.0060f), V(tilt_of(0, -0.13f) - 0.013f, -HY - 0.004f, ZF + 0.0075f), V(tilt_of(0, -0.17f) - 0.018f, -HY - 0.046f, ZF + 0.0010f)}, 0.0100f, 14, 1.0f, 0.0f, false, 5),
	lay({V(tilt_of(1, 0.0f) - 0.001f, YB[1] - 0.020f, ZF + 0.0070f), V(tilt_of(1, -0.03f), YB[1] - 0.052f, ZF + 0.0060f), V(tilt_of(1, -0.06f) + 0.003f, YB[1] - 0.080f, ZF + 0.0060f), V(tilt_of(1, -0.09f) + 0.010f, YB[1] - 0.106f, ZF + 0.0200f), V(tilt_of(1, -0.11f) + 0.018f, YB[1] - 0.122f, ZF + 0.0430f)}, 0.0100f, 15, 1.0f, 0.0f, false, 5)};
static const strand SLING = lay({V(-HX - 0.0130f, 0.0300f, 0.000f), V(-HX - 0.0200f, 0.0600f, -0.003f), V(-HX - LAP - 0.0130f, 0.1000f, -0.008f), V(-HX - LAP - 0.0040f, TOPY - 0.004f, -0.016f), V(-HX + 0.0350f, TOPY + 0.0110f, -0.034f), V(-0.300f, TOPY + 0.0080f, -0.050f), V(XB[0], TOPY + 0.0130f, -0.058f), V(-0.130f, TOPY + 0.0260f, -0.054f), V(-0.040f, TOPY + 0.0480f, -0.040f), V(0.045f, TOPY + 0.0520f, -0.026f), V(0.130f, TOPY + 0.0280f, -0.022f), V(XB[1], TOPY + 0.0130f, -0.028f), V(0.330f, TOPY + 0.0080f, -0.030f),
	V(HX - 0.020f, TOPY + 0.0100f, -0.022f), V(HX + LAP + 0.0180f, TOPY - 0.0080f, -0.010f), V(HX + 0.0720f, 0.0640f, 0.006f), V(HX + 0.0920f, -0.0200f, 0.014f), V(HX + 0.0840f, -0.0980f, 0.020f), V(HX + 0.0540f, -0.1360f, 0.020f), V(HX + 0.0260f, -0.1060f, 0.012f), V(HX + 0.0150f, -0.0360f, 0.006f), V(HX + 0.0130f, 0.0300f, 0.0f)}, 0.0100f, 7, 1.0f, 0.0f, false, 6);

// ---- 垫脚的石头：左边一块厚的，右边两片薄的摞着 ----
struct rock { v3 c, r; float yaw, roll; int id; };
static const rock RK[] = {{V(-0.255f, 0.032f, 0.020f), V(0.128f, 0.060f, 0.150f), 0.35f, -0.03f, 81}, {V(0.225f, 0.014f, 0.000f), V(0.150f, 0.034f, 0.158f), -0.40f, 0.02f, 82}, {V(0.250f, 0.052f, 0.012f), V(0.118f, 0.030f, 0.138f), 0.60f, -0.05f, 83}};
static hit stone(v3 p, const rock& k) {
	v3 l = into(p - k.c, k.yaw, 0.0f, k.roll); float far = len(l) - 0.24f; hit h; h.mat = STONE; h.id = k.id; h.t = l.x; h.a = l.y; h.b = l.z; h.tone = 0.80f; if (far > 0.05f) { h.d = far; return h; }
	plane f[11]; for (int i = 0; i < 9; i++) { float a = 0.698f * i + 0.5f * rnd1(k.id * 9 + i, 737), u = 0.35f * (rnd1(k.id * 9 + i, 738) - 0.5f); v3 n = norm(V(std::cos(a), u, std::sin(a))); f[i] = {n, len(n * k.r) * (0.86f + 0.16f * rnd1(k.id * 9 + i, 739))}; }
	f[9] = {norm(V(0.03f, 1, 0.05f)), k.r.y * 0.86f}; f[10] = {V(0, -1, 0), k.r.y * 0.90f};
	h.d = hull(l, f, 11, 0.012f) + 0.0040f * fbm(l * V(9, 30, 9) + V(k.id, 0, 0), 3, 740); return h;
}
static void build(v3 p, hit& h) {
	v3 q = local(p); float near_ = brick(q - V(0, 0.01f, 0), V(HX + LAP, HY + 0.01f, HZ + LAP), 0.0f);
	if (near_ < 0.10f) {
		hit w = wood(q); float s = hull_(q), press = 9.0f;
		for (int i = 0; i < 2; i++) {
			float x = q.x - tilt_of(i, q.y) - 0.0014f * gn(V(q.y * 9.0f, i, q.z > 0 ? 1.0f : 5.0f), 742); if (std::fabs(x) > 0.09f) continue;
			bool flat = std::fabs(q.z) < HZ - 0.005f; float along = flat ? q.z : q.y, wide = WB * (1.0f + 0.05f * gn(V(along * 8.0f, i * 3.0f, flat), 747));
			float d = smax(std::fabs(s - 0.0034f) - 0.0031f, std::fabs(x) - wide, 0.0014f); press = std::fmin(press, d);
			bool front = q.z > 0.05f; if (front) d = smax(d, -std::fmax(std::fabs(q.y - YB[i] - 0.004f) - 0.020f, 0.0f - q.z), 0.0020f);                                              // 铁环当中是空的，看得见箱板
			put(h, hide(d, along, x, s, 4 + i, 1.0f));
			if (!front) continue;
			// 上头那截皮条的头：套过铁环折回来，两颗钉子铆住
			float y = q.y - YB[i], neck = std::fmin(wide, 0.0125f + 0.55f * std::fmax(y - 0.044f, 0.0f));
			put(h, hide(smax(std::fabs(s - 0.0100f) - 0.0030f, std::fmax(std::fabs(x) - neck, std::fmax(0.036f - y, y - 0.094f + 0.1f * x)), 0.0016f), q.y, x, s, 24 + i, 0.92f));
			for (int j = 0; j < 2; j++) put(h, nail(V(x, y, s), V(j ? 0.0070f : -0.0065f, 0.0800f - 0.003f * j, 0.0134f), V(0, 0, 1), 0.0052f, 790 + i * 2 + j));
			// 铁环
			float in = RING.at(x, y), lean = 0.0125f - 0.03f * y; put(h, iron(std::sqrt(sqr(in + 0.0030f) + sqr(s - lean)) - 0.0052f * (1.0f + 0.10f * gn(V(x * 40.0f, y * 40.0f, i), 743)), V(x, y, s), 71 + i, 0.75f, 1.7f));
			// 底下那截穿过环折下来：环底上鼓一道，再拦腰缠一道掖住
			{ float g = std::sqrt(sqr((y + 0.0265f) * 0.95f) + sqr(s - lean - 0.0005f)); put(h, hide(smax(std::fabs(g - 0.0088f) - 0.0029f, std::fmax(std::fabs(x) - wide + 0.0010f, -(y + 0.0285f)), 0.0016f), g * 0.01f + y, x, s, 34 + i, 1.0f)); }
			{ float yb = y + (i ? 0.0640f : 0.0680f) - (i ? -0.16f : 0.13f) * x, g = slab(x, s - 0.0090f, wide + 0.0050f, 0.0105f, 0.0060f); put(h, hide(smax(std::fabs(g) - 0.0029f, std::fabs(yb) - 0.0155f, 0.0018f), std::atan2(s - 0.009f, x) * 0.025f, yb, g, 44 + i, 1.06f)); }
		}
		if (press < 0.02f) w.d = smax(w.d, -(press - 0.0010f), 0.0040f);                                                                                                            // 勒久了，盖沿上压出槽
		put(h, w);
		// 两头挂背带的铁环，拿一片皮钉在箱板上
		for (float g : {-1.0f, 1.0f}) {
			v3 l = V(q.x * g - HX - 0.0120f, q.y - 0.0300f, q.z); if (len(l) > 0.14f) continue;
			put(h, iron(std::sqrt(sqr(std::sqrt(sqr(l.y) + sqr(l.z)) - 0.0190f) + sqr(l.x)) - 0.0042f, l, 87 + (g > 0), 0.55f));
			float e = q.x * g - HX; put(h, hide(smax(std::fabs(e - 0.0030f - 0.0080f * step01(0.0f, 0.016f, q.y)) - 0.0030f, std::fmax(std::fabs(q.z) - 0.0165f - 0.0040f * step01(0.0f, -0.05f, q.y), std::fmax(q.y - 0.0180f, -0.0780f - q.y)), 0.0016f), q.y, q.z, e, 54 + (g > 0), 0.92f));
			for (int j = 0; j < 2; j++) put(h, nail(q, V(g * (HX + 0.0062f), -0.0300f - 0.032f * j, (j ? 0.005f : -0.006f)), V(g, 0, 0), 0.0058f, 795 + j + (g > 0 ? 2 : 0)));
		}
	} else { h.d = near_ - 0.06f; h.mat = WOOD; h.id = 11; }
	for (int i = 0; i < 2; i++) put(h, band(q, TAIL[i], V(1, 0, 0), WB * 0.94f, 0.0029f, 1.02f));
	put(h, band(q, SLING, V(0, 0, 1), 0.0165f, 0.0029f, 0.95f, 1.24f, 1.05f, 0.16f));
	for (const rock& k : RK) { put(h, stone(p, k)); if (p.y < 0.06f && k.id != 83) { float a = std::sqrt(sqr((p.x - k.c.x) / k.r.x) + sqr((p.z - k.c.z) / k.r.z)); if (a < 1.9f) put(h, silt(p, (a - 0.90f) * 0.12f, 0.006f, 0.020f, 95)); } }
}
extern "C" void prepare() { cast(1.7f, false); }
// ==== 往下只管细处和颜色 ====
static float scuff(v3 p, const hit& q) { return step01(0.12f, 0.42f, gn(p * V(13, 9, 13) + V(q.id, 0, 0), 801) + 0.5f * gn(p * V(60, 30, 60), 802) - 0.10f); }
static float punch(const hit& q) {                                           // 皮条头上拿锥子扎的一溜眼
	if (q.id != 14 && q.id != 15) return 9.0f; float f = (q.L - q.t - 0.020f) / 0.022f, c = std::floor(f + 0.5f); if (c < 0 || c > 3) return 9.0f; return std::sqrt(sqr((f - c) * 0.022f) + sqr(q.a)) - 0.0026f;
}
static float own_in(v3 p, const hit& q) {
	v3 g = V(q.t, q.a, q.b); float d = 0;
	cell w = worley(g * 190.0f + V(q.id, 0, 0), 803); d += 0.00030f * step01(0.16f, 0.02f, w.f2 - w.f1);                            // 皮上的粒
	float crease = std::fabs(gn(V(g.x * 42.0f + 0.8f * gn(g * 30.0f, 804), g.y * 9.0f, q.id), 805)); d += 0.0009f * step01(0.10f, 0.0f, crease) * step01(-0.05f, 0.25f, gn(g * 14.0f + V(q.id, 3, 0), 806));     // 横着的折印
	float cut_ = std::fabs(gn(V(g.x * 6.0f + g.y * 25.0f, g.y * 6.0f - g.x * 11.0f, q.id), 807)); d += 0.0007f * step01(0.012f, 0.0f, cut_) * step01(0.10f, 0.30f, gn(g * 8.0f + V(7, q.id, 0), 808));                       // 划痕
	d += 0.0010f * gn(g * 34.0f + V(0, 0, q.id), 809) + 0.0008f * bell(std::fabs(q.a) - 0.0155f, 0.0011f) * (q.id < 30 ? 1.0f : 0.0f);                                                       // 边上压的一道线
	return d + 0.0030f * step01(0.0006f, -0.0008f, punch(q));
}
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	v3 g = V(q.t, q.a, q.b); float sc = scuff(p, q), up = step01(0.25f, 0.85f, n.y);
	float t = 0.130f * q.tone * (1.0f + 0.30f * fbm(g * 9.0f + V(q.id, 0, 0), 3, 811) + 0.16f * gn(g * 60.0f, 812)) * mix(1.0f, 0.35f, cave);
	t *= 1.0f + 1.5f * edge + 1.10f * sc * (0.35f + 0.65f * step01(0.0f, 0.4f, edge));
	a = V(1.12f, 1.0f, 0.84f) * t; a = mix(a, V(0.02f, 0.02f, 0.02f), step01(0.0008f, -0.0006f, punch(q)));
	a = a * mix(1.0f, 0.58f, std::fmax(up, 0.8f * sat(flow))); rough = mix(0.50f + 0.10f * gn(g * 30.0f, 813), 0.80f, sc); rough = mix(rough, 0.40f + 0.14f * gn(p * 24.0f, 814), up);
	damp = 0.10f + 0.45f * up + 0.4f * sat(flow) + 0.4f * wet;
}
static float soak(v3) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat != OWN && q.mat != IRON && q.mat != WOOD) return;
	v3 l = local(p);
	if (q.mat == WOOD && q.id == 11 && l.z > HZ - 0.01f) {                   // 铰链印子：边上一圈锈黑，钉眼往下淌一道
		float g = ghost(l), h = holes(l); c.alb = mix(c.alb, V(0.075f, 0.050f, 0.036f), 0.70f * bell(g - 0.0016f, 0.0034f) * sat(0.75f + gn(p * 40.0f, 827)));
		c.alb = mix(c.alb, V(0.020f, 0.017f, 0.015f), step01(0.0036f, 0.0026f, h));
		for (int i = 0; i < 4; i++) { float dy = GY + (i == 2 ? 0.006f : i == 3 ? -0.007f : 0.0f) - l.y; if (dy > 0 && dy < 0.05f) c.alb = mix(c.alb, V(0.105f, 0.062f, 0.040f), 0.55f * bell(l.x - HOLE[i] - 0.002f * gn(V(dy * 60.0f, i, 0), 828), 0.0035f) * step01(0.05f, 0.0f, dy)); }
	}
	if (q.mat == WOOD && q.id >= 21 && q.id <= 26) { float b = step01(0.0040f, 0.0005f, bite(l)); if (b > 0) { c.alb = mix(c.alb, V(0.46f, 0.42f, 0.35f) * (0.75f + 0.35f * gn(V(l.x * 40.0f, l.y * 260.0f, l.z * 190.0f), 759)), 0.70f * b * step01(0.3f, 0.7f, q.d > -9.0f ? 1.0f : 0.0f)); c.rough = mix(c.rough, 0.90f, b); } }
	if (q.mat == WOOD && l.z > 0.0f) {                                       // 铁环底下一小片锈水印
		for (int i = 0; i < 2; i++) { float dx = std::fabs(l.x - tilt_of(i, l.y)) - 0.026f, dy = YB[i] - l.y; if (dy > -0.03f && dy < 0.12f) c.alb = mix(c.alb, V(0.115f, 0.070f, 0.045f), 0.45f * bell(dx, 0.007f) * step01(0.12f, 0.0f, dy) * sat(0.6f + gn(V(l.x * 90.0f, l.y * 3.0f, 0.5f), 826))); }
	}
	// 路上溅的泥点：底下密，往上稀，全是干了的
	float up = p.y - 0.07f, most = step01(0.22f, 0.0f, up); cell w = worley(p * V(58, 46, 58) + V(0.8f * gn(p * 30.0f, 821), 0, 0), 822);
	float dot_ = step01(0.36f, 0.26f, w.f1 * (1.0f + 1.6f * rnd(w.id))) * step01(1.0f - 0.72f * most, 1.02f - 0.72f * most, rnd(w.id + 17) + 0.25f * gn(p * 8.0f, 823)), film = 0.45f * step01(0.10f, 0.0f, up + 0.05f * gn(p * 9.0f, 824));
	float m = std::fmax(dot_ * 0.80f, film) * step01(-0.6f, 0.0f, n.y + 0.3f); c.alb = mix(c.alb, mud_tone(p, 0.2f, 0.0f) * 1.4f, m); c.rough = mix(c.rough, 0.92f, m); c.damp = mix(c.damp, 0.15f, m);
}
#include "goods_end.hpp"
