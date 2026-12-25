// 地底的水面：几乎全黑，只剩倒影。两种用法：
//   mirror = 真的把岸上的东西在水底下再画一遍（stage.gd 的倒影镜头），这里按水的起伏抖开；
//   needle = 不画第二遍，只算那根白针映在水里的一道碎光（针尖栈道的镜头总往下看，别的倒影看不出来）。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D wave : filter_linear_mipmap_anisotropic, repeat_enable; // RG 细波往哪边歪，BA 宽波
uniform sampler2D puff : filter_linear_mipmap, repeat_enable; // 雾的花
uniform sampler2D shore : filter_linear_mipmap, repeat_disable, hint_default_black; // 离岸多远：0.5 是岸线
uniform float reach = 12.0; // 岸线图里从黑到白一共几米
uniform sampler2D net : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black; // 连成网的白沫
uniform float net_on = 0.0;
uniform vec4 drops[6]; // 人踩出来的水圈：x、z、过了几秒、多强
uniform vec3 chart = vec3(0.0, 0.0, 1.0); // 岸线图盖住哪一块：左、近边（Godot 的 z）、边长
uniform vec3 deep = vec3(0.003, 0.004, 0.006); // 水自己的颜色
uniform vec3 low = vec3(0.010, 0.013, 0.018); // 平着反射出去看到的（远处的雾、崖）
uniform vec3 high = vec3(0.004, 0.005, 0.007); // 往上反射看到的
uniform vec3 foam = vec3(0.05, 0.058, 0.068); // 岸边那圈白沫
uniform float needle = 0.0;
uniform vec3 needle_col = vec3(0.62, 0.64, 0.67);
uniform vec2 puff_mid = vec2(0.0); // 雾的花最浓的地方，对着针尖
uniform vec3 mist_col = vec3(0.150, 0.157, 0.168); // 针尖底下那团雾
uniform float ripple = 1.0; // 满湖细波纹多明显
uniform float veil = 0.0; // 人走起来的时候湖上那层飘着的薄雾：最浓的地方盖住几成
uniform vec3 veil_col = vec3(0.050, 0.058, 0.070);
uniform vec4 posts[6]; // 岸上映在水里的亮东西：x、z、多粗、多高
uniform vec3 posts_lit[6];
uniform float rough = 0.055; // 波有多陡
uniform float glint = 0.36; // 白针的倒影碎得多开
uniform float slow = 0.02; // 水动得多快
uniform bool use_mirror = false;
uniform sampler2D mirror : filter_linear, repeat_disable, hint_default_black;
uniform mat4 mirror_view;
uniform float mirror_gain = 1.0;
uniform float grey = 0.0; // 倒影褪掉几成颜色：暖光映在黑水里不发褐
uniform vec3 tint = vec3(1.0); // 倒影再偏一点什么颜色：黑水发蓝
uniform float streak = 0.0; // 亮的东西在水里往下拖多长一道
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = 0.0;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec3 bend(vec2 p, float t, float far) {
	vec4 a = texture(wave, p / 4.1 + vec2(0.13, 0.31) * t);
	vec4 b = texture(wave, p.yx / 9.7 + vec2(-0.21, 0.09) * t);
	vec2 s = (a.rg + b.rg - 1.0) * 1.0 + (a.ba + b.ba - 1.0) * 1.2;
	s *= rough * (0.55 + 0.45 * exp(-far / 60.0));
	return normalize(vec3(s.x, 1.0, s.y));
}

float girth(float h) { // 白针在 h 米高的地方多粗
	float z = max(h - 0.95, 0.0);
	return 0.086 * z * (1.0 + 0.10 * exp(-z / 6.0));
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 v = world - eye;
	float far = length(v);
	v /= far;
	float t = (clock < 0.0 ? TIME : clock) * slow;
	vec3 n = bend(world.xz, t, far);
	float ring_ = 0.0;
	for (int i = 0; i < 6; i++) { // 脚踩出来的一圈圈
		if (drops[i].w > 0.0) {
			vec2 o = (world.xz - drops[i].xy);
			float l = length(o);
			float e = l - drops[i].z * 0.95;
			float a = drops[i].w * exp(-drops[i].z * 1.5) * exp(-e * e * 26.0) * smoothstep(0.0, 0.12, l);
			n = normalize(n + vec3(o.x, 0.0, o.y) / max(l, 0.02) * a * cos(e * 21.0) * 0.16);
			ring_ += a * smoothstep(0.2, 1.0, cos(e * 21.0));
		}
	}
	vec3 r = reflect(v, n);
	r.y = abs(r.y);
	float f = 0.02 + 0.98 * pow(1.0 - max(dot(-v, n), 0.0), 5.0);
	vec3 seen = mix(low, high, smoothstep(0.0, 0.7, r.y));
	if (use_mirror) { // 倒影图是从水底下正对着拍的：水平的水面上，同一个像素就是它的倒影，再按波的歪斜挪开
		vec4 q = mirror_view * vec4(world, 1.0);
		vec2 uv = q.xy / q.w * 0.5 + 0.5;
		vec2 o = n.xz * vec2(0.55, 1.5) * (0.35 + 0.65 * smoothstep(2.0, 25.0, far));
		vec3 sum = vec3(0.0);
		for (int i = 0; i < 4; i++) { // 顺着竖向拖开一点，像真的水
			vec2 w = uv + o * (0.55 + 0.3 * float(i));
			w = clamp(w, vec2(0.003), vec2(0.997));
			sum += to_linear(texture(mirror, vec2(w.x, 1.0 - w.y)).rgb);
		}
		seen = sum * 0.25 * mirror_gain;
		vec3 drip = vec3(0.0);
		if (streak > 0.0) { // 灯火映在微微起伏的水上：往近处拖成一长条，断断续续
			vec3 tail = vec3(0.0);
			float all = 0.0;
			for (int i = 1; i <= 14; i++) {
				float u = float(i) / 14.0;
				vec2 w = uv + vec2(n.x * 0.35 * u, -0.17 * u * u - 0.004 * float(i)) + o * 0.6;
				if (w.y < 0.003 || w.y > 0.997 || w.x < 0.003 || w.x > 0.997) {
					continue;
				}
				float k = exp(-2.6 * u);
				tail += max(to_linear(texture(mirror, vec2(w.x, 1.0 - w.y)).rgb) - 0.50, vec3(0.0)) * k; // 只有火苗这么亮的才拖，壳面上的亮不拖
				all += k;
			}
			float broken = smoothstep(0.35, 0.75, 0.5 + 9.0 * n.z);
			drip = tail / max(all, 0.01) * streak * 6.0 * (0.25 + 0.75 * broken);
		}
		seen = mix(seen, vec3(dot(seen, vec3(0.2126, 0.7152, 0.0722))), grey) * tint + mix(drip, vec3(dot(drip, vec3(0.2126, 0.7152, 0.0722))), grey * 0.5);
		f = mix(f, 1.0, 0.03); // 黑镜：比真的水更照得见一点
	}
	vec3 c = deep + seen * f * (use_mirror ? 1.0 : 6.0);

	if (needle > 0.0) { // 满湖细细的波纹：看得出是水，不是一块黑板
		vec2 p = world.xz;
		vec4 w1 = texture(wave, vec2(p.x / 7.0, p.y / 2.6) + t * vec2(0.5, 0.3)), w2 = texture(wave, vec2(p.x / 19.0, p.y / 6.1) - t * vec2(0.2, 0.4)), w3 = texture(wave, vec2(p.x / 47.0, p.y / 13.0) + t * vec2(0.05, 0.1)); // 横着拉长的一道道；远处细波糊成一片，得靠大的那两层
		float tip = (w1.g - 0.5) * 1.5 + (w2.g - 0.5) * 1.7 + (w3.g - 0.5) * 1.7 + (w3.a - 0.5) * 0.8;
		c += (low * 0.55 + deep) * ripple * clamp(tip, -0.5, 1.0) * (0.55 + 0.45 * smoothstep(-0.5, 0.6, w2.a * 2.0 - 1.0));
		// 白针和岸上几处亮东西的倒影：波一歪，碎成一粒一粒的亮
		float hit = 0.0;
		vec3 far_hit = vec3(0.0);
		for (int i = 0; i < 4; i++) {
			vec2 o = p + (vec2(float(i % 2), float(i / 2)) - 0.5) * vec2(0.05, 0.08);
			vec4 w = texture(wave, o / 2.6 + t * vec2(0.9, 0.5)) + texture(wave, o.yx / 0.83 - t * vec2(0.4, 0.8));
			vec3 m = normalize(vec3((w.rg - 1.0) * glint + (w.ba - 1.0) * glint * 0.5, 1.0).xzy);
			vec3 e = reflect(v, m);
			e.y = abs(e.y);
			vec2 h = normalize(e.xz);
			float rise = e.y / max(length(e.xz), 0.02);
			float k = max(-dot(world.xz, h), 0.0);
			float up = k * rise;
			hit += smoothstep(0.08, -0.08, length(world.xz + h * k) - girth(up)) * step(0.95, up) * step(0.5, k);
			for (int j = 0; j < 6; j++) { // posts：x、z、多粗、多高；亮多少在 posts_lit
				if (posts[j].z <= 0.0) {
					break;
				}
				vec2 q = world.xz - posts[j].xy;
				float l = max(-dot(q, h), 0.0);
				far_hit += posts_lit[j] * smoothstep(0.1, -0.1, length(q + h * l) - posts[j].z) * step(l * rise, posts[j].w) * step(0.1, l);
			}
		}
		vec4 s1 = texture(wave, p / 1.9 + t * vec2(0.7, -0.5)), s2 = texture(wave, p.yx / 4.3 + t * vec2(-0.3, 0.6));
		float spark = smoothstep(0.50, 0.74, 0.5 + (s1.r + s1.a - 1.0) * 0.9 + (s2.g - 0.5) * 0.9); // 只留波尖上的一粒粒
		float bright = 0.05 + 9.0 * spark * spark;
		c += needle_col * needle * (f * 1.5 + 0.012) * pow(hit / 4.0, 1.4) * 2.2 * bright;
		c += far_hit / 4.0 * (f * 1.5 + 0.012) * bright;
	}

	// 岸边一圈白沫
	vec2 u = vec2((world.x - chart.x) / chart.z, 1.0 + (world.z - chart.y) / chart.z);
	if (u.x > 0.0 && u.x < 1.0 && u.y > 0.0 && u.y < 1.0) {
		float d = (0.5 - texture(shore, u).r) * reach; // 离岸几米，水里是正的
		float w = texture(puff, world.xz / 7.0 + t * 0.4).r + 0.5 * texture(puff, world.zx / 2.3).r - 0.75;
		float thin = net_on > 0.0 ? 0.35 : 1.0; // 静水：只贴着石头一条细边
		float band = exp(-pow((d - (0.35 + w * 1.3) * thin) / (0.28 * thin), 2.0)) + (1.35 * thin - 0.35) * 0.35 * step(0.5, thin) * exp(-pow((d - 1.6 - w * 2.2) / 0.5, 2.0));
		band *= smoothstep(-0.5, 0.5, w + 0.25);
		if (net_on > 0.0) { // 静水：细边也是一缕缕的沫，不是一片奶白
			float m = texture(net, world.xz / 5.0 + 0.12 * (texture(puff, world.zx / 9.0 + t * 0.2).rg - 0.5)).r;
			band *= 0.10 + 2.2 * m * m;
			c += foam * net_on * 4.2 * m * m * smoothstep(0.12, 0.75, texture(shore, u).g + w * 0.35) * smoothstep(60.0, 20.0, far);
		}
		c += foam * band;
	}

	c += foam * ring_ * 0.5;

	// 针尖底下那一团贴着水的雾：一朵朵的，慢慢飘
	if (needle > 0.0) {
		vec2 p = world.xz;
		vec2 q = p + 1.5 * (texture(puff, p / 9.0 + t * 0.15).rg - 0.5);
		float s = texture(puff, q / 12.0 + puff_mid + t * 0.05).r * 0.62 + texture(puff, q.yx / 5.1 + 0.4 - t * 0.08).r * 0.28 + texture(puff, q / 2.2).r * 0.10;
		float ring = exp(-pow(length((p - vec2(0.0, 0.4)) / vec2(6.6, 8.8)), 2.4));
		float thick = clamp(ring * smoothstep(0.26, 0.86, s) * 1.25, 0.0, 0.85);
		c = mix(c, mist_col * (0.55 + 0.9 * thick), thick * 0.85);
	}
	if (veil > 0.0) { // 一块浓、一块淡，横着拉开，慢慢飘
		vec2 p = world.xz;
		vec2 q = vec2(p.x / 58.0, p.y / 25.0) + 0.05 * (texture(puff, p / 31.0 + t * 0.1).rg - 0.5) + t * vec2(0.06, 0.02);
		float s = texture(puff, q).r * 0.62 + texture(puff, q * 2.7 + 0.37 - t * 0.09).r * 0.38;
		c = mix(c, veil_col * (0.72 + 0.56 * smoothstep(0.30, 0.72, s)), veil * (0.62 + 0.38 * smoothstep(0.28, 0.66, s)));
	}
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
