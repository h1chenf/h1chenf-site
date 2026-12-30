// 接漏的石臼：舂东西舂了几十年，窝子深得快透底了。磕掉一个角。
#include "core.hpp"
static const box BOX{V(-0.24f, -0.05f, -0.24f), V(0.24f, 0.32f, 0.24f)};
static const float CELL = 0.0038f, LOW = 0.045f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const float LEVEL = 0.202f;
static float cup(v3 q) { return len(V(q.x - 0.004f, std::fmin(q.y - 0.215f, 0.0f) * 0.80f, q.z)) - 0.108f - 0.030f * step01(0.17f, 0.25f, q.y); }
static void build(v3 p, hit& h) {
	v3 q = into(p, 0.5f, 0.03f, -0.05f); float t = sat(q.y / 0.245f), w = mix(0.118f, 0.152f, std::pow(t, 0.7f)) - 0.012f * bell(t - 0.34f, 0.16f), sq = std::pow(std::pow(std::fabs(q.x), 3.4f) + std::pow(std::fabs(q.z), 3.4f), 1.0f / 3.4f); hit k; k.mat = OWN; k.id = 80; k.t = q.x; k.a = q.y; k.b = q.z;
	k.d = smax(smax(sq - w, q.y - 0.245f - 0.004f * gn(V(q.x * 12.0f, 0.5f, q.z * 12.0f), 821), 0.012f), -cup(q), 0.008f); v3 e = q - V(0.150f, 0.262f, 0.110f); k.d = smax(k.d, -(len(e) - 0.088f * (1.0f + 0.4f * gn(q * 20.0f, 822))), 0.006f); k.d = (k.d + 0.0035f * gn(q * 16.0f, 823)) * 0.85f; put(h, k);
	put(h, water(p, cup(q) + 0.002f, LEVEL));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { v3 q = into(p, 0.5f, 0.03f, -0.05f); return step01(LEVEL + 0.030f, LEVEL + 0.004f, p.y + 0.012f * gn(p * 24.0f, 828)) * step01(0.012f, 0.004f, cup(q)); }
// 石头：外头一凿挨一凿斜着剔的；里头让杵子舂了几十年，又光又滑；磕掉的那个角还糙着
static void zone_(v3 l, float* in, float* snap) { *in = step01(0.011f, 0.003f, cup(l)); *snap = (1.0f - *in) * step01(0.011f, 0.004f, std::fabs(len(l - V(0.150f, 0.262f, 0.110f)) - 0.088f * (1.0f + 0.4f * gn(l * 20.0f, 822)))); }
static float chisel_(v3 l) {                                      // 石匠一道一道斜着拉出来的长凿痕，磨掉了大半
	float s = std::fabs(l.x) > std::fabs(l.z) ? l.z * (l.x > 0 ? -1.0f : 1.0f) : l.x * (l.z > 0 ? 1.0f : -1.0f), u = 0.80f * s + 0.60f * l.y, v = -0.60f * s + 0.80f * l.y + 0.0060f * gn(l * 9.0f, 833) + 0.0016f * gn(l * 40.0f, 834), row = v / 0.0092f; int k = (int)std::floor(row); float f = row - k;
	return std::pow(std::sin(3.14159265f * f), 1.4f) * step01(-0.20f, 0.25f, gn(V(u * 15.0f, (k + 60) * 3.7f, 0.5f), 835)) * step01(-0.25f, 0.20f, gn(l * 10.0f, 840)) * (0.35f + 0.65f * rnd1(k + 60, 835));
}
static float own_in(v3 p, const hit& q) {
	if (q.id != 80) return case_in(p, q); v3 l = V(q.t, q.a, q.b); float in, snap; zone_(l, &in, &snap); float out = (1.0f - in) * (1.0f - snap), sand = 0.0005f * gn(l * 400.0f, 831) + 0.0010f * step01(0.40f, 0.62f, gn(l * 110.0f, 832));
	return out * (0.0019f * chisel_(l) + 0.0036f * fbm(l * 13.0f, 4, 836, 0.55f)) + sand * mix(1.0f, 0.22f, in) + snap * (0.0042f * chips(l, 0.034f, 837) + 0.0018f * chips(l, 0.013f, 838)) + in * 0.0006f * gn(V(l.x * 40.0f, l.y * 140.0f, l.z * 40.0f), 839);
}
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	if (q.id != 80) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); return; }
	v3 l = V(q.t, q.a, q.b); float in, snap; zone_(l, &in, &snap); float rho = std::fmax(std::sqrt(l.x * l.x + l.z * l.z), 1e-4f), up = step01(0.45f, 0.90f, n.y);
	float t = 0.42f * (1.0f + 0.30f * fbm(l * 5.0f, 4, 851, 0.6f) + 0.15f * gn(l * 130.0f, 852) - 0.26f * step01(0.42f, 0.60f, gn(l * 210.0f, 853))) * (1.0f + 0.5f * edge) * mix(1.0f, 0.32f, cave); a = V(1.02f, 1.0f, 0.95f) * t; rough = 0.90f; damp = 0.18f;
	a = mix(a, V(0.33f, 0.325f, 0.305f) * (1.0f + 0.16f * gn(l * 26.0f, 854)), 0.65f * in); rough = mix(rough, 0.50f, in); a = mix(a, a * 1.18f, snap);
	a = mix(a, V(0.150f, 0.150f, 0.138f) * (1.0f + 0.4f * edge), 0.55f * up * (1.0f - in));                                         // 朝天的面淋黑了
	a = mix(a, V(0.47f, 0.46f, 0.43f), 0.45f * in * scale_(p.y, LEVEL, l.x / rho, l.z / rho, 11, 0.012f, 3));
	float run = step01(0.30f, 0.62f, snap + 0.5f * gn(V(l.x * 30.0f, l.y * 3.0f, l.z * 30.0f), 855)) * step01(LEVEL + 0.03f, LEVEL - 0.01f, p.y), w = std::fmax(std::fmax(wet, 0.8f * step01(0.5f, 1.3f, flow)), 0.9f * run);        // 满了从磕掉的角上漫出来
	a = a * mix(1.0f, 0.40f, w); rough = mix(rough, 0.36f, w); damp = mix(damp, 0.95f, w);
}
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
