// 陷住的板车：近处那只轮子陷到轴，车把翘起来。箱子和倒扣的凳子还绑在上头，来的人没有再推它。
#include "core.hpp"
static const box BOX{V(-1.36f, -0.04f, -0.76f), V(0.94f, 1.30f, 0.84f)};
static const float CELL = 0.0060f, LOW = 0.26f;
#include "goods.hpp"

static const float WR = 0.400f, AXLE = 0.255f, SIDE = 0.470f, YAW = 0.20f, PITCH = 0.174f, ROLL = -0.323f;      // 轮子半径、轴离地多高、轮子离正中多远；车往镜头这边歪，车把朝上翘
static inline v3 local(v3 p) { return into(p - V(0.04f, AXLE, 0), YAW, PITCH, ROLL) + V(0, WR, 0); }
static inline v3 world(v3 q) {
	q = q - V(0, WR, 0);
	float c = std::cos(ROLL), s = std::sin(ROLL); q = V(c * q.x - s * q.y, s * q.x + c * q.y, q.z);
	c = std::cos(PITCH); s = std::sin(PITCH); q = V(q.x, c * q.y - s * q.z, s * q.y + c * q.z);
	return roty(q, -YAW) + V(0.04f, AXLE, 0);
}
// 一根圆的或带棱的木条，从 a 到 b：粗细从 ra 到 rb，flat 小于 1 是压扁的
static hit stick(v3 q, v3 a, v3 b, float ra, float rb, int id, float tone = 1.0f, float rag_a = 0.0f, float rag_b = 0.0f) {
	hit h; h.id = id; h.tone = tone; h.deep = 0.32f;
	v3 ab = b - a, u = norm(ab), e = q - a; float L = len(ab), t = dot(e, u);
	v3 o = e - u * t; float r = len(o), rad = mix(ra, rb, sat(t / L));
	h.L = L * 0.5f; h.W = ra; h.t = t - h.L;
	if (r > rad + 0.06f || t < -0.06f || t > L + 0.06f) { h.d = std::fmax(r - rad, std::fmax(-t, t - L)) - 0.012f; return h; }
	v3 x = norm(cross(u, std::fabs(u.y) < 0.8f ? V(0, 1, 0) : V(1, 0, 0))), y = cross(x, u);
	h.a = dot(o, x); h.b = dot(o, y);
	float s = id * 3.3f, hew = 0.10f * ra * std::cos(5.0f * std::atan2(h.b, h.a) + s) + 0.10f * ra * gn(V(t * 9.0f, s, h.a * 40.0f), 731);        // 斧子削的，不是车出来的圆
	h.d = smax(r - rad + hew, std::fmax(-t - rag_a * (0.5f + gn(V(h.a * 90.0f, s, h.b * 90.0f), 732)), t - L + rag_b * (0.5f + gn(V(h.a * 90.0f, s + 4, h.b * 90.0f), 733))), rag_a + rag_b > 0 ? 0.0012f : 0.005f) * 0.9f;
	return h;
}

struct wheel { float z, spin; int id, broke; };
static const wheel WH[2] = {{SIDE, 0.17f, 100, 3}, {-SIDE, 0.95f, 130, 4}};
static const float STEP = 0.62831853f;                                 // 十根辐条
static void roll_on(v3 q, const wheel& w, hit& h) {
	float x = q.x, y = q.y - WR, rho = std::sqrt(x * x + y * y), z = q.z - w.z;
	float far = std::fmax(rho - 0.412f, std::fabs(z) - 0.150f);
	if (far > 0.05f) { h.d = std::fmin(h.d, far - 0.005f); return; }
	float th = std::atan2(y, x) - w.spin; if (th < 0) th += 6.2831853f; if (th < 0) th += 6.2831853f;
	z -= 0.0050f * std::sin(th * 2.0f + w.id);                                        // 走久了，轮子不平了
	{   // 轮圈：五块弯木头拼的
		const float A = 1.25663706f; int i = (int)std::floor(th / A) % 5; float m = th - (i + 0.5f) * A, gap = (0.5f * A - std::fabs(m)) * rho;
		hit k; k.id = w.id + 1 + i; k.t = m * rho; k.a = rho - 0.361f; k.b = z; k.L = 0.24f; k.W = 0.031f; k.tone = 0.95f; k.deep = 0.55f;
		float in = 0.0305f + 0.0040f * std::cos(10.0f * th) + 0.0020f * gn(V(m * 6.0f, k.id, 0), 734);
		v3 e = V(std::fmax(std::fabs(k.a) - in + 0.007f, 0.0f), std::fmax(std::fabs(z) - 0.0215f + 0.007f, 0.0f), 0);
		k.d = std::sqrt(e.x * e.x + e.y * e.y) - 0.007f + 0.0016f * gn(V(m * 14.0f, k.id, z * 40.0f), 735);
		k.d = smax(k.d, (i == 1 ? 0.0032f : 0.0009f) - gap, 0.002f); put(h, k);
	}
	{   // 铁箍：滚磨过，有一段翘起来
		float lift = w.id == 100 ? 0.012f * bell(wrapped(th - 2.55f), 0.16f) : 0.0f;
		put(h, iron(smax(std::fabs(rho - 0.3968f - lift) - 0.0046f - 0.0008f * gn(V(th * 9.0f, w.id, z * 30.0f), 736), std::fabs(z) - 0.0235f, 0.0022f), V(th * 0.40f, z, rho), w.id + 7, 0.25f));
	}
	{   // 辐条
		int k0 = (int)std::floor(th / STEP + 0.5f), k = k0 % 10; float a = th - k0 * STEP - 0.05f * (rnd1(w.id + k, 737) - 0.5f), px = rho * std::cos(a), py = rho * std::sin(a), u = sat((px - 0.05f) / 0.29f);
		hit s; s.id = w.id + 11 + k; s.t = px - 0.19f; s.a = py; s.b = z; s.L = 0.15f; s.W = 0.019f; s.deep = 0.45f; s.tone = 0.90f + 0.2f * rnd1(w.id + k, 738);
		float hw = mix(0.0205f, 0.0150f, u) + 0.0012f * gn(V(px * 20.0f, s.id, 0), 739), ht = mix(0.0165f, 0.0125f, u), r = 0.0075f;
		v3 e = V(std::fmax(std::fabs(py) - hw + r, 0.0f), std::fmax(std::fabs(z) - ht + r, 0.0f), 0);
		s.d = std::sqrt(e.x * e.x + e.y * e.y) + std::fmin(std::fmax(std::fabs(py) - hw + r, std::fabs(z) - ht + r), 0.0f) - r;
		s.d = std::fmax(s.d, px - 0.342f);
		if (k == w.broke) s.d = smax(s.d, px - 0.188f - 0.030f * gn(V(py * 110.0f, w.id, z * 110.0f), 740) - 1.1f * py, 0.0008f);      // 断了一根
		if (k == (w.broke + 1) % 10 && w.id == 130) s.d = 9.0f;                              // 那一根干脆没了
		if (px > 0.02f) put(h, s);
	}
	{   // 轮毂
		float R = 0.055f + 0.013f * bell(z, 0.045f) - 0.008f * step01(0.05f, 0.10f, std::fabs(z)) + 0.0010f * gn(V(x * 30.0f, y * 30.0f, z * 8.0f), 741);
		hit k; k.id = w.id + 8; k.t = z; k.a = x; k.b = y; k.L = 0.095f; k.W = 0.06f; k.deep = 0.5f; k.tone = 0.7f; k.d = smax(rho - R, std::fabs(z) - 0.095f, 0.006f); put(h, k);
		for (float zz : {-0.074f, 0.074f}) put(h, iron(smax(std::fabs(rho - 0.0535f) - 0.0052f, std::fabs(z - zz) - 0.0095f, 0.002f), V(th * 0.06f, z, rho), w.id + 9, 0.1f));
		float o = w.z > 0 ? 1.0f : -1.0f;
		hit x_; x_.id = w.id + 10; x_.t = z; x_.a = x; x_.b = y; x_.L = 0.13f; x_.W = 0.02f; x_.tone = 0.5f; x_.d = smax(rho - 0.0215f, std::fabs(z - o * 0.02f) - 0.112f, 0.005f); put(h, x_);
		put(h, iron(seg(V(x, y, z), V(-0.010f, -0.046f, o * 0.112f), V(0.012f, 0.050f, o * 0.112f), 0.0062f, 0.0068f), V(x, y, z), w.id + 22, 0.0f));      // 插住轮子的铁销
	}
}
// 两根大梁：一头是车把，手握的地方磨细了
static hit beam(v3 q, float s) {
	hit h; h.id = s > 0 ? 1 : 2; h.L = 0.96f; h.W = 0.034f; h.tone = 1.0f; h.deep = 0.8f;
	float x = q.x, k = step01(-0.76f, -1.00f, x), zc = s * (0.306f - 0.045f * step01(-0.62f, -1.20f, x)), yc = 0.478f + 0.034f * step01(-0.55f, -1.20f, x) + 0.004f * gn(V(x * 2.2f, s, 0), 742);
	h.t = x + 0.31f; h.a = q.y - yc; h.b = q.z - zc;
	float tip = s > 0 ? -1.262f : -1.236f, hy = mix(0.0345f, 0.0195f, k) + 0.0040f * bell(x - tip, 0.03f), hz = mix(0.0275f, 0.0185f, k) + 0.0035f * bell(x - tip, 0.03f), r = mix(0.009f, 0.0170f, k);
	float ey = std::fabs(h.a) - hy + r, ez = std::fabs(h.b) - hz + r;
	h.d = std::sqrt(sqr(std::fmax(ey, 0.0f)) + sqr(std::fmax(ez, 0.0f))) + std::fmin(std::fmax(ey, ez), 0.0f) - r;
	h.d = smax(h.d + 0.0018f * gn(V(x * 7.0f, s, h.a * 30.0f), 743), std::fmax(tip - x, x - 0.655f), 0.007f);
	h.worn = step01(-1.02f, -1.09f, x) * step01(tip - 0.02f, tip + 0.03f, x);
	return h;
}
static const float DECK = 0.5250f;                                      // 车板上头那面
static const plank BED[] = {
	{V(-0.010f, DECK - 0.0115f, 0.262f), V(0.610f, 0.0115f, 0.0555f), 0.0f, 0.0f, 0.004f, 31}, {V(0.004f, DECK - 0.0110f, 0.145f), V(0.628f, 0.0115f, 0.0580f), 0.006f, 0.0f, -0.002f, 32}, {V(-0.020f, DECK - 0.0110f, 0.026f), V(0.606f, 0.0115f, 0.0570f), -0.004f, 0.0f, 0.0f, 33},
	{V(0.012f, DECK - 0.0115f, -0.098f), V(0.632f, 0.0115f, 0.0600f), 0.004f, 0.0f, 0.003f, 34}, {V(-0.004f, DECK - 0.0110f, -0.232f), V(0.616f, 0.0115f, 0.0640f), 0.0f, 0.0f, 0.0f, 35}};
static const plank UNDER[] = {
	{V(0.0f, WR + 0.006f, 0.0f), V(0.385f, 0.038f, 0.042f), 1.5708f, 0.0f, 0.0f, 41, true, 0.007f}, {V(-0.565f, 0.482f, 0.0f), V(0.345f, 0.0200f, 0.0250f), 1.5708f, 0.0f, 0.0f, 42}, {V(0.565f, 0.482f, 0.0f), V(0.345f, 0.0200f, 0.0250f), 1.5708f, 0.0f, 0.0f, 43},
	{V(0.628f, 0.596f, 0.0f), V(0.330f, 0.060f, 0.0110f), 1.5708f, 0.0f, 0.0f, 44, false, 0.005f}};
static const plank POST[] = {{V(0.606f, 0.624f, 0.302f), V(0.150f, 0.0165f, 0.0200f), 0.0f, 0.05f, 1.545f, 45, true, 0.005f}, {V(0.606f, 0.616f, -0.302f), V(0.142f, 0.0165f, 0.0200f), 0.0f, -0.06f, 1.60f, 46, true, 0.005f}};

// 条板箱：缝里看得见里头叠着的衣裳；盖板少了一条
static const v3 CR = V(0.330f, 0.142f, 0.222f), CC = V(0.262f, DECK + 0.144f, 0.004f);
static inline v3 in_crate(v3 q) { return into(q - CC, 0.045f, 0.0f, 0.012f); }
static void crate(v3 q, hit& h) {
	v3 c = in_crate(q);
	float far = brick(c, CR + V(0.03f, 0.03f, 0.03f), 0.0f);
	if (far > 0.06f) { h.d = std::fmin(h.d, far); return; }
	for (int i = 0; i < 4; i++) { float sx = i & 1 ? 1.0f : -1.0f, sz = i & 2 ? 1.0f : -1.0f; put(h, board(c, plank{V(sx * (CR.x - 0.022f), 0, sz * (CR.z - 0.022f)), V(CR.y, 0.0200f, 0.0200f), 0.0f, 0.0f, 1.5708f, 51 + i, true, 0.004f})); }
	for (int s = 0; s < 2; s++) for (int i = 0; i < 3; i++) {
		float y = -0.094f + 0.094f * i, k = s ? 1.0f : -1.0f; int n = 55 + s * 3 + i;
		put(h, board(c, plank{V(0.004f * (i - 1), y, k * (CR.z + 0.0085f)), V(CR.x + 0.004f, 0.0355f, 0.0085f), 0.0f, 0.0f, 0.012f * (rnd1(n, 744) - 0.5f), n, false, 0.0035f}));
		put(h, board(c, plank{V(k * (CR.x + 0.0085f), y + 0.004f, 0), V(CR.z + 0.016f, 0.0355f, 0.0085f), 1.5708f, 0.0f, 0.014f * (rnd1(n, 745) - 0.5f), n + 6, false, 0.0035f}));
		for (float x : {-CR.x + 0.022f, CR.x - 0.022f}) put(h, nail(c, V(x, y + 0.010f * (rnd1(n, 746) - 0.5f), k * (CR.z + 0.0172f)), V(0, 0, k), 0.0058f, 600 + n));
	}
	const float LZ[4] = {-0.178f, -0.066f, 0.050f, 0.186f};
	for (int i = 0; i < 4; i++) if (i != 2) put(h, board(c, plank{V(0.0f, CR.y + 0.0095f, LZ[i]), V(CR.x + 0.012f, 0.0095f, 0.050f), i == 3 ? 0.03f : 0.0f, 0.0f, 0.0f, 71 + i, true, 0.0035f}));
	hit f; f.mat = CLOTH; f.id = 80; f.t = c.x; f.a = c.y * 3.0f + c.z; f.tone = 0.62f;                      // 衣裳：一层一层叠的
	float y = c.y / 0.036f + 0.35f * gn(V(c.x * 5.0f, 0.5f, c.z * 5.0f), 747), fold = std::fabs(y - std::floor(y) - 0.5f);
	f.d = (brick(c, V(CR.x - 0.022f, CR.y - 0.012f, CR.z - 0.012f), 0.02f) + 0.014f * sqr(fold * 2.0f) + 0.010f * gn(c * 9.0f, 748)) * 0.6f; put(h, f);
}
// 倒扣的方凳：四条腿朝天，有一条短一截
static const v3 ST = V(0.150f, DECK + 0.144f + 0.142f + 0.0190f + 0.0135f, 0.012f);
static inline v3 in_stool(v3 q) { return into(q - ST, -0.22f, 0.0f, 0.030f); }
static v3 leg_at(int i, float t) { float sx = i & 1 ? 1.0f : -1.0f, sz = i & 2 ? 1.0f : -1.0f; return V(sx * mix(0.118f, 0.152f, t), 0.010f + 0.350f * t, sz * mix(0.090f, 0.120f, t)); }
static void stool(v3 q, hit& h) {
	v3 c = in_stool(q);
	float far = brick(c - V(0, 0.18f, 0), V(0.19f, 0.215f, 0.155f), 0.0f);
	if (far > 0.05f) { h.d = std::fmin(h.d, far); return; }
	put(h, board(c, plank{V(0, 0, 0), V(0.172f, 0.0145f, 0.136f), 0.0f, 0.0f, 0.0f, 81, true, 0.006f, 0.0f, 0.003f}));
	for (int i = 0; i < 4; i++) { bool sn = i == 1; put(h, stick(c, leg_at(i, 0), leg_at(i, sn ? 0.70f : 1.0f), 0.0165f, 0.0130f, 82 + i, 1.0f, 0.0f, sn ? 0.05f : 0.0f)); }
	put(h, stick(c, leg_at(0, 0.60f), leg_at(1, 0.60f), 0.0100f, 0.0100f, 86)); put(h, stick(c, leg_at(2, 0.64f), leg_at(3, 0.64f), 0.0100f, 0.0100f, 87));
	put(h, stick(c, leg_at(0, 0.44f), leg_at(2, 0.44f), 0.0100f, 0.0100f, 88)); put(h, stick(c, leg_at(1, 0.44f), leg_at(3, 0.44f), 0.0100f, 0.0100f, 89));
}
// 绳：两道横着勒过箱子，从大梁底下兜过去；一道从后挡板拉到前横梁
static const float TOPY = DECK + 0.144f + 0.142f + 0.0190f;
static const strand RA = route({V(0.060f, 0.432f, 0.343f), V(0.066f, TOPY + 0.006f, 0.252f), V(0.074f, TOPY + 0.034f, 0.140f), V(0.082f, TOPY + 0.034f, -0.118f), V(0.080f, TOPY + 0.006f, -0.244f), V(0.074f, 0.432f, -0.343f)}, 0.020f, 0.0092f, 201, true, 0.003f, 1.35f);
static const strand RB = route({V(0.452f, 0.432f, 0.343f), V(0.440f, TOPY + 0.006f, 0.252f), V(0.446f, TOPY + 0.006f, -0.244f), V(0.450f, 0.432f, -0.343f)}, 0.020f, 0.0092f, 202, true, 0.003f, 1.35f);
static const strand RC = route({V(0.642f, 0.470f, 0.070f), V(0.648f, 0.668f, 0.066f), V(0.604f, TOPY + 0.010f, 0.062f), V(0.360f, TOPY + 0.010f, 0.058f), V(-0.088f, TOPY + 0.004f, 0.050f), V(-0.590f, 0.520f, 0.036f), V(-0.602f, 0.462f, 0.034f)}, 0.022f, 0.0092f, 203, false, 0.003f, 1.35f);
static const strand KN = trefoil(V(0.063f, 0.640f, 0.312f), V(0.0f, 0.2f, 1.0f), V(0, 1, 0), 0.030f, 0.0092f, 204, 1.35f, 0.6f, 0.4f);
static const strand E1 = lay({V(0.058f, 0.632f, 0.322f), V(0.040f, 0.600f, 0.338f), V(0.034f, 0.540f, 0.350f), V(0.046f, 0.470f, 0.362f), V(0.040f, 0.400f, 0.366f)}, 0.0088f, 205, 1.3f, 1.0f), E2 = lay({V(0.072f, 0.632f, 0.322f), V(0.092f, 0.606f, 0.336f), V(0.100f, 0.562f, 0.344f), V(0.092f, 0.520f, 0.352f)}, 0.0088f, 206, 1.3f, 1.0f);
// 撑车用的木棍，拿绳吊在前横梁上，车把一翘它就悬着
static const v3 DOWN = into(V(0, -1, 0), YAW, PITCH, ROLL), HANG = V(-0.565f, 0.462f, 0.215f);
static const strand LOOP = lay({HANG + V(0.0f, 0.044f, 0.0f), HANG + V(0.030f, 0.020f, 0.0f), HANG + V(0.012f, -0.020f, 0.004f) + DOWN * 0.020f, HANG + V(-0.012f, -0.020f, -0.004f) + DOWN * 0.020f, HANG + V(-0.030f, 0.020f, 0.0f)}, 0.0072f, 207, 1.2f, 0.0f, true);

static const v3 HUB[2] = {world(V(0, WR, SIDE)), world(V(0, WR, -SIDE))}, TAIL = world(V(0.655f, 0.444f, 0.306f));
static void build(v3 p, hit& h) {
	v3 q = local(p);
	for (const wheel& w : WH) roll_on(q, w, h);
	for (float s : {1.0f, -1.0f}) put(h, beam(q, s));
	float bed = brick(q - V(0, 0.52f, 0), V(0.70f, 0.26f, 0.42f), 0.0f);
	if (bed < 0.05f) {
		for (const plank& b : BED) {
			hit k = board(q, b);
			if (b.id == 31) cut(k, q.x + 0.470f + 0.060f * gn(V(q.z * 34.0f, 0.5f, 0), 749) + 0.9f * (q.z - 0.262f) - 0.016f * gn(V(q.z * 150.0f, q.y * 60.0f, 0), 750), 0.0008f);         // 近处这条前头断了
			put(h, k);
		}
		for (const plank& b : UNDER) put(h, board(q, b));
		for (const plank& b : POST) put(h, board(q, b));
	} else h.d = std::fmin(h.d, bed);
	crate(q, h); stool(q, h);
	for (const strand* k : {&RA, &RB, &RC, &KN, &E1, &E2, &LOOP}) put(h, rope(q, *k));
	v3 a = HANG + DOWN * 0.034f; put(h, stick(q, a - DOWN * 0.050f, a + DOWN * 0.300f + V(0.02f, 0, 0), 0.0185f, 0.0165f, 91, 0.95f, 0.0f, 0.010f));
	// 泥：近处的轮子陷进去，两边拱起来；远处那只浅；车尾蹭着地
	if (p.y < 0.16f) for (int i = 0; i < 2; i++) {
		v3 e = roty(p - HUB[i], YAW); float L = i ? 0.21f : 0.355f, away = len(V(std::fmax(std::fabs(e.x) - L, 0.0f), 0, std::fmax(std::fabs(e.z) - 0.022f, 0.0f)));
		if (away < 0.34f) put(h, silt(p, away - 0.004f, i ? 0.026f : 0.078f, i ? 0.10f : 0.21f, 95 + i));
	}
	if (p.y < 0.10f) { v3 e = roty(p - TAIL, YAW); float away = len(V(std::fmax(std::fabs(e.x + 0.02f) - 0.05f, 0.0f), 0, std::fmax(std::fabs(e.z) - 0.03f, 0.0f))); if (away < 0.20f) put(h, silt(p, away, 0.040f, 0.11f, 97)); }
}
extern "C" void prepare() { cast(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n;
	v3 l = local(p);
	if (q.mat == WOOD) for (const wheel& w : WH) {                                 // 轴上的油泥往外甩，辐条根上黑
		float r = std::sqrt(sqr(l.x) + sqr(l.y - WR));
		if (std::fabs(l.z - w.z) < 0.12f) c.alb = c.alb * mix(1.0f, 0.38f, step01(0.150f, 0.060f, r + 0.05f * gn(p * 22.0f, 751)));
	}
	// 轮子下半截裹着干泥
	if (std::fabs(std::fabs(l.z) - SIDE) < 0.05f && (q.mat == WOOD || q.mat == IRON)) c.alb = mix(c.alb, mud_tone(p, 0, 0) * 1.25f, 0.75f * step01(0.34f, 0.16f, p.y + 0.12f * gn(p * V(9, 5, 9), 752)));
}
#include "goods_end.hpp"
