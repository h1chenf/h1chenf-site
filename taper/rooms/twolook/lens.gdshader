shader_type canvas_item;
// 罩在整屏上的一层：四边压暗一点，加一点点胶片颗粒。只压暗，不糊边。
// 黑白片里再多做一件事：把颜色全抽掉。敌人出手前那一下本来靠颜色分（金的架得住，红的架不住），抽掉就分不出了，换成黑白的说法：
// 架得住的是一点白、外头一圈黑，架不住的反过来，一点黑、外头一圈白。站在白雾跟前、黑墙跟前都看得见。
uniform sampler2D seen : hint_screen_texture, repeat_disable, filter_nearest;
uniform float dark = 0.46;
uniform vec2 mid = vec2(0.52, 0.50);
uniform vec2 wide = vec2(0.64, 0.62);
uniform float grain = 0.05;
uniform float drain = 0.0;           // 1 = 一点颜色都不留
uniform float punch = 0.0;           // 黑的再黑一点、白的再白一点
uniform float ring = 0.0042;         // 那一圈多宽（占屏幕高的几成）

float h(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }

// 这一点是不是出手前的那点颜色：x 金的几成，y 红的几成。只认偏黄还是偏红，跟灰的掺在一起也认得出。
vec2 tell(vec3 c) {
	float low = min(c.g, c.b);
	float some = smoothstep(0.07, 0.20, c.r - low) * step(c.b, c.r);
	float gold = smoothstep(0.30, 0.46, (c.g - c.b) / max(c.r - low, 0.001));
	return vec2(some * gold, some * (1.0 - gold));
}

void fragment() {
	vec2 d = (UV - mid) / wide;
	float v = 1.0 - dark * clamp(dot(d, d), 0.0, 1.4);
	float t = floor(TIME * 24.0);
	float g = h(floor(FRAGCOORD.xy) + vec2(t * 7.13, t * 3.71)) + h(floor(FRAGCOORD.xy * 0.5) + vec2(t * 1.7, t * 9.3)) - 1.0;
	vec3 c = textureLod(seen, SCREEN_UV, 0.0).rgb;
	if (drain > 0.0) {
		float y = pow(dot(pow(c, vec3(2.2)), vec3(0.2126, 0.7152, 0.0722)), 0.4545);
		y = mix(y, y * y * (3.0 - 2.0 * y), punch);
		y = min(y, mix(0.78, y, 0.6));       // 天和雾再亮也压在规范的 8.8 以下，最白的只留给灯和出手前那一下
		vec2 own = tell(c);
		vec2 near = own;
		vec2 px = vec2(SCREEN_PIXEL_SIZE.x / SCREEN_PIXEL_SIZE.y, 1.0) * ring;
		for (int i = 0; i < 16; i++) {
			float a = float(i) * 0.785398 + (i < 8 ? 0.0 : 0.3927);
			near = max(near, tell(textureLod(seen, SCREEN_UV + vec2(cos(a), sin(a)) * px * (i < 8 ? 1.0 : 0.5), 0.0).rgb) * (i < 8 ? 0.8 : 1.0));
		}
		y = mix(y, 0.03, near.x * (1.0 - own.x));
		y = mix(y, 0.96, near.y * (1.0 - own.y) * (1.0 - near.x));
		y = mix(y, 1.0, own.x);
		y = mix(y, 0.02, own.y);
		c = mix(c, vec3(y), drain);
	}
	COLOR = vec4(c * pow(max(v, 0.0), 0.4545) * (1.0 + grain * g), 1.0);
}
