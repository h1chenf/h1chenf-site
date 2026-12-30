// 满缸：接檐水的大陶缸。缸自己歪着，水是平的，刚好从缺了口的那边往外淌。
// 裂过一道，从缺口往下，四颗铁锔子拉着。肩上有釉，淌到半腰停住，下半截是素的。
#include "core.hpp"
static const box BOX{V(-0.54f, -0.03f, -0.52f), V(0.54f, 0.89f, 0.56f)};
static const float CELL = 0.0048f, LOW = 0.20f;
#include "goods.hpp"

static const v3 LEAN = V(-0.045f, 0.0f, 0.060f);                 // 往左前方歪
static inline v3 local(v3 p) { v3 q = p - V(0.01f, -0.055f, 0.0f); return into(q, 0.0f, LEAN.z, -LEAN.x); }
static const float WATERY = 0.716f;                                // 水面多高（世界里的）：刚漫过缺口的底

static outline turned() {                                         // 半边剖面：x 是离轴心多远，y 是高
	const v3 k[] = {V(0, 0, 0), V(0.150f, 0.000f, 0), V(0.176f, 0.012f, 0), V(0.206f, 0.090f, 0), V(0.258f, 0.210f, 0), V(0.316f, 0.340f, 0), V(0.360f, 0.450f, 0), V(0.379f, 0.535f, 0), V(0.372f, 0.612f, 0), V(0.334f, 0.690f, 0), V(0.286f, 0.744f, 0), V(0.268f, 0.772f, 0),
		V(0.276f, 0.788f, 0), V(0.297f, 0.798f, 0), V(0.305f, 0.816f, 0), V(0.299f, 0.836f, 0), V(0.280f, 0.846f, 0), V(0.262f, 0.840f, 0), V(0.252f, 0.822f, 0), V(0.250f, 0.795f, 0), V(0.262f, 0.765f, 0), V(0.300f, 0.715f, 0), V(0.300f, 0.690f, 0), V(0.0f, 0.690f, 0)};
	const int n = sizeof k / sizeof k[0];
	outline o;
	for (int i = 0; i < n - 1; i++) {
		bool line = i == 0 || i >= n - 3;
		for (int j = 0; j < (line ? 1 : 4); j++) o.q.push_back(line ? k[i] : bend(k[std::max(i - 1, 1)], k[i], k[i + 1], k[std::min(i + 2, n - 2)], j / 4.0f));
	}
	o.q.push_back(k[n - 1]);
	return o;
}
static const outline SIDE = turned();
static const float CHIP = 2.02f;                                  // 缺口朝哪边（弧度，0 = 右，1.57 = 朝镜头）
static inline float turn_of(v3 q) { return std::atan2(q.z, q.x); }
static inline float wrapa(float a) { while (a > 3.14159265f) a -= 6.2831853f; while (a < -3.14159265f) a += 6.2831853f; return a; }
// 裂缝走到哪儿：给高度，答朝哪边
static inline float crack_at(float y) { return CHIP - 0.115f + 0.10f * gn(V(y * 5.0f, 0.5f, 0), 741) + 0.045f * gn(V(y * 17.0f, 0.5f, 0), 742) + 0.012f * gn(V(y * 60.0f, 0.5f, 0), 743) + 0.10f * (0.80f - y); }
static const float PINY[4] = {0.695f, 0.602f, 0.502f, 0.405f}, PINR[4] = {0.10f, -0.16f, 0.07f, -0.10f};

static inline float wobble(float c, float s, float y) { return 0.0075f * gn(V(c * 1.1f, y * 2.0f, s * 1.1f), 751) + 0.0035f * gn(V(c * 2.6f, y * 7.0f, s * 2.6f), 752); }
static float shell(v3 q, float* rho_ = nullptr) {
	float th = turn_of(q), rho = std::sqrt(q.x * q.x + q.z * q.z), c = std::cos(th), s = std::sin(th);
	// 手盘的，不圆：左右前后各鼓一点，一圈一圈粗细不匀
	float wob = wobble(c, s, q.y);
	float lip = step01(0.77f, 0.80f, q.y);
	float dy = 0.0050f * lip * gn(V(c * 1.6f, 4.5f, s * 1.6f), 753);
	if (rho_) *rho_ = rho;
	return SIDE.at(rho - wob * step01(0.0f, 0.10f, rho), q.y - dy);
}
static void build(v3 p, hit& h) {
	v3 q = local(p);
	float out = std::sqrt(q.x * q.x + q.z * q.z);
	float quick = std::fmax(out - 0.40f, q.y - 0.86f);
	if (quick > 0.05f) { h.d = quick; h.mat = CLAY; }
	else {
		hit k; k.mat = CLAY; k.id = 1; k.t = turn_of(q); k.a = q.y;
		k.d = shell(q);
		float th = turn_of(q), off = wrapa(th - CHIP) * out;
		if (q.y > 0.70f) {                                              // 缺口：磕掉的一块，断面朝里斜，一片一片的
			// 底是斜着断的，两头高低不一样；右头断得陡，左头一级一级往上
			float bite = std::fmax(std::fabs(off + 0.012f) - 0.150f - 0.030f * (off > 0 ? 1.0f : -0.4f), (0.786f + 0.10f * off * (off < 0 ? -1.0f : 0.35f) + 0.022f * step01(0.055f, 0.075f, off) + 0.010f * gn(V(off * 26.0f, 0.5f, 0), 754) - q.y) * 1.0f);
			bite = smax(bite, 0.55f * (std::fabs(off) - 0.115f) + 0.80f * (0.800f - q.y), 0.010f) + 0.006f * chips(V(q.x, q.y * 0.6f, q.z), 0.075f, 744) + 0.0045f * gn(q * 42.0f, 745) + 0.0030f * gn(q * 105.0f, 755);
			k.d = smax(k.d, -bite, 0.0025f);
			float small = std::sqrt(sqr(wrapa(th - 0.55f) * out / 0.024f) + sqr((q.y - 0.856f) / 0.022f)) - 1.0f;      // 另外一处小的
			k.d = smax(k.d, -(small * 0.018f + 0.005f * chips(q, 0.014f, 746)), 0.002f);
		}
		if (q.y > 0.30f && q.y < 0.86f) {                              // 裂缝
			float cr = std::fabs(wrapa(th - crack_at(q.y)) * out), open = 0.0021f * step01(0.32f, 0.46f, q.y) * mix(0.7f, 1.35f, step01(0.55f, 0.80f, q.y));
			if (std::fabs(k.d) < 0.03f) k.d = smax(k.d, open - cr - 0.0f + 0.0f * k.d, 0.0008f) < 0 ? k.d : std::fmax(k.d, std::fmin(open - cr, 0.006f + k.d * 0.0f));
			for (int i = 0; i < 4; i++) {                                   // 锔子
				float s = wrapa(th - crack_at(PINY[i])) * out, y = q.y - PINY[i];
				if (std::fabs(s) > 0.06f || std::fabs(y) > 0.06f) continue;
				float cc = std::cos(PINR[i]), ss = std::sin(PINR[i]), a = cc * s + ss * y, b = -ss * s + cc * y, sh = shell(q);
				float d = smax(std::fmax(std::fabs(a) - 0.0270f, std::fabs(b) - 0.0062f * (1.0f - 0.25f * sqr(a / 0.027f))), std::fabs(sh - 0.0022f) - 0.0026f, 0.0022f);
				for (float e : {-1.0f, 1.0f}) d = smin(d, len(V(a - e * 0.0250f, b, (sh - 0.0010f) * 1.2f)) - 0.0066f, 0.003f);
				put(h, iron(d, V(a, b, sh), 60 + i, 0.15f));
			}
		}
		put(h, k);
		// 水
		float rho = std::sqrt(sqr(q.x) + sqr(q.z));
		hit w; w.mat = WATER; w.id = 9; w.d = std::fmax(p.y - WATERY, std::fmax(rho - (q.y < 0.744f ? std::fmin(0.281f + 0.86f * (0.744f - q.y), 0.312f) : 0.281f - 0.017f * step01(0.744f, 0.772f, q.y)) - (rho > 0.2f ? wobble(q.x / rho, q.z / rho, q.y) : 0.0f), 0.66f - q.y)); put(h, w);          // 边藏在缸壁当中：宽了会从脖子上戳出来
	}
	float away = std::sqrt(sqr(p.x + 0.0f) + sqr(p.z)) - 0.190f;
	if (p.y < 0.11f && away < 0.24f) put(h, silt(p, away - 0.004f, 0.042f + 0.016f * step01(0.10f, -0.25f, p.x), 0.140f, 95));
}
extern "C" void prepare() { cast(1.6f, false); }
// ==== 往下只管细处和颜色 ====
// 从缺口往下淌的那一道：越往下越宽，边上一缕一缕
static float spill(v3 p) {
	v3 q = local(p);
	float th = turn_of(q), out = std::sqrt(q.x * q.x + q.z * q.z), fall = sat((0.80f - q.y) / 0.78f);
	float off = wrapa(th - CHIP + 0.02f - 0.05f * fall) * out + 0.018f * gn(V(q.y * 3.0f, 1.5f, 0), 747), w = mix(0.105f, 0.150f, std::pow(fall, 0.7f)) * (1.0f + 0.30f * gn(V(q.y * 6.0f, 6.5f, 0), 748));
	return step01(1.10f, 0.55f, std::fabs(off) / w + 0.30f * gn(V(off * 60.0f, q.y * 2.2f, 0), 749) + 0.16f * gn(V(off * 150.0f, q.y * 5.0f, 0), 750)) * step01(0.88f, 0.83f, q.y);
}
static float soak(v3 p) { return spill(p); }
// 釉停在哪儿：几道长的往下拖，头是圆的，一道粗一道细
static float glaze_at(float th) {
	float cc = std::cos(th), ss = std::sin(th), y = 0.478f + 0.034f * gn(V(cc * 1.6f, 0.5f, ss * 1.6f), 761) + 0.008f * gn(V(cc * 6.0f, 3.5f, ss * 6.0f), 762), low = y;
	for (int n : {11, 23}) {
		float u = (th + 3.14159265f) / 6.2831853f * n; int i = (int)std::floor(u);
		for (int j = i - 1; j <= i + 1; j++) {
			int k = ((j % n) + n) % n + n * 100;
			if (rnd1(k, 763) < 0.34f) continue;
			float run = (n == 11 ? 0.030f + 0.170f * sqr(rnd1(k, 766)) : 0.010f + 0.060f * sqr(rnd1(k, 766)));
			float w = (n == 11 ? 0.075f + 0.060f * rnd1(k, 764) : 0.13f + 0.12f * rnd1(k, 764)), x = std::fabs(u - (j + 0.5f + 0.6f * (rnd1(k, 765) - 0.5f))) / w;
			// 头上是个圆珠，往上收成细腰，到釉边又撇开
			float drop = x < 1 ? run * (1.0f - 0.22f * (1.0f - std::sqrt(1 - x * x))) : run * 0.55f * std::exp(-(x - 1.0f) * 2.6f);
			low = std::fmin(low, y - drop * (x < 1 ? 1.0f : 0.55f));
		}
	}
	return low;
}
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat != CLAY) return;
	v3 l = local(p);
	float th = turn_of(l), cc = std::cos(th), ss = std::sin(th), wet = spill(p);
	// 釉：肩上一层，淌到半腰，一条一条长短不齐
	float edge = glaze_at(th), g = step01(edge - 0.003f, edge + 0.004f, l.y), rim = bell(l.y - edge - 0.008f, 0.007f);
	// 釉磕掉了露出素胎：口沿、肩上最鼓的地方
	float bare = step01(0.10f, 0.16f, gn(p * 27.0f, 764) + 0.45f * gn(p * 80.0f, 765) - 0.46f + 0.46f * bell(l.y - 0.838f, 0.016f) + 0.12f * bell(l.y - 0.545f, 0.05f));
	float broke = step01(0.09f, 0.07f, std::fabs(wrapa(th - CHIP)) * 0.13f) * step01(0.768f, 0.780f, l.y) * step01(-0.35f, 0.15f, n.y - 0.1f) * step01(0.0025f, 0.006f, -shell(l));       // 断口：新茬，颜色浅，糙
	g *= 1.0f - std::fmax(bare, broke);
	float mott = 1.0f + 0.35f * gn(p * V(16, 7, 16), 766) + 0.20f * gn(p * V(60, 26, 60), 767);
	v3 gl = V(0.098f, 0.092f, 0.077f) * mott * (1.0f - 0.45f * rim);
	c.alb = mix(c.alb, gl * mix(1.0f, 0.62f, wet), g);
	// 釉老了：起了一层雾，一片糙一片还剩点亮，细麻点到处都是
	c.rough = mix(c.rough, mix(0.86f, 0.46f, wet) + 0.12f * gn(p * 11.0f, 773) + 0.10f * gn(p * 60.0f, 768), g);
	c.damp = mix(c.damp, mix(0.02f, 0.32f, wet), g);
	// 肩上磕掉釉的小点：茬口早让泥水染黑了，迎着光别一片一片反白
	{ float chip = bare * step01(edge - 0.003f, edge + 0.004f, l.y) * (1.0f - broke); c.alb = c.alb * mix(1.0f, 0.42f, chip); c.rough = mix(c.rough, 0.94f, chip); c.damp = mix(c.damp, 0.02f, chip); }
	if (broke > 0.01f) { c.alb = mix(c.alb, V(0.33f, 0.30f, 0.26f) * (0.9f + 0.3f * gn(p * 90.0f, 769)) * mix(1.0f, 0.55f, wet), broke); c.rough = mix(c.rough, 0.90f, broke); }
	// 下半截素胎：窑火熏的一块深一块浅，水碱一道横线
	c.alb = c.alb * mix(1.0f, 0.80f + 0.38f * step01(-0.25f, 0.30f, gn(V(cc * 1.3f, l.y * 2.4f, ss * 1.3f), 770)), 1.0f - g);
	float line = bell(l.y - 0.175f - 0.012f * gn(V(cc * 3.0f, 0, ss * 3.0f), 771), 0.010f) * (0.5f + 0.5f * gn(p * 50.0f, 772));
	c.alb = mix(c.alb, V(0.46f, 0.45f, 0.42f), 0.45f * sat(line) * (1.0f - g) * (1.0f - wet));
	// 裂缝里渗出来的一圈深色
	float cr = std::fabs(wrapa(th - crack_at(l.y)) * std::sqrt(l.x * l.x + l.z * l.z));
	c.alb = c.alb * mix(1.0f, 0.45f, bell(cr, 0.007f + 0.004f * gn(p * 30.0f, 773)) * step01(0.33f, 0.40f, l.y));
}
#include "goods_end.hpp"
