// 破缸：粗陶缸，肚子在半腰，只剩小半边。后头还立着一片，带着原来的口沿；前头碎到脚面高，兜着一汪雨水。掉下来的一大片扣在右边地上，还有两块小的。
// 没人补它：跟那口锔过的满缸不是一家的。
#include "core.hpp"
static const box BOX{V(-0.52f, -0.03f, -0.50f), V(0.86f, 0.74f, 0.62f)};
static const float CELL = 0.0046f, LOW = 0.16f;
#include "goods.hpp"

static const float RAD = 3.14159265f / 180.0f, WATERY = 0.112f, THICK = 0.0125f;                // 水面多高；壁厚的一半
static const v3 LEAN = V(0.050f, 0.0f, -0.030f);
static inline v3 local(v3 p) { return into(p - V(0, -0.030f, 0), 0.0f, LEAN.z, -LEAN.x); }
static float side(float y) {                                       // 缸壁正中离轴心多远：肚子在半腰，往口底下收
	y = std::fmin(std::fmax(y, 0.0f), 0.630f); return y < 0.335f ? 0.368f - 0.158f * std::pow((0.335f - y) / 0.335f, 2.1f) : 0.368f - 0.072f * std::pow((y - 0.335f) / 0.285f, 1.9f);
}
// 断口走到哪儿：绕一圈（度，0 = 右，90 = 朝镜头），各处还剩多高。尖角之间是一道道弧
struct node { float a, y, sag; };                                      // sag：这一段往下凹多少（占这段长的几成）
// 左边留一小截口沿，一道长弧兜下来，右边还留着半个鼓肚子，前头豁开看得见里头。断成一级一级的、右边塌平了，涂黑都像椅子、靴子
static const node EDGE[] = {{-10, 0.432f, 0.03f}, {5, 0.458f, 0.05f}, {20, 0.376f, 0.12f}, {35, 0.296f, 0.10f}, {53, 0.146f, -0.03f}, {84, 0.166f, 0.06f}, {113, 0.128f, 0.10f}, {138, 0.232f, 0.08f}, {151, 0.214f, 0.10f}, {166, 0.386f, 0.03f}, {172, 0.366f, 0.08f}, {182, 0.600f, 0.02f}, {187, 0.760f, 0},
	{229, 0.760f, 0.02f}, {234, 0.655f, 0.12f}, {253, 0.474f, 0.05f}, {267, 0.392f, 0.02f}, {273, 0.440f, 0.12f}, {299, 0.306f, 0.03f}, {309, 0.348f, 0.05f}, {324, 0.322f, 0.06f}, {338, 0.402f, 0.03f}, {350, 0.432f, 0}};
static outline standing() {
	outline o; const int n = sizeof EDGE / sizeof EDGE[0]; const float W = 0.36f * RAD;
	auto run = [&](float off) {
		for (int i = 0; i < n - 1; i++) {
			float a0 = EDGE[i].a, a1 = EDGE[i + 1].a, y0 = EDGE[i].y, y1 = EDGE[i + 1].y;
			int m = std::max(2, (int)std::ceil((std::fabs(a1 - a0) * W + std::fabs(y1 - y0)) / 0.018f));
			float sag = EDGE[i].sag * std::sqrt(sqr((a1 - a0) * W) + sqr(y1 - y0));
			for (int j = 0; j < m; j++) { float t = j / (float)m, b = 4 * t * (1 - t) * sag; o.q.push_back(V((mix(a0, a1, t) + off) * W, mix(y0, y1, t) - b + 0.0035f * gn(V(i * 3.1f + t * 9.0f, 0.5f, 0), 752), 0)); }
		}
	};
	run(-360); run(0); run(360);
	o.q.push_back(V(710 * W, EDGE[n - 1].y, 0)); o.q.push_back(V(710 * W, -0.3f, 0)); o.q.push_back(V(-370 * W, -0.3f, 0));
	return o;
}
static const outline WALL = standing();
static outline piece(std::initializer_list<v3> p) { outline o; o.q = p; return o; }
// 地上那几片：形状写在摊平了的缸壁上（横 = 绕着走多远，竖 = 高）
static const outline BIG = piece({V(-0.172f, 0.060f, 0), V(-0.120f, 0.118f, 0), V(-0.060f, 0.107f, 0), V(0.010f, 0.142f, 0), V(0.090f, 0.120f, 0), V(0.150f, 0.040f, 0), V(0.128f, -0.030f, 0), V(0.162f, -0.082f, 0), V(0.070f, -0.110f, 0), V(0.012f, -0.092f, 0), V(-0.070f, -0.128f, 0), V(-0.128f, -0.060f, 0)});
static const outline MID = piece({V(-0.070f, 0.032f, 0), V(-0.010f, 0.066f, 0), V(0.062f, 0.036f, 0), V(0.078f, -0.024f, 0), V(0.010f, -0.050f, 0), V(-0.060f, -0.036f, 0)});
static const outline BIT = piece({V(-0.036f, 0.014f, 0), V(0.006f, 0.034f, 0), V(0.040f, 0.004f, 0), V(0.014f, -0.028f, 0), V(-0.026f, -0.022f, 0)});
struct shard { v3 c, x, y; const outline* o; float bend, y0; int id; };        // 在哪、横着朝哪、竖着朝哪；bend 弯的半径
static hit fallen(v3 p, const shard& s) {
	hit h; h.mat = CLAY; h.id = s.id;
	v3 q = p - s.c; float far = len(q); if (far > 0.32f) { h.d = far - 0.24f; return h; }
	v3 x = norm(s.x), y = norm(s.y - x * dot(s.y, x)), z = cross(x, y);
	float a = dot(q, x), b = dot(q, y), e = dot(q, z) + s.bend;                       // z 朝缸外头
	float th = std::atan2(a, e), rho = std::sqrt(a * a + e * e), u = th * s.bend;
	float wall = std::fabs(rho - s.bend + 0.0015f * gn(V(u * 14.0f, b * 14.0f, s.id), 753)) - THICK, cut = s.o->at(u, b) + 0.004f * gn(V(u * 34.0f, b * 34.0f, s.id), 754);
	h.d = smax(wall, cut, 0.003f) * 0.9f; h.t = u; h.a = b + s.y0; h.b = rho - s.bend;
	return h;
}
static const shard SH[3] = {
	{V(0.500f, 0.034f, 0.090f), V(0.90f, -0.10f, -0.42f), V(0.36f, 0.24f, 0.90f), &BIG, 0.360f, 0.30f, 3},
	{V(0.330f, 0.022f, 0.345f), V(-0.55f, 0.06f, 0.83f), V(0.80f, 0.20f, 0.56f), &MID, 0.300f, 0.20f, 4},
	{V(-0.200f, 0.017f, 0.420f), V(0.95f, 0.10f, 0.25f), V(-0.20f, 0.12f, 0.97f), &BIT, 0.300f, 0.10f, 5}};

static float shell(v3 q, float* th_ = nullptr) {
	float th = std::atan2(q.z, q.x), rho = std::sqrt(q.x * q.x + q.z * q.z), c = std::cos(th), s = std::sin(th);
	float R = side(q.y) + 0.0065f * gn(V(c * 1.2f, q.y * 2.0f, s * 1.2f), 755) + 0.0030f * gn(V(c * 2.8f, q.y * 8.0f, s * 2.8f), 756);
	if (th_) *th_ = th;
	float d = std::fabs(rho - R) - THICK - 0.006f * step01(0.06f, 0.0f, q.y);
	// 一道泥条箍在外头，拿拇指一下一下摁扁的
	float press = 0.5f + 0.5f * std::cos(th * 34.0f), band = std::sqrt(sqr(q.y - 0.455f - 0.004f * gn(V(c * 3, 0.5f, s * 3), 757)) + sqr((rho - R - THICK) * 1.2f)) - (0.0150f + 0.0050f * press);
	d = smin(d, band, 0.008f);
	// 口沿：往外翻的一圈厚边
	d = smin(d, std::sqrt(sqr(std::fmax(std::fabs(q.y - 0.674f) - 0.011f, 0.0f)) + sqr(std::fmax(std::fabs(rho - R - 0.022f) - 0.012f, 0.0f))) - 0.0215f, 0.012f);
	float floor_ = std::fmax(rho - R, std::fabs(q.y - 0.040f) - 0.018f);
	return std::fmax(smin(d, floor_, 0.020f), q.y - 0.720f);
}
static void build(v3 p, hit& h) {
	v3 q = local(p); float th;
	hit k; k.mat = CLAY; k.id = 1; k.d = shell(q, &th); k.t = th; k.a = q.y; k.b = std::sqrt(q.x * q.x + q.z * q.z) - side(q.y);
	if (k.d < 0.08f) {
		float a = th / RAD; if (a < -10) a += 360;
		float cut = WALL.at(a * 0.36f * RAD, q.y + 0.45f * k.b * (rnd1((int)std::floor(a / 23.0f), 758) - 0.3f)) + 0.0030f * gn(V(a * 0.30f, q.y * 40.0f, k.b * 60.0f), 759);        // 断面不是直上直下的，往里往外斜
		k.d = smax(k.d, cut, 0.0025f);
	}
	put(h, k);
	float rho = std::sqrt(q.x * q.x + q.z * q.z);
	hit w; w.mat = WATER; w.id = 9; w.d = std::fmax(p.y - WATERY, std::fmax(rho - side(q.y), 0.02f - q.y)); put(h, w);
	for (const shard& s : SH) put(h, fallen(p, s));
	float away = std::sqrt(p.x * p.x + p.z * p.z) - 0.232f;
	if (p.y < 0.10f && away > -0.03f && away < 0.22f) put(h, silt(p, away, 0.036f, 0.120f, 95));
	for (int i = 0; i < 3; i++) { float o = std::sqrt(sqr(p.x - SH[i].c.x) + sqr(p.z - SH[i].c.z)), r = i == 0 ? 0.085f : i == 1 ? 0.040f : 0.020f; if (p.y < 0.06f && o < r + 0.10f) put(h, silt(p, std::fmax(o - r, -0.02f), 0.013f, 0.034f, 96 + i)); }
}
extern "C" void prepare() { cast(1.6f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) {                                          // 泡着水的那一截从里往外洇
	v3 q = local(p); return step01(0.20f, 0.12f, p.y + 0.030f * gn(V(std::atan2(q.z, q.x) * 3.0f, 0.5f, 0), 761) + 0.012f * gn(p * 40.0f, 762));
}
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n;
	if (q.mat != CLAY) return;
	float in = step01(0.004f, -0.004f, q.b), y = q.a;
	// 里头：一圈一圈的水碱，天旱一回落一道
	float lines = 0; for (int i = 0; i < 5; i++) lines = std::fmax(lines, bell(y - 0.150f - 0.052f * i - 0.010f * rnd1(i, 763) - 0.004f * gn(V(q.t * 5.0f, i, 0), 764), 0.0035f + 0.004f * rnd1(i, 765)) * (0.45f + 0.55f * gn(V(q.t * 16.0f, y * 30.0f, i), 766)));
	c.alb = mix(c.alb, V(0.40f, 0.39f, 0.36f), 0.50f * sat(lines) * in);
	c.alb = c.alb * mix(1.0f, 0.70f, in);
	// 窑里熏的：一块深一块浅；外头挂了一层薄薄的黑釉，只刷到泥条底下，刷子印子
	float brush = 0.440f - 0.035f * gn(V(q.t * 2.2f, 0.5f, 0), 767) - 0.020f * gn(V(q.t * 11.0f, 0.5f, 0), 768), g = (1 - in) * step01(brush - 0.004f, brush + 0.006f, y) * (1.0f - step01(0.12f, 0.20f, gn(p * 24.0f, 769) + 0.4f * gn(p * 70.0f, 770)));
	c.alb = mix(c.alb, V(0.100f, 0.094f, 0.082f) * (1.0f + 0.4f * gn(p * V(20, 9, 20), 771)), g); c.rough = mix(c.rough, 0.30f, g);
	// 断茬：陶胎里头夹着砂，灰的，两边一线浅
	float core = step01(THICK - 0.0015f, THICK - 0.0045f, std::fabs(q.b));
	if (core > 0.01f && y > 0.10f) { v3 raw = V(0.215f, 0.200f, 0.180f) * (1.0f + 0.35f * gn(p * 140.0f, 772) + 0.25f * gn(p * 45.0f, 773)); c.alb = mix(c.alb, raw * mix(1.0f, 0.6f, soak(p)), 0.85f * core); c.rough = mix(c.rough, 0.92f, core); }
}
#include "goods_end.hpp"
