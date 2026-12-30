// 枯灰岗那盏灯：半边破缸横躺在一块矮石头上，缸口朝左、朝人这边转过来一点，灯点在缸肚子里，拿缸壁挡着风。
// 上头那半边没了，看得见里头；近处这一侧还留着一截矮墙，正好挡住火苗下头一半。掉下来的那一大片没扔，竖着插在前头的灰里，弯的那面朝着火，跟缸合起来像两只手拢着。
// 火苗、罩光归 stage/lamp_jar.gd。灯芯的头在 WICK。
#include "core.hpp"
static const box BOX{V(-1.16f, -0.10f, -0.86f), V(1.36f, 0.92f, 0.82f)};
static const float CELL = 0.0085f, LOW = 0.16f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"

static const float RAD = 3.14159265f / 180.0f, THICK = 0.0150f, LONG = 1.000f;                     // 壁厚的一半；缸有多深
static const v3 AX = norm(V(-0.790f, 0.135f, 0.600f)), UP = norm(V(0, 1, 0) - AX * AX.y), SD = -cross(AX, UP), C0 = V(0.500f, 0.270f, -0.330f);        // 缸底朝缸口的方向；它的上头；朝着人的那一侧；缸底正中
static inline v3 local(v3 p) { v3 q = p - C0; return V(dot(q, UP), dot(q, AX), dot(q, SD)); }       // x 往上，y 往缸口，z 朝人
static v3 wor(v3 q) { return C0 + UP * q.x + AX * q.y + SD * q.z; }
static float side(float y) { y = std::fmin(std::fmax(y, 0.0f), LONG); return y < 0.60f ? 0.420f - 0.128f * std::pow((0.60f - y) / 0.60f, 2.0f) : 0.420f - 0.062f * std::pow((y - 0.60f) / 0.40f, 1.8f); }
// 肚子上头整个塌穿了，前后都透：剩下一道口沿像个箍立着，底下连着一道槽，后头是缸底那半截。破口的边写在摊平了的缸壁上（绕一圈多少度，0 = 上头，90 = 朝人；离缸底多远）
static const v3 HOLE_[] = {V(114, 0.700f, 0), V(110, 0.800f, 0), V(100, 0.890f, 0), V(72, 0.945f, 0), V(44, 0.905f, 0), V(20, 0.930f, 0), V(-12, 0.945f, 0), V(-40, 0.900f, 0), V(-66, 0.930f, 0), V(-94, 0.905f, 0), V(-112, 0.780f, 0), V(-104, 0.600f, 0), V(-82, 0.530f, 0), V(-62, 0.555f, 0), V(-40, 0.425f, 0), V(-16, 0.470f, 0), V(6, 0.385f, 0), V(24, 0.445f, 0), V(48, 0.350f, 0), V(70, 0.318f, 0), V(90, 0.400f, 0), V(102, 0.540f, 0)};
static outline broken() {
	outline o; const int n = sizeof HOLE_ / sizeof HOLE_[0]; const float W = 0.41f * RAD;
	for (int i = 0; i < n; i++) { v3 a = HOLE_[i], b = HOLE_[(i + 1) % n]; a.x *= W; b.x *= W; int m = std::max(2, (int)std::ceil(len(b - a) / 0.020f)); for (int j = 0; j < m; j++) { v3 q = mix(a, b, j / (float)m); o.q.push_back(q + V(gn(V(i * 3.1f + j * 0.7f, 0.5f, 0), 951), gn(V(i * 3.1f + j * 0.7f, 4.5f, 0), 952), 0) * 0.008f); } }
	return o;
}
static const outline HOLE = broken();
static float shell(v3 q, float* th_ = nullptr) {
	float th = std::atan2(q.z, q.x), rho = std::sqrt(q.x * q.x + q.z * q.z), c = std::cos(th), s = std::sin(th), R = side(q.y) + 0.0080f * gn(V(c * 1.2f, q.y * 2.0f, s * 1.2f), 955) + 0.0034f * gn(V(c * 2.8f, q.y * 8.0f, s * 2.8f), 956); if (th_) *th_ = th;
	float d = std::fabs(rho - R) - THICK - 0.008f * step01(0.08f, 0.0f, q.y); d = smin(d, std::sqrt(sqr(std::fmax(std::fabs(q.y - LONG + 0.004f) - 0.014f, 0.0f)) + sqr(std::fmax(std::fabs(rho - R - 0.026f) - 0.016f, 0.0f))) - 0.0245f, 0.014f);          // 口沿：往外翻的一圈厚边
	return smax(std::fmax(smin(d, std::fmax(rho - R, std::fabs(q.y - 0.024f) - 0.024f), 0.026f), q.y - LONG - 0.045f), -q.y, 0.012f);
}
static const v3 WICK = V(-0.100f, 0.236f, 0.120f);
static const v3 DISH = WICK + V(0.030f, -0.040f, -0.004f);
static hit dish(v3 p) {                                              // 一只捏出嘴的泥盏，灯芯搭在嘴上
	hit h; h.mat = CLAY; h.id = 2; v3 q = p - DISH; float th = std::atan2(q.z, q.x), lip = 0.012f * bell(wrapped(th - 3.0f), 0.42f), r = std::sqrt(q.x * q.x + q.z * q.z); h.t = th * 0.05f; h.a = q.y; h.b = r;
	h.d = smax(std::fabs(std::sqrt(sqr(r / (1.0f + lip * 14.0f)) + sqr((q.y - 0.052f) * 1.25f)) - 0.066f) - 0.0042f, q.y - 0.010f, 0.003f) * 0.8f; return h;
}
// 掉下来的那一大片：形状写在摊平了的缸壁上（横 = 绕着走多远，竖 = 顺着缸多长）
static outline piece(std::initializer_list<v3> p) { outline o; o.q = p; return o; }
static const outline BIG = piece({V(-0.236f, -0.200f, 0), V(-0.262f, 0.020f, 0), V(-0.200f, 0.150f, 0), V(-0.214f, 0.262f, 0), V(-0.080f, 0.300f, 0), V(-0.010f, 0.388f, 0), V(0.096f, 0.356f, 0), V(0.180f, 0.210f, 0), V(0.166f, 0.090f, 0), V(0.236f, -0.020f, 0), V(0.190f, -0.220f, 0), V(0.0f, -0.300f, 0)});
static const v3 SC = V(-0.780f, 0.000f, 0.380f), SO = norm(V(-0.10f, 0.95f, 0.25f)), SY = norm(V(-0.86f, 0.02f, 0.50f));       // 在哪、鼓的那面朝哪、竖着朝哪：扣在灰里，只露一道拱着的边
static hit fallen(v3 p) {
	hit h; h.mat = CLAY; h.id = 3; v3 q = p - SC; float far = len(q); if (far > 0.60f) { h.d = far - 0.50f; return h; }
	v3 z = norm(SO - SY * dot(SO, SY)), x = cross(SY, z); float bend = 0.375f, a = dot(q, x), b = dot(q, SY), e = dot(q, z) + bend, th = std::atan2(a, e), rho = std::sqrt(a * a + e * e), u = th * bend;
	float wall = std::fabs(rho - bend + 0.0040f * gn(V(u * 6.0f, b * 6.0f, 1.5f), 953)) - THICK, cut = BIG.at(u, b) + 0.004f * gn(V(u * 34.0f, b * 34.0f, 3.5f), 954); h.d = smax(wall, cut, 0.003f) * 0.9f; h.t = u; h.a = b + 0.45f; h.b = rho - bend; return h;
}
static const rock_ REST[] = {{V(0.300f, 0.030f, 0.300f), V(0.130f, 0.110f, 0.110f), 0.5f, 0.2f, 43}};          // 近处底下塞着一小块，缸才不滚
static float ashy(float x, float z) {                                // 灰：风从右边来，一道坡堆到缸底上；左边让缸挡着，只有薄薄一层
	float r = sat(1.0f - std::sqrt(sqr((x - 0.52f) / (x > 0.52f ? 0.86f : 0.74f)) + sqr((z + 0.16f) / 0.60f))), l = sat(1.0f - std::sqrt(sqr((x + 0.40f) / 0.46f) + sqr((z - 0.20f) / 0.52f)));
	return std::fmax(0.215f * r * r * (3 - 2 * r), 0.085f * l * l * (3 - 2 * l)) - 0.012f;
}
static void build(v3 p, hit& h) {
	v3 q = local(p); float th; hit k; k.mat = CLAY; k.id = 1; k.d = shell(q, &th); k.t = th; k.a = q.y; k.b = std::sqrt(q.x * q.x + q.z * q.z) - side(q.y);
	if (k.d < 0.08f) { float a = th / RAD; k.d = smax(k.d, -HOLE.at(a * 0.41f * RAD, q.y + 0.45f * k.b * (rnd1((int)std::floor(a / 23.0f), 958) - 0.3f)) + 0.0030f * gn(V(a * 0.30f, q.y * 40.0f, k.b * 60.0f), 959), 0.0025f); }
	put(h, k); put(h, dish(p)); put(h, fallen(p));
	if (k.d < 0.40f && q.y > 0.0f && q.y < LONG) { hit a; a.mat = MUD; a.id = 96; a.a = p.x; a.t = p.z; a.d = std::fmax((p.y - 0.150f - 0.045f * step01(0.3f, 0.0f, q.y) + 0.040f * step01(0.70f, 1.0f, q.y) - 0.010f * gn(p * V(5, 0, 5), 961)) * 0.8f, std::sqrt(q.x * q.x + q.z * q.z) - side(q.y)); put(h, a); }                 // 吹进缸里的灰，灯盏坐在上头
	for (const rock_& r : REST) put(h, stone(p, r));
	hit s; s.mat = MUD; s.id = 95; s.a = p.x; s.t = p.z; s.d = (p.y - ashy(p.x, p.z)) * 0.7f; float edge = std::fmax(-p.y - 0.03f, -0.03f); s.d = std::fmax(s.d, edge); put(h, s);
}
extern "C" void prepare() { WHOLE = false; fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 1.7f); keep_big(G, 0.0008f, 300); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
