// 走、跑、停、转身、影穿的主角（12-22，hero_loco.gd）：画法和 act_figure.gdshader 一模一样，只是图多，压成两字节一像素：
//   TEXTURE  灰度：0–0.25 = 边上那一像素盖住了多少，0.25–1 = 往里离轮廓多远（量程 deep 像素）
//   nrm_tex  一半大小：R G = 法线 x y，B = 0 普通 / 0.5 引线 / 1 刀
shader_type canvas_item;

uniform sampler2D nrm_tex : filter_linear;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec2 foot_px = vec2(0.0);        // 这一格脚底在图集里的位置
uniform vec3 ink = vec3(0.030, 0.031, 0.036);
uniform vec3 mist = vec3(0.50, 0.51, 0.53);
uniform float edge_eat = 2.4;            // 干笔边最多吃进去几像素
uniform float noise_scale = 0.010;
uniform float rim_px = 3.0;
uniform float rim_amount = 0.22;
uniform vec2 light_dir = vec2(0.35, 0.6);
uniform float blade_lift = 0.05;
uniform float deep = 12.0;
uniform float boil = 0.0;
uniform float body_shade = 0.035;
uniform float flash = 0.0;
uniform vec4 flash_color : source_color = vec4(1.0, 0.86, 0.44, 1.0);

varying vec4 mod_color;

void vertex() {
	mod_color = COLOR;
}

void fragment() {
	float v = texture(TEXTURE, UV).r;
	float s = v < 0.25 ? v * 4.0 : 1.0 + (v - 0.25) / 0.75 * (deep - 1.0);
	float cov = min(s, 1.0);
	float d = s < 1.0 ? smoothstep(0.2, 0.8, s) : s;
	vec3 t = texture(nrm_tex, UV).rgb;
	float k = t.b;
	vec2 px = UV / TEXTURE_PIXEL_SIZE - foot_px;
	float keep = clamp(k * 2.0, 0.0, 1.0);
	vec2 nuv = vec2(px.x * noise_scale * 2.2, px.y * noise_scale) + vec2(boil * 0.37, boil * 0.61);
	float n = texture(noise_tex, nuv).r;
	float n2 = texture(noise_tex, nuv * 3.1 + 0.5).r;
	float eat = edge_eat * mix(n * 0.75 + n2 * 0.25, 0.0, keep);
	float a = cov * clamp((d + 1.0 - eat) / 1.6, 0.0, 1.0);
	a *= mix(1.0, 0.55, smoothstep(0.78, 0.95, n2) * step(d, 3.0) * (1.0 - keep));

	vec2 nrm = t.rg * 2.0 - 1.0;
	float facing = clamp(0.45 + 0.55 * dot(normalize(nrm + 1e-4), normalize(light_dir)), 0.0, 1.0);
	// 刀是块平板：差不多正对镜头时，往哪边偏一丝都会让亮暗整个翻面。这时按“正对镜头”算，和老图集里平着的刀一样亮，出招收回来不会闪一下
	float sq = clamp(0.45 + 0.55 * dot(vec2(0.7071), normalize(light_dir)), 0.0, 1.0);
	facing = mix(facing, sq, (1.0 - smoothstep(0.35, 0.8, length(nrm))) * clamp(k * 2.0 - 1.0, 0.0, 1.0));
	float rim = (1.0 - smoothstep(0.0, rim_px, d)) * rim_amount * facing;
	vec3 col = ink + body_shade * ((facing - 0.6) + (n - 0.5) * 0.8) * (1.0 - keep);
	col = max(col, vec3(0.0));
	col = mix(col, mist, rim);
	col += blade_lift * clamp(k * 2.0 - 1.0, 0.0, 1.0) * vec3(0.9, 0.95, 1.05);
	if (flash > 0.5) {
		col = mix(col, flash_color.rgb, smoothstep(0.35, 0.75, keep));
	}
	COLOR = vec4(col, a) * mod_color;
}
