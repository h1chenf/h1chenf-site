// 鹤在湿石台上的倒影：同主角的 hero_reflect.gdshader，只是鹤的图集把覆盖率编在 G 里（见 crane_figure.gdshader），要先拆出来。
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
	// 水纹横抖 ±1.5 图集像素（图集很宽，不能按 UV 抖，不然会抖进隔壁那一帧）
	float wob = (texture(noise_tex, vec2(UV.x * 3.0, ly * 0.02)).r - 0.5) * 3.0 * TEXTURE_PIXEL_SIZE.x;
	float code = texture(TEXTURE, UV + vec2(wob, 0.0)).g * 255.0;
	float a = code <= 100.0 ? code / 100.0 : 1.0;
	float fade = clamp(1.0 - ly / fade_px, 0.0, 1.0);
	float clip = 1.0 - smoothstep(clip_y - 6.0, clip_y, wy);
	COLOR = vec4(ink, a * strength * fade * fade * clip);
}
