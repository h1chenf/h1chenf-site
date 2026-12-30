// 坐偏了的条凳：一整根木头劈开的面，来的人总坐同一头，坐出一个深坑，磨得发亮；另一头还是新的，长了苔。
// 一条腿断过，换了根没去皮的树枝，拿麻绳绑着。左头裂了一道，拿铁锔子拉住。
#include "core.hpp"
static const box BOX{V(-0.84f, -0.03f, -0.27f), V(0.84f, 0.56f, 0.28f)};
static const float CELL = 0.0040f, LOW = 0.13f;
#include "goods.hpp"

static inline v3 local(v3 p) { return into(p - V(0.0f, -0.018f, 0.0f), 0.0f, 0.0f, -0.018f); }          // 坐的那头低
static const float LEN = 0.780f, DEEP = 0.150f, SEAT = 0.468f, THICK = 0.094f;                                // 半长、半宽、面多高、面多厚

// 面：上头平，底下是半根圆木，前沿顺着树皮走，不直
static hit slab_(v3 q) {
	hit h; h.id = 5; h.L = LEN; h.W = DEEP; h.t = q.x; h.a = q.z; h.tone = 1.05f; h.deep = 1.15f;
	float top = SEAT + 0.004f * gn(V(q.x * 2.1f, 0.5f, q.z * 3.0f), 701);
	// 坐出来的坑：靠右一头，前沿也磨塌了
	float s = (q.x - 0.455f) / 0.235f, seat = std::exp(-s * s * s * s * 0.55f - s * s * 0.45f), front = step01(-0.16f, 0.13f, q.z);
	float dip = seat * (0.070f + 0.012f * front) * (1.0f - 0.10f * step01(0.02f, -0.15f, q.z)) * step01(LEN + 0.02f, LEN - 0.11f, q.x);      // 后沿也磨下去，涂黑了才看得见
	top -= dip;
	h.worn = sat(seat * 1.35f) * step01(-0.06f, 0.01f, q.y - (SEAT - THICK * 0.72f)) * step01(-0.155f, -0.09f, q.z);
	h.b = q.y - SEAT + 0.030f;
	float wane = 0.012f * gn(V(q.x * 2.3f, 3.5f, 0), 702) + 0.006f * gn(V(q.x * 6.5f, 3.5f, 0), 703);
	float zf = DEEP + wane, zb = -DEEP + 0.010f * gn(V(q.x * 2.0f, 9.5f, 0), 704);
	float mid = 0.5f * (zf + zb), half = 0.5f * (zf - zb), v = (q.z - mid) / half;
	float bot = SEAT - THICK - 0.012f - 0.016f * seat + 0.046f * sqr(v) * std::fabs(v) + 0.004f * gn(V(q.x * 4.0f, 7.5f, q.z * 6.0f), 705);        // 底下鼓着
	float d = smax(q.y - top, bot - q.y, 0.010f);
	float r = mix(0.010f, 0.030f, h.worn);                                                                                    // 前沿：坐过的地方磨得很圆
	d = smax(d, std::fabs(q.z - mid) - half, r);
	float end = std::fabs(q.x) - LEN + (q.x > 0 ? 0.010f : 0.004f) * gn(V(q.z * 9.0f, q.y * 9.0f, q.x > 0 ? 1.5f : 4.5f), 706) + 0.09f * sqr(q.z) * (q.x > 0 ? -1.0f : 1.0f);
	d = smax(d, end, 0.007f);
	d += 0.0016f * chips(V(q.x * 0.5f, q.y, q.z), 0.055f, 707) * (1.0f - h.worn);
	h.d = d > 0.008f ? 0.008f + (d - 0.008f) * 0.65f : (d < -0.008f ? -0.008f + (d + 0.008f) * 0.65f : d);          // 底下的弧陡，远一点就报少些，免得走过头
	return h;
}
struct leg { v3 a, b; float ra, rb; int id; bool twig; };
static const leg LEGS[4] = {
	{V(-0.585f, SEAT - 0.004f, 0.078f), V(-0.665f, -0.06f, 0.150f), 0.0270f, 0.0225f, 21, false}, {V(-0.600f, SEAT - 0.004f, -0.080f), V(-0.660f, -0.06f, -0.158f), 0.0265f, 0.0220f, 22, false},
	{V(0.600f, SEAT - 0.080f, -0.082f), V(0.672f, -0.06f, -0.155f), 0.0268f, 0.0220f, 23, false}, {V(0.556f, SEAT - 0.092f, 0.086f), V(0.660f, -0.06f, 0.150f), 0.0235f, 0.0190f, 24, true}};
static const leg STUB{V(0.602f, SEAT - 0.082f, 0.080f), V(0.678f, -0.06f, 0.150f), 0.0262f, 0.0215f, 25, false};          // 断了的那条，只剩上头一截
static hit leg_(v3 q, const leg& k) {
	hit h; h.id = k.id; h.deep = k.twig ? 0.5f : 0.9f;
	v3 ax = k.b - k.a; float L = len(ax); ax = ax * (1.0f / L);
	v3 e = q - k.a; float t = dot(e, ax);
	v3 x = norm(cross(ax, V(0, 0, 1))), z = cross(ax, x);
	if (k.twig) { float bow = 0.022f * std::sin(3.0f * t / L) + 0.010f * std::sin(9.0f * t / L + 1.0f); e = e - x * bow - z * (0.5f * bow); }
	float a = dot(e, x), b = dot(e, z), r = mix(k.ra, k.rb, sat(t / L));
	h.t = t - L * 0.5f; h.a = a; h.b = b; h.L = L * 0.5f; h.W = r; h.tone = k.twig ? 0.62f : 0.92f;
	float d;
	if (k.twig) {                                                       // 没去皮的树枝：节、皮的竖裂
		float th = std::atan2(b, a);
		r *= 1.0f + 0.10f * gn(V(t * 14.0f, std::cos(th) * 0.8f, std::sin(th) * 0.8f), 711) + 0.30f * bell(t - 0.205f, 0.018f) * step01(-0.3f, 0.6f, std::cos(th - 0.6f));
		d = std::sqrt(a * a + b * b) - r + 0.0022f * step01(0.12f, 0.0f, std::fabs(gn(V(std::cos(th) * 4.0f, std::sin(th) * 4.0f, t * 9.0f), 712)));
		d = std::fmin(d, seg(e, ax * 0.205f, ax * 0.190f + x * 0.050f + z * 0.022f, 0.010f, 0.0085f));
	} else {                                                            // 削出来的八面
		d = -9.0f;
		for (int i = 0; i < 8; i++) { float c = std::cos(i * 0.7853982f + 0.2f * k.id), s = std::sin(i * 0.7853982f + 0.2f * k.id); d = std::fmax(d, a * c + b * s - r * (1.0f + 0.05f * gn(V(t * 5.0f, i * 3.0f, k.id), 713))); }
	}
	h.d = std::fmax(d, -t);
	h.d = std::fmax(h.d, t - L);
	return h;
}
// 前脸那道裂和两颗锔子
static float split_at(v3 q) { return q.y - (SEAT - 0.030f + 0.014f * gn(V(q.x * 5.0f, 0.5f, 0), 721) + 0.004f * gn(V(q.x * 19.0f, 0.5f, 0), 722)); }
static const float DOG[2] = {-0.690f, -0.590f};
static const plank BAR{V(-0.632f, 0.165f, 0.0f), V(0.150f, 0.0165f, 0.0105f), 1.5707963f, 0.03f, 0, 41, false, 0.004f, 0, 0, 1.2f, 0.9f};
static const plank BAR2{V(0.638f, 0.148f, 0.0f), V(0.146f, 0.0160f, 0.0105f), 1.5707963f, -0.02f, 0, 42, false, 0.004f, 0, 0, 1.2f, 0.9f};
static strand wrap(v3 c, v3 ax, float r, int turns, float pitch, int id, float rr, float wide = 0) {        // 一圈一圈缠；wide = 两根并着，左右再宽多少
	ax = norm(ax); v3 x = norm(cross(ax, V(0, 0, 1))), z = cross(ax, x);
	strand k; k.r = rr; k.id = id; k.tone = 1.0f;
	int n = turns * 14;
	for (int i = 0; i <= n; i++) { float a = i / 14.0f * 6.2831853f, t = i / 14.0f * pitch, w = r + rr * 0.72f + 0.0016f * gn(V(a * 0.8f, id, 0), 731); k.q.push_back(c + ax * (t + 0.0020f * gn(V(a * 0.7f, id, 4.5f), 732)) + x * ((w + wide) * std::cos(a)) + z * (w * std::sin(a))); }
	return k.finish();
}
static const v3 TAX = LEGS[3].b - LEGS[3].a;
static const strand BIND = wrap(mix(LEGS[3].a, STUB.a, 0.5f) + TAX * 0.055f, TAX, 0.0275f, 5, 0.0195f, 51, 0.0096f, 0.0240f);
static const strand BKNOT = trefoil(LEGS[3].a + TAX * 0.150f + V(0.020f, 0, 0.044f), V(0.1f, 0.1f, 1), V(0.2f, 1, 0), 0.024f, 0.0096f, 52, 1.0f, 0.6f, 0.8f);
static const strand BTAIL = lay({LEGS[3].a + TAX * 0.180f + V(0.004f, 0, 0.050f), LEGS[3].a + TAX * 0.215f + V(-0.018f, 0, 0.058f), LEGS[3].a + TAX * 0.285f + V(-0.030f, 0, 0.048f), LEGS[3].a + TAX * 0.360f + V(-0.034f, 0, 0.040f)}, 0.0094f, 53, 0.96f, 0.9f);

static void build(v3 p, hit& h) {
	v3 q = local(p);
	hit s = slab_(q);
	if (s.d < 0.05f) {
		// 榫眼：左头两条腿的榫头穿到面上来，楔子劈开；右头的坐塌了，看不见
		float sp = split_at(q), run = step01(-0.42f, -0.58f, q.x), open = 0.0042f * run;
		if (q.z > 0.0f && run > 0) s.d = smax(s.d, -(std::fmax(std::fabs(sp) - open, -(q.z - 0.030f))), 0.0015f);
	}
	put(h, s);
	for (const leg& k : LEGS) {
		if (off_box(q, V(std::fmin(k.a.x, k.b.x) - 0.09f, k.b.y, std::fmin(k.a.z, k.b.z) - 0.07f), V(std::fmax(k.a.x, k.b.x) + 0.09f, k.a.y + 0.02f, std::fmax(k.a.z, k.b.z) + 0.07f)) > sqr(0.06f)) { h.d = std::fmin(h.d, 9.0f); continue; }
		hit g = leg_(q, k);
		if (!k.twig && k.a.x < 0) {
			v3 ax = norm(k.b - k.a), e = q - k.a; v3 x = norm(cross(ax, V(0, 0, 1)));
			g.d = std::fmin(g.d + 0.0f, 9.0f);
			(void)e; (void)x;
		}
		put(h, g);
	}
	if (off_box(q, V(0.55f, 0.26f, 0.03f), V(0.70f, SEAT, 0.16f)) < sqr(0.05f)) {      // 断茬：一丛长刺
		hit g = leg_(q, STUB);
		v3 ax = norm(STUB.b - STUB.a), e = q - STUB.a; float t = dot(e, ax);
		v3 o = e - ax * t;
		g.d = std::fmax(g.d, t - 0.135f - 0.030f * gn(V(o.x * 90.0f, 0.5f, o.z * 90.0f), 741) - 0.7f * o.x);
		put(h, g);
	}
	put(h, board(q, BAR)); put(h, board(q, BAR2));
	for (const strand* k : {&BIND, &BKNOT, &BTAIL}) put(h, rope(q, *k));
	for (int i = 0; i < 2; i++) {                                    // 锔子：一根扁铁，两头打进木头里
		float y = split_at(V(DOG[i], 0, 0)) * -1.0f, zf = DEEP + 0.012f * gn(V(DOG[i] * 2.3f, 3.5f, 0), 702) + 0.006f * gn(V(DOG[i] * 6.5f, 3.5f, 0), 703);
		v3 l = into(q - V(DOG[i], y, zf - 0.002f), 0, 0, i ? 0.20f : -0.12f);
		float d = brick(l, V(0.0070f, 0.0300f, 0.0036f), 0.0020f);
		for (float e : {-1.0f, 1.0f}) d = std::fmin(d, brick(l - V(0, e * 0.0275f, -0.004f), V(0.0072f, 0.0050f, 0.0090f), 0.0022f));
		put(h, iron(d, l, 61 + i, 0.1f));
	}
	// 没人坐的那头长了苔
	if (q.y > SEAT - 0.03f && q.x < 0.15f) {
		float cover = step01(0.40f, 0.95f, 0.75f * step01(-0.02f, -0.62f, q.x) + 0.35f * step01(0.02f, -0.14f, q.z) - 0.35f * step01(0.08f, 0.15f, q.z) + 0.55f * gn(q * V(7, 7, 7), 816) + 0.30f * gn(q * V(21, 21, 21), 817));
		if (cover > 0.02f) put(h, cushion(s.d + 0.0035f - 0.0130f * cover * (0.7f + 0.5f * moss_up(q)), p, 90));
	}
	if (p.y < 0.07f) for (const leg& k : LEGS) {
		v3 f = k.b + (k.a - k.b) * ((0.0f - k.b.y) / (k.a.y - k.b.y));
		float away = std::sqrt(sqr(q.x - f.x) + sqr(q.z - f.z)) - k.rb;
		if (away < 0.12f) put(h, silt(p, away - 0.004f, 0.011f + (k.a.x > 0 ? 0.008f : 0.0f), 0.070f, 95 + k.id));
	}
}
extern "C" void prepare() { cast(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { v3 q = local(p); return 0.55f * step01(0.05f, 0.0f, std::fabs(split_at(q))) * step01(-0.40f, -0.60f, q.x) * step01(0.05f, 0.12f, q.z); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	v3 l = local(p);
	if (q.mat == WOOD && q.id == 5) {
		// 榫头的断面和楔子：左头两个圆
		if (n.y > 0.5f) for (int i = 0; i < 2; i++) {
			v3 a = LEGS[i].a; float r = std::sqrt(sqr(l.x - a.x) + sqr(l.z - a.z));
			c.alb = c.alb * mix(1.0f, 0.22f, bell(r - 0.0265f, 0.0022f));
			if (r < 0.0255f) { c.alb = c.alb * (0.70f + 0.25f * std::sin(r * 1400.0f)); c.alb = c.alb * mix(1.0f, 0.25f, step01(0.0030f, 0.0015f, std::fabs((l.x - a.x) * 0.2f + (l.z - a.z)))); }
		}
		float dx = 9; for (float x : DOG) dx = std::fmin(dx, std::fabs(l.x - x));
		float drip = step01(0.016f, 0.004f, dx + 0.004f * gn(V(l.x * 90.0f, l.y * 4.0f, 0), 823)) * step01(0.0f, 0.10f, l.z) * step01(SEAT - 0.055f, SEAT - 0.065f, l.y);
		c.alb = mix(c.alb, V(0.150f, 0.082f, 0.045f), drip * 0.7f);
	}
}
#include "goods_end.hpp"
