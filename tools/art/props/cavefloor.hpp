// 洞里走的干地：四块（cavefloor_crust 水退干的、_spall 塌石板铺的、_rise 往上一段、_drop 往下一段）共用的。四米一截，左右随便接，也接得上水边那九块。
// 规矩跟水边一样：人踩的那条 z -0.45 到 0.45 照 walk(x) 走，左右两头各留半米平的；后沿堆高低不一的石头；前头到 z 1.6 上下断下去，黑掉。
// .cpp 里先写好：BOX、walk(x) 路有多高、FALLS 散着的大块、land(p) 整块地（不管两头），再 include。
//   WORN(p) 踩得发亮的那条（0 到 1）；MUD(p) 盖着泥的（0 到 1）；OWN_BLOCK 有别的转着放的石头：own_turn(p, n) 里转好答 true
#pragma once
#ifndef WORN
#define WORN(p) 0.0f
#endif
#ifndef MUD
#define MUD(p) 0.0f
#endif
static const fallen F[] = {FALLS};
static float loose(v3 p) { float d = 9.0f; for (const fallen& f : F) d = std::fmin(d, fallen_d(p, f)); return d; }
static float shape(v3 p) {
	float d = std::fmin(land(p), std::fmax(loose(p), std::fabs(p.x) - 2.06f)) + 0.12f * std::fmax(std::fabs(p.x) - 1.985f, 0.0f);            // 过了格线往里缩一点，藏进隔壁那一截里头
	d = std::fmax(d, std::fabs(p.x) - 2.12f);
	return std::fmax(std::fmax(d, BOX.lo.z + 0.06f - p.z), (walk(p.x) - 0.96f - p.y) * 0.94f);
}
static v3 turned(v3 p, v3& n) {
#ifdef OWN_BLOCK
	if (own_turn(p, n)) return facing(p, n);
#endif
	return loose(p) < 0.03f ? follow(F, p, n) : facing(p, n);
}
extern "C" void prepare() {
	const float c = DRY ? 0.0140f : QUICK ? 0.0110f : 0.0072f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.2f);
	redistance(G, 4);
	if (DRY) { keep_big(G, 0.02f, 300); return; }
	knock(G, QUICK ? 240 : 380, 0.016f, 0.075f, 5, [&](v3 p, v3 n) { return EDGY(p); });
	knock(G, QUICK ? 280 : 460, 0.008f, 0.038f, 7, [&](v3 p, v3 n) { return 0.7f * EDGY(p); }, true);
	keep_big(G, 0.02f, 300);
	field big = G;
	const float f = QUICK ? 0.0095f : 0.0052f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
