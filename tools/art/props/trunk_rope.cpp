// 捆死的大箱：来送人的那天就捆着，没打开过。左头陷进泥里，绳子勒进了盖子，右前角的铁皮掉了，只剩一块白印。
#include "core.hpp"
static const box BOX{V(-0.62f, -0.03f, -0.44f), V(0.60f, 0.58f, 0.50f)};
static const float CELL = 0.0038f, LOW = 0.17f;
#include "goods.hpp"

static const float HX = 0.42f, HY = 0.425f, HZ = 0.245f, TH = 0.028f, TOP = HY + 0.037f, LZ = 0.262f, LX = 0.437f;      // 箱身半长、高、半厚，板厚，盖子上皮，盖子探出来多少
static inline v3 local(v3 p) { return into(p - V(0.0f, -0.050f, 0.0f), 0.0f, -0.018f, 0.050f); }                        // 整个歪着：左头低

static const plank FRONT[2] = {{V(0, 0.1160f, HZ - TH / 2), V(HX, 0.1160f, TH / 2), 0, 0, 0, 11, false, 0.005f}, {V(0, 0.3300f, HZ - TH / 2), V(HX, 0.0955f, TH / 2), 0, 0, 0.004f, 12, false, 0.006f}};
static const plank BACK[2] = {{V(0, 0.0980f, -HZ + TH / 2), V(HX, 0.0980f, TH / 2), 0, 0, 0, 13, false, 0.005f}, {V(0, 0.3120f, -HZ + TH / 2), V(HX, 0.1130f, TH / 2), 0, 0, 0, 14, false, 0.006f}};
static const plank ENDS[4] = {{V(HX - TH / 2, 0.1350f, 0), V(HZ, 0.1350f, TH / 2), 1.5707963f, 0, 0, 15, false, 0.005f}, {V(HX - TH / 2, 0.3490f, 0), V(HZ, 0.0765f, TH / 2), 1.5707963f, 0, 0, 16, false, 0.006f},
	{V(-HX + TH / 2, 0.1080f, 0), V(HZ, 0.1080f, TH / 2), 1.5707963f, 0, 0, 17, false, 0.005f}, {V(-HX + TH / 2, 0.3220f, 0), V(HZ, 0.1035f, TH / 2), 1.5707963f, 0, 0, 18, false, 0.006f}};
static const plank LID[3] = {
	{V(-0.003f, HY + 0.0190f, 0.178f), V(LX, 0.0180f, 0.0835f), 0, 0.012f, 0, 21, true, 0.009f, -0.004f, 0.004f},           // 靠前这块两头翘
	{V(0.005f, HY + 0.0180f, 0.010f), V(LX - 0.003f, 0.0170f, 0.0800f), 0, 0, -0.003f, 22, true, 0.007f, 0.003f, -0.004f},
	{V(0.000f, HY + 0.0190f, -0.1675f), V(LX + 0.002f, 0.0185f, 0.0940f), 0, -0.010f, 0.002f, 23, true, 0.008f, 0.0f, 0.004f}};
static const plank BATTEN[2] = {{V(-0.330f, TOP + 0.0125f, 0.002f), V(0.252f, 0.0135f, 0.031f), 1.5707963f, 0, 0, 31, true, 0.006f}, {V(0.338f, TOP + 0.0125f, -0.004f), V(0.249f, 0.0130f, 0.033f), 1.5607963f, 0, 0, 32, true, 0.006f}};

static const float R = 0.0128f;                       // 绳多粗
static strand hoop(float x, float off, int id, float z0 = 0) {
	float b = R * 0.55f;                                                        // 勒进去小半根
	return route({V(x, -0.03f, HZ + b), V(x + off * 0.6f, HY - 0.012f, LZ + b * 0.7f), V(x + off, TOP + b, LZ - 0.004f), V(x + off * 0.4f, TOP + b, -LZ + 0.004f), V(x, HY - 0.012f, -LZ - b * 0.7f), V(x, -0.03f, -HZ - b)}, 0.020f, R, id, false, 0.0035f, 1.0f);
}
static const strand RA = hoop(-0.196f, 0.010f, 41), RB = hoop(0.204f, 0.004f, 42), RB2 = hoop(0.233f, -0.008f, 43);
static const strand RC = route({V(-HX - R * 0.6f, -0.03f, 0.070f), V(-LX - R * 0.5f, HY - 0.012f, 0.068f), V(-LX + 0.004f, TOP + R * 0.5f, 0.066f), V(-0.365f, TOP + 0.026f + R * 0.6f, 0.066f), V(-0.295f, TOP + 0.026f + R * 0.6f, 0.066f), V(-0.255f, TOP + R * 0.7f, 0.066f),
	V(-0.235f, TOP + R * 0.9f, 0.066f), V(-0.188f, TOP + R * 2.7f, 0.065f), V(-0.140f, TOP + R * 0.8f, 0.064f), V(0.020f, TOP + R * 0.4f, 0.060f), V(0.165f, TOP + R * 0.8f, 0.062f), V(0.204f, TOP + R * 2.7f, 0.064f), V(0.226f, TOP + R * 2.7f, 0.064f), V(0.270f, TOP + R * 0.9f, 0.064f),
	V(0.302f, TOP + 0.026f + R * 0.6f, 0.066f), V(0.372f, TOP + 0.026f + R * 0.6f, 0.066f), V(LX - 0.004f, TOP + R * 0.5f, 0.068f), V(LX + R * 0.5f, HY - 0.012f, 0.070f), V(HX + R * 0.6f, -0.03f, 0.070f)}, 0.016f, R, 44, false, 0.0025f, 0.96f);
// 结打在前脸盖沿底下，两根绳头垂着
static const strand KNOT_ = trefoil(V(0.214f, 0.374f, HZ + 0.036f), V(0.05f, 0.25f, 1.0f), V(0.25f, 1, 0), 0.034f, R * 0.98f, 45, 1.0f, 0.62f, 0.35f);
static const strand TAIL1 = lay({V(0.205f, 0.366f, HZ + 0.040f), V(0.190f, 0.342f, HZ + 0.050f), V(0.176f, 0.300f, HZ + 0.030f), V(0.170f, 0.250f, HZ + 0.017f), V(0.177f, 0.195f, HZ + 0.015f), V(0.172f, 0.158f, HZ + 0.016f)}, R * 0.95f, 46, 0.96f, 0.75f);
static const strand TAIL2 = lay({V(0.226f, 0.368f, HZ + 0.040f), V(0.246f, 0.350f, HZ + 0.049f), V(0.262f, 0.322f, HZ + 0.030f), V(0.270f, 0.286f, HZ + 0.017f), V(0.264f, 0.262f, HZ + 0.016f)}, R * 0.95f, 47, 0.92f, 0.85f);
static const strand COLLAR = route({V(-0.206f, TOP + R * 2.2f, 0.092f), V(-0.176f, TOP + R * 3.4f, 0.080f), V(-0.170f, TOP + R * 3.2f, 0.050f), V(-0.206f, TOP + R * 2.0f, 0.040f), V(-0.214f, TOP + R * 2.0f, 0.070f)}, 0.012f, R * 0.95f, 48, true, 0.0f, 0.97f);      // 十字上再缠一道
// 右头的提手：绳穿过两个眼，垂下来一截
static const strand GRIP = lay({V(HX - 0.03f, 0.306f, -0.085f), V(HX + 0.010f, 0.306f, -0.082f), V(HX + 0.030f, 0.286f, -0.066f), V(HX + 0.036f, 0.244f, -0.036f), V(HX + 0.038f, 0.226f, 0.000f), V(HX + 0.036f, 0.242f, 0.034f), V(HX + 0.030f, 0.284f, 0.064f), V(HX + 0.010f, 0.306f, 0.080f), V(HX - 0.03f, 0.306f, 0.083f)}, 0.0135f, 49, 0.90f);
static const strand GRIP2 = lay({V(-HX + 0.03f, 0.302f, -0.080f), V(-HX - 0.010f, 0.302f, -0.078f), V(-HX - 0.028f, 0.280f, -0.060f), V(-HX - 0.036f, 0.246f, -0.030f), V(-HX - 0.037f, 0.234f, 0.004f), V(-HX - 0.034f, 0.250f, 0.036f), V(-HX - 0.026f, 0.284f, 0.062f), V(-HX - 0.010f, 0.302f, 0.076f), V(-HX + 0.03f, 0.302f, 0.080f)}, 0.0135f, 50, 0.90f);
static const strand STRING = lay({V(-0.196f, 0.330f, HZ + 0.018f), V(-0.176f, 0.318f, HZ + 0.026f), V(-0.158f, 0.296f, HZ + 0.020f), V(-0.150f, 0.276f, HZ + 0.013f)}, 0.0062f, 51, 0.85f);
static const plank TAG{V(-0.143f, 0.217f, HZ + 0.0105f), V(0.0335f, 0.0520f, 0.0062f), 0.05f, -0.02f, -0.13f, 61, false, 0.004f, 0.0f, 0.004f, 0.5f, 0.95f};

static outline eye(float w, float top, float bot, int n = 14) {              // 针眼的样子：上头圆，往下收尖
	outline o;
	for (int i = 0; i <= n; i++) { float a = 3.14159265f * i / n; o.q.push_back(V(w * std::cos(a), top - w + w * std::sin(a), 0)); }
	for (int i = 1; i < n; i++) { float t = i / (float)n; o.q.push_back(V(-w * std::pow(1 - t, 0.75f), mix(top - w, bot, t), 0)); }
	o.q.push_back(V(0, bot, 0));
	for (int i = n - 1; i > 0; i--) { float t = i / (float)n; o.q.push_back(V(w * std::pow(1 - t, 0.75f), mix(top - w, bot, t), 0)); }
	return o;
}
static const outline PLATE = eye(0.052f, 0.066f, -0.098f);
static const outline SLOT{{V(-0.0055f, 0.010f, 0), V(-0.0030f, 0.017f, 0), V(0.0030f, 0.017f, 0), V(0.0055f, 0.010f, 0), V(0.0040f, -0.020f, 0), V(0.0f, -0.028f, 0), V(-0.0040f, -0.020f, 0)}};     // 钥匙眼：一只针眼
static const v3 PC = V(-0.010f, 0.322f, HZ);

struct corner_cap { float sx, sz; bool lid; int id; };
static const corner_cap CAPS[7] = {{-1, 1, false, 71}, {1, 1, false, 72}, {-1, -1, false, 73}, {1, -1, false, 74}, {-1, 1, true, 75}, {-1, -1, true, 76}, {1, -1, true, 77}};      // 盖子右前角那块掉了

static float lid_box(v3 q) { return brick(q - V(0, (HY + TOP) * 0.5f, 0), V(LX, (TOP - HY) * 0.5f, LZ), 0.006f); }
static float body_box(v3 q) { return brick(q - V(0, HY * 0.5f - 0.02f, 0), V(HX, HY * 0.5f + 0.02f, HZ), 0.005f); }
static float cap_region(v3 q, const corner_cap& k) {
	float u = (k.lid ? LX : HX) - k.sx * q.x, w = (k.lid ? LZ : HZ) - k.sz * q.z, rag = 0.004f * gn(q * 30.0f + V(k.id, 0, 0), 811);
	if (k.lid) return smax(std::fmax(u - 0.082f, w - 0.078f), u + w - 0.118f, 0.010f) + rag;
	return smax(std::fmax(u - 0.105f, w - 0.095f), (u + w) * 0.80f + (q.y - 0.150f), 0.012f) + rag;
}
static const v3 PIN[] = {V(-0.330f, TOP + 0.027f, 0.205f), V(-0.336f, TOP + 0.027f, -0.010f), V(-0.326f, TOP + 0.027f, -0.190f), V(0.338f, TOP + 0.027f, 0.200f), V(0.334f, TOP + 0.027f, 0.012f), V(0.342f, TOP + 0.027f, -0.200f)};

static void build(v3 p, hit& h) {
	v3 q = local(p);
	float shell = brick(q - V(0, TOP * 0.5f - 0.02f, 0), V(LX, TOP * 0.5f + 0.02f, LZ), 0.0f);
	hit w;                                                       // 木头先拼好，再让绳子勒出槽
	if (shell < 0.12f) {
		float fh = 0.0708f, x_in = (HX - TH) - std::fabs(q.x), z_in = (HZ - TH) - std::fabs(q.z);      // 四个角一指一指咬着
		float m = q.y / (2 * fh); m = (m - std::floor(m)) * 2 * fh;
		float odd = std::fabs(m - fh * 1.5f) - fh * 0.5f, even = std::fabs(m - fh * 0.5f) - fh * 0.5f; even = std::fmin(even, std::fabs(m - fh * 2.5f) - fh * 0.5f);
		for (const plank& b : FRONT) { hit k = board(q, b); cut(k, std::fmax(x_in + 0.0004f, odd), 0.0022f); put(w, k); }
		for (const plank& b : BACK) { hit k = board(q, b); cut(k, std::fmax(x_in + 0.0004f, odd), 0.0022f); put(w, k); }
		for (const plank& b : ENDS) {
			hit k = board(q, b); cut(k, std::fmax(z_in + 0.0004f, even), 0.0022f);
			for (float s : {-0.084f, 0.082f}) cut(k, seg(q, V(b.c.x - 0.05f, b.c.x > 0 ? 0.306f : 0.302f, s), V(b.c.x + 0.05f, b.c.x > 0 ? 0.306f : 0.302f, s), 0.0165f, 0.0165f), 0.004f);
			put(w, k);
		}
		for (const plank& b : LID) put(w, board(q, b));
		for (const plank& b : BATTEN) put(w, board(q, b));
		for (const corner_cap& k : CAPS) {                                  // 铁皮包着的地方木头刨平了，不会戳出来
			float g = std::fmax(cap_region(q, k), k.lid ? HY + 0.0015f - q.y : -9.0f);
			if (g < (k.lid ? 0.001f : 0.012f)) w.d = smax(w.d, (k.lid ? lid_box(q) : body_box(q)) + 0.0012f - 0.5f * std::fmax(g, 0.0f), 0.002f);
		}
		// 前面那条盖板右头崩掉一块
		cut(w, dot(q - V(LX - 0.030f, TOP - 0.004f, LZ), norm(V(0.75f, 0.42f, 0.62f))) * -1.0f - 0.006f * chips(q, 0.030f, 812), 0.004f);
	}
	float rp = 9.0f;
	const strand* near_ = nullptr;
	for (const strand* s : {&RA, &RB, &RB2, &RC, &KNOT_, &TAIL1, &TAIL2, &COLLAR, &GRIP, &GRIP2, &STRING}) {
		hit k = rope(q, *s);
		if (s == &RA || s == &RB || s == &RB2 || s == &RC) rp = std::fmin(rp, k.d);
		put(h, k); (void)near_;
	}
	if (rp < 0.03f) w.d = smax(w.d, -(rp - 0.0022f), 0.007f);
	put(h, w);
	if (shell < 0.06f) {
		// 铁皮
		float db = body_box(q), dl = lid_box(q);
		for (const corner_cap& k : CAPS) {
			float g = std::fmax(cap_region(q, k), k.lid ? HY + 0.002f - q.y : -9.0f);
			if (g > 0.05f) continue;
			float lift = 0.0052f + (k.id == 72 ? 0.010f * step01(0.10f, 0.17f, q.y + 0.25f * (HX - q.x)) : 0.0f);      // 右前下角那块翘起来一点
			float d = smax(std::fabs((k.lid ? dl : db) - lift * 0.5f) - lift * 0.5f - 0.0f, g, 0.0025f);
			put(h, iron(d, q, k.id, 0.35f * step01(0.02f, -0.005f, g + 0.03f)));
			for (int i = 0; i < 2; i++) {                                                       // 每面两颗钉
				float a = i ? 0.024f : 0.068f, y = k.lid ? (HY + TOP) * 0.5f + 0.001f : (i ? 0.098f : 0.050f);
				float X = k.lid ? LX : HX, Z = k.lid ? LZ : HZ;
				if (k.lid) { put(h, nail(q, V(k.sx * (X - (i ? 0.022f : 0.060f)), TOP + 0.005f, k.sz * (Z - (i ? 0.052f : 0.022f))), V(0, 1, 0), 0.0074f, k.id * 10 + i)); if (i) put(h, nail(q, V(k.sx * (X - 0.040f), y, k.sz * (Z + 0.005f)), V(0, 0, k.sz), 0.0066f, k.id * 10 + 3)); }
				else { put(h, nail(q, V(k.sx * (X - a), y, k.sz * (Z + lift)), V(0, 0, k.sz), 0.0078f, k.id * 10 + i)); put(h, nail(q, V(k.sx * (X + lift), y, k.sz * (Z - a)), V(k.sx, 0, 0), 0.0078f, k.id * 10 + 4 + i)); }
			}
		}
		// 锁牌、搭扣
		v3 l = q - PC;
		if (std::fabs(l.x) < 0.14f && l.z > -0.06f && l.z < 0.12f && l.y > -0.16f && l.y < 0.20f) {
			float o = PLATE.at(l.x, l.y), slot = SLOT.at(l.x + 0.001f, l.y + 0.020f);
			float d = smax(o + 0.002f * gn(q * 45.0f, 813), std::fabs(l.z - 0.0030f - 0.0016f * gn(q * 16.0f, 814)) - 0.0034f, 0.0022f);
			d = std::fmin(d, smax(std::fabs(slot - 0.0050f) - 0.0040f, std::fabs(l.z - 0.0070f) - 0.0030f, 0.0025f));          // 钥匙眼外头一圈鼓边
			d = smax(d, -std::fmax(slot, -l.z - 0.010f), 0.0015f);
			hit k = iron(d, q, 80, 0.5f * bell(slot, 0.016f)); put(h, k);
			if (slot < 0.02f) w.d = smax(w.d, -std::fmax(slot, -(l.z + 0.016f)), 0.001f);
			for (int i = 0; i < 4; i++) put(h, nail(q, PC + (i < 2 ? V((i ? 1 : -1) * 0.036f, 0.020f, 0.0072f) : V((i == 2 ? 1 : -1) * 0.018f, i == 2 ? -0.056f : -0.060f, 0.0072f)), V(0, 0, 1), 0.0070f, 801 + i));
		}
		{   // 搭扣从盖子上折下来，尖头插进锁牌顶上
			v3 a = q - V(PC.x, 0, 0);
			float wide = 0.0205f + 0.004f * gn(V(q.y * 20.0f, q.z * 20.0f, 0), 815);
			float over = std::fmax(std::fabs(a.x) - wide, std::fmax(-(q.z - 0.170f), -(q.y - 0.352f)));
			float d = smax(std::fabs(dl - 0.0030f) - 0.0030f, over, 0.002f);
			float drop = smax(std::fmax(std::fabs(a.x) - wide * mix(0.60f, 1.0f, sat((q.y - 0.352f) / 0.06f)), std::fabs(q.y - 0.392f) - 0.044f), std::fabs(q.z - mix(HZ + 0.011f, LZ + 0.003f, sat((q.y - 0.36f) / 0.06f))) - 0.0034f, 0.002f);
			put(h, iron(std::fmin(d, drop), q, 81, 0.25f));
			put(h, nail(q, V(PC.x - 0.004f, TOP + 0.006f, 0.196f), V(0, 1, 0), 0.0074f, 811)); put(h, nail(q, V(PC.x + 0.004f, TOP + 0.006f, 0.232f), V(0, 1, 0), 0.0074f, 812));
		}
		for (int i = 0; i < 6; i++) put(h, nail(q, PIN[i], V(0, 1, 0), 0.0076f, 900 + i));
		// 名牌：字早泡没了
		{ hit k = board(q, TAG); v3 g = into(q - TAG.c, TAG.yaw, TAG.pitch, TAG.roll); cut(k, dot(V(std::fabs(g.x), g.y, 0) - V(0.0335f, 0.034f, 0), norm(V(1, 0.9f, 0))) * -1.0f, 0.002f); cut(k, std::sqrt(sqr(g.x) + sqr(g.y - 0.038f)) - 0.0065f, 0.002f); put(h, k); }
		// 苔：盖子靠里、板缝、绳子边上，左头多
		if (q.y > TOP - 0.03f) {
			float seam_ = std::fmin(std::fabs(q.z - 0.092f), std::fabs(q.z + 0.071f)), by = 0.5f * bell(seam_, 0.020f) + 0.45f * bell(rp, 0.022f) + 0.55f * step01(-0.02f, -0.24f, q.z) + 0.50f * step01(-0.05f, -0.42f, q.x) - 0.30f * step01(0.15f, 0.24f, q.z);
			float cover = step01(0.42f, 0.95f, by + 0.55f * gn(q * V(8, 8, 8), 816) + 0.30f * gn(q * V(23, 23, 23), 817));
			if (cover > 0.02f) put(h, cushion(w.d + 0.0035f - 0.0160f * cover * (0.7f + 0.5f * moss_up(q)), p, 90));
		}
	}
	// 脚下挤出来的泥，左头陷得深，泥也高
	float away = len(V(std::fmax(std::fabs(q.x) - HX, 0.0f), 0, std::fmax(std::fabs(q.z) - HZ, 0.0f)));
	if (p.y < 0.12f && away < 0.24f) put(h, silt(p, away - 0.006f, mix(0.050f, 0.016f, step01(-0.45f, 0.35f, p.x)), mix(0.15f, 0.085f, step01(-0.45f, 0.35f, p.x)), 95));
}
extern "C" void prepare() { cast(1.7f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) {
	v3 q = local(p);
	return 0.75f * step01(0.05f, 0.0f, std::fabs(q.y - 0.2325f)) * step01(0.0f, 0.4f, gn(q * V(6, 2, 6), 818)) + 0.5f * step01(0.0f, 0.12f, q.y - 0.02f) * 0.0f;
}
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	v3 l = local(p);
	if (q.mat == WOOD) {
		if (q.id == 61) {                                                             // 名牌：墨泡开了，往下拖成几缕
			v3 g = into(l - TAG.c, TAG.yaw, TAG.pitch, TAG.roll);
			float ink = step01(0.02f, 0.40f, gn(V(g.x * 70.0f, g.y * 9.0f, 1.5f), 821) + 0.4f * gn(V(g.x * 160.0f, g.y * 20.0f, 2.5f), 822)) * step01(0.030f, 0.010f, g.y) * step01(-0.052f, -0.020f, g.y);
			c.alb = c.alb * mix(1.15f, 0.45f, ink); return;
		}
		// 铁锈顺着木头往下拖
		float under = 0;
		if (l.z > HZ - 0.02f) {
			float dx = std::fabs(l.x - PC.x), dy = PC.y - 0.070f - l.y;
			if (dy > -0.02f) under = std::fmax(under, step01(0.052f, 0.020f, dx + 0.010f * gn(V(l.x * 60.0f, l.y * 3.0f, 0), 823)) * step01(0.20f, 0.0f, dy) * (0.55f + 0.6f * gn(V(l.x * 90.0f, l.y * 2.0f, 4.5f), 824)));
		}
		c.alb = mix(c.alb, V(0.150f, 0.082f, 0.045f), sat(under) * 0.75f);
		// 掉了的那块铁皮：底下的木头没晒过，颜色嫩，留着两个钉眼和一圈锈边
		corner_cap gone{1, 1, true, 78};
		float g = cap_region(l, gone);
		if (l.y > HY - 0.002f && g < 0.006f) {
			c.alb = mix(c.alb, V(0.52f, 0.47f, 0.38f) * (0.8f + 0.3f * gn(l * V(20, 120, 120), 825)), 0.70f * step01(0.0f, -0.004f, g));
			c.alb = mix(c.alb, V(0.11f, 0.060f, 0.035f), 0.85f * bell(g, 0.0035f));
			for (int i = 0; i < 2; i++) c.alb = mix(c.alb, V(0.03f, 0.02f, 0.015f), step01(0.0050f, 0.0030f, len(V(l.x - (LX - (i ? 0.022f : 0.060f)), 0, l.z - (LZ - (i ? 0.052f : 0.022f)))) + (l.y > TOP - 0.012f ? 0.0f : 1.0f)));
		}
	}
	(void)n;
}
#include "goods_end.hpp"
