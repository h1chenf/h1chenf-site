#pragma once
// 石阶底下的崖身的后半：淋雨、颜色。见 rise.hpp
#ifndef FRESH
#define FRESH(p) 0.0f
#endif
static float fresh(v3 p) { return FRESH(p); }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), SEED + 80)); }      // 雨从哪几条道上往下冲：别处的面留着歇眼
extern "C" void prepare() {
	SHUT = 0.15f; EDGE = 0.7f;
	hew(BOX, {0.032f, 0.0120f, 3.0f, 450, 0.0010f, 0.100f, 1.5f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(1.05f, 1.40f, p.z + 4.0f * step01(0.1f, 1.0f, under(p))) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
#ifndef TONE_
#define TONE_ 0.66f
#endif
static const float TONE = TONE_;
static float lip(v3 p) { return std::fmax(under(p), 0.0f); }
static float wetfoot(v3) { return 0.0f; }
#ifndef SHADE
// 石阶前头那一溜朝天的面压深三成：太阳从石阶缝里漏下来，不压就是一片一片碎玻璃
static float ledge(v3 p) { return mix(1.0f, 0.50f, step01(0.40f, 0.80f, G.up(p, 0.10f).y) * step01(1.7f, 1.0f, under(p))); }
#define SHADE(p) ledge(p)
#endif
#include "patchy.hpp"
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
