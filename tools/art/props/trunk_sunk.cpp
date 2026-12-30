// 陷下去的箱：来得最早的那一口。左头整个没进泥里，右头还翘着，铁环耷拉着。盖子撑开一道缝，里头灌满了泥，一棵小树从盖板当中顶了出来。
#include "core.hpp"
static const box BOX{V(-0.80f, -0.03f, -0.44f), V(0.72f, 1.14f, 0.50f)};
static const float CELL = 0.0044f, LOW = 0.24f;
#define OWNED
#include "goods.hpp"
#include "rods.hpp"

static const float Q = 1.5707963f;
struct seat { v3 c; float yaw, pitch, roll; };
static const seat SB{V(0.010f, -0.052f, 0.000f), 0.20f, 0.035f, 0.205f};                     // 箱身
static const v3 R = V(0.470f, 0.190f, 0.205f);
static const seat SL{V(0.0f, 0.0f, -0.205f), 0.0f, -0.165f, 0.055f};                          // 盖子：绕着后沿掀起来，右头掀得高（坐标从箱身里算）
static inline v3 in_(v3 p, const seat& s) { return into(p - s.c, s.yaw, s.pitch, s.roll); }
static v3 out_(v3 l, const seat& s) {
	float c = std::cos(s.roll), n = std::sin(s.roll); v3 a = V(c * l.x - n * l.y, n * l.x + c * l.y, l.z);
	c = std::cos(s.pitch); n = std::sin(s.pitch); a = V(a.x, c * a.y - n * a.z, n * a.y + c * a.z); return roty(a, -s.yaw) + s.c;
}
static inline v3 lid_(v3 l) { return in_(l - V(0, R.y + 0.004f, 0), SL); }                    // 箱身坐标 -> 盖子坐标：y 从盖子底面往上，z 从后沿往前
static v3 from_lid(v3 m) { return out_(out_(m, SL) + V(0, R.y + 0.004f, 0), SB); }
static const v3 HOLE = V(0.060f, 0.0f, 0.215f);                          // 树从盖子的哪儿出来
static const plank BODY[] = {
	{V(0, 0.118f, R.z - 0.0125f), V(R.x, 0.0700f, 0.0125f), 0, 0, 0.002f, 11, false, 0.006f}, {V(0, -0.032f, R.z - 0.0135f), V(R.x, 0.0780f, 0.0125f), 0, 0, -0.003f, 12, false, 0.006f},
	{V(0, 0.115f, -R.z + 0.0125f), V(R.x, 0.0720f, 0.0125f), 0, 0, 0, 13, false, 0.006f},
	{V(R.x - 0.0130f, 0.120f, 0.0f), V(R.z - 0.026f, 0.0690f, 0.0130f), Q, 0, 0.004f, 14, false, 0.006f}, {V(R.x - 0.0140f, -0.026f, 0.0f), V(R.z - 0.026f, 0.0740f, 0.0130f), Q, 0, -0.006f, 15, false, 0.006f},
	{V(-R.x + 0.0130f, 0.115f, 0.0f), V(R.z - 0.026f, 0.0700f, 0.0130f), Q, 0, 0, 16, false, 0.006f}};
static const plank LID[] = {
	{V(0.004f, 0.0135f, 0.0690f), V(R.x + 0.014f, 0.0130f, 0.0680f), 0, 0, 0, 21, true, 0.007f, 0.004f, 0.003f}, {V(-0.002f, 0.0140f, 0.2140f), V(R.x + 0.010f, 0.0130f, 0.0740f), 0, 0, 0.0f, 22, true, 0.007f, 0.004f, -0.003f}, {V(0.006f, 0.0135f, 0.3610f), V(R.x + 0.016f, 0.0130f, 0.0700f), 0, 0, 0, 23, true, 0.008f, 0.004f, 0.005f}};
static hit lid(v3 m) {
	hit h; float far = std::fmax(std::fmax(std::fabs(m.x) - R.x - 0.03f, std::fabs(m.y - 0.014f) - 0.04f), std::fabs(m.z - 0.215f) - 0.24f); if (far > 0.12f) { h.d = far; return h; }
	put(h, board(m, LID[0])); put(h, board(m, LID[2]));
	// 当中那块让树顶断了：两截往上翘，断口长长短短的
	for (float g : {-1.0f, 1.0f}) {
		float u = std::fmax(0.0f, 0.26f - g * (m.x - HOLE.x)) / 0.26f, up = (g > 0 ? 0.034f : 0.046f) * u * u; v3 b = m; b.y -= up; hit t = board(b, LID[1]); t.id = g > 0 ? 24 : 22;
		float rag = 0.030f * gn(V(m.z * 60.0f, g, 0.5f), 731) + 0.014f * gn(V(m.z * 170.0f, g, 0.5f), 732) + 0.10f * (m.z - HOLE.z) * g;
		cut(t, g * (m.x - HOLE.x) - 0.012f - rag, 0.0015f); t.d *= 0.9f; put(h, t);
	}
	// 两道扁铁箍着盖子，前头折下来一截；右边那道锈断了，翘着
	for (int i = 0; i < 2; i++) {
		float x = m.x - (i ? 0.290f : -0.285f); if (std::fabs(x) > 0.08f) continue;
		float w = 0.0165f + 0.0022f * gn(V(m.z * 26.0f, i, 0), 733), lift = i ? 0.050f * sqr(step01(0.20f, 0.36f, m.z)) : 0.0f, y = m.y - 0.0300f - lift, end = i ? 0.378f + 0.012f * gn(V(x * 90.0f, 0.5f, 0), 734) : 0.4320f;
		float d = smax(std::fabs(y) - 0.0030f, std::fmax(std::fabs(x) - w, std::fmax(m.z - end, 0.004f - m.z)), 0.0012f);
		if (!i) d = std::fmin(d, brick(V(x, m.y + 0.022f, m.z - 0.4345f), V(0.0165f, 0.0540f, 0.0030f), 0.0014f));
		put(h, iron(d, V(x, m.z, y), 71 + i, 0.1f));
		for (float z : {0.045f, 0.150f, 0.330f}) if (!(i && z > 0.2f)) put(h, nail(m, V(i ? 0.290f : -0.285f, 0.0345f, z), V(0, 1, 0), 0.0066f, 740 + i * 4 + (int)(z * 10)));
	}
	return h;
}
// 灌进箱子里的泥：前头跟箱沿齐，往里高
static float fill_top(v3 l) { return 0.168f + 0.020f * gn(V(l.x * 5.0f, 0.5f, l.z * 5.0f), 735) + 0.006f * gn(V(l.x * 19.0f, 0.5f, l.z * 19.0f), 736) - 0.05f * step01(0.15f, 0.19f, l.z) + 0.03f * bell(len(V(l.x - 0.07f, 0, l.z - 0.01f)), 0.07f); }
// 小树：从箱子里头长上来，先歪着找缝，出来以后往亮处弯
static const v3 S0 = from_lid(HOLE + V(-0.010f, -0.080f, -0.006f)), S1 = from_lid(HOLE + V(0.002f, 0.014f, 0.0f));
static const limb STEM = grow({S0, S1, S1 + V(-0.022f, 0.110f, 0.006f), S1 + V(-0.018f, 0.232f, 0.004f), S1 + V(-0.026f, 0.330f, 0.002f), S1 + V(-0.002f, 0.440f, -0.006f), S1 + V(-0.008f, 0.535f, -0.008f), S1 + V(0.016f, 0.640f, -0.014f), S1 + V(0.012f, 0.720f, -0.016f), S1 + V(0.036f, 0.815f, -0.024f)}, {0.0150f, 0.0138f, 0.0122f, 0.0110f, 0.0102f, 0.0088f, 0.0078f, 0.0066f, 0.0054f, 0.0040f}, 31, 0.62f);
static v3 on(float u) { const strand& k = STEM.k; float at = u * k.s.back(); size_t i = 0; while (i + 2 < k.q.size() && k.s[i + 1] < at) i++; return mix(k.q[i], k.q[i + 1], sat((at - k.s[i]) / std::fmax(k.s[i + 1] - k.s[i], 1e-6f))); }
// 一根小条子：从主干上斜着分出去，走两步拐一下，慢慢往上抬；每根上头再分一两根细的
static v3 way(const limb& m, float u, v3* dir) { const strand& k = m.k; float at = u * k.s.back(); size_t i = 0; while (i + 2 < k.q.size() && k.s[i + 1] < at) i++; *dir = norm(k.q[i + 1] - k.q[i]); return mix(k.q[i], k.q[i + 1], sat((at - k.s[i]) / std::fmax(k.s[i + 1] - k.s[i], 1e-6f))); }
static limb sprig(v3 a, v3 d, float L, float r0, float r1, int id) {
	d = norm(d); v3 s = norm(cross(d, V(0, 1, 0))), up = V(0, 1, 0); float k = rnd1(id, 751) < 0.5f ? 1.0f : -1.0f; v3 b = a + d * (0.30f * L) + s * (0.035f * L * k), c = b + norm(d + up * 0.30f) * (0.28f * L) - s * (0.070f * L * k), e = c + norm(d + up * 0.75f) * (0.24f * L) + s * (0.045f * L * k), f = e + norm(d + up * 0.55f) * (0.18f * L);
	return grow({a, b, c, e, f}, {r0, mix(r0, r1, 0.35f), mix(r0, r1, 0.6f), mix(r0, r1, 0.85f), r1}, id, 0.62f, 4);
}
struct frond { v3 c, d, n; float L, W; int id; };
static std::vector<limb> TW; static std::vector<frond> FR;
static bool plant() {
	const struct { float u; v3 d; float L; } M[] = {{0.36f, V(-0.95f, 0.62f, 0.25f), 0.205f}, {0.475f, V(0.95f, 0.70f, -0.15f), 0.250f}, {0.585f, V(-0.80f, 0.75f, -0.35f), 0.215f}, {0.70f, V(0.75f, 0.85f, 0.35f), 0.180f}, {0.80f, V(-0.75f, 0.95f, 0.10f), 0.130f}, {0.89f, V(0.55f, 0.95f, -0.25f), 0.085f}};
	int id = 32;
	auto hang = [&](v3 c, v3 d, float big) { v3 g = norm(norm(V(d.x, 0, d.z)) + V(0.35f * (rnd1((int)FR.size(), 756) - 0.5f), 0.22f - 0.75f * rnd1(id * 3 + (int)FR.size(), 752), 0.9f * (rnd1((int)FR.size(), 757) - 0.4f))); v3 side = norm(cross(g, V(0, 1, 0)) + V(0, 0.5f * (rnd1((int)FR.size(), 753) - 0.5f), 0)); FR.push_back({c, g, norm(cross(side, g)), (0.046f + 0.020f * rnd1((int)FR.size(), 758)) * big, 0.0132f * big, 40 + (int)FR.size()}); };
	for (const auto& m : M) {
		v3 d, a = way(STEM, m.u, &d); limb t = sprig(a, m.d, m.L, 0.0070f, 0.0040f, id++); TW.push_back(t);
		if (m.L > 0.15f) { v3 e, b = way(t, 0.46f, &e), s = norm(cross(e, V(0, 1, 0))); float g = rnd1(id, 754) < 0.5f ? 1.0f : -1.0f; limb w = sprig(b, e * 0.70f + V(0, 0.22f, 0) + s * (0.95f * g), 0.42f * m.L, 0.0050f, 0.0038f, id++); TW.push_back(w); hang(w.k.q.back(), m.d, 0.85f); }
		hang(t.k.q.back(), m.d, 1.0f); { v3 e, b = way(t, 0.72f, &e); hang(b, V(m.d.x * 0.5f, 0, m.d.z + 0.8f), 0.9f); if (m.L > 0.12f) { b = way(t, 0.34f, &e); hang(b, V(m.d.x * 0.7f, 0, m.d.z - 0.8f), 0.75f); } }
	}
	hang(STEM.k.q.back(), V(0.8f, 0, 0.3f), 0.9f); hang(STEM.k.q.back(), V(-0.5f, 0, 0.6f), 0.75f); return true;
}
static const bool PLANTED = plant();
static hit leaves(v3 p) {                                               // 几片叶子，让雨打得耷拉着：当中一道筋，两边往下兜
	hit h; h.mat = OWN; h.d = 9.0f;
	for (const frond& f : FR) {
		v3 e = p - f.c; float far = len(e - f.d * (0.5f * f.L)) - 0.85f * f.L; if (far > 0.012f) { h.d = std::fmin(h.d, far); continue; }
		float x = dot(e, f.d) / f.L, w = dot(e, f.n) + 0.62f * f.L * x * x, v = dot(e, cross(f.n, f.d)), W_ = f.W * std::pow(std::sin(3.14159f * std::pow(sat(x), 0.80f)) + 0.002f, 0.85f);
		w += 0.35f * std::fabs(v); float th = 0.0030f * (1.0f - 0.55f * sqr(sat(std::fabs(v) / std::fmax(W_, 0.001f)))), d = smax(smax(std::fabs(w) - th, (std::fabs(v) - W_) * 0.75f, 0.0012f), std::fmax(-x, x - 1.0f) * f.L, 0.0010f) * 0.80f;
		if (d < h.d) { h.d = d; h.id = f.id; h.t = x; h.a = v / f.W; h.b = w; }
	}
	return h;
}
// 右头的铁环：一只马眼钉，环耷拉在外头
static const v3 EYE = V(R.x + 0.010f, 0.132f, 0.004f);
static void build(v3 p, hit& h) {
	v3 l = in_(p, SB); float far = brick(l, R + V(0.02f, 0.02f, 0.02f), 0.0f);
	if (far < 0.10f && l.y > -0.12f) {
		for (const plank& b : BODY) put(h, board(l, b));
		hit m; m.mat = MUD; m.id = 97; m.t = p.x; m.a = p.y; m.b = p.z; m.d = std::fmax((l.y - fill_top(l)) * 0.85f, std::fmax(std::fabs(l.x) - R.x + 0.020f, std::fabs(l.z) - R.z + 0.020f)); put(h, m);
		// 右头两个角包着铁
		for (float g : {-1.0f, 1.0f}) { float a = l.x - R.x, b = l.z * g - R.z, s = std::fmax(a, b); if (l.y < 0.195f && l.y > -0.02f && s < 0.03f && a > -0.08f && b > -0.08f) put(h, iron(smax(std::fabs(brick(l, R, 0.007f) - 0.0022f) - 0.0022f, std::fmax(std::fmax(-a, -b) - 0.050f - 0.004f * gn(V(l.y * 40.0f, g, 0), 737), std::fmin(-a, -b) > 0.02f ? 1.0f : -1.0f), 0.0012f), l, 75 + (g > 0), 0.05f)); }
	} else put(h, [&] { hit t; t.d = std::fmax(far - 0.04f, 0.02f); t.id = 11; return t; }());
	put(h, lid(lid_(l)));
	{ v3 e = l - EYE; if (len(e) < 0.20f) {
		put(h, iron(smax(std::sqrt(sqr(e.y) + sqr(e.z)) - 0.0300f, std::fabs(e.x + 0.0075f) - 0.0040f, 0.002f), e, 77, 0.0f));                       // 圆铁片，正中一只弯钩，钩着大环
		put(h, iron(std::sqrt(sqr(std::sqrt(sqr(e.x - 0.002f) + sqr(e.y)) - 0.0130f) + sqr(e.z)) - 0.0062f, e, 78, 0.1f));
		v3 g = into(e - V(0.0170f, -0.006f, 0), 0.0f, 0.0f, -0.205f); g.y += 0.050f; put(h, iron(std::sqrt(sqr(std::sqrt(sqr(g.z * 0.90f) + sqr(g.y)) - 0.0500f) + sqr(g.x - 0.05f * g.y)) - 0.0078f, g, 79, 0.25f)); } }
	// 细条子：W 写大，板子上那种大节疤、裂口就落不到它身上
	{ hit t = branch(p, STEM, 0.0f); t.W = 0.5f; put(h, t); } for (const limb& m_ : TW) { hit t = branch(p, m_, 0.0f); t.W = 0.5f; put(h, t); } put(h, leaves(p));
	// 苔：盖子左头、靠里、板缝里厚，右头翘起来的地方薄
	v3 m = lid_(l); if (m.y > -0.01f && m.y < 0.10f && std::fabs(m.x) < R.x + 0.05f && m.z > -0.03f && m.z < 0.46f) {
		float seam_ = std::fmin(std::fabs(m.z - 0.139f), std::fabs(m.z - 0.290f)), by = 0.80f * step01(0.12f, -0.36f, m.x) + 0.45f * step01(0.20f, 0.02f, m.z) + 0.45f * bell(seam_, 0.022f) + 0.40f * bell(len(V(m.x - HOLE.x, 0, m.z - HOLE.z)), 0.075f) - 0.45f * step01(0.24f, 0.44f, m.x) - 0.25f * step01(0.36f, 0.43f, m.z);
		float cover = step01(0.34f, 0.92f, by + 0.50f * gn(m * V(7, 7, 7), 816) + 0.28f * gn(m * V(21, 21, 21), 817));
		if (cover > 0.02f) { hit t; for (const plank& b : LID) put(t, board(m, b)); put(h, cushion(t.d + 0.0035f - 0.0240f * cover * (0.7f + 0.5f * moss_up(m)), p, 90)); }
	}
	// 四周的泥：左头漫上来，盖住半边盖子；右头让它拱开一圈
	if (p.y < 0.24f) {
		v3 e = V(std::fmax(std::fabs(l.x) - R.x, 0.0f), 0, std::fmax(std::fabs(l.z) - R.z, 0.0f)); float a = len(e), left = step01(0.02f, -0.46f, l.x), front = step01(-0.1f, 0.2f, l.z);
		hit g; g.mat = MUD; g.id = 95; g.t = p.x; g.a = p.y; g.b = p.z; float wide = 0.120f + 0.150f * left + 0.03f * gn(V(p.x * 4.0f, 0.5f, p.z * 4.0f), 738), u = sat(1.0f - a / wide);
		float over = left * step01(0.0f, -0.30f, l.x + 0.10f) * (0.026f + 0.016f * gn(V(p.x * 8.0f, 2.5f, p.z * 8.0f), 739)), top = (0.036f + 0.022f * left + 0.010f * front) * u * u * (3.0f - 2.0f * u) * (1.0f + 0.35f * gn(V(p.x * 9.0f, 3.5f, p.z * 9.0f), 740)) + over * u * u - 0.024f * sqr(1.0f - u) + 0.006f * u * gn(V(p.x * 26.0f, 4.5f, p.z * 26.0f), 741) - 0.003f;
		g.d = (p.y - top) * 0.78f; if (a > wide + 0.03f) g.d = std::fmax(g.d, 0.02f); put(h, g);
	}
}
extern "C" void prepare() { cast(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float own_in(v3 p, const hit& q) { return 0.0006f * step01(0.10f, 0.0f, std::fabs(std::sin((q.t + 0.35f * std::fabs(q.a)) * 24.0f))) + 0.0009f * step01(0.10f, 0.03f, std::fabs(q.a)) + 0.0004f * gn(p * 220.0f, 834); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	float eaten = step01(0.10f, 0.35f, gn(V(q.t * 5.0f, q.a * 2.0f, q.id), 835)); a = mix(V(0.120f, 0.135f, 0.078f), V(0.165f, 0.130f, 0.080f), eaten) * (0.85f + 0.5f * edge + 0.3f * gn(p * 90.0f, 836)); a = mix(a, a * 1.5f, step01(0.10f, 0.02f, std::fabs(q.a))); rough = 0.52f; damp = 0.55f;
}
static float soak(v3 p) { return 0.6f * step01(0.20f, 0.04f, p.y + 0.06f * gn(p * V(5, 3, 5), 818)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	v3 l = in_(p, SB), m = lid_(l);
	if (q.mat == WOOD && q.id >= 31 && q.id <= 60) { c.alb = V(0.115f, 0.108f, 0.098f) * (0.8f + 0.5f * gn(p * V(90, 30, 90), 831) + 0.4f * step01(0.3f, 0.7f, gn(p * V(40, 150, 40), 832))); c.rough = 0.72f; return; }      // 活树：皮光一点，有横的皮孔
	if (q.mat != WOOD) return;
	// 铁箍底下往外洇的锈
	float s = 0; for (int i = 0; i < 2; i++) { float x = std::fabs(m.x - (i ? 0.290f : -0.285f)); s = std::fmax(s, step01(0.050f, 0.012f, x + 0.012f * gn(V(m.x * 30.0f, m.z * 8.0f, i), 833))); }
	c.alb = mix(c.alb, V(0.140f, 0.080f, 0.046f), 0.50f * s * step01(-0.02f, 0.01f, m.y));
	// 右头铁环磨出来的一道弧
	if (q.id == 14 || q.id == 15) { float r = std::fabs(len(V(0, l.y - EYE.y + 0.02f, l.z - EYE.z)) - 0.075f); c.alb = mix(c.alb, V(0.10f, 0.062f, 0.038f), 0.6f * step01(0.014f, 0.004f, r) * step01(0.10f, 0.05f, l.y)); }
}
#include "goods_end.hpp"
