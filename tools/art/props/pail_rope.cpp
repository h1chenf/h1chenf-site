// 绳提木桶：十三片桶板箍成的，两片高出来穿绳。上头那道铁箍松了，滑下来斜挂着，原先箍着的地方留一圈白印；一片桶板断了半截。
#include "core.hpp"
static const box BOX{V(-0.30f, -0.03f, -0.29f), V(0.30f, 0.50f, 0.32f)};
static const float CELL = 0.0030f, LOW = 0.10f;
#include "goods.hpp"

static inline v3 local(v3 p) { return into(p - V(0.0f, -0.014f, 0.0f), 0.0f, 0.035f, -0.045f); }
static const int N = 13;
static const float R0 = 0.142f, R1 = 0.186f, H = 0.335f, TH = 0.0185f;         // 底下半径、口上半径、桶板多高、多厚
static inline float wide_at(float y) { return mix(R0, R1, y / H); }
static float EDGE[N + 1];                                                          // 每片从哪儿到哪儿，宽窄不一
static int stave_of(float th, float* mid, float* half) {
	static bool done = false;
	if (!done) {
		#pragma omp critical(edges)
		if (!done) { float s = 0; for (int i = 0; i <= N; i++) { EDGE[i] = s; s += 0.80f + 0.45f * rnd1(i, 741); } for (int i = 0; i <= N; i++) EDGE[i] *= 6.2831853f / (s - (0.80f + 0.45f * rnd1(N, 741))); done = true; }
	}
	float a = th - 0.20f; while (a < 0) a += 6.2831853f; while (a >= 6.2831853f) a -= 6.2831853f;
	int i = 0; while (i < N - 1 && a >= EDGE[i + 1]) i++;
	*mid = a - 0.5f * (EDGE[i] + EDGE[i + 1]); *half = 0.5f * (EDGE[i + 1] - EDGE[i]);
	return i;
}
static float mid_of(int i) { float m, h; stave_of(0, &m, &h); return 0.5f * (EDGE[i] + EDGE[i + 1]) + 0.20f; }
static int EAR[2] = {-1, -1};
static int ear(int k) {                                                       // 正左、正右那两片是耳朵
	if (EAR[k] < 0) { float m, h; EAR[k] = stave_of(k ? 3.14159265f : 0.0f, &m, &h); }
	return EAR[k];
}
static const int BROKE_AT = 3;                                                // 断了半截的那片

static hit staves(v3 q) {
	hit k; k.id = 1; k.d = 9;
	float rho = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x), m, hf;
	int i = stave_of(th, &m, &hf);
	int e0 = ear(0), e1 = ear(1);
	float best = 9;
	for (int o = -1; o <= 1; o++) {                                          // 挨着的三片都量，缝才干净
		int j = (i + o + N) % N;
		float jm, jh = 0.5f * (EDGE[j + 1] - EDGE[j]);
		jm = o == 0 ? m : (o < 0 ? m + hf + jh : m - hf - jh);
		float R = wide_at(q.y), s = jm * R, w = jh * R - 0.0010f, push = 0.0022f * (rnd1(j, 742) - 0.5f) * 2.0f + 0.0040f * (rnd1(j, 743) - 0.5f) * (q.y / H);
		// 每片外头是弧的，里头近乎平
		float r = rho - R - push, tall = H + 0.010f * (rnd1(j, 744) - 0.5f);
		if (j == e0 || j == e1) tall = H + 0.082f;
		if (j == BROKE_AT) { tall = 0.205f + 0.020f * gn(V(s * 60.0f, 0.5f, r * 60.0f), 745) + 0.55f * s + 0.010f * gn(V(s * 190.0f, 0.5f, r * 120.0f), 746); }
		if (j == (e0 + N - 2) % N) { r -= 0.006f * step01(0.12f, 0.34f, q.y); }                                  // 箍一松，有一片往外张
		float d = smax(std::fabs(s) - w, std::fabs(r + TH * 0.5f) - TH * 0.5f, 0.0045f);
		float top = q.y - tall;
		if (j == e0 || j == e1) top = std::fmax(top, std::sqrt(sqr(s) + sqr(std::fmax(q.y - (H + 0.052f), 0.0f) * 1.15f)) - 0.036f - 9.0f * step01(0, 1, H + 0.030f - q.y));
		d = smax(d, top, j == BROKE_AT ? 0.0008f : 0.0045f);
		d = smax(d, -q.y, 0.004f);
		if (j == e0 || j == e1) { d = smax(d, std::fmax(std::fabs(s) - mix(w, 0.031f, step01(H - 0.012f, H + 0.020f, q.y)), -9.0f), 0.004f); d = smax(d, 0.0165f - std::sqrt(sqr(s) + sqr(q.y - (H + 0.040f))), 0.004f); }
		if (d < best) { best = d; k.id = 11 + j; k.t = q.y - H * 0.5f; k.a = s; k.b = r; k.L = tall * 0.5f; k.W = w; k.d = d; k.tone = 0.92f; k.deep = 0.38f; }
	}
	k.d *= 0.92f;
	return k;
}
struct ring { float y, tall, tx, tz, slack; int id; };
static const ring HOOP[2] = {{0.066f, 0.0125f, 0.0f, 0.0f, 0.0f, 71}, {0.212f, 0.0118f, 0.105f, -0.060f, 0.0030f, 72}};
static float hoop_d(v3 q, const ring& k, float* along) {
	float y = q.y - k.y - k.tx * q.x - k.tz * q.z, rho = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x);
	float R = std::fmax(wide_at(q.y), wide_at(k.y) + k.slack * 0.0f) + 0.0010f + k.slack * (0.6f + 0.6f * std::cos(th - 2.4f)) + 0.0010f * gn(V(std::cos(th) * 3.0f, k.id, std::sin(th) * 3.0f), 751);
	*along = th * R;
	float d = smax(std::fabs(y) - k.tall - 0.0010f * gn(V(th * 6.0f, k.id, 0), 752), std::fabs(rho - R - 0.0022f) - 0.0024f, 0.0018f);
	// 搭头：两层叠着，两颗铆钉
	float lap = wrapped(th - (k.id == 71 ? 1.30f : 1.86f)) * R;
	d = std::fmin(d, smax(std::fmax(std::fabs(y) - k.tall * 0.96f, std::fabs(lap) - 0.034f), std::fabs(rho - R - 0.0062f) - 0.0022f, 0.0018f));
	for (float e : {-0.018f, 0.018f}) d = std::fmin(d, len(V(lap - e, y, (rho - R - 0.0084f) * 1.6f)) - 0.0062f);
	return d;
}
static const v3 EA = V(R1 + 0.022f, H + 0.036f, 0), EB = V(-R1 - 0.022f, H + 0.036f, 0);
// 提绳：穿过两个耳朵，在外头打结，中间软下来搭在桶口前沿
static const strand GRIP = lay({V(0.232f, H + 0.034f, 0.002f), V(0.200f, H + 0.040f, 0.0f), V(0.166f, H + 0.046f, 0.012f), V(0.150f, H + 0.046f, 0.052f), V(0.146f, H + 0.028f, 0.102f), V(0.140f, H - 0.006f, 0.142f), V(0.118f, H - 0.056f, 0.164f), V(0.078f, H - 0.094f, 0.188f), V(0.026f, H - 0.098f, 0.200f), V(-0.024f, H - 0.066f, 0.200f), V(-0.062f, H - 0.018f, 0.192f),
	V(-0.092f, H + 0.018f, 0.158f), V(-0.120f, H + 0.036f, 0.102f), V(-0.148f, H + 0.044f, 0.044f), V(-0.172f, H + 0.042f, 0.008f), V(-0.200f, H + 0.038f, 0.0f), V(-0.232f, H + 0.034f, 0.0f)}, 0.0118f, 41);
static const strand K1 = trefoil(V(0.214f, H + 0.036f, 0.0f), V(1, 0.1f, 0.2f), V(0, 1, 0.2f), 0.0245f, 0.0110f, 42, 1.0f, 0.62f, 0.4f), K2 = trefoil(V(-0.214f, H + 0.036f, 0.0f), V(-1, 0.1f, 0.2f), V(0, 1, -0.1f), 0.0245f, 0.0110f, 43, 1.0f, 0.62f, 1.3f);
static const strand T1 = lay({V(0.220f, H + 0.026f, 0.012f), V(0.227f, H + 0.004f, 0.018f), V(0.224f, H - 0.026f, 0.020f), V(0.214f, H - 0.054f, 0.018f)}, 0.0110f, 44, 0.95f, 1.0f), T2 = lay({V(-0.220f, H + 0.026f, 0.012f), V(-0.230f, H + 0.010f, 0.020f), V(-0.230f, H - 0.012f, 0.022f)}, 0.0110f, 45, 0.95f, 1.0f);

static void build(v3 p, hit& h) {
	v3 q = local(p);
	float out = std::sqrt(q.x * q.x + q.z * q.z);
	if (out < 0.27f && q.y < 0.50f) {
		hit s = staves(q);
		// 桶底
		hit b; b.id = 31; b.t = q.x; b.a = q.z - 0.02f; b.b = q.y; b.L = 0.15f; b.W = 0.05f; b.d = smax(out - wide_at(0.03f) + 0.006f, std::fabs(q.y - 0.028f) - 0.010f, 0.002f);
		// 耳朵上磨出来的绳槽
		float g = rope_far(q, GRIP);
		if (g < 0.02f) { hit r = rope(q, GRIP); s.d = smax(s.d, -(r.d - 0.0015f), 0.005f); s.worn = 0.8f * bell(std::fmax(r.d, 0.0f), 0.010f); }
		put(h, s); put(h, b);
		hit w; w.mat = WATER; w.id = 9; w.d = std::fmax(std::fmax(p.y - 0.154f, 0.024f - q.y), out - wide_at(q.y) + 0.012f); put(h, w);          // 一直满到底：只画一层皮，底下就白白多出一肚子看不见的面
		for (const ring& k : HOOP) { float al; float d = hoop_d(q, k, &al); put(h, iron(d, V(al, q.y, out), k.id, 0.10f)); }
	} else h.d = std::fmin(h.d, std::fmax(std::fmax(out - 0.21f, q.y - 0.44f), 0.03f));
	for (const strand* k : {&GRIP, &K1, &K2, &T1, &T2}) put(h, rope(q, *k));
	float away = std::sqrt(p.x * p.x + p.z * p.z) - R0;
	if (p.y < 0.07f && away < 0.14f && away > -0.06f) put(h, silt(p, away - 0.002f, 0.017f, 0.090f, 95));
}
extern "C" void prepare() { ear(0); ear(1); cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { v3 q = local(p); return 0.8f * step01(0.17f, 0.13f, q.y + 0.03f * gn(V(q.x * 9.0f, 0, q.z * 9.0f), 761)) * step01(0.0f, 0.5f, 0.5f + gn(V(q.x * 30.0f, q.y * 3.0f, q.z * 30.0f), 762)); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n;
	if (q.mat != WOOD) return;
	v3 l = local(p);
	if (q.id > 30) { c.alb = c.alb * 0.5f; return; }
	if (q.b < -TH * 0.55f) { c.alb = c.alb * 0.45f; c.damp = 0.8f; return; }                      // 桶里头常年泡着，黑
	// 上头那道箍原先在的地方：一圈没晒过的，边上两道锈
	float y = l.y - 0.262f - 0.0015f * gn(V(l.x * 20.0f, 0, l.z * 20.0f), 763), in = step01(0.0135f, 0.0115f, std::fabs(y));
	c.alb = mix(c.alb, V(0.50f, 0.455f, 0.375f) * (0.82f + 0.35f * gn(V(q.a * 140.0f, q.t * 9.0f, q.id), 764)), 0.62f * in);
	c.alb = mix(c.alb, V(0.105f, 0.058f, 0.034f), 0.75f * bell(std::fabs(y) - 0.0125f, 0.0030f) * step01(-0.3f, 0.2f, gn(p * 30.0f, 765)));
	// 铁箍底下拖下来的锈
	for (const ring& k : HOOP) {
		float d = k.y - k.tall + k.tx * l.x + k.tz * l.z - l.y;
		if (d > -0.004f && d < 0.11f) c.alb = mix(c.alb, V(0.130f, 0.072f, 0.042f), 0.65f * sat(0.25f + 1.6f * gn(V(l.x * 46.0f, l.y * 2.5f, l.z * 46.0f), 766)) * step01(0.11f, 0.0f, d));
	}
}
#include "goods_end.hpp"
