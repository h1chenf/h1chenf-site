// 主角 v4 精灵上色：贴图是烘好的三张图（颜色 / 法线 / 遮罩），这里只管“离灯远近”。
//   离灯远：颜色乘一点冷色，身体仍然是深墨色，不描边；
//   靠近灯：朝灯的面按法线分两档加暖光，朝灯那一侧的轮廓出 1px 暖轮廓光。
// 全是硬像素：不做渐变、不做半透明、不用墨洇边。算法同 tools/art/blender/anim/hero_lighting.py。
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D normal_tex : filter_nearest;
uniform sampler2D mask_tex : filter_nearest;
uniform vec3 far_tint = vec3(0.93, 0.96, 1.00);
uniform vec3 lamp_warm = vec3(1.00, 0.74, 0.40);
uniform vec3 rim_warm = vec3(0.86, 0.80, 0.70);
uniform vec2 lamp_dir = vec2(0.0, 0.0);   // 灯相对主角的方向（贴图空间：x 朝主角面对的方向，y 向上）
uniform float lamp_strength = 0.0;        // 0 = 离灯远，1 = 贴着灯
uniform vec4 flash_color : source_color = vec4(1.0, 0.86, 0.44, 1.0);
uniform float flash = 0.0;                // 引线绷亮（架住的一瞬）：只亮引线缠的右小臂和刀刃

varying vec4 tint_in;   // 节点的 modulate（影穿半透明、残影淡出要用）

void vertex() {
	tint_in = COLOR;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (c.a <= 0.5) {
		COLOR = vec4(0.0);
	} else {
		vec3 n = texture(normal_tex, UV).rgb * 2.0 - 1.0;
		vec3 m = texture(mask_tex, UV).rgb;
		float far = 1.0 - lamp_strength;
		vec3 col = c.rgb * mix(vec3(1.0), far_tint, far);
		if (lamp_strength > 0.02) {
			vec3 l = normalize(vec3(lamp_dir, 0.45));
			float d = clamp(dot(n, l), 0.0, 1.0);
			float band = d > 0.62 ? 1.0 : (d > 0.25 ? 0.45 : 0.0);
			col += c.rgb * lamp_warm * band * lamp_strength * 1.1;   // 身体受了灯也还是暗的，亮的只有那条轮廓
			if (lamp_strength > 0.15 && m.g < 0.5 && m.b < 0.5) {   // 刀只有 1–2px 宽，描边会整条变亮，不描
				vec2 px = TEXTURE_PIXEL_SIZE;
				float dx = lamp_dir.x > 0.3 ? 1.0 : (lamp_dir.x < -0.3 ? -1.0 : 0.0);
				float dy = lamp_dir.y > 0.3 ? -1.0 : (lamp_dir.y < -0.3 ? 1.0 : 0.0);
				bool edge = (dx != 0.0 && texture(TEXTURE, UV + vec2(dx, 0.0) * px).a <= 0.5) || (dy != 0.0 && texture(TEXTURE, UV + vec2(0.0, dy) * px).a <= 0.5);
				vec2 l2 = normalize(lamp_dir + vec2(0.0001));
				if (edge && dot(n.xy, l2) > 0.15) {
					col = rim_warm * min(1.0, 0.55 + lamp_strength * 0.5);
				}
			}
		}
		if (flash > 0.5 && (m.r > 0.5 || m.b > 0.5)) {
			col = flash_color.rgb;
		}
		COLOR = vec4(col, 1.0) * tint_in;
	}
}
