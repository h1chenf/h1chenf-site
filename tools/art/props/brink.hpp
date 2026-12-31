// 路沿底下水边上的小件：有水的房间，水面在路面往下 0.31 米，路沿齐齐地扎进水里，一条长横线。拿这几件把那条线断开。
// 两三米宽，单独一块，左右不用接；坐标跟路一样：y = 0 是走的面，z = 1 是路沿，往镜头是正的，左头 x = 0。水是房间自己的，不画在贴图里。
// 只做到水面底下二十厘米：再深，映在水里是一大坨黑。
// 用它的 .cpp 先写 VAR、VERGE_TOP、VERGE_LEN、VERGE_BOX，再包进来；别的照 verge.hpp 写。
#pragma once
static const float SEA = -0.31f;
static float form_sea() { static const float s = std::getenv("FORM_SEA") ? (float)std::atof(std::getenv("FORM_SEA")) : SEA; return s; }          // 看形的时候可以把水放低：FORM_SEA=-0.46 是村街那边的水
#define FORM_SEA form_sea()
#define VERGE_ALONE -0.66f
#define FLOOR_Y -0.72f
#ifndef VERGE_DROPS
#define VERGE_DROPS 26000
#endif
#define CELL 0.0070f
#include "verge.hpp"
#ifndef OWN_WATER                                                     // 自己有几汪高过房间水面的水（一级一级的石灰华池子），自己写
static float WATER(float, float) { return -9.0f; }
#endif
// 挨着水的一圈：刚让水打湿的是黑的，边上毛毛糙糙；湿归湿，不许亮成一条白边
static inline void tide(v3 p, v3 n, Paint& c) {
	const float up = p.y - SEA + 0.010f * gn(V(p.x * 5.0f, 0.5f, p.z * 5.0f), 2901) + 0.005f * gn(V(p.x * 19.0f, 0.5f, p.z * 19.0f), 2902), wet = step01(0.052f, 0.018f, up);
	c.alb = c.alb * mix(1.0f, 0.42f, wet); c.rough = mix(c.rough, std::fmax(c.rough, 0.80f), wet); c.damp *= mix(1.0f, 0.25f, wet);
}
#define TIDE(p, n, c) tide(p, n, c)
