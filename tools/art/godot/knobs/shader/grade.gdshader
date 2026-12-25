// 出画面前的最后一道。换颜色；高精像素底下，把几个小点并成一格，再把明暗收成一档一档。
shader_type canvas_item;
uniform sampler2D src : filter_nearest, repeat_disable;
uniform int block = 1; // 几乘几个小点并成一格；1 是打光 3D，不并
uniform float steps = 0.0; // 从黑到白分几档，0 不分
uniform float keep = 0.12; // 几乎无色：原来的颜色留几成
uniform float own = 0.0; // 1：一个地方一个主色
uniform vec3 tint = vec3(0.8, 0.95, 1.0); // 这个地方的主色
uniform float sat = 0.18; // 主色多浓，docs/08 里中景最多 18%

float luma(vec3 c) {
	return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

void fragment() {
	vec3 c;
	if (block <= 1) {
		c = textureLod(src, UV, 0.0).rgb;
	} else { // 一格取最像大家的那个点，不取平均：平均出来边是糊的，不像点出来的
		ivec2 o = ivec2(floor(UV * vec2(textureSize(src, 0)) / float(block))) * block;
		vec3 sum = vec3(0.0);
		for (int i = 0; i < block * block; i++) {
			sum += texelFetch(src, o + ivec2(i % block, i / block), 0).rgb;
		}
		sum /= float(block * block);
		float best = 9.0;
		for (int i = 0; i < block * block; i++) {
			vec3 t = texelFetch(src, o + ivec2(i % block, i / block), 0).rgb;
			float d = dot(t - sum, t - sum);
			if (d < best) {
				best = d;
				c = t;
			}
		}
		c = mix(sum, c, 0.6);
	}
	float g = luma(c);
	if (steps > 0.0) {
		ivec2 at = ivec2(mod(FRAGCOORD.xy, 2.0)); // 两档交界那一窄条上，隔一格撒一点，别处都是平的
		float grit = (at.x == at.y ? 0.25 : -0.25) * (at.x == 0 ? 0.40 : 0.20) * smoothstep(0.07, 0.12, g); // 人身上那么黑的地方不撒
		float q = floor(g * steps + 0.5 + grit) / steps;
		c *= q / max(g, 0.002);
		g = q;
	}
	float flame = smoothstep(0.50, 0.80, g) * smoothstep(0.06, 0.18, c.r - c.b); // 灯火自己的暖色一直留着，还要再暖一点，不然在冷地方看着发蓝
	flame = max(flame, smoothstep(0.90, 0.97, g)); // 火苗芯子
	vec3 lamp = g * vec3(1.10, 0.985, 0.76);
	vec3 plain = mix(vec3(g), c, keep);
	vec3 hue = tint / max(tint.r, max(tint.g, tint.b));
	hue = mix(vec3(1.0), hue, sat * (1.0 - 0.6 * smoothstep(0.40, 0.85, g)) / max(1.0 - min(hue.r, min(hue.g, hue.b)), 0.001));
	vec3 one = g * hue / luma(hue);
	COLOR = vec4(mix(mix(plain, one, own), lamp, flame), 1.0);
}
