shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://rooms/twolook/light.gdshaderinc"
// 街上的屋、桥、灯笼：模型是真的，明暗是照着模型打好光、存成一张长卷，按“没动的时候在哪儿”贴回去，所以灯笼、布晃起来画跟着走。
// 长卷的透明度那一格存的是画的时候那儿离镜头多远。这一点要是比它远，说明画的时候被前头的东西挡住了，拿旁边抹开的颜色补上。
uniform sampler2D scroll : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 far_range = vec2(-3.0, 9.0);
uniform float tilt = 0.055;
uniform float plane = -1.0;          // 人走的那条线，在模型原来的坐标里是多少
uniform float wind = 0.075;          // 灯笼晃几弧度

varying float deep;
varying vec3 at;

void vertex() {
	deep = cos(tilt) * (-VERTEX.z + plane) - sin(tilt) * VERTEX.y;
	at = VERTEX;
	float amt = CUSTOM0.w * wind;
	if (amt > 0.0) {
		vec3 d = VERTEX - CUSTOM0.xyz;
		float ph = CUSTOM0.x * 1.7 + CUSTOM0.z * 0.9;
		float cloth = step(0.05, abs(CUSTOM0.w - 1.0));         // 灯笼整个晃，布和纸从上往下一浪一浪
		float gust = 0.55 + 0.45 * sin(TIME * 0.37 + CUSTOM0.x * 0.13);
		float a = amt * gust * (0.62 * sin(TIME * 1.25 + ph) + 0.38 * sin(TIME * 2.17 + ph * 1.7 + cloth * d.y * 1.4));
		float s = sin(a);
		float c = cos(a);
		VERTEX = CUSTOM0.xyz + vec3(c * d.x - s * d.y, s * d.x + c * d.y, d.z + 0.6 * s * d.y);
	}
}

void fragment() {
	vec4 c = texture(scroll, UV);
	float behind = deep - mix(far_range.x, far_range.y, c.a);
	vec3 o = mix(c.rgb, textureLod(scroll, UV, 5.0).rgb * 0.92, smoothstep(0.20, 0.45, behind));
	ALBEDO = o * mix(1.0, flame(at.x), smoothstep(0.03, 0.20, o.r - o.b));       // 暖的地方是灯照着的，跟着灯火一明一暗
}
