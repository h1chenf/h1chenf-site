// 绳盘：粗绳一圈一圈盘着，盘的人没回来。底下两层沤黑了，陷进泥里；顶上一圈滑下来，绳头甩在外面散开。
#include "core.hpp"
static const box BOX{V(-0.42f, -0.03f, -0.36f), V(0.62f, 0.29f, 0.40f)};
static const float CELL = 0.0034f, LOW = 0.10f;
#include "goods.hpp"

static const float R = 0.0158f;
static strand coil() {                                               // 从里往外、从下往上，一层一层盘；最后一圈松了，拖到地上
	strand k; k.r = R; k.id = 41; k.tone = 0.96f; k.fray = 1.15f;
	std::vector<v3> c;
	const float turns[4] = {3.6f, 3.4f, 2.7f, 1.9f}, rin[4] = {0.140f, 0.150f, 0.165f, 0.190f};
	float a = 0.4f, y = R * 0.55f;
	for (int l = 0; l < 4; l++) {
		bool outw = l % 2 == 0;
		int n = (int)(turns[l] * 16);
		float r0 = rin[l], r1 = rin[l] + turns[l] * R * 1.98f;
		for (int i = 0; i < n; i++) {
			float u = i / (float)n, r = mix(outw ? r0 : r1, outw ? r1 : r0, u);
			float wob = 0.010f * gn(V(std::cos(a) * 1.3f, l * 3.1f + r * 9.0f, std::sin(a) * 1.3f), 731) + 0.004f * gn(V(a * 1.7f, l * 5.0f, 0.5f), 732);
			float up = y + 0.0050f * gn(V(std::cos(a) * 1.6f, l * 2.7f + r * 14.0f, std::sin(a) * 1.6f), 733) - 0.016f * step01(0.16f, 0.30f, r) * l * 0.35f;
			c.push_back(V((r + wob) * 1.08f * std::cos(a) + 0.006f * l, up, (r + wob) * 0.94f * std::sin(a)));
			a += 6.2831853f / 16;
		}
		y += R * 1.62f;
	}
	// 滑下来的那一圈：从顶上出来，塌过右边，到地上，甩一个弯
	v3 e = c.back(), was = c[c.size() - 2], go = norm(e - was);
	(void)go;
	float a1 = std::atan2(e.z / 0.94f, e.x / 1.08f);
	for (int i = 1; i <= 9; i++) { float b = a1 + i * 0.35f, r = 0.205f + 0.0125f * i, t = i / 9.0f; c.push_back(V(r * 1.08f * std::cos(b) + 0.018f, mix(e.y + 0.006f, R * 4.6f, t * t), r * 0.96f * std::sin(b))); }
	v3 l = c.back();
	c.push_back(V(l.x + 0.030f, R * 3.1f, l.z + 0.055f));
	(void)l;
	c.push_back(V(0.335f, R * 1.15f, 0.135f)); c.push_back(V(0.395f, R * 0.72f, 0.215f)); c.push_back(V(0.462f, R * 0.70f, 0.248f)); c.push_back(V(0.520f, R * 0.72f, 0.208f)); c.push_back(V(0.530f, R * 0.80f, 0.140f)); c.push_back(V(0.492f, R * 0.78f, 0.086f));
	int n = (int)c.size();
	auto at = [&](int i) { return i < 0 ? c[0] * 2.0f - c[1] : (i >= n ? c[n - 1] * 2.0f - c[n - 2] : c[i]); };
	for (int i = 0; i < n - 1; i++) for (int j = 0; j < 3; j++) k.q.push_back(bend(at(i - 1), at(i), at(i + 1), at(i + 2), j / 3.0f));
	k.q.push_back(c[n - 1]);
	return k.finish();
}
static const strand COIL = coil();
// 拦腰扎着的一小截细绳：怕散
static const strand TIE = route({V(-0.205f, 0.004f, 0.110f), V(-0.262f, 0.020f, 0.148f), V(-0.258f, 0.080f, 0.146f), V(-0.200f, 0.113f, 0.114f), V(-0.140f, 0.106f, 0.080f), V(-0.122f, 0.060f, 0.066f), V(-0.140f, 0.010f, 0.076f)}, 0.020f, 0.0088f, 42, true, 0.002f, 0.80f);

static void build(v3 p, hit& h) {
	hit r = rope(p, COIL);
	r.wet = 0.85f * step01(R * 3.4f, R * 1.0f, p.y + 0.010f * gn(p * 12.0f, 741));
	put(h, r); put(h, rope(p, TIE));
	float out = std::sqrt(sqr(p.x / 1.08f) + sqr(p.z / 0.94f));
	if (p.y < 0.09f && out < 0.42f) put(h, silt(p, out - 0.262f, 0.016f, 0.10f, 95));
	if (p.y < 0.05f && out <= 0.262f) { hit m = silt(p, -0.03f, 0.016f, 0.10f, 95); put(h, m); }                          // 盘心里也积了泥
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
	c.alb = c.alb * mix(0.80f, 1.22f, step01(R * 2.0f, R * 6.5f, p.y));
}
#include "goods_end.hpp"
