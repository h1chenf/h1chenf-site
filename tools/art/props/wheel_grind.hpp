// 石轮这一套共用的尺寸：轴在哪儿、轮子多大、曲柄多长、踏板搁哪儿。架子、轮子、连杆、踏板四件都照这一份，stage/wheel.gd 里的数要跟这儿一样。
#pragma once
static const v3 AX = V(0.0f, 0.770f, 0.0f);                                // 轴心
static const float WHEEL = 0.390f, HALF = 0.052f;                          // 半径、半厚
static const float CRANK = 0.105f, PINZ = 0.585f, TURN = 0.90f;             // 曲柄多长、连杆挂在前后多远、停着的时候转到哪儿（弧度）
static const v3 HINGE = V(-0.640f, 0.085f, 0.585f);                         // 踏板的转轴
static const float HOOKX = 0.660f, ROD = 0.640f;                            // 连杆挂在踏板上离转轴多远；连杆多长
static inline v3 pin() { return AX + V(CRANK * std::cos(TURN), CRANK * std::sin(TURN), PINZ); }
static float tread_angle() {                                               // 踏板抬起来多少：连杆长短不变，两个圆的交点
	v3 p = pin(); float dx = p.x - HINGE.x, dy = p.y - HINGE.y, D = std::sqrt(dx * dx + dy * dy), c = (HOOKX * HOOKX + D * D - ROD * ROD) / (2 * HOOKX * D); return std::atan2(dy, dx) - std::acos(clampf(c, -1.0f, 1.0f));
}
static const v3 HANG = V(-0.066f, 1.640f, -0.052f), SPOUT = V(-0.088f, 1.292f, -0.040f);          // 小罐的绳子搭在树杈的哪儿、水从哪儿滴下来（stage/wheel.gd 里也是这两个数）
