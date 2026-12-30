#pragma once
// 崖边路底下的崖身：第一章 x 92 到 108，一整座，切成两件（brow_a 左、brow_b 右），两件用的是这同一个形状。再往右托着台阶的那截是路和桥的 zc_step_ledge。
// 石层整个往右下斜三十三度七，跟台阶一个斜法。左边是一整块黑，往右一层一层断在半空，越掏越薄；当中从 x 96 到 105.5 是掏空的，看得见里头还有一层石头。
// 掏空的顶是一个层面：顺着石层斜着往右下收，到 x 107.5 落进水里（-1.25），那以上的石层一直连到台阶底下去。主美 12-30 定的。
// 坐标：底下的函数里 x 是第一章的 x，y 从路面（2.33）量起，z 朝镜头。三件各自的原点：x = AT，路中线，路面。
// 写之前先定：AT、FROM、TO（顺着石层量，从哪道缝到哪道缝）、BOX、FLOOR_Y
#include "cliff.hpp"
#include "pile.hpp"
#include "scan.hpp"

static inline v3 W(v3 p) { return V(p.x + AT, p.y, p.z); }
static const float SD = 0.5547f, CD = 0.83205f;             // 斜三十三度七：台阶四米八下三米二
static const v3 LAY = norm(V(SD, CD, 0.05f));
static inline float lvl(v3 w) { return SD * (w.x - 110.6f) + CD * w.y; }                   // 在石层里多高：0 是台阶的尖连成的那条线
static inline float along(v3 w) { return CD * (w.x - 110.6f) - SD * w.y; }                 // 顺着石层往右下多远：0 是台阶口
static float bed(v3 p) { const v3 w = W(p); return lvl(w) + 0.05f * w.z + 0.05f * gn(w * 0.7f, 71) + 0.012f * gn(w * 2.9f, 72); }
// 一层一层：顶、底（lvl）、右头断在哪儿（along，在顶上那儿量）、断口往里歪多少、前脸在哪儿、越往里断得越早还是越晚
struct sheet { float hi, lo, end, lean, z, twist; };
// 掏空的顶以上（lvl -4.7 往上）几层是连着的，一直过 x 108。底下的断在半空，从右往左是两口大的加一口小的（主美定的：大小差一倍以上，最深那口在 x 99 到 103）：
// 每一口的顶都是一个层面，顺着石层往右下斜；左边是垂直着石层的断口。一口跟一口当中垂下来一块厚的
static const sheet C_[] = {
	{0.60f, -1.42f, 40.0f, 0.0f, 1.44f, 0.0f},
	{-1.40f, -2.54f, 40.0f, 0.0f, 1.40f, 0.0f},
	{-2.52f, -2.66f, 40.0f, 0.0f, 1.12f, 0.0f},                // 软的一道：在 x 108 上是路面往下 1.31 到 1.44，跟路和桥那件对得上
	{-2.64f, -3.43f, 40.0f, 0.0f, 1.43f, 0.0f},
	{-3.41f, -3.53f, 40.0f, 0.0f, 1.14f, 0.0f},                // 又一道：2.37 到 2.49
	{-3.51f, -4.70f, 40.0f, 0.0f, 1.46f, 0.0f},                // 右边那口的顶：从 x 103.7 到水边，一条干净的长斜线
	{-4.68f, -5.00f, -5.20f, 0.0f, 1.34f, 0.0f},
	{-4.98f, -6.10f, -4.90f, 0.07f, 1.60f, -0.08f},            // 头一块垂着的，尖在 x 103.1、路面往下 2.35；它的底就是当中那口的顶
	{-6.08f, -6.46f, -9.02f, 0.0f, 1.32f, 0.0f},               // 当中那口最深，顶到路底下
	{-6.44f, -7.62f, -8.84f, -0.06f, 1.62f, 0.10f},
	{-7.60f, -7.76f, -9.04f, 0.0f, 1.42f, 0.0f},
	{-7.74f, -8.92f, -8.66f, 0.10f, 1.84f, 0.12f},             // 第二块垂着的，探得最靠前，尖在 x 98.4
	{-8.90f, -9.22f, -10.12f, 0.0f, 1.40f, 0.0f},              // 左边那口小的
	{-9.20f, -10.42f, -9.90f, 0.08f, 1.68f, -0.08f},
	{-10.40f, -10.76f, -10.35f, 0.0f, 1.44f, 0.0f},
	{-10.74f, -12.60f, -9.92f, 0.10f, 1.90f, 0.10f},
	{-12.58f, -12.96f, -10.9f, 0.0f, 1.46f, 0.0f},
	{-12.94f, -18.0f, -10.4f, 0.10f, 1.74f, 0.0f},
};
// 掉下去的块：从探出来的那几道上崩走的，让斜着的亮边断开（lvl、along、z、三个半长、歪多少）
struct chip_ { float s, t, z, hs, ht, hz, lean; };
static const chip_ GONE[] = { {-4.70f, -3.05f, 0.9f, 0.20f, 0.70f, 1.6f, 0.2f}, {-2.60f, -3.30f, 1.65f, 0.26f, 0.62f, 0.30f, 0.4f}, {-4.55f, -1.55f, 1.75f, 0.34f, 0.60f, 0.36f, -0.5f}, {-6.12f, -4.90f, 1.7f, 0.20f, 0.26f, 0.7f, 0.5f},
	{-8.95f, -8.62f, 1.9f, 0.22f, 0.34f, 0.5f, -0.4f}, {-7.70f, -11.9f, 2.0f, 0.50f, 0.95f, 0.42f, 0.3f}, {-10.6f, -14.4f, 1.95f, 0.42f, 1.0f, 0.36f, -0.3f}, {-12.8f, -12.4f, 2.0f, 0.50f, 0.8f, 0.42f, 0.4f} };
static float missing(v3 w) {
	const float s = lvl(w), t = along(w); float d = 9;
	for (const chip_& c : GONE) d = std::fmin(d, std::fmax(std::fmax(std::fabs(s - c.s) - c.hs, std::fabs(t - c.t + c.lean * (s - c.s)) - c.ht), std::fabs(w.z - c.z) - c.hz));
	return d;
}
// 掏空的地方里头那面石壁：z -3 到 -5，一块一块前后错着，把后头的天挡死。看穿了就成一座天生桥，那是设定里不许的。右头跟着顶往前收，收到水边
static inline float deep_z(v3 w, float t, int id) { const float k = step01(94.8f, 97.6f, w.x) * step01(107.7f, 104.9f, w.x); return -1.10f - k * (2.75f + 1.15f * (notches(t + 0.25f * lvl(w) + 71.0f, 2.3f, 1300 + id) - 0.45f)); }
static inline float steps(float y, float h) { const float t = y / h, i = std::floor(t); return h * (i + 0.5f + step01(0.80f, 0.97f, t - i)); }          // 一级一级的
static float strata(v3 w) {
	const float s = lvl(w), t = along(w), rim = -9.0f; float d = 9;
	for (const sheet& c : C_) {
		const float up = s - c.hi, low = c.lo - s; if (std::fmax(up, low) > std::fmin(d, 0.9f) + 0.1f) continue;
		const int id = (int)(c.hi * -10);
		const float jog = 0.13f * (notches(t + 0.3f * w.z + 60.0f, 2.9f, 900 + id) - 0.45f);                                                   // 同一层里一块一块前后错一点
		const float end = (t - c.end - c.lean * (s - c.hi) - c.twist * (21.6f + 0.3f * s - steps(w.z + 20.0f + 0.3f * s, 0.80f)) - 0.30f * (notches(w.z + 20.0f + 0.3f * s, 0.80f, 700 + id) - 0.4f) - 0.12f * (notches(s + 60.0f, 0.21f, 720 + id) - 0.5f)) / std::sqrt(1.0f + c.lean * c.lean + c.twist * c.twist);
		// 崖沿：离路面一米以内往外探，探到 z 2.04，路沿的石板（厚七十厘米、前沿 1.94）整块坐在石头上，底下不露一截板底；软的那几道照样缩进去
		const float brim = step01(-1.35f, -0.62f, w.y) * step01(107.4f, 106.4f, w.x), face = mix(c.z, 2.04f - (c.hi - c.lo < 0.6f ? 0.12f : 0.0f), brim);
		const float front = w.z - face - jog * (1.0f - 0.45f * brim), back = std::fmax(w.z - deep_z(w, t, id % 7) - 0.9f * (c.z - 1.55f) - 1.6f * jog, rim);                              // 里头那面也是同样的层，也一道一道进出
		d = std::fmin(d, smax(smax(up, low, 0.02f), std::fmin(smax(end, front, 0.02f), back), 0.02f));
	}
	d = carve(d, missing(w), 0.02f);
	// 最深那口顶到路底下（x 99.4 到 100.9）：石板底下卡着一块石头托住，底边顺着层理斜，断成两截，不露一条平直的板底
	const float q = w.x - 100.15f + 0.10f * gn(V(1.0f, w.y * 1.7f, w.z * 1.3f), 41), hem = 0.92f + 0.24f * q + 0.17f * step01(0.0f, 0.04f, q - 0.16f + 0.30f * (w.z - 1.6f)) + 0.03f * gn(w * 2.3f, 43);
	return std::fmin(d, smax(smax(-w.y - hem, w.y + 0.55f, 0.02f), smax(std::fabs(q) - 1.45f, std::fmax(w.z - 1.98f + 0.09f * notches(w.x + 70.0f, 0.62f, 44), -1.2f - w.z), 0.02f), 0.02f));
}
// 路沿外头翘上来的几道石层头（z 1.62 往前，最高到路面往下十二厘米）：路基坐在石头里，不是搁在一条直线上。左边是立着的断口，顶上顺着层理往右下斜
struct horn { float x, top, z, thick, run; };                 // 尖在哪儿、多高、探到哪儿、这一层多厚、往右下多长
static const horn H_[] = { {93.35f, -0.13f, 1.94f, 0.62f, 2.5f}, {97.20f, -0.22f, 1.90f, 0.46f, 1.7f}, {101.95f, -0.40f, 1.76f, 0.30f, 0.9f}, {104.90f, -0.27f, 1.80f, 0.44f, 1.5f} };
static float horns(v3 w) {
	float d = 9;
	for (const horn& h : H_) {
		const v3 q = w - V(h.x, h.top, 0); if (std::fabs(q.x) > 3.4f || std::fabs(q.y) > 3.0f) continue; const int id = (int)(h.x * 10);
		const float s = SD * q.x + CD * q.y, t = CD * q.x - SD * q.y, n = notches(t + 20.0f, 0.42f, id);
		const float top = s + 0.10f * (n - 0.3f), left = -t - 0.10f * notches(s + 20.0f, 0.23f, id + 1), right = t - h.run + 0.4f * (notches(s + 9.0f, 0.2f, id + 3) - 0.5f);
		const float face = w.z - h.z + 0.14f * notches(t + 9.0f + 0.4f * s, 0.55f, id + 2) + 0.06f * std::fmax(t, 0.0f), back = 1.625f - w.z;
		const float blunt = q.y + 0.09f + 0.07f * notches(q.x + 9.0f, 0.22f, id + 5) + 0.10f * q.x;                                                      // 尖上磕掉一块
		d = std::fmin(d, smax(smax(smax(std::fmax(top, blunt), -s - h.thick, 0.015f), std::fmax(left, right), 0.015f), std::fmax(face, back), 0.02f));
	}
	return d;
}
static float form(v3 w) { return strata(w); }
static float torn(v3 w) {                                    // 哪儿碎：断口、崩掉的地方；大面整着
	const float s = lvl(w), t = along(w); float g = std::fabs(missing(w)) + 0.06f;
	for (const sheet& c : C_) if (c.hi - c.lo > 0.5f && c.end < 30) g = std::fmin(g, std::hypot(std::fmax(std::fmax(s - c.hi, c.lo - s), 0.0f), t - c.end - c.lean * (s - c.hi)) + 0.08f);
	return sat(step01(0.62f, 0.08f, g) + 0.35f * step01(0.24f, 0.44f, gn(w * V(0.5f, 0.7f, 0.5f), 95)));
}
static const shards S = shatter(V(106.0f, -3.4f, 0.0f), V(18.0f, 10.0f, 3.6f), LAY, 5, {V(5.6f, 2.6f, 1.8f), V(0.42f, 0.30f, 0.32f), 0.042f, 3.0f, 0.16f, 0.12f}, 53, torn);
static float roof(v3 w) {                                     // 顶上。路底下插进路基四十厘米（到 -0.20），不漏光；路沿外头（z 1.62 往前）自己就是崖沿，在 -0.28 上下高低错着。这样两种路都接得上：路和桥的路块，或者只有一张薄路面的
	const float t = along(w), out_ = step01(1.56f, 1.62f, w.z), n = notches(t + 30.0f + 0.2f * w.z, 0.85f, 151);
	return w.y + mix(0.20f, 0.36f - 0.17f * n + 0.05f * gn(w * V(2.1f, 0, 2.1f), 9), out_);
}
// 两件中间那道缝：两边用同一条，每层石头各断在各的地方，错在层理上，看着就是石头自己的竖缝。放在左边整块实心的地方，掏空那三口全在 brow_b 里
static inline float joint(v3 w, float t) {
	static const float J[][2] = {{-7.75f, 0.62f}, {-8.91f, -0.50f}, {-9.21f, -0.24f}, {-10.41f, 0.42f}, {-10.75f, 0.24f}};
	const float s = lvl(w); float o = -0.28f; for (const auto& j : J) o += j[1] * step01(0.03f, -0.03f, s - j[0]);
	return along(w) - t - o + 0.06f * gn(w * 0.8f, 31) + 0.025f * gn(w * 2.6f, 32);
}
static float base(v3 p) {
	const v3 o = W(p), w = warped(o, 1.9f, 0.05f, 1);
	float d = cracked(w, S, form);
	d += 0.035f * chips(o * V(1.0f, 0.6f, 1.0f), 1.15f, 21) + 0.030f * fbm(o * 0.62f, 2, 77);
	d = std::fmin(smax(d, roof(o), 0.035f), horns(w) + 0.022f * chips(o * V(1.0f, 0.7f, 1.0f), 0.55f, 27));
	d = smax(d, 92.3f + 0.45f * (notches(o.y + 11.0f, 1.3f, 125) - 0.4f) + 0.35f * std::fmax(o.z - 0.6f, 0.0f) - o.x, 0.03f);                   // 左头往里折
	const float in = o.x - 107.92f + 0.05f * gn(o * 1.9f, 33);                                                                                   // 右头搭进路和桥那件三十来厘米，搭进去的缩在人家的脸后头
	d = smax(d, std::fmax(in - 0.36f, std::fmin(in * 3.0f, o.z - 1.20f)), 0.03f); d = smax(d, std::fmin(o.x - 107.1f, o.y + 0.60f), 0.02f);              // 右头半米让出来：路和桥那件的左头是露着路基的
	d = std::fmax(d, -joint(w, FROM)); const float j = joint(w, TO); return std::fmin(std::fmax(d, j), std::fmax(d + 0.03f, j - 0.07f));                   // 右头伸七厘米的舌头，缩在人家脸后头三厘米：缝里看不见天
}
static float fresh(v3 p) { const v3 w = W(p); return step01(0.16f, 0.02f, std::fabs(missing(w))) * step01(-0.45f, 0.05f, gn(w * 0.9f, 91)); }
static float zone(v3 p) { const v3 w = W(p); return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(w.x * 0.75f, w.y * 0.10f, w.z * 0.4f + 5.0f), 87)); }
// 台面要平：路压在上头；两件相接的缝跟前不贴起伏，两边才对得上；断口和底下的面只贴四成，不然一层一层的断头揉成圆的，像手指头
static inline v3 lull(v3 p) { const v3 w = W(p); const float k = step01(0.05f, 0.55f, std::fmin(std::fabs(joint(w, FROM)), std::fabs(joint(w, TO)))); const float in = mix(0.35f, 1.0f, step01(0.6f, 1.4f, p.z)); return V(0.22f * in, 0.22f * in * step01(-0.45f, -0.80f, p.y), 1) * (k * step01(1.52f, 1.60f, p.z + 9.0f * step01(-0.24f, -0.40f, p.y))); }
#define LULL(p) lull(p)
