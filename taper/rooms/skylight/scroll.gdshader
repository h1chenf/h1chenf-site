shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// 街上的屋、桥、灯笼：模型是真的，颜色是一张画好的长卷，照“没动的时候在哪儿”贴回去，所以灯笼、布晃起来画跟着走，不会滑。
// 长卷的透明度那一格存的是画的时候那儿离镜头多远。这一点要是比它远，说明画的时候被前头的东西挡住了，拿这样东西自己的颜色补上，再蹭几道笔触。
uniform sampler2D scroll : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;      // 一小块笔触，四边接得上，平均是 0.5
uniform vec2 far_range = vec2(-3.0, 9.0);
uniform float tilt = 0.055;
uniform float plane = -1.0;          // 人走的那条线，在模型原来的坐标里是多少
uniform float wind = 0.075;          // 灯笼晃几弧度
uniform vec3 floor_col = vec3(0.022, 0.032, 0.036);      // 暗处垫的底色：黑归黑，不能死黑，更不能比主角还黑
uniform float open_up = 0.75;        // 暗处里头的深浅拉开几倍

varying float deep;
varying vec3 own;
varying vec3 at;
varying vec3 up;

void vertex() {
	deep = cos(tilt) * (-VERTEX.z + plane) - sin(tilt) * VERTEX.y;
	own = COLOR.rgb;
	at = VERTEX;
	up = abs(NORMAL);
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
	vec2 g = up.z > max(up.x, up.y) ? at.xy : (up.x > up.y ? at.zy : at.xz);
	vec3 rest = mix(own, textureLod(scroll, UV, 4.0).rgb, 0.45) * 0.8 * (0.45 + 1.1 * texture(grain, g * 0.42).r);
	vec3 o = mix(c.rgb, rest, smoothstep(0.20, 0.45, behind));
	float y = dot(o, vec3(0.30, 0.59, 0.11));
	float w = 1.0 - smoothstep(0.015, 0.15, y);
	ALBEDO = mix(o, vec3(y), 0.30 * w) * (1.0 + open_up * w) + floor_col * w;
}
