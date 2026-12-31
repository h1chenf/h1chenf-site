// 平路肆叁，崖顶上用的：没有石板，崖顶的石头自己就是路。石层往右头斜着插下去，跟底下那面崖是一座山；修路的人拿錾子把头顶上凿平了，硬的层一条一条高一点，软的层让水和脚磨成一道道浅沟，斜着穿过路面。
// 谁做的：天生的石头，人只凿平了头顶。怎么坏的：崖边上每一层自己断自己的，硬的探出去，软的缩进来，断茬新旧不一。
// 影子：沿口是一排长短不一的斜牙，一颗一颗往右倒，没有一段是平的；底下的斜纹一直接到崖里去。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.15f, 1.72f}};
static const int VAR = 173;
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.000f, -0.560f, 1.300f), V(0.130f, 0.062f, 0.090f), 0.420f, 0.160f, -0.500f, 17301, 0.60f, 3, 0, 0.62f, 0, 0, 0.012f, 0},          // 断下来卡在两层当中的
	{V(2.980f, -0.600f, 1.360f), V(0.090f, 0.050f, 0.070f), -0.300f, 0.100f, -0.440f, 17302, 0.80f, 2, 0, 0.60f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]), PAVE = 0;
// 石层：l 是往上数第几米。层往右头插下去二十九度，走向斜着穿过路面（左前到右后）
static inline float ply(v3 p) { return 0.470f * p.x + 0.860f * p.y + 0.200f * p.z + 0.020f * gn(p * 0.9f, 17311) + 0.007f * gn(p * 3.7f, 17312); }
struct lamina { float lo, hi, out; int seed; };                       // 硬的一层：从哪到哪，沿口上探到哪儿（z）
static const lamina LAM[] = {{-0.66f, -0.36f, 1.18f, 1}, {-0.32f, -0.10f, 1.02f, 2}, {-0.07f, 0.17f, 1.22f, 3}, {0.21f, 0.33f, 0.80f, 4}, {0.36f, 0.70f, 1.14f, 5}, {0.75f, 0.86f, 0.70f, 6}, {0.89f, 1.10f, 0.96f, 7}, {1.13f, 1.21f, 0.76f, 8}, {1.25f, 1.63f, 1.24f, 9}, {1.68f, 1.79f, 0.82f, 10}, {1.82f, 2.30f, 1.10f, 11}};
static float reach(float x, float y, const lamina& s) {              // 断茬：一节一节的，节和节错开；越往下越往外
	const float q = (y + 0.10f * x) / (0.13f + 0.09f * rnd1(s.seed, 17321)) + s.seed * 0.37f + 30.0f; const int i = (int)std::floor(q); const float g = q - i;
	const float a = rnd1(i * 7 + s.seed * 31, 17322) - 0.5f, b = rnd1((i + 1) * 7 + s.seed * 31, 17322) - 0.5f;
	return s.out - 0.30f * std::fmin(y + 0.05f, 0.0f) + 0.20f * mix(a, b, step01(0.80f, 1.0f, g)) * step01(0.02f, -0.10f, y) + 0.05f * gn(V(x * 2.3f, y * 2.0f, s.seed * 1.7f), 17323);
}
static inline float tread(v3 p, float l) {                             // 凿平的头顶：每层自己高一点低一点，沿口上没人走的地方还毛着
	int k = 0; for (const lamina& s : LAM) if (l > 0.5f * (s.lo + s.hi)) k = s.seed; const float rim = step01(0.42f, 0.86f, p.z), wild = std::fmax(rim, step01(-0.72f, -1.02f, p.z));
	return -0.004f + 0.007f * gn(V(p.x * 1.9f, 0.5f, p.z * 2.1f), 17324) + 0.003f * gn(V(p.x * 6.0f, 0.5f, p.z * 7.0f), 17325) - 0.012f * bell(p.z - 0.12f, 0.45f) + rim * (0.050f * (rnd1(k, 17326) - 0.62f) - 0.030f) + wild * 0.012f * gn(V(p.x * 5.0f, 0.5f, p.z * 5.0f), 17327);
}
static float rock(v3 p) {
	const float side = std::fmax(0.030f + 0.012f * gn(V(0.4f, p.y * 5.0f, p.z * 2.6f), 17331) - p.x, p.x - 3.970f - 0.012f * gn(V(0.8f, p.y * 5.0f, p.z * 2.6f), 17332));
	const v3 w = p + V(gn(p * 2.3f, 17333), gn(p * 2.3f, 17334), gn(p * 2.3f, 17335)) * 0.020f;
	const float l = ply(p), top = tread(p, l), chip = 0.030f * facets(p * V(1.0f, 1.3f, 1.0f), 0.19f, 17336) + 0.011f * facets(p, 0.075f, 17337);
	float d = 9.0f;
	for (const lamina& s : LAM) {
		const float a = std::fmax(s.lo - l, l - s.hi) + 0.006f * gn(p * 9.0f, 17338); if (a > 0.20f) continue;
		// 横着断的缝：把长的层分成两三截，错开一点点
		const float jq = p.z / (0.62f + 0.5f * rnd1(s.seed, 17341)) + s.seed * 0.43f + 20.0f + 0.10f * gn(V(l * 6.0f, 0.5f, s.seed * 1.3f), 17342); const int ji = (int)std::floor(jq); const float off = 0.012f * (rnd1(ji + s.seed * 57, 17343) - 0.5f);
		const float y = p.y - top - off * step01(0.0f, 0.4f, std::fabs(p.z)), z = (w.z - reach(w.x, w.y, s) + chip) * 0.92f;
		d = std::fmin(d, smax(smax(a * 0.95f, z, 0.022f), y, 0.014f));
	}
	// 软的那几层：面上低两三厘米，沿口缩进去
	const float soft = smax((w.z - 0.66f + 0.30f * std::fmin(p.y, 0.0f) + 0.07f * gn(V(p.x * 2.0f, p.y * 3.0f, 0.5f), 17344) + chip) * 0.92f, p.y - top + 0.022f + 0.010f * gn(V(p.x * 7.0f, 0.5f, p.z * 3.0f), 17345), 0.025f);
	d = smin(d, soft, 0.010f);
	return smax(d, side, 0.018f);
}
static float dig(v3 p) { return 0.40f * step01(0.10f, 0.40f, p.x) * step01(3.90f, 3.60f, p.x); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return rock(p); }
#define PLUG 0.10f
#define ROCK_BED(p) ply(p)
#define ROCK_LIP(p) (-0.02f - (p).y)
#define ROUGH_PITS 0.26f
#define GULLY 0.35f
#define ROCK_MARK(p, n) adze(p, n)
static float adze(v3 p, v3 n);
// 沿口朝镜头那面压黑：崖顶上底下没有东西托着，沿口一亮就是一道白边
#define TINT(p, n, c) shade_(p, n, c)
static inline void shade_(v3 p, v3 n, Paint& c) { const float f = std::fmax(step01(0.10f, 0.45f, n.z) * step01(0.80f, 0.55f, n.y) * step01(0.30f, 0.60f, p.z), 0.80f * step01(-0.025f, -0.070f, p.y)); c.alb = c.alb * mix(1.0f, 0.50f, f); c.rough = mix(c.rough, std::fmax(c.rough, 0.86f), f); c.damp *= mix(1.0f, 0.40f, f); }          // 断下去的斜面冲着光，也压
static const inkline INK[] = {{1, 0.90f, 0.030f, 0.00f, -0.18f, 1}, {1, 2.60f, 0.024f, 0.00f, -0.16f, 2}};
#include "pave.hpp"
static float adze(v3 p, v3 n) {                                          // 一道一道斜錾印，断断续续；人走得多的地方磨没了
	if (n.y < 0.80f || p.z > 0.70f) return 0.0f;
	const float a = 0.55f, s = p.x * std::cos(a) + p.z * std::sin(a), t = -p.x * std::sin(a) + p.z * std::cos(a) + 0.012f * gn(V(p.x * 3.0f, 0.5f, p.z * 3.0f), 17351), w = 0.040f, q = t / w; const int i = (int)std::floor(q); const float g = q - i;
	return 0.0038f * std::pow(std::fmax(std::sin(3.14159265f * g), 0.0f), 1.5f) * step01(-0.15f, 0.25f, gn(V(s * 6.0f + rnd1(i, 17352) * 40.0f, i * 0.7f, 2.5f), 17353)) * (0.6f + 0.8f * rnd1(i, 17354)) * step01(0.20f, 0.55f, std::fabs(p.z - 0.05f));
}
