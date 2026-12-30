// 探石层的公共部分（栈道后头）：几片厚石板一片搭一片往右下斜，顶面往后往下斜，底下往后往上收。每件自己给出石板、立着的残块、掉了的地方。
// 用法：先 #define FLOOR_Y、BOX，包 core/cliff/scan，再包这份；接着写 T、STUB、GONE 三张表和 SEED，最后包 ledge_end.hpp
#pragma once
static const float BACKFALL = 0.26f;                         // 顶面往后每米低多少：比镜头低头的角度陡，就看不见
static const v3 LAY = norm(V(0.145f, 1.0f, -BACKFALL));
// 一片：左右两头在哪儿、左头前沿的顶有多高、每米往右低多少、多厚、前脸在哪儿、两头的断面歪多少
struct flag { float x0, x1, y0, dip, thick, z, tilt0, tilt1; };
struct bite { v3 at, half; float turn, rise; };             // 掉了的一块：在哪儿、半个多大、两边歪多少、顶上那道裂面每米往右低多少（斜着崩的，不是方方正正一个门洞）
