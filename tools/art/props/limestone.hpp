// 石灰岩的皮：薄层、水窝、蚀坑、崩口、裂缝、缝合线、地衣、墨一样的黑水痕、脚下的苔。几块石头共用，看着才是同一座山上的。
// 用它的 .cpp 先写好：
//   bed(p)      岩层里的高低（层是斜的，不一定等于 p.y）
//   fresh(p)    新崩开没多久的地方（0 到 1）：棱利、颜色浅、没坑没苔
//   CRACK[]     几道大节理：朝哪、离原点多远、多歪、开多大
//   SEAM[]      缝合线在哪几层：bed 的高、齿高、齿宽
//   LOW         苔从地面往上长到多高（米）
//   FOOT(p)     离自己脚下多高，不写就是 p.y（地面这类往下长的要另给）
//   INK[]       几道黑水痕，一道一道定
//   crown(p)    离自己的顶多近（1 在顶上，0 往下）：常年淋雨的顶是发黑的，轮廓才从雾里跳出来
//   sore(p)     哪儿长蚀坑（0 到 1）：岩层底下、背风的地方多，平的大面留着歇眼
//   FILM        水走过的地方淡淡灰一层，要不要（新崩下来的散石不要）
//   PITS        蚀坑多不多、深不深（大石头 1，小块的少些，不然像海绵）
#pragma once
#include "core.hpp"
#include "erode.hpp"                 // G、SCAR

#ifndef FOOT
#define FOOT(p) (p).y
#endif
#ifndef SOGGY
#define SOGGY 0.0f                   // 整块多湿几成：躺在泥水里的碎石写 0.25，正面也是黑的
#endif
#ifndef DENT
#define DENT 1.0f                    // 水窝（指头印那么大的浅凹）多深：整面朝着光的大坡写小些，不然像锤子敲过的
#endif
#ifndef SUNLIT
#define SUNLIT(p, n) 1.0f                 // 一大片正对着光的面拍出来白过头（量出来过 8）：在这里写到 0.7 上下，只压那一片
#endif
#ifndef FINE
#define FINE 1.0f                    // 坑、水窝、崩口、麻面整体细几倍：三十厘米以下的小石头写 1.8，不然小石头上长着大石头的坑，像海绵
#endif
#ifndef DRYCUT
#define DRYCUT 0.0f                 // 新断口多毛（0 到 1）：断面朝着光又挂着水，拍出来是一片白，压颜色压不下去，得让它毛、让它挂不住水。朝右上的大断面写 1
#endif
#ifndef WETROUGH
#define WETROUGH 0.40f               // 挂着水的地方多滑
#endif
#ifndef HANG
#define HANG(p) gn(V((p).x * 21.0f, (p).y * 1.7f, (p).z * 21.0f), 221)                              // 水从沿上往下挂的一缕一缕。又大又平的一面上会挂得太匀，像搓衣板，自己另写
#endif
#ifndef FLOWN
#define FLOWN(p, f) (f)                                               // 淋雨算出来的水，在哪儿照用、哪儿收掉几成
#endif
// 苔和泥长在哪儿：脚下、朝天又背风的台子上
#ifndef MOSSY
#define MOSSY(p) 1.0f                    // 苔肯不肯长：新掰开的断面写小，苔是一粒粒鼓出来的，长在平断面上像鱼鳞
#endif
static float moss_at(v3 p, v3 n) {
	float low = step01(LOW, LOW * 0.08f, FOOT(p) + LOW * 0.38f * gn(p * 5.0f, 171)), top = step01(0.45f, 0.85f, n.y) * step01(LOW * 3.6f, LOW * 1.7f, FOOT(p)) * step01(0.0f, 0.25f, gn(p * 3.3f, 173));
	return sat(std::fmax(low * step01(-0.35f, 0.25f, n.y + 0.9f * gn(p * 9.0f, 175)), 0.9f * top)) * MOSSY(p);
}
static float sut(v3 p) {
	float y = bed(p), r = 9.0f;
	for (const seam& q : SEAM) r = std::fmin(r, std::fabs(suture(y - q.y, p, q.tall, q.wide, q.seed)));
	return r;
}

// 薄薄的沉积层：厚薄不一，硬的凸一点、软的凹一点
static float leaf_bed(v3 p) {
	float y = bed(p) + 0.004f * gn(p * 13.0f, 185);
	return 0.55f * gn(V(0.3f, y * 34.0f, 0.7f), 187) + 0.45f * gn(V(2.3f, y * 95.0f, 4.7f), 189);
}
static float lichen(v3 p, v3 n, float* rim) {
	*rim = 0;
	float grow = step01(-0.35f, 0.15f, n.y);
	if (grow <= 0) return 0;
	grow *= step01(-0.05f, 0.25f, gn(p * 2.3f + V(0, 3, 0), 217));
	if (grow <= 0) return 0;
	cell li = worley(p * 13.0f + V(gn(p * 34.0f, 211), gn(p * 34.0f, 212), gn(p * 34.0f, 213)) * 0.30f, 215);
	float r = 0.14f + 0.34f * sqr(rnd(li.id)), q = li.f1 / r;
	float w = grow * (rnd(mixh(li.id + 3)) < 0.62f ? 1.0f : 0.0f);
	*rim = w * bell(q - 1.0f, 0.12f);
	return w * step01(1.02f, 0.86f, q);
}

// 湿到几成：淋着的、水淌过的、脚下溅着的是湿的，发黑发亮；檐底下干着，浅、糙。干湿交界往下挂一缕一缕
static float soaked(v3 p, v3 n, float flow, float hang, float rag) {
	float beat = rained(p, n) * sat(0.34f + 0.95f * (n.y * 0.98f + n.x * 0.17f));
	float splash = 0.55f * step01(LOW * 1.6f, LOW * 0.3f, FOOT(p));
	return step01(0.24f, 0.62f, beat + 0.75f * sat(flow * (1.0f + 0.5f * hang)) + splash + SOGGY + 0.20f * hang + 0.22f * rag);
}

static float rock_skin(v3 p) {
	float d = body(p);
	if (d > 0.04f || d < -0.04f) return d;
	v3 n = G.up(p, 0.012f);
	float f = fresh(p), old = 1.0f - f;
	// 薄层
	d -= (0.0020f + 0.0014f * f) * leaf_bed(p) * step01(0.95f, 0.5f, std::fabs(n.y)) * step01(-0.35f, 0.25f, gn(p * 3.1f, 119));
	// 水窝：指头印那么大的浅凹，一片一片的
	float dent = old * step01(-0.10f, 0.25f, gn(p * 2.7f, 109));
	if (dent > 0) d += 0.0036f / FINE * DENT * dent * step01(0.70f, 0.05f, worley(p * V(19, 13, 19) * FINE, 107).f1);
	// 蚀坑：成群，不匀，边是利的
	float where = step01(-0.10f, 0.34f, gn(p * 2.4f + V(5, 0, 0), 113) + 0.30f * gn(V(0.7f, bed(p) * 14.0f, 0.2f), 115)) * old * PITS * sore(p);
	v3 w = p * FINE; w = w + V(gn(w * 26.0f, 121), 0.6f * gn(w * 26.0f, 122), gn(w * 26.0f, 123)) * 0.016f;
	float hole = fbm(w * V(25.0f, 17.0f, 25.0f), 2, 127, 0.45f), hole2 = fbm(w * V(66.0f, 52.0f, 66.0f), 2, 129, 0.5f), hole3 = gn(w * 150.0f, 131);
	d += 0.0080f / FINE * PITS * step01(mix(0.62f, 0.24f, where), mix(0.80f, 0.44f, where), hole);
	d += 0.0045f / FINE * mix(0.4f, 1.0f, PITS) * step01(mix(0.46f, 0.10f, where), mix(0.60f, 0.28f, where), hole2);
	d += 0.0016f / FINE * step01(mix(0.45f, 0.10f, where), mix(0.65f, 0.40f, where), hole3);
	// 崩掉的小片：平的，边利
	float chip = step01(0.10f, 0.22f, gn(p * 4.2f + V(0, 6, 2), 135));
	if (chip > 0) d -= chip / FINE * (0.0075f * chips(p * V(1.0f, 1.3f, 1.0f), 0.060f / FINE, 137) + 0.0035f * chips(p, 0.024f / FINE, 139));
	// 裂缝：几道大的节理，走一段断一段，缝边崩了口
	float h, c = 0;
	for (const crack& k : CRACK) {
		float j = joint(p, k.n, k.at, k.wob, k.seed, &h);
		c = std::fmax(c, k.open * h * bell(j, 0.0014f + 0.0036f * step01(0.0f, 0.4f, gn(p * 12.0f, k.seed + 4))));
	}
	d += 0.0090f * c;
	float line = step01(-0.05f, 0.15f, gn(p * 2.6f, 159));
	if (line > 0) d += 0.0030f * bell(sut(p), 0.0019f) * line;
	// 细麻面
	d += (0.0017f * old + 0.0007f) / FINE * fbm(p * 44.0f * FINE, 4, 161, 0.68f) + 0.0006f * gn(p * 230.0f, 167);
	// 地衣薄薄一层壳
	float rim, li = lichen(p, n, &rim);
	d -= 0.0008f * li + 0.0008f * rim;
	// 苔是长在外头的，鼓出来一层，绒的
	float m = moss_at(p, n);
	if (m > 0.01f) { cell t = worley(p * 70.0f, 181); d = mix(d, body(p) - 0.0030f - 0.0050f * step01(0.75f, 0.1f, t.f1) * (0.6f + 0.6f * gn(p * 14.0f, 183)), m * 0.85f); }
	return d;
}

static Paint rock_paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c;
	flow = FLOWN(p, flow);
	float f = std::fmax(fresh(p), SCAR.at(p));
	// 一层深一层浅，新断口亮
	float lay = 0.13f * gn(V(1.7f, bed(p) * 9.0f, 0.3f), 191) + 0.16f * leaf_bed(p);
	float t = 0.50f * (1.0f + lay + 0.24f * fbm(p * 3.4f, 3, 201) + 0.20f * fbm(p * 19.0f, 4, 203, 0.62f) + 0.12f * gn(p * 120.0f, 205));
	t = mix(t, 0.62f * (1.0f + 0.6f * lay + 0.14f * fbm(p * 23.0f, 3, 207)), f * 0.75f);
	v3 a = mix(V(0.965f, 1.0f, 1.03f), V(1.06f, 1.0f, 0.90f), step01(-0.1f, 0.4f, gn(p * 2.2f, 209)) * 0.6f) * t;
	// 地衣：一小块一小块灰白的，边上一圈深
	float rim, li = lichen(p, n, &rim);
	a = mix(a, V(0.66f, 0.67f, 0.61f) * (1 + 0.30f * gn(p * 90.0f, 219)), 0.60f * li);
	a = mix(a, V(0.20f, 0.205f, 0.19f), 0.45f * rim);
	a = a * (1.0f + 0.45f * edge) * mix(1.0f, 0.30f, cave);
	// 缝合线里是黑泥
	a = mix(a, V(0.060f, 0.055f, 0.050f), 0.80f * bell(sut(p), 0.0026f) * step01(-0.05f, 0.15f, gn(p * 2.6f, 159)));
	// 顶上常年淋雨，长满黑的；底边往下挂，一缕长一缕短
	float hang = HANG(p), rag = fbm(p * V(30.0f, 12.0f, 30.0f), 3, 224, 0.6f);
	float cap = step01(0.22f, 0.62f, crown(p) + 0.22f * hang + 0.20f * rag + 0.10f * n.y) * (1 - 0.6f * f);
	a = mix(a, V(0.140f, 0.143f, 0.132f) * (1.0f + 0.75f * edge + 0.35f * rag) * mix(1.0f, 0.45f, cave), 0.90f * cap);
	// 墨一样的黑水痕：就那几道；别处水走过的只留一层淡灰
	float ink = 0;
	for (const inkline& k : INK) ink = std::fmax(ink, ink_d(p, n, k));
	float film = step01(0.45f, 1.3f, flow * (1.0f + 0.9f * hang)) * step01(0.80f, 0.35f, n.y) * step01(-0.55f, -0.1f, n.y);
	a = a * mix(1.0f, 0.80f, film * FILM);
	a = mix(a, V(0.105f, 0.108f, 0.098f) * (1.0f + 0.35f * edge + 0.25f * rag) * mix(1.0f, 0.5f, cave), 0.80f * ink);
	// 干湿：淋着的发黑，檐底下干着的浅一截
	float wet = std::fmax(soaked(p, n, flow, hang, rag), 0.85f * ink);
	a = a * mix(1.22f, 0.88f, wet);
	// 泥溅上来的一圈，再往下是苔
	float mud = step01(LOW * 1.30f, LOW * 0.38f, FOOT(p) + LOW * 0.35f * gn(p * 6.0f, 225)) * 0.55f;
	a = mix(a, V(0.17f, 0.145f, 0.11f) * (1.0f + 0.5f * edge) * mix(1.0f, 0.4f, cave), mud);
	float m = moss_at(p, n);
	a = mix(a, V(0.095f, 0.120f, 0.060f) * (1.0f + 0.8f * gn(p * 75.0f, 227) + 0.5f * edge) * mix(1.0f, 0.35f, cave), m);
	a = a * SUNLIT(p, n);
	c.alb = V(clampf(a.x, 0.02f, 0.78f), clampf(a.y, 0.02f, 0.78f), clampf(a.z, 0.02f, 0.78f));
	// 糙：干的 0.9；淋湿的地方挂着一层水，凹处汪着更滑，凸出来的粒子把水顶破了还是糙的——高光才碎成一粒一粒
	float slick = wet * (1.0f - 0.45f * sat(edge * 1.6f)) * mix(0.72f, 1.0f, step01(-0.25f, 0.30f, gn(p * 31.0f, 233) + 0.6f * gn(p * 11.0f, 235)));
	const float dry = sat(DRYCUT * f * 1.15f);
	c.rough = mix(mix(mix(mix(0.92f, 0.80f, f), WETROUGH, slick), 0.95f, m), 0.88f, dry);
	c.damp = sat(wet + 0.25f * mud + 0.25f * cave * wet - 0.25f * edge) * mix(1.0f, 0.55f, m) * mix(1.0f, 0.26f, dry);
	(void)ao;
	return c;
}
#ifndef OWN_SKIN
static float skin(v3 p) { return rock_skin(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { return rock_paint(p, n, flow, ao, cave, edge); }
#endif
