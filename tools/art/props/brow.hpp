#pragma once
// 崖边路底下的崖身：第一章 x 92 到 119，路和下崖的台阶都在它身上，一整座，切成三件（brow_a 左、brow_b 中、brow_c 右），三件用的是这同一个形状。
// 石层整个往右下斜三十三度七，跟台阶一个斜法。左边是一整块黑，往右一层一层断在半空，越掏越薄，到台阶口只剩一米；掏空的地方看得见里头还有一层石头。
// 台阶底下那一层硬的一直斜到水边，压在一块大石脚上。照主美的小样 V12、V13、C1（一间一幅画_12-30/主美_构图小样）。
// 坐标：底下的函数里 x 是第一章的 x，y 从路面（2.33）量起，z 朝镜头。三件各自的原点：x = AT，路中线，路面。
// 写之前先定：AT、FROM、TO（顺着石层量，从哪道缝到哪道缝）、BOX、FLOOR_Y
#include "cliff.hpp"
#include "scan.hpp"

static inline v3 W(v3 p) { return V(p.x + AT, p.y, p.z); }
static const float SD = 0.5547f, CD = 0.83205f;             // 斜三十三度七：台阶四米八下三米二
static const v3 LAY = norm(V(SD, CD, 0.05f));
static inline float lvl(v3 w) { return SD * (w.x - 110.6f) + CD * w.y; }                   // 在石层里多高：0 是台阶的尖连成的那条线
static inline float along(v3 w) { return CD * (w.x - 110.6f) - SD * w.y; }                 // 顺着石层往右下多远：0 是台阶口
static float bed(v3 p) { const v3 w = W(p); return lvl(w) + 0.05f * w.z + 0.05f * gn(w * 0.7f, 71) + 0.012f * gn(w * 2.9f, 72); }
// 一层一层：顶、底（lvl）、右头断在哪儿（along，在顶上那儿量）、断口往里歪多少、前脸在哪儿、越往里断得越早还是越晚
struct sheet { float hi, lo, end, lean, z, twist; };
static const sheet C_[] = {
	{-0.40f, -1.08f, 40.0f, 0.0f, 1.60f, 0.0f},                // 台阶底下那一层：硬，一直斜到水边
	{-1.06f, -1.46f, 0.30f, 0.50f, 1.44f, 0.10f},
	{-1.44f, -1.74f, -1.20f, 0.2f, 1.18f, 0.0f},               // 软的，往里缩
	{-1.72f, -2.62f, -0.42f, 0.42f, 1.68f, -0.16f},
	{-2.60f, -2.98f, -2.60f, 0.0f, 1.20f, 0.0f},
	{-2.96f, -4.72f, -1.72f, 0.66f, 1.74f, 0.14f},             // 大的一层
	{-4.70f, -5.12f, -4.60f, 0.1f, 1.26f, 0.0f},
	{-5.10f, -6.02f, -3.35f, 0.30f, 1.96f, -0.10f},            // 探出来的一道
	{-6.00f, -8.30f, -4.75f, 0.55f, 1.58f, 0.10f},             // 最大的一层，素的
	{-8.28f, -8.78f, -7.30f, 0.0f, 1.22f, 0.0f},
	{-8.76f, -10.15f, -5.95f, 0.40f, 1.90f, 0.12f},
	{-10.13f, -12.7f, -7.10f, 0.45f, 1.62f, 0.0f},
	{-12.68f, -13.1f, -8.8f, 0.0f, 1.25f, 0.0f},
	{-13.08f, -18.0f, -7.8f, 0.2f, 1.86f, 0.0f},
};
// 掉下去的块：从探出来的那几道上崩走的，让斜着的亮边断开（lvl、along、z、三个半长、歪多少）
struct chip_ { float s, t, z, hs, ht, hz, lean; };
static const chip_ GONE[] = { {-3.15f, -7.10f, 1.80f, 0.42f, 0.75f, 0.42f, 0.5f}, {-5.10f, -9.20f, 2.0f, 0.62f, 0.95f, 0.46f, -0.4f}, {-5.35f, -5.55f, 2.0f, 0.38f, 0.42f, 0.40f, 0.6f}, {-9.0f, -9.6f, 2.0f, 0.55f, 0.9f, 0.5f, 0.3f},
	{-1.95f, -4.4f, 1.75f, 0.30f, 0.62f, 0.34f, -0.5f}, {-8.55f, -13.2f, 2.0f, 0.60f, 0.8f, 0.5f, 0.5f}, {-3.3f, -12.6f, 1.8f, 0.5f, 1.1f, 0.40f, -0.3f}, {-0.95f, 1.6f, 1.75f, 0.24f, 0.5f, 0.28f, 0.4f}, {-0.92f, 4.2f, 1.75f, 0.22f, 0.8f, 0.30f, -0.4f} };
static float missing(v3 w) {
	const float s = lvl(w), t = along(w); float d = 9;
	for (const chip_& c : GONE) d = std::fmin(d, std::fmax(std::fmax(std::fabs(s - c.s) - c.hs, std::fabs(t - c.t + c.lean * (s - c.s)) - c.ht), std::fabs(w.z - c.z) - c.hz));
	return d;
}
static inline float deep_z(float x) { return -1.10f - 0.95f * step01(103.0f, 108.5f, x) * step01(115.5f, 111.0f, x); }                  // 掏空的地方里头那面：当中最深，两边浅
static float strata(v3 w) {
	const float s = lvl(w), t = along(w), in = deep_z(w.x), rim = w.x - 115.4f + 0.4f * notches(w.y + 9.0f, 1.1f, 640); float d = 9;
	for (const sheet& c : C_) {
		const float up = s - c.hi, low = c.lo - s; if (std::fmax(up, low) > std::fmin(d, 0.9f) + 0.1f) continue;
		const int id = (int)(c.hi * -10);
		const float jog = 0.16f * (notches(t + 0.3f * w.z + 60.0f, 2.3f, 900 + id) - 0.45f);                                                   // 同一层里一块一块前后错一点
		const float end = (t - c.end - c.lean * (s - c.hi) - c.twist * (1.6f - w.z) - 0.22f * (notches(w.z + 20.0f, 0.95f, 700 + id) - 0.4f)) / std::sqrt(1.0f + c.lean * c.lean + c.twist * c.twist);
		const float front = w.z - c.z - jog, back = std::fmax(w.z - in - 0.62f * (c.z - 1.55f) - 1.6f * jog, rim);                              // 里头那面也是同样的层，也一道一道进出
		d = std::fmin(d, smax(smax(up, low, 0.03f), std::fmin(smax(end, front, 0.03f), back), 0.03f));
	}
	return carve(d, missing(w), 0.02f);
}
// 台阶底下的石脚：站在水里，往前铺开一块，挡在水边
static const plane LEG[] = { thru(V(-0.93f, 0.36f, 0.05f), V(113.35f, -3.25f, 0.4f)), thru(V(0.90f, 0.42f, 0.10f), V(116.75f, -3.70f, 0.6f)), thru(V(0.04f, 0.06f, 1.0f), V(115.0f, -3.4f, 1.66f)), thru(V(0.10f, 1.0f, 0.02f), V(115.4f, -3.74f, 0.0f)) };
static const plane TOE1[] = { thru(V(-0.95f, 0.30f, 0.10f), V(113.30f, -3.42f, 2.4f)), thru(V(0.30f, 0.95f, 0.06f), V(115.3f, -3.34f, 2.2f)), thru(V(0.86f, 0.50f, 0.10f), V(117.35f, -3.95f, 2.3f)), thru(V(0.10f, 0.22f, 0.97f), V(115.4f, -3.5f, 2.72f)) };
static const plane TOE2[] = { thru(V(-0.90f, 0.42f, 0.10f), V(115.2f, -4.0f, 2.3f)), thru(V(0.42f, 0.90f, 0.10f), V(117.6f, -3.72f, 2.1f)), thru(V(0.90f, 0.42f, 0.10f), V(118.95f, -4.50f, 2.2f)), thru(V(-0.10f, 0.26f, 0.96f), V(117.4f, -4.0f, 2.50f)) };
static float foot(v3 w) {
	if (w.x < 110.0f) return 9;
	float d = inside(w, LEG, 4, 0.05f);
	d = std::fmin(d, smax(inside(w, TOE1, 4, 0.05f), 1.0f - w.z, 0.05f));
	return std::fmin(d, smax(inside(w, TOE2, 4, 0.05f), 0.9f - w.z, 0.05f));
}
static float form(v3 w) { return smin(strata(w), foot(w), 0.02f); }
static float torn(v3 w) {                                    // 哪儿碎：断口、崩掉的地方；大面整着
	const float s = lvl(w), t = along(w); float g = std::fabs(missing(w)) + 0.06f;
	for (const sheet& c : C_) if (c.hi - c.lo > 0.5f && c.end < 30) g = std::fmin(g, std::hypot(std::fmax(std::fmax(s - c.hi, c.lo - s), 0.0f), t - c.end - c.lean * (s - c.hi)) + 0.08f);
	return sat(step01(0.62f, 0.08f, g) + 0.35f * step01(0.24f, 0.44f, gn(w * V(0.5f, 0.7f, 0.5f), 95)));
}
static const shards S = shatter(V(106.0f, -3.4f, 0.0f), V(18.0f, 10.0f, 3.6f), LAY, 5, {V(5.6f, 2.6f, 1.8f), V(0.42f, 0.30f, 0.32f), 0.042f, 3.0f, 0.16f, 0.12f}, 53, torn);
static float roof(v3 w) {                                    // 顶上：路底下的台面，过了台阶口跟着台阶斜下去，再到水边那段平地
	const float d = smax(w.y - SHELF - 0.018f * gn(w * V(1.6f, 0, 1.6f), 9), lvl(w) + 0.50f + 0.02f * gn(w * 1.4f, 10), 0.03f) + 0.10f * step01(1.62f, 2.2f, w.z);
	return w.x < 114.0f ? d : std::fmin(d, w.y + 3.80f - 1.2f * step01(1.55f, 1.75f, w.z));
}
static inline float joint(v3 w, float t) { return along(w) - t + 0.11f * gn(w * 0.8f, 31) + 0.04f * gn(w * 2.6f, 32); }                     // 两件中间那道缝：两边用同一条
static float base(v3 p) {
	const v3 o = W(p), w = warped(o, 1.9f, 0.08f, 1);
	float d = cracked(w, S, form);
	d += 0.07f * chips(o * V(1.0f, 0.6f, 1.0f), 1.15f, 21) + 0.045f * fbm(o * 0.62f, 2, 77);
	const float bite = 0.30f * sat(1.5f * notches(o.x + 0.12f * gn(o * 1.3f, 12), 0.85f, 147) - 0.55f) * step01(1.60f, 1.74f, o.z + 0.05f * gn(o * 2.3f, 13));
	d = smax(d, roof(o) + (o.x < 110.6f ? bite : 0.0f), 0.035f);
	d = smax(d, 92.3f + 0.45f * (notches(o.y + 11.0f, 1.3f, 125) - 0.4f) + 0.35f * std::fmax(o.z - 0.6f, 0.0f) - o.x, 0.03f);                   // 左头往里折
	return std::fmax(d, std::fmax(joint(w, TO), -joint(w, FROM)) + 0.012f);
}
static float fresh(v3 p) { const v3 w = W(p); return step01(0.16f, 0.02f, std::fabs(missing(w))) * step01(-0.45f, 0.05f, gn(w * 0.9f, 91)); }
static float zone(v3 p) { const v3 w = W(p); return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(w.x * 0.75f, w.y * 0.10f, w.z * 0.4f + 5.0f), 87)); }
// 台面要平：路压在上头；两件相接的缝跟前不贴起伏，两边才对得上；断口和底下的面只贴四成，不然一层一层的断头揉成圆的，像手指头
static inline v3 lull(v3 p) { const v3 w = W(p); const float k = step01(0.05f, 0.55f, std::fmin(std::fabs(joint(w, FROM)), std::fabs(joint(w, TO)))); return V(0.35f, 0.40f * step01(-0.72f, -1.15f, p.y), 1) * k; }
#define LULL(p) lull(p)
