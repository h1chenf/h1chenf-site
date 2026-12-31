// 咬着吊板那根绳的铁钉：一根旧撬棍尖，斜着砸进崖缝里，头砸成了蘑菇；绳子绕三圈打个死结，尾巴再牵到旁边一只木楔上保着。
// 原点就是吊板那根绳的顶上（zc_sling_board 的原点）。钉子往后（-z）扎进石头，后头得是崖壁或者大木头：离原点二十六厘米往后都埋在里头。
#define FLOOR_Y -9.0f
#include "core.hpp"
static const box BOX{V(-0.36f, -0.24f, -0.46f), V(0.16f, 0.30f, 0.16f)};
static const float CELL = 0.0042f, LOW = -0.001f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"

static const v3 NA = V(0.020f, 0.066f, 0.092f), NB = V(-0.012f, -0.104f, -0.400f), NU_ = norm(NB - NA);       // 露在外头的钉头、扎进石头里的尖：往里往下斜，绳子才滑不出来
static const limb SHANK = grow({NA, mix(NA, NB, 0.25f) + V(0.0f, -0.005f, 0.0f), mix(NA, NB, 0.6f), NB}, {0.0175f, 0.0185f, 0.0175f, 0.0060f}, 21, 1.0f, 8);
static const spine SP = {&SHANK};
static hit spike(v3 p) {                                             // 八棱的铁棍，头上砸开了花
	v3 e = p - NA; float t = dot(e, NU_), L = len(NB - NA); v3 x = norm(cross(NU_, V(0, 1, 0))), y = cross(x, NU_); float a = dot(e, x), b = dot(e, y) + 0.006f * std::sin(3.14159f * sat(t / L)), th = std::atan2(b, a), r = std::sqrt(a * a + b * b);
	float oct = r * std::cos(std::fabs(std::fmod(th + 6.2831853f + 0.3926991f, 0.7853982f) - 0.3926991f)), R = 0.0165f * step01(L + 0.004f, L - 0.110f, t) + 0.0015f, d = std::fmax(oct - R, std::fmax(-t, t - L));
	float rag = 0.0060f * gn(V(std::cos(th) * 2.2f, 0.5f, std::sin(th) * 2.2f), 961), head = smax(r - (0.0270f + rag - 0.55f * std::fmax(t, 0.0f)), std::fabs(t + 0.002f - 0.10f * r) - 0.0085f, 0.004f); return iron(smin(d, head, 0.006f) * 0.85f, V(a, t, b), 21, 0.55f * step01(0.016f, 0.0f, t));
}
static const v3 WA = V(-0.250f, 0.196f, 0.070f), WB = V(-0.236f, 0.150f, -0.300f);             // 木楔，保险的那一头
static hit wedge(v3 p) {
	v3 u = norm(WB - WA), x = norm(cross(u, V(0, 1, 0))), y = cross(x, u), e = p - WA; float t = dot(e, u), L = len(WB - WA), k = sat(t / L); hit h; h.mat = WOOD; h.id = 6; h.tone = 1.0f; h.deep = 0.8f; h.W = 0.030f;
	float a = dot(e, x), b = dot(e, y), split = 0.0040f * gn(V(a * 90.0f, b * 90.0f, 0.5f), 962); h.a = a; h.b = b; h.t = t - 0.5f * L; h.L = 0.5f * L; h.d = brick(V(a, t - 0.5f * L + split * step01(0.03f, 0.0f, t), b), V(mix(0.0290f, 0.0200f, k), 0.5f * L, mix(0.0240f, 0.0050f, k)), 0.005f) * 0.8f; return h;
}
static std::vector<strand> ropes() {
	std::vector<strand> k; float s = 0; for (size_t i = 1; i < SHANK.k.q.size(); i++) if (len(SHANK.k.q[i] - SHANK.k.q[0]) >= 0.098f) { s = SHANK.k.s[i]; break; }
	k.push_back(coil(SP, s, 3.2f, 0.0142f, 61, 1.2f, 0.0300f, 1.15f)); v3 c = SP.at(s);                                                      // 绕三圈
	k.push_back(lay({c + V(0.030f, 0.004f, 0.010f), c + V(0.020f, -0.026f, 0.020f), V(0.004f, -0.030f, 0.004f), V(0.0f, -0.090f, 0.0f), V(0.003f, -0.170f, 0.002f)}, 0.0142f, 62, 1.15f));                                 // 往下走的那一根：接着吊板那根，套在外头一截
	k.push_back(trefoil(V(0.002f, -0.052f, 0.004f), V(0, 0, 1), V(0, 1, 0), 0.030f, 0.0125f, 63, 1.15f, 0.8f, 0.5f));
	v3 a = c + V(-0.030f, 0.006f, -0.020f), w = mix(WA, WB, 0.22f); k.push_back(lay({c + V(0.0f, 0.032f, -0.030f), a, mix(a, w, 0.4f) + V(0, -0.034f, 0.010f), mix(a, w, 0.8f) + V(0, -0.020f, 0.012f), w + V(0.030f, -0.012f, 0.006f), w + V(0.006f, 0.034f, 0.0f), w + V(-0.036f, 0.004f, -0.008f), w + V(-0.004f, -0.036f, -0.014f), w + V(0.034f, 0.002f, -0.022f), w + V(0.004f, 0.036f, -0.028f), w + V(-0.034f, -0.010f, -0.030f), w + V(-0.040f, -0.080f, -0.018f), w + V(-0.046f, -0.170f, -0.012f)}, 0.0092f, 64, 1.1f, 1.0f));
	return k;
}
static const std::vector<strand> TIE = ropes();
static void build(v3 p, hit& h) { put(h, spike(p)); put(h, wedge(p)); for (const strand& k : TIE) put(h, rope(p, k)); }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
