// 歇着的背架：远看是一个披着东西的人坐在石头上低着头，手里扶着棍子；走近了，是一副背架，上头的锅把布顶成了头，底下的搁板把布撑成了膝盖。
#include "core.hpp"
static const box BOX{V(-0.86f, -0.06f, -0.66f), V(0.92f, 1.48f, 0.74f)};
static const float CELL = 0.0064f, LOW = 0.20f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"

static const rock_ SEAT[] = {
	{V(-0.080f, 0.150f, -0.010f), V(0.440f, 0.290f, 0.360f), 0.25f, 0.03f, 81}, {V(0.360f, 0.040f, 0.250f), V(0.150f, 0.090f, 0.120f), -0.5f, 0.10f, 82}, {V(-0.480f, 0.040f, 0.220f), V(0.170f, 0.100f, 0.130f), 0.8f, -0.08f, 83}};
// 背架：两根带杈的枝子当边框，往后仰着
static const limb RAIL[2] = {
	grow({V(0.215f, 0.360f, 0.175f), V(0.180f, 0.560f, 0.172f), V(0.118f, 0.860f, 0.160f), V(0.070f, 1.120f, 0.140f), V(0.040f, 1.265f, 0.130f)}, {0.0190f, 0.0195f, 0.0180f, 0.0160f, 0.0130f}, 1, 1.0f, 6),
	grow({V(0.215f, 0.365f, -0.180f), V(0.176f, 0.570f, -0.178f), V(0.122f, 0.850f, -0.160f), V(0.066f, 1.130f, -0.142f), V(0.046f, 1.225f, -0.140f)}, {0.0190f, 0.0195f, 0.0180f, 0.0160f, 0.0130f}, 2, 1.0f, 6)};
static const limb SHELF[2] = {      // 搁板的两根杈：本来朝后托着箱子，这一头也伸出来一截
	grow({V(-0.330f, 0.446f, 0.170f), V(-0.050f, 0.438f, 0.176f), V(0.210f, 0.452f, 0.182f), V(0.360f, 0.486f, 0.170f), V(0.455f, 0.535f, 0.150f)}, {0.0150f, 0.0175f, 0.0190f, 0.0165f, 0.0140f}, 3, 1.0f, 6),
	grow({V(-0.320f, 0.448f, -0.176f), V(-0.050f, 0.440f, -0.180f), V(0.200f, 0.454f, -0.178f), V(0.330f, 0.480f, -0.160f), V(0.415f, 0.512f, -0.140f)}, {0.0150f, 0.0175f, 0.0190f, 0.0165f, 0.0140f}, 4, 1.0f, 6)};
struct bar_ { v3 a, b; float r; int id; };
static const bar_ BARS[] = {{V(0.160f, 0.640f, -0.215f), V(0.160f, 0.648f, 0.215f), 0.0125f, 11}, {V(0.106f, 0.900f, -0.205f), V(0.106f, 0.896f, 0.200f), 0.0125f, 12}, {V(-0.200f, 0.468f, -0.230f), V(-0.200f, 0.472f, 0.225f), 0.0130f, 13}, {V(0.060f, 0.470f, -0.235f), V(0.060f, 0.468f, 0.230f), 0.0130f, 14}, {V(0.385f, 0.512f, -0.200f), V(0.385f, 0.520f, 0.215f), 0.0120f, 15}};
static const seat CB = {V(-0.105f, 0.615f, 0.000f), 0.03f, 0.0f, -0.035f};
static const crate CASE = {V(0.205f, 0.132f, 0.218f), 0.0100f, 2, 2, 2, false, false, false, 100, 0.6f, 1.0f};
static const v3 ROLL0 = V(-0.115f, 0.880f, -0.205f), ROLL1 = V(-0.110f, 0.884f, 0.200f), POT = V(0.070f, 1.214f, 0.000f);
static const float RR = 0.140f, PR = 0.100f;
static float inside(v3 p) {                                                  // 落布的时候碰的
	float d = brick(in_(p, CB), CASE.r, 0.01f); d = std::fmin(d, seg(p, ROLL0, ROLL1, RR, RR)); d = std::fmin(d, len(V(p.x - POT.x, (p.y - POT.y) * 0.95f, p.z - POT.z)) - PR);
	d = std::fmin(d, seg(p, V(-0.04f, 1.02f, 0), V(0.050f, 1.14f, 0), 0.052f, 0.046f));
	for (const limb& m : RAIL) d = std::fmin(d, seg(p, m.k.q.front(), m.k.q.back(), 0.020f, 0.016f));
	for (const limb& m : SHELF) { d = std::fmin(d, seg(p, V(0.0f, 0.44f, m.k.q[0].z), m.k.q[18], 0.018f, 0.018f)); d = std::fmin(d, seg(p, m.k.q[18], m.k.q.back(), 0.018f, 0.014f)); }
	d = std::fmin(d, seg(p, BARS[4].a, BARS[4].b, 0.016f, 0.016f));
	for (const rock_& k : SEAT) { v3 l = roty(p - k.c, k.yaw); d = std::fmin(d, (len(V(l.x / k.r.x, l.y / k.r.y, l.z / k.r.z)) - 0.90f) * k.r.y); }
	return d;
}
// 蒙在上头的旧布：从头顶盖下来，脖子那儿捆了一道，前头搭过搁板垂到脚边
static const float SP = 0.0170f; static const int NX = 134, NY = 112;
static const float U0 = 0.98f, V0 = 0.5f * (NY - 1) * SP;                       // 布上哪一点压在头顶
static const v3 NECK = V(0.022f, 1.098f, 0.0f), NAX = norm(V(0.44f, 1.0f, 0.0f)); static const float NR = 0.062f;
static float torn(float u, float v) {                                        // 大于 0 就没布了：朝镜头这一侧豁开一大块，看得见里头的箱子和架子
	float x = u - U0, z = v - V0; float e = std::fmin(z - 0.300f - 0.10f * std::fabs(x - 0.10f), 0.34f - std::fabs(x - 0.16f) + 0.35f * (z - 0.6f)) ;
	float hem = std::fmax(-x - 0.90f, x - 1.18f) * 0.6f; return std::fmax(e, hem) + 0.050f * gn(V(u * 4.5f, v * 4.5f, 0.5f), 744) + 0.022f * gn(V(u * 13.0f, v * 13.0f, 0.5f), 745);
}
static const bool SOFT_ = (CLOTH_.soft = true);
static void cover() {
	sheet c; c.stiff = 0.55f; c.thick = 0.0125f; c.stretch = 0.2f; c.rub = 0.60f; c.floor_y = 0.008f; c.dt = 1.0f / 600.0f;
	c.flat(NX, NY, SP, V(POT.x - U0 + 0.02f, POT.y + PR + 0.012f, -V0), V(1, 0, 0), V(0, 0, 1));
	for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) { int m = c.id(i, j); float x = i * SP - U0, z = j * SP - V0; c.x[m].y += 0.004f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 735) - 0.10f * sqr(len(V(x, 0, z))); if (torn(i * SP, j * SP) > SP * 1.2f) c.hole[m] = 1; }
	c.q = c.x;
	v3 X = norm(cross(NAX, V(0, 0, 1))), Z = V(0, 0, 1);
	c.fall(2300, inside, [&](int t) {
		if (t == 1700) c.damp = 0.985f;
		float k = sat((t - 500) / 700.0f); if (k <= 0) return; float R = mix(0.34f, NR, k);
		#pragma omp parallel for schedule(static)
		for (int m = 0; m < NX * NY; m++) {                                          // 脖子上勒一道：布上离头顶二十来公分的那一圈往绳子里收
			float x = (m % NX) * SP - U0, z = (m / NX) * SP - V0, r = std::sqrt(x * x + z * z); if (std::fabs(r - 0.255f) > 0.020f) continue;
			v3& p = c.x[m]; v3 e = p - NECK; float h_ = dot(e, NAX); v3 o = e - NAX * h_; float l = len(o); if (l > R) p = p - o * (std::fmin(l - R, 0.0030f) / l); p = p - NAX * clampf(h_, -0.0012f, 0.0012f) * k;
		}
	});
	(void)X; (void)Z; CLOTH_.add(c, 0, 0, 2, 3); CLOTH_.take(0.0046f, 0.0052f, 0.008f);
}
static strand band() { std::vector<v3> q; v3 X = norm(cross(NAX, V(0, 0, 1))); for (int i = 0; i <= 30; i++) { float a = i * 0.5235988f + 1.2f; q.push_back(NECK + X * ((NR + 0.013f) * std::cos(a)) + V(0, 0, (NR + 0.013f) * std::sin(a)) + NAX * (0.011f * (i / 12.0f - 1.2f))); } v3 e = q.back(); q.push_back(e + V(0.020f, -0.040f, 0.020f)); q.push_back(e + V(0.030f, -0.130f, 0.026f)); q.push_back(e + V(0.024f, -0.220f, 0.024f)); return lay(q, 0.0070f, 41, 1.2f, 0.8f, false, 3); }
static const strand BAND = band();
// 棍子：斜靠在肩上，插在脚跟前，背带绕着它搭了一圈
static const limb STAFF = grow({V(0.640f, -0.12f, 0.240f), V(0.600f, 0.06f, 0.236f), V(0.480f, 0.56f, 0.222f), V(0.330f, 1.06f, 0.206f), V(0.226f, 1.400f, 0.196f)}, {0.0150f, 0.0160f, 0.0175f, 0.0190f, 0.0200f}, 5, 1.0f, 7);
static const strand STRAP = lay({V(0.110f, 0.930f, 0.176f), V(0.200f, 0.880f, 0.214f), V(0.330f, 0.800f, 0.236f), V(0.430f, 0.770f, 0.250f), V(0.446f, 0.748f, 0.212f), V(0.400f, 0.730f, 0.196f), V(0.300f, 0.700f, 0.206f), V(0.200f, 0.600f, 0.200f), V(0.176f, 0.560f, 0.186f)}, 0.0130f, 42, 1.0f);

static void build(v3 p, hit& h) {
	for (const rock_& k : SEAT) put(h, stone(p, k));
	for (const limb& m : RAIL) { hit t = branch(p, m, 0.8f); t.deep = 0.6f; put(h, t); }
	for (const limb& m : SHELF) { hit t = branch(p, m, 0.6f); t.deep = 0.6f; put(h, t); }
	for (const bar_& b : BARS) put(h, stick(p, b.a, b.b, b.r, b.r * 0.9f, b.id, 0.95f, 0.005f, 0.005f));
	{ v3 l = in_(p, CB); float far = brick(l, CASE.r, 0.0f); if (far < 0.05f) crated(h, l, CASE); else h.d = std::fmin(h.d, far); }
	{ float t; hit k; k.mat = CLOTH; k.id = 7; k.tone = 0.7f; float d = seg(p, ROLL0, ROLL1, RR, RR, &t); v3 e = p - ROLL0; float a = std::atan2(e.y, e.x); k.t = e.z; k.a = a * RR; k.d = (d + 0.006f * std::sin(a * 9.0f + 5.0f * t) * step01(0.05f, 0.0f, std::fabs(d)) + 0.008f * gn(p * 9.0f, 731)) * 0.7f; put(h, k); }
	put(h, iron(smax(std::fabs(len(V(p.x - POT.x, (p.y - POT.y) * 0.95f, p.z - POT.z)) - PR + 0.004f) - 0.0040f, POT.y - 0.055f - p.y, 0.003f), p - POT, 8, 0.1f));
	hit c = cloth(p, CLOTH_, 9, 0.55f); if (std::fabs(c.d) < 0.0085f) { cut(c, -torn(c.t, c.a) - 0.006f * gn(V(c.t * 46.0f, c.a * 46.0f, 1.5f), 750) - 0.005f * gn(V(c.t * 130.0f, c.a * 130.0f, 1.5f), 751), 0.003f); cut(c, std::fmin(std::fmin(c.t, (NX - 1) * SP - c.t), std::fmin(c.a, (NY - 1) * SP - c.a)) - 0.008f, 0.003f); } put(h, c);
	put(h, rope(p, BAND)); put(h, rope(p, STRAP)); { hit t = branch(p, STAFF, 1.0f); t.deep = 0.5f; put(h, t); }
	if (p.y < 0.14f) { float o = 9; for (const rock_& k : SEAT) o = std::fmin(o, (std::sqrt(sqr((p.x - k.c.x) / k.r.x) + sqr((p.z - k.c.z) / k.r.z)) - 0.92f) * std::fmin(k.r.x, k.r.z)); if (o < 0.16f) put(h, silt(p, std::fmax(o, -0.03f), 0.040f, 0.13f, 91)); put(h, silt(p, len(V(p.x - 0.612f, 0, p.z - 0.237f)) - 0.016f, 0.030f, 0.08f, 92)); }
}
extern "C" void prepare() { cover(); cast(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
