// 绳盘：粗绳一圈一圈盘了七层，盘的人没回来。底下两层沤黑了，陷进泥里；上头几圈往右塌，最后一圈松开翘着，绳头搭过右边甩在外面。
#include "core.hpp"
static const box BOX{V(-0.42f, -0.03f, -0.36f), V(0.62f, 0.29f, 0.40f)};
static const float CELL = 0.0034f, LOW = 0.10f;
#include "goods.hpp"

static const float R = 0.0158f;
static strand coil() {                                               // 从下往上一层一层盘，盘到七层；上头几圈往右塌，最后一圈松开翘起来，搭过右边拖到地上
	strand k; k.r = R; k.id = 41; k.tone = 0.96f; k.fray = 1.15f;
	std::vector<v3> c;
	const int L = 7;
	const float turns[L] = {3.4f, 3.3f, 3.0f, 2.7f, 2.3f, 1.9f, 1.15f}, rin[L] = {0.128f, 0.128f, 0.136f, 0.142f, 0.152f, 0.163f, 0.186f};
	float a = 0.4f, y = R * 0.55f;
	for (int l = 0; l < L; l++) {
		bool outw = l % 2 == 0;
		int n = (int)(turns[l] * 16);
		float r0 = rin[l], r1 = rin[l] + turns[l] * R * 1.98f, slide = step01(1.5f, 6.0f, (float)l);
		for (int i = 0; i < n; i++) {
			float u = i / (float)n, r = mix(outw ? r0 : r1, outw ? r1 : r0, u);
			float wob = 0.010f * gn(V(std::cos(a) * 1.3f, l * 3.1f + r * 9.0f, std::sin(a) * 1.3f), 731) + 0.004f * gn(V(a * 1.7f, l * 5.0f, 0.5f), 732);
			float up = y + 0.0055f * gn(V(std::cos(a) * 1.6f, l * 2.7f + r * 14.0f, std::sin(a) * 1.6f), 733) - 0.016f * step01(0.16f, 0.30f, r) * std::min(l, 3) * 0.35f;
			if (l == 5) { float g = step01(-0.35f, -0.95f, std::cos(a)) * step01(0.55f, 0.95f, u); r += 0.034f * g; up -= 0.017f * g; }        // 左边滑出来半圈
			if (l == 3) { float g = step01(0.45f, 0.95f, std::sin(a + 0.35f)) * step01(0.60f, 1.0f, 1.0f - std::fabs(2.0f * u - 0.35f)); r += 0.012f * g; up -= 0.006f * g; }
			float x = (r + wob) * 1.08f * std::cos(a), z = (r + wob) * 0.94f * std::sin(a);
			c.push_back(V(x + 0.050f * slide, up - 0.13f * slide * (x + 0.05f), z + 0.012f * slide));       // 塌的那边低、往外滑
			a += 6.2831853f / 16;
		}
		y += R * 1.60f;
	}
	// 松开的那一头：贴着顶上绕过后头，到右边自己拱出去一道弯，落到地上，甩一个弯散在外头
	v3 e = c.back();
	float a1 = std::atan2((e.z - 0.012f) / 0.94f, (e.x - 0.050f) / 1.08f), a2 = 6.2831853f - 0.42f;
	if (a1 < 0) a1 += 6.2831853f;
	const int M = 7;
	for (int i = 1; i <= M; i++) {
		float t = i / (float)M, b = mix(a1, a2, t), r = mix(0.205f, 0.236f, t), x = r * 1.08f * std::cos(b);
		c.push_back(V(x + 0.050f, y - R * 0.1f - 0.13f * (x + 0.05f) + 0.012f * t, r * 0.94f * std::sin(b) + 0.012f));
	}
	c.push_back(V(0.345f, 0.146f, -0.030f)); c.push_back(V(0.386f, 0.104f, 0.030f)); c.push_back(V(0.402f, 0.052f, 0.096f)); c.push_back(V(0.415f, R * 1.02f, 0.160f));
	c.push_back(V(0.446f, R * 0.72f, 0.222f)); c.push_back(V(0.502f, R * 0.70f, 0.246f)); c.push_back(V(0.552f, R * 0.72f, 0.204f)); c.push_back(V(0.556f, R * 0.80f, 0.136f)); c.push_back(V(0.514f, R * 0.78f, 0.088f));
	int n = (int)c.size();
	auto at = [&](int i) { return i < 0 ? c[0] * 2.0f - c[1] : (i >= n ? c[n - 1] * 2.0f - c[n - 2] : c[i]); };
	for (int i = 0; i < n - 1; i++) for (int j = 0; j < 3; j++) k.q.push_back(bend(at(i - 1), at(i), at(i + 1), at(i + 2), j / 3.0f));
	k.q.push_back(c[n - 1]);
	return k.finish();
}
static const strand COIL = coil();
// 拦腰扎着的一小截细绳：怕散
static v3 tie_at(float rho, float y, float s = 0) { return V(-0.540f * rho + 0.050f * s, y, 0.815f * rho + 0.012f * s); }
static const strand TIE = route({tie_at(0.200f, 0.002f), tie_at(0.257f, 0.024f), tie_at(0.266f, 0.082f), tie_at(0.262f, 0.140f, 0.6f), tie_at(0.226f, 0.190f, 1), tie_at(0.170f, 0.200f, 1), tie_at(0.122f, 0.176f, 0.9f), tie_at(0.108f, 0.095f, 0.4f), tie_at(0.114f, 0.020f)}, 0.020f, 0.0088f, 42, true, 0.002f, 0.80f);

static void build(v3 p, hit& h) {
	hit r = rope(p, COIL);
	r.wet = 0.85f * step01(R * 3.4f, R * 1.0f, p.y + 0.010f * gn(p * 12.0f, 741));
	put(h, r); put(h, rope(p, TIE));
	float out = std::sqrt(sqr(p.x / 1.08f) + sqr(p.z / 0.94f));
	if (p.y < 0.09f && out < 0.42f) put(h, silt(p, out - 0.246f, 0.016f, 0.10f, 95));
	if (p.y < 0.05f && out <= 0.246f) { hit m = silt(p, -0.03f, 0.016f, 0.10f, 95); put(h, m); }                          // 盘心里也积了泥
	// 苔从盘心和背阴的缝里长出来
	if (h.d < 0.03f && p.y < 0.12f) {
		float cover = step01(0.50f, 0.98f, 0.55f * step01(-0.05f, -0.26f, p.x + 0.4f * p.z) + 0.40f * step01(0.17f, 0.08f, out) + 0.55f * gn(p * V(8, 8, 8), 816) + 0.30f * gn(p * V(23, 23, 23), 817));
		if (cover > 0.02f) put(h, cushion(h.d + 0.0035f - 0.0120f * cover * (0.7f + 0.5f * moss_up(p)), p, 90));
	}
}
extern "C" void prepare() { cast(1.4f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n;
	if (q.mat != ROPE || q.id != 41) return;
	// 顶上那圈磨得起毛发白，底下沤得发黑
	c.alb = c.alb * mix(0.80f, 1.22f, step01(R * 2.0f, R * 9.5f, p.y));
}
#include "goods_end.hpp"
