// 把一张画（Qwen 照结构图画的那一屏）从画它的那台镜头方向投回模型上：画上是什么，模型表面就是什么；
// 镜头一平移，模型是真 3D、有真视差，表面的画跟着模型走。画上没有的面（侧面、背面）按朝向压暗（Gemini 第 1 条：侧面补暗，不拉丝）。
// 走透明队列、自己写深度：叠在近层卡片（透明、不写深度）上面，自己内部的前后遮挡照常。
shader_type spatial;
render_mode unshaded, cull_back, depth_draw_always;

uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform mat4 proj_vp;                 // 画这张画的镜头：投影 × 视图
uniform vec3 proj_dir = vec3(0.0, -0.1, -1.0);   // 那台镜头的视线方向（世界）
uniform float side_dark = 0.35;       // 侧面压到多暗
varying vec3 wpos;
varying vec3 wnrm;

vec3 undo_toe(vec3 c) {
	vec3 y = mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
	vec3 x = c + 0.03;
	for (int i = 0; i < 4; i++) {
		vec3 f = x * (x * (x * 0.305306011 + 0.682171111) + 0.012522878) - y;
		vec3 d = x * (x * 0.915918033 + 1.364342222) + 0.012522878;
		x -= f / d;
	}
	return x;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec4 c = proj_vp * vec4(wpos, 1.0);
	vec2 uv = c.xy / c.w * vec2(0.5, -0.5) + 0.5;
	vec3 col = texture(tex, uv).rgb;
	float facing = clamp(dot(normalize(wnrm), -normalize(proj_dir)), 0.0, 1.0);
	col *= mix(side_dark, 1.0, smoothstep(0.05, 0.45, facing));
	ALBEDO = undo_toe(col);
	ALPHA = 1.0;
}
