// 平路肆叁，崖顶上用的：没有石板，崖顶的石头自己就是路。石层往右头斜着插下去，跟底下那面崖是一座山；修路的人拿錾子把头顶上凿平了，硬的层一条一条高一点，软的层让水和脚磨成一道道浅沟，斜着穿过路面。
// 谁做的：天生的石头，人只凿平了头顶。怎么坏的：崖边上每一层自己断自己的，硬的探出去，软的缩进来，断茬新旧不一。
// 影子：沿口大半是平的，断开三处，宽窄不一样，右边那处断得只剩半截；面上斜着裂了几道缝；底下的斜纹一直接到崖里去。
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
struct lamina { float lo, hi, out, turn; int seed; };                 // 硬的一层：从哪到哪，沿口上探到哪儿（z），断口往右一米多探出多少
// 亮着的斜面是硬层的顶。四五道一般宽、一般斜，远看像一排爪子勾着崖沿：只留三道，左边窄的一道、当中宽的一道、右边断得只剩半截的一道
static const lamina LAM[] = {{-0.66f, -0.36f, 1.18f, 0, 1}, {-0.32f, -0.10f, 1.02f, 0, 2}, {-0.07f, 0.17f, 1.20f, -0.22f, 3}, {0.20f, 0.33f, 1.05f, 0, 4}, {0.36f, 0.70f, 1.18f, 0.08f, 5}, {0.75f, 0.89f, 0.72f, 0, 6}, {0.93f, 1.10f, 0.99f, 0, 7}, {1.12f, 1.22f, 1.06f, 0, 8}, {1.25f, 1.63f, 1.23f, 0, 9}, {1.68f, 1.79f, 0.90f, 0, 10}, {1.82f, 2.30f, 1.14f, 0, 11}};
static float reach(float x, float y, const lamina& s) {              // 断茬：一节一节的，节和节错开；越往下越往外
	const float q = (y + 0.10f * x) / (0.13f + 0.09f * rnd1(s.seed, 17321)) + s.seed * 0.37f + 30.0f; const int i = (int)std::floor(q); const float g = q - i;
	const float a = rnd1(i * 7 + s.seed * 31, 17322) - 0.5f, b = rnd1((i + 1) * 7 + s.seed * 31, 17322) - 0.5f;
	float out = s.out + s.turn * clampf(x - (s.hi - 0.20f) / 0.47f, -0.5f, 1.2f);
	if (s.seed == 9) out -= (0.235f + 0.05f * gn(V(x * 6.0f, y * 6.0f, 0.5f), 17328)) * step01(-0.012f, 0.020f, x - 3.395f + 0.22f * (y + 0.16f) + 0.060f * gn(V(0.5f, y * 7.0f, 0.5f), 17329));          // 右边那一道：尖头崩掉了，只剩半截
	return out - 0.30f * std::fmin(y + 0.05f, 0.0f) + 0.20f * mix(a, b, step01(0.80f, 1.0f, g)) * step01(0.02f, -0.10f, y) + 0.05f * gn(V(x * 2.3f, y * 2.0f, s.seed * 1.7f), 17323);
}
// 面上裂开的缝：在哪（沿口那张脸上的 x、y）、朝哪边斜、管多长、多宽、多深，右手那半往里错多少
struct rift { float x, y, a, len, w, deep, back; }; static const rift RIFT[] = {{1.190f, -0.250f, 1.22f, 0.34f, 0.0080f, 0.100f, 0.040f}, {2.420f, -0.300f, 0.80f, 0.42f, 0.0060f, 0.085f, -0.032f}, {2.980f, -0.230f, 1.62f, 0.26f, 0.0090f, 0.110f, 0.030f}, {0.300f, -0.400f, 1.00f, 0.17f, 0.0050f, 0.070f, 0.020f}};
static float rifts(v3 p, float* back) {                              // 裂缝挖掉多深；back 是两边错开的
	float cut_ = 0.0f; *back = 0.0f;
	for (const rift& r : RIFT) {
		const float dx = p.x - r.x, dy = p.y - r.y, c = std::cos(r.a), s = std::sin(r.a), u = c * dx + s * dy + 0.0f, v = s * dx - c * dy + 0.052f * gn(V(u * 4.5f, r.x * 9.0f, 0.5f), 17346) + 0.020f * (rnd1((int)std::floor((u + 2.0f) / 0.085f) + (int)(r.x * 50.0f), 17349) - 0.5f) + 0.008f * gn(V(p.x * 22.0f, p.y * 22.0f, r.x * 9.0f), 17347), on = step01(r.len, r.len - 0.10f, std::fabs(u));
		if (on <= 0.0f || std::fabs(v) > 0.30f) continue;
		cut_ = std::fmax(cut_, on * r.deep * step01(1.0f, 0.15f, std::fabs(v) / (r.w * (0.55f + 0.9f * sat(0.5f + u / r.len))))); *back += on * r.back * step01(-0.004f, 0.006f, v) * step01(0.26f, 0.16f, v);
	}
	return cut_;
}
static inline float tread(v3 p, float l) {                             // 凿平的头顶：每层自己高一点低一点，沿口上没人走的地方还毛着
	int k = 0; for (const lamina& s : LAM) if (l > 0.5f * (s.lo + s.hi)) k = s.seed; const float rim = step01(0.42f, 0.86f, p.z), wild = std::fmax(rim, step01(-0.72f, -1.02f, p.z));
	return -0.004f + 0.007f * gn(V(p.x * 1.9f, 0.5f, p.z * 2.1f), 17324) + 0.003f * gn(V(p.x * 6.0f, 0.5f, p.z * 7.0f), 17325) - 0.012f * bell(p.z - 0.12f, 0.45f) + rim * (0.050f * (rnd1(k, 17326) - 0.62f) - 0.030f) + wild * 0.012f * gn(V(p.x * 5.0f, 0.5f, p.z * 5.0f), 17327);
}
static float rock(v3 p) {
	const float side = std::fmax(0.030f + 0.012f * gn(V(0.4f, p.y * 5.0f, p.z * 2.6f), 17331) - p.x, p.x - 3.970f - 0.012f * gn(V(0.8f, p.y * 5.0f, p.z * 2.6f), 17332));
	const v3 w = p + V(gn(p * 2.3f, 17333), gn(p * 2.3f, 17334), gn(p * 2.3f, 17335)) * 0.020f;
	const float l = ply(p), top = tread(p, l), chip = 0.046f * facets(p * V(1.0f, 1.3f, 1.0f), 0.260f, 17336) + 0.022f * facets(p, 0.115f, 17337) + 0.008f * facets(p, 0.048f, 17339);
	float back; const float gap = rifts(p, &back);
	float d = 9.0f;
	for (const lamina& s : LAM) {
		const float peel = 0.013f * step01(0.02f, 0.05f, gn(V(p.x * 3.1f, 0.5f, p.z * 4.3f) + V(s.seed * 1.9f, 0, 0), 17318)) + 0.009f * step01(0.0f, 0.03f, gn(V(p.x * 6.5f, 1.5f, p.z * 8.0f) + V(s.seed * 2.3f, 0, 0), 17319));          // 层面上一张一张揭掉的薄皮，留下一道道毛边
		const float a = std::fmax(s.lo - l, l - s.hi + peel * step01(0.30f, 0.55f, p.z)) + 0.006f * gn(p * 9.0f, 17338); if (a > 0.20f) continue;
		// 横着断的缝：把长的层分成两三截，错开一点点
		const float jq = p.z / (0.62f + 0.5f * rnd1(s.seed, 17341)) + s.seed * 0.43f + 20.0f + 0.10f * gn(V(l * 6.0f, 0.5f, s.seed * 1.3f), 17342); const int ji = (int)std::floor(jq); const float off = 0.012f * (rnd1(ji + s.seed * 57, 17343) - 0.5f);
		const float y = p.y - top - off * step01(0.0f, 0.4f, std::fabs(p.z)), z = (w.z - reach(w.x, w.y, s) + chip + gap + back) * 0.92f;
		d = std::fmin(d, smax(smax(a * 0.95f, z, 0.012f), y, 0.012f));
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
