// 枯灰岗那盏灯：一口破了的大缸横躺在灰里，缸口朝左、往人这边转一点，缸底朝右挡着风。灯点在脖子里头，挨着缸口：朝人那半边口沿掉了，火苗从缺口里露出上半截，
// 剩下的半圈口沿罩在火上头挡雨。肚子顶上塌了一个洞，灰从那儿落进去，里头也透着一点亮。掉下来的那片口沿躺在左边灰里。
// 火苗、里头那层暖归 stage/lamp_open.gd。灯芯的头在 WICK。
#include "core.hpp"
static const box BOX{V(-1.16f, -0.10f, -0.86f), V(1.36f, 0.92f, 0.82f)};
static const float CELL = 0.0085f, LOW = 0.16f;
#define OWNED
#define CLAY_AXIS
#include "case.hpp"
#include "posts.hpp"

static const float RAD = 3.14159265f / 180.0f, THICK = 0.0150f, LONG = 0.950f;                     // 壁厚的一半；缸底到口沿多长
static const v3 AX = norm(V(-0.925f, 0.160f, 0.340f)), UP = norm(V(0, 1, 0) - AX * AX.y), SD = -cross(AX, UP), C0 = V(0.440f, 0.318f, -0.170f);        // 缸底朝缸口的方向；它的上头；朝着人的那一侧；缸底正中
static inline v3 local(v3 p) { v3 q = p - C0; return V(dot(q, UP), dot(q, AX), dot(q, SD)); }       // x 往上，y 往缸口，z 朝人
static v3 clay_at(v3 p, const hit& q) { return q.id == 1 ? local(p) : p; }              // 盘缸的时候留下的一圈圈，跟着缸躺倒
static float side(float y) {                                         // 缸底窄，肚子鼓，脖子收一道，口沿往外翻
	static const float Y[] = {0.00f, 0.10f, 0.24f, 0.41f, 0.54f, 0.645f, 0.735f, 0.840f, 0.95f}, R[] = {0.262f, 0.332f, 0.405f, 0.440f, 0.418f, 0.345f, 0.274f, 0.258f, 0.290f}; const int n = 9; y = std::fmin(std::fmax(y, 0.0f), LONG); int i = 0; while (i < n - 2 && y > Y[i + 1]) i++;
	float h = Y[i + 1] - Y[i], t = (y - Y[i]) / h, m0 = i ? (R[i + 1] - R[i - 1]) / (Y[i + 1] - Y[i - 1]) : (R[1] - R[0]) / h, m1 = i < n - 2 ? (R[i + 2] - R[i]) / (Y[i + 2] - Y[i]) : (R[n - 1] - R[n - 2]) / h, a = t * t, b = a * t;
	return (2 * b - 3 * a + 1) * R[i] + (b - 2 * a + t) * h * m0 + (3 * a - 2 * b) * R[i + 1] + (b - a) * h * m1;
}
// 两处破口，写在摊平了的缸壁上（绕一圈多少度，0 = 上头，90 = 朝人；离缸底多远）：朝人那半边的口沿连着一块肩膀；肚子顶上那个洞
static outline broken(std::initializer_list<v3> c, int seed) {
	outline o; std::vector<v3> q(c); const int n = (int)q.size(); const float W = 0.41f * RAD;
	for (int i = 0; i < n; i++) { v3 a = q[i], b = q[(i + 1) % n]; a.x *= W; b.x *= W; int m = std::max(2, (int)std::ceil(len(b - a) / 0.020f)); for (int j = 0; j < m; j++) o.q.push_back(mix(a, b, j / (float)m) + V(gn(V(i * 3.1f + j * 0.7f, 0.5f, seed), 951), gn(V(i * 3.1f + j * 0.7f, 4.5f, seed), 952), 0) * 0.007f); }
	return o;
}
static const outline LIP_ = broken({V(36, 1.100f, 0), V(38, 0.950f, 0), V(50, 0.870f, 0), V(42, 0.790f, 0), V(58, 0.700f, 0), V(86, 0.655f, 0), V(108, 0.690f, 0), V(117, 0.745f, 0), V(129, 0.795f, 0), V(127, 0.880f, 0), V(118, 0.925f, 0), V(125, 1.100f, 0)}, 1);
static const outline TOP_ = broken({V(-46, 0.300f, 0), V(-20, 0.220f, 0), V(6, 0.262f, 0), V(30, 0.190f, 0), V(58, 0.270f, 0), V(68, 0.400f, 0), V(52, 0.510f, 0), V(27, 0.560f, 0), V(10, 0.525f, 0), V(-14, 0.600f, 0), V(-40, 0.515f, 0), V(-58, 0.415f, 0)}, 2);
static float shell(v3 q, float* th_ = nullptr) {
	float th = std::atan2(q.z, q.x), rho = std::sqrt(q.x * q.x + q.z * q.z), c = std::cos(th), s = std::sin(th), R = side(q.y) + 0.0080f * gn(V(c * 1.2f, q.y * 2.0f, s * 1.2f), 955) + 0.0034f * gn(V(c * 2.8f, q.y * 8.0f, s * 2.8f), 956); if (th_) *th_ = th;
	float d = std::fabs(rho - R) - THICK - 0.008f * step01(0.08f, 0.0f, q.y); d = smin(d, std::sqrt(sqr(std::fmax(std::fabs(q.y - LONG + 0.004f) - 0.014f, 0.0f)) + sqr(std::fmax(std::fabs(rho - R - 0.030f) - 0.022f, 0.0f))) - 0.0290f, 0.012f);          // 口沿：往外翻的一圈厚边
	return smax(std::fmax(smin(d, std::fmax(rho - R, std::fabs(q.y - 0.024f) - 0.024f), 0.026f), q.y - LONG - 0.045f), -q.y, 0.012f);
}
static const v3 WICK = V(-0.305f, 0.262f, 0.085f);
static const v3 DISH = WICK + V(0.030f, -0.040f, -0.004f);
static hit dish(v3 p) {                                              // 一只捏出嘴的泥盏，灯芯搭在嘴上
	hit h; h.mat = CLAY; h.id = 2; v3 q = p - DISH; float th = std::atan2(q.z, q.x), lip = 0.012f * bell(wrapped(th - 3.0f), 0.42f), r = std::sqrt(q.x * q.x + q.z * q.z); h.t = th * 0.05f; h.a = q.y; h.b = r;
	h.d = smax(std::fabs(std::sqrt(sqr(r / (1.0f + lip * 14.0f)) + sqr((q.y - 0.052f) * 1.25f)) - 0.066f) - 0.0042f, q.y - 0.010f, 0.003f) * 0.8f; return h;
}
// 掉下来的那片口沿：形状写在摊平了的缸壁上（横 = 绕着走多远，竖 = 顺着缸多长，口沿在上头），扣在左边灰里
static outline piece(std::initializer_list<v3> p) { outline o; o.q = p; return o; }
static const outline BIG = piece({V(-0.176f, 0.150f, 0), V(-0.196f, 0.040f, 0), V(-0.140f, -0.060f, 0), V(-0.062f, -0.090f, 0), V(0.030f, -0.150f, 0), V(0.090f, -0.070f, 0), V(0.172f, -0.030f, 0), V(0.150f, 0.060f, 0), V(0.188f, 0.150f, 0)});
static const v3 SC = V(-0.880f, 0.018f, 0.330f), SO = norm(V(0.10f, 0.94f, 0.30f)), SY = norm(V(-0.90f, 0.10f, -0.42f));       // 在哪、鼓的那面朝哪、口沿朝哪
static hit fallen(v3 p) {
	hit h; h.mat = CLAY; h.id = 3; v3 q = p - SC; float far = len(q); if (far > 0.42f) { h.d = far - 0.34f; return h; }
	v3 z = norm(SO - SY * dot(SO, SY)), x = cross(SY, z); float bend = 0.262f, a = dot(q, x), b = dot(q, SY), e = dot(q, z) + bend, th = std::atan2(a, e), rho = std::sqrt(a * a + e * e), u = th * bend, R = bend + 0.030f * step01(-0.02f, 0.14f, b) + 0.09f * sqr(std::fmin(b + 0.02f, 0.0f)) * 4.0f;
	float wall = std::fabs(rho - R + 0.0040f * gn(V(u * 6.0f, b * 6.0f, 1.5f), 953)) - THICK; wall = smin(wall, std::sqrt(sqr(std::fmax(std::fabs(b - 0.142f) - 0.010f, 0.0f)) + sqr(std::fmax(std::fabs(rho - R - 0.024f) - 0.016f, 0.0f))) - 0.0250f, 0.012f);
	float cut = BIG.at(u, b) + 0.004f * gn(V(u * 34.0f, b * 34.0f, 3.5f), 954); h.d = smax(wall, cut, 0.003f) * 0.9f; h.t = u; h.a = b + 0.60f; h.b = rho - R; return h;
}
static const rock_ REST[] = {{V(0.300f, 0.030f, 0.300f), V(0.130f, 0.110f, 0.110f), 0.5f, 0.2f, 43}};          // 近处底下塞着一小块，缸才不滚
static float ashy(float x, float z) {                                // 灰：风从右边来，一道坡堆到缸底上；左边让缸挡着，只有薄薄一层
	float r = sat(1.0f - std::sqrt(sqr((x - 0.52f) / (x > 0.52f ? 0.86f : 0.74f)) + sqr((z + 0.16f) / 0.60f))), l = sat(1.0f - std::sqrt(sqr((x + 0.52f) / 0.50f) + sqr((z - 0.16f) / 0.50f)));
	return std::fmax(0.215f * r * r * (3 - 2 * r), 0.085f * l * l * (3 - 2 * l)) - 0.012f;
}
struct flake_ { float open, lift, bit; };                            // 灰壳：大半是整的，只有几处干得厉害的裂开几道口子；上头散着没烧透的渣子
static flake_ crusted(v3 p) {
	v3 g = V(p.x * 7.5f + 0.55f * gn(V(p.x * 7.0f, 0, p.z * 7.0f), 971) + 0.20f * gn(V(p.x * 26.0f, 0, p.z * 26.0f), 997), 0.5f, p.z * 7.5f + 0.55f * gn(V(p.x * 7.0f, 0, p.z * 7.0f), 972) + 0.20f * gn(V(p.x * 26.0f, 0, p.z * 26.0f), 998)); cell w = worley(g, 973); float e = w.f2 - w.f1, dry = step01(0.08f, 0.42f, gn(V(p.x * 3.4f, 0.5f, p.z * 3.4f), 999) + 0.35f * gn(V(p.x * 11.0f, 0.5f, p.z * 11.0f), 1000)), thin = 0.022f + 0.022f * gn(V(p.x * 18.0f, 0, p.z * 18.0f), 1001);
	cell b = worley(V(p.x * 34.0f, 0.5f, p.z * 34.0f), 1002); return {dry * step01(thin + 0.020f, thin, e), dry * step01(0.20f, 0.06f, e), rnd(b.id) < 0.13f ? step01(0.30f, 0.12f, b.f1 * (1.0f + rnd(b.id + 5))) : 0.0f};
}
static float crust(v3 p) {                                           // 裂口陷下去，边上翘一点；风推出来的细纹；渣子鼓出来
	if (p.y > 0.30f) return 0.0f;
	flake_ f = crusted(p);
	return 0.0030f * f.lift - 0.0065f * f.open + 0.0045f * f.bit + 0.0022f * std::sin(p.x * 118.0f + 5.0f * gn(V(p.x * 3.0f, 0, p.z * 6.0f), 974)) * step01(-0.15f, 0.35f, gn(V(p.x * 4.0f, 0, p.z * 4.0f), 975)) * (1.0f - f.lift);
}
static void build(v3 p, hit& h) {
	v3 q = local(p); float th; hit k; k.mat = CLAY; k.id = 1; k.d = shell(q, &th); k.t = th; k.a = q.y; k.b = std::sqrt(q.x * q.x + q.z * q.z) - side(q.y);
	if (k.d < 0.08f) { float a = th / RAD; k.d = smax(k.d, -std::fmin(LIP_.at(a * 0.41f * RAD, q.y + 0.35f * k.b), TOP_.at(a * 0.41f * RAD, q.y - 0.40f * k.b)) + 0.0030f * gn(V(a * 0.30f, q.y * 40.0f, k.b * 60.0f), 959), 0.0025f); }
	put(h, k); put(h, dish(p)); put(h, fallen(p));
	if (k.d < 0.40f && q.y > 0.0f && q.y < LONG) { hit a; a.mat = MUD; a.id = 96; a.a = p.x; a.t = p.z; a.d = std::fmax((p.y - 0.212f - 0.050f * step01(0.40f, 0.05f, q.y) + 0.040f * step01(0.84f, 0.95f, q.y) - 0.010f * gn(p * V(5, 0, 5), 961)) * 0.8f, std::sqrt(q.x * q.x + q.z * q.z) - side(q.y)); put(h, a); }                 // 吹进缸里的灰，灯盏坐在上头
	for (const rock_& r : REST) put(h, stone(p, r));
	hit s; s.mat = MUD; s.id = 95; s.a = p.x; s.t = p.z; s.d = (p.y - ashy(p.x, p.z) - crust(p)) * 0.7f; float edge = std::fmax(-p.y - 0.03f, -0.03f); s.d = std::fmax(s.d, edge); put(h, s);
}
extern "C" void prepare() { WHOLE = false; fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 1.7f); keep_big(G, 0.0008f, 300); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
// 灰：淋湿了又干，结一层硬壳，裂成一片片，边上翘起来一点；风从右边来，壳面上推出一道道细纹。最亮五格，不能像雪
static v3 ash_tone(v3 p, float cave, float edge) {
	flake_ f = crusted(p); float t = 0.165f * (1.0f + 0.30f * fbm(p * 5.0f, 3, 974) + 0.14f * gn(p * 160.0f, 975) + 0.45f * edge + 0.22f * f.lift);
	return V(1.02f, 1.0f, 0.97f) * (t * mix(1.0f, 0.45f, f.open) * mix(1.0f, 0.38f, f.bit) * mix(1.0f, 0.40f, cave));
}
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	const float bare = sat(1.0f - c.damp); (void)bare; float up = step01(0.2f, 0.8f, n.y); v3 ash = ash_tone(p, 0.0f, 0.0f);
	if (q.mat == MUD) { c.alb = ash; c.rough = 0.88f - 0.16f * step01(0.0f, 0.5f, gn(p * 5.0f, 976)); c.damp = 0.35f; return; }
	if (q.id == 1 || q.id == 3) {
		const float y = q.id == 1 ? q.a : q.a + 0.20f, th = q.id == 1 ? q.t : q.t * 3.6f + 1.2f, C1 = std::cos(th), S1 = std::sin(th), in = step01(0.004f, -0.008f, q.b), cut = q.id == 1 ? std::fmin(LIP_.at(th * 0.41f, y + 0.35f * q.b), TOP_.at(th * 0.41f, y - 0.40f * q.b)) : BIG.at(q.t, q.a - 0.60f) * -1.0f;
		float end = 0.300f + 0.040f * gn(V(C1 * 2.0f, 0.5f, S1 * 2.0f), 977) - 0.085f * std::fmax(gn(V(C1 * 7.0f, 1.5f, S1 * 7.0f), 978), 0.0f), chip = 0; const float close = step01(0.075f, 0.012f, std::fabs(cut));
		for (int i = 0; i < 2; i++) { v3 g = p * (i ? 52.0f : 24.0f) + V(0.45f * gn(p * 40.0f, 979), 0.45f * gn(p * 40.0f, 980), i * 9.0f); cell w = worley(g, 992 + i); chip = std::fmax(chip, step01(0.02f, 0.05f, w.f2 - w.f1) * (rnd(w.id) < (i ? 0.30f : 0.46f) * close + (i ? 0.012f : 0.010f) ? 1.0f : 0.0f)); }
		float glaze = (1.0f - in) * step01(end - 0.004f, end + 0.004f, y) * (1.0f - 0.92f * chip);      // 外头一层黑釉，流到离底一尺的地方停住；挨着破口的地方一片片崩掉了，别处只零星几点
		c.alb = mix(c.alb, V(0.062f, 0.056f, 0.048f) * (1.0f + 0.35f * fbm(p * 7.0f, 3, 981) + 1.3f * step01(end + 0.022f, end + 0.002f, y)), 0.90f * glaze); c.rough = mix(c.rough, 0.27f + 0.12f * gn(p * 20.0f, 982), 0.9f * glaze); c.damp = mix(c.damp, 0.55f, glaze);
		float rim = 0; for (int i = 0; i < 4; i++) rim = std::fmax(rim, bell(y - (0.700f - 0.070f * i - 0.016f * i * i) - 0.004f * gn(V(C1 * 3.0f, i, S1 * 3.0f), 983), 0.0035f) * (0.35f + 0.65f * rnd1(i, 984))); c.alb = mix(c.alb, V(0.42f, 0.41f, 0.37f), 0.42f * in * rim * step01(-0.3f, 0.3f, gn(V(C1 * 8.0f, y * 30.0f, S1 * 8.0f), 985)));                 // 从前立着盛水，里头一圈圈水碱
		float raw = step01(0.0075f, 0.0030f, std::fabs(cut)); c.alb = mix(c.alb, V(0.330f, 0.300f, 0.262f) * (1.0f + 0.35f * gn(p * 210.0f, 986) - 0.5f * step01(0.35f, 0.5f, gn(p * 95.0f, 987))), 0.62f * raw); c.rough = mix(c.rough, 0.95f, raw);                 // 茬口：没上釉的粗泥，夹着砂
		if (q.id == 1) { v3 w = local(WICK); float so = in * bell(y - w.y - 0.03f, 0.150f) * step01(0.05f, 0.75f, C1 + 0.20f * gn(p * 14.0f, 988)); c.alb = mix(c.alb, V(0.020f, 0.019f, 0.018f), 0.55f * so); c.rough = mix(c.rough, 0.96f, so);
			float far = len(p - WICK) + 0.45f * (p.y - 0.56f) + 0.035f * gn(V(C1 * 6.0f, y * 5.0f, S1 * 6.0f), 994) + 0.020f * gn(p * 30.0f, 995), smoke = in * step01(0.705f, 0.865f, far); c.alb = c.alb * (1.0f + 0.45f * in * step01(0.60f, 0.70f, far)); c.alb = mix(c.alb, V(0.012f, 0.0115f, 0.011f), 0.96f * smoke); c.rough = mix(c.rough, 0.96f, smoke); }                       // 火苗正上头，熏出来一片；烟往里头高处走，越远越高熏得越黑，所以从肩上那个洞看进去，挨着火那头亮，往上黑下去
	}
	if (q.id == 2) { v3 e = p - WICK; float s = bell(len(e), 0.022f), oil = step01(-0.010f, -0.024f, q.a) * step01(0.0f, 0.4f, n.y); c.alb = mix(c.alb, V(0.022f, 0.020f, 0.018f), std::fmax(0.85f * s, 0.7f * oil)); c.rough = mix(c.rough, 0.22f, oil); }
	float film = std::fmax(step01(0.150f, 0.0f, p.y - ashy(p.x, p.z) + 0.060f * gn(p * V(12, 4, 12), 989) + 0.020f * gn(p * V(60, 16, 60), 996)) * 0.78f, 0.50f * up * step01(0.05f, 0.5f, gn(p * 8.0f, 990) + 0.4f * gn(p * 40.0f, 991))); if (q.id != 2) { c.alb = mix(c.alb, ash, film); c.rough = mix(c.rough, 0.90f, film); }      // 灰糊在底下，也落在朝天的面上
}
#include "goods_end.hpp"
