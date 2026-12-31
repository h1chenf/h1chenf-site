// 雾涧吊桥那盏灯：桥头一截旧桩，拿绳子捆着一只瘪了的旧铜盆。盆口朝左、朝着对岸，往人这边转一点；灯点在盆跟前，盆挡着右边来的风和雨，把光往对岸送。
// 火苗、外头那层暖归 stage/lamp_open.gd。灯芯的头在 WICK。
#include "core.hpp"
static const box BOX{V(-0.66f, -0.10f, -0.44f), V(0.62f, 2.02f, 0.46f)};
static const float CELL = 0.0062f, LOW = 0.14f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"

static const float RAD = 3.14159265f / 180.0f;
// 桩子：往悬空的那边歪，头上断了
static const limb POST = grow({V(0.100f, -0.30f, 0.0f), V(0.080f, 0.02f, 0.0f), V(0.054f, 0.46f, -0.006f), V(0.018f, 0.92f, -0.010f), V(-0.012f, 1.28f, -0.006f), V(-0.034f, 1.56f, 0.0f), V(-0.050f, 1.82f, 0.004f)}, {0.088f, 0.085f, 0.077f, 0.071f, 0.067f, 0.063f, 0.058f}, 5, 0.9f, 10);
static const spine SP = {&POST};
static hit post(v3 p) {
	hit h = branch(p, POST, 1.1f); if (h.d > 0.05f) return h; h.deep = 1.15f; h.W = 0.075f; float t = h.t + h.L, L = 2.0f * h.L;
	float f1 = gn(V(h.a * 40.0f, h.b * 40.0f, 0.5f), 861), f2 = gn(V(h.a * 110.0f, h.b * 110.0f, 3.5f), 862), u = p.x + 0.040f;
	float top = L - 0.200f + mix(0.150f + 1.3f * (u + 0.02f), -0.020f - 0.9f * u, step01(-0.006f, 0.006f, u + 0.012f)) + 0.026f * f1 + 0.014f * f2; h.d = smax(h.d, (t - top) * 0.34f, 0.0014f);          // 左边一片长茬子，右边塌下去
	hewn(h, SP, 0.55f, 1.95f, 0.80f, 5); return h;
}
// 盆：平底、直直的斜壁、窄窄一圈卷沿。沿子一宽、壁一鼓就像顶帽子。N 是盆口朝哪儿，B 是盆底正中
static const v3 N = norm(V(-0.945f, -0.175f, 0.285f)), B = V(-0.128f, 1.245f, 0.044f), NU = norm(V(0, 1, 0) - N * N.y), NS = cross(N, NU);
static const turned PAN = spin({V(0.0f, 0.004f, 0), V(0.080f, 0.0f, 0), V(0.150f, 0.001f, 0), V(0.168f, 0.012f, 0), V(0.190f, 0.060f, 0), V(0.214f, 0.116f, 0), V(0.236f, 0.170f, 0), V(0.250f, 0.179f, 0), V(0.266f, 0.176f, 0), V(0.270f, 0.166f, 0)}, 0.0052f);
static hit pan(v3 p) {
	hit h; h.mat = BRASS; h.id = 7; v3 e = p - B; float far = len(e - N * 0.07f); if (far > 0.40f) { h.d = far - 0.36f; return h; }
	float y = dot(e, N), a = dot(e, NU), b = dot(e, NS), rho = std::sqrt(a * a + b * b), th = std::atan2(b, a);      // th 0 = 上头
	float dent = bell(wrapped(th + 0.62f), 0.30f) * step01(0.060f, 0.165f, y), sag = 0.4f * bell(wrapped(th - 2.6f), 0.55f) * step01(0.040f, 0.140f, y);                      // 沿上敲瘪一处，底下还有一处浅的
	rho += 0.064f * dent + 0.030f * sag; y += 0.034f * dent * step01(0.19f, 0.27f, rho); rho += 0.0024f * gn(V(std::cos(th) * 2.0f, y * 14.0f, std::sin(th) * 2.0f), 965);
	h.d = turned_at(PAN, rho, y) * 0.86f; h.t = th * 0.18f; h.a = y; h.b = rho; for (float s : {-0.030f, 0.030f}) h.d = smax(h.d, 0.0085f - std::sqrt(sqr(a - s) + b * b), 0.002f); return h;
}
static const v3 WICK = B + N * 0.250f + V(0.0f, -0.010f, 0.0f), DISH = WICK + V(0.030f, -0.040f, -0.004f);
static hit dish(v3 p) {
	hit h; h.mat = CLAY; h.id = 2; v3 q = p - DISH; float th = std::atan2(q.z, q.x), lip = 0.012f * bell(wrapped(th - 3.0f), 0.42f), r = std::sqrt(q.x * q.x + q.z * q.z); h.t = th * 0.05f; h.a = q.y; h.b = r;
	h.d = smax(std::fabs(std::sqrt(sqr(r / (1.0f + lip * 14.0f)) + sqr((q.y - 0.052f) * 1.25f)) - 0.066f) - 0.0042f, q.y - 0.010f, 0.003f) * 0.8f; return h;
}
// 托灯盏的铁条：旧箍子掰的，一头钉在桩上，弯一道往上兜住盏
static const strand ARM = lay({V(0.026f, 0.898f, 0.070f), V(-0.070f, 0.884f, 0.092f), V(-0.222f, 0.898f, 0.110f), V(-0.330f, 0.985f, 0.114f), DISH + V(0.0f, -0.018f, 0.0f)}, 0.0100f, 31, 1.0f, 0.0f, false, 8);
static std::vector<strand> ropes() {
	std::vector<strand> k; float s = 0; for (size_t i = 1; i < POST.k.q.size(); i++) if (POST.k.q[i].y >= 1.245f) { s = POST.k.s[i]; break; }
	k.push_back(coil(SP, s, 5.2f, 0.0110f, 61, 2.4f, 0.0245f, 1.0f, {V(0.020f, -0.030f, 0.020f), V(0.040f, -0.120f, 0.030f), V(0.052f, -0.260f, 0.026f), V(0.046f, -0.380f, 0.024f)}, 1.0f));
	// 沿子底下勒一圈，往上牵一道，绑在桩子高处
	{ std::vector<v3> q; for (int i = 0; i < 14; i++) { float w = i * 0.4487990f, r = 0.2385f; q.push_back(B + N * 0.150f + NU * (r * std::cos(w)) + NS * (r * std::sin(w))); } k.push_back(lay(q, 0.0088f, 63, 1.0f, 0.0f, true, 5)); }
	float hi = 0; for (size_t i = 1; i < POST.k.q.size(); i++) if (POST.k.q[i].y >= 1.560f) { hi = POST.k.s[i]; break; }
	k.push_back(coil(SP, hi, 2.4f, 0.0094f, 64, 0.9f, 0.0215f, 1.0f, {V(0.018f, -0.026f, 0.014f), V(0.032f, -0.100f, 0.020f)}, 1.0f)); v3 up = B + N * 0.150f + NU * 0.240f, on = V(-0.092f, 1.560f, 0.030f); k.push_back(lay({up + V(0.004f, -0.014f, 0.010f), up + V(0, 0.010f, 0.006f), mix(up, on, 0.5f), on, V(-0.040f, 1.590f, 0.062f)}, 0.0088f, 65, 1.0f));
	v3 q = B + N * 0.013f; k.push_back(lay({B + NU * 0.030f - N * 0.03f, q + NU * 0.030f, q, q - NU * 0.030f, B - NU * 0.030f - N * 0.03f}, 0.0085f, 62, 1.0f));               // 盆底锥了两个眼，绳子从里头兜一道
	return k;
}
static const std::vector<strand> TIE = ropes();
static const rock_ FOOT[] = {{V(0.265f, 0.060f, 0.050f), V(0.150f, 0.125f, 0.125f), 0.4f, 0.20f, 11}, {V(-0.110f, 0.030f, 0.085f), V(0.120f, 0.075f, 0.095f), -0.3f, -0.10f, 12}, {V(0.080f, 0.030f, -0.200f), V(0.150f, 0.090f, 0.100f), 0.9f, 0.05f, 14}, {V(-0.400f, 0.010f, 0.060f), V(0.085f, 0.048f, 0.070f), 1.7f, 0.10f, 17}};
static void build(v3 p, hit& h) {
	put(h, post(p)); if (p.y > 0.76f) { put(h, pan(p)); put(h, dish(p)); hit a = rope(p, ARM); put(h, iron(a.d, p, 31, 0.1f)); put(h, nail(p, V(0.008f, 0.896f, 0.082f), V(0.1f, 0, 1), 0.012f, 33)); for (const strand& k : TIE) put(h, rope(p, k)); }
	if (p.y < 0.36f) footing(p, h, FOOT, 0.018f, 0.045f, 95);
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.id == 7) {                                                         // 盆：朝火的里头有人常擦，发亮，一圈圈擦痕；外头、沿子底下长一层黑绿；火苗正上头熏黑一片
		const float y = q.a, rho = q.b, th = q.t / 0.18f, in = step01(-0.05f, 0.25f, dot(n, N)) * step01(0.252f, 0.240f, rho); cell w = worley(V(std::cos(th) * rho * 52.0f, y * 30.0f, std::sin(th) * rho * 52.0f), 971); float ham = rnd(w.id);
		float wipe = in * sat(0.80f + 0.35f * gn(V(rho * 75.0f, th * 1.6f, 0.5f), 972) + 0.30f * gn(p * 7.0f, 973) - 0.9f * step01(0.185f, 0.240f, rho)); v3 clean = V(0.50f, 0.40f, 0.22f) * (0.86f + 0.28f * ham), old = mix(V(0.090f, 0.083f, 0.062f), V(0.190f, 0.225f, 0.185f), step01(0.05f, 0.45f, gn(p * 11.0f, 974) + 0.5f * gn(p * 47.0f, 975) + 0.5f * step01(0.225f, 0.252f, rho))) * (0.85f + 0.3f * ham);
		float so = in * bell(rho * std::sin(th), 0.050f) * step01(0.045f, 0.140f, rho * std::cos(th) + 0.020f * gn(p * 30.0f, 976)); c.alb = mix(mix(old, clean, wipe), V(0.030f, 0.028f, 0.026f), 0.70f * so); c.rough = mix(mix(0.72f, 0.26f + 0.10f * ham, wipe), 0.90f, so); c.damp = 0.15f + 0.3f * (1.0f - in);
		float hole = 9.0f; for (float s : {-0.030f, 0.030f}) hole = std::fmin(hole, std::sqrt(sqr(rho * std::cos(th) - s) + sqr(rho * std::sin(th)))); c.alb = mix(c.alb, V(0.16f, 0.20f, 0.165f), 0.6f * in * bell(hole - 0.010f, 0.007f));                                              // 锥出来的两个眼边上发绿
	}
	if (q.id == 2) { v3 e = p - WICK; float s = bell(len(e), 0.022f), oil = step01(-0.010f, -0.024f, q.a) * step01(0.0f, 0.4f, n.y); c.alb = mix(c.alb, V(0.022f, 0.020f, 0.018f), std::fmax(0.85f * s, 0.7f * oil)); c.rough = mix(c.rough, 0.22f, oil); }
	if (q.mat == WOOD && q.id == POST.k.id) {
		float raw = step01(1.62f, 1.70f, p.y + 0.030f * gn(p * V(60, 6, 60), 977)); c.alb = mix(c.alb, V(0.300f, 0.262f, 0.205f) * (1.0f + 0.40f * gn(V(q.a * 170.0f, q.t * 9.0f, q.b * 170.0f), 978)), 0.40f * raw);          // 断口还新一点
		float dy = 0.893f - p.y; if (dy > 0 && dy < 0.34f) { float s = step01(0.34f, 0.0f, dy) * bell(p.x - 0.006f + 0.006f * gn(V(0.5f, p.y * 18.0f, 0.5f), 979), 0.016f) * step01(0.0f, 0.5f, n.z); c.alb = mix(c.alb, V(0.082f, 0.047f, 0.030f), 0.70f * s); }                       // 钉子底下淌的锈
	}
	splash(p, n, c, 0.16f, 0.6f);
}
#include "goods_end.hpp"
