// 湿石台上主角的倒影（轮廓存在灰度那一路里，见 hero_figure.gdshader）：同一张剪影上下翻，只留脚下一小段（石台前沿以下不画），横向带一点水纹抖动。
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 ink = vec3(0.03, 0.031, 0.036);
uniform float strength = 0.42;
uniform float fade_px = 40.0;
uniform float clip_y = 940.0;    // 石台前沿（世界 y），以下不画

varying float ly;
varying float wy;

void vertex() {
	ly = VERTEX.y;
	wy = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).y;
}

void fragment() {
	float wob = (texture(noise_tex, vec2(UV.x * 3.0, ly * 0.02)).r - 0.5) * 0.004;
	float u = clamp(UV.x + wob, REGION_RECT.x, REGION_RECT.x + REGION_RECT.z);     // 晃出这一格就取边上空的那一列，别取到隔壁那格
	float a = min(texture(TEXTURE, vec2(u, UV.y)).r * 4.0, 1.0);
	float fade = clamp(1.0 - ly / fade_px, 0.0, 1.0);
	float clip = 1.0 - smoothstep(clip_y - 6.0, clip_y, wy);
	COLOR = vec4(ink, a * strength * fade * fade * clip);
}
