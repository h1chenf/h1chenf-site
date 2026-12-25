// 针尖黑湖的水：黑水上一层透明的蜡皮。皮上的圈和裂纹是从用户图上抠的，照他那个镜头投下来；倒影是水底下另一个镜头现画的（stage.gd），这里按水的起伏抖碎。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D skin : filter_linear_mipmap, repeat_disable;
uniform vec4 box; // 蜡皮那张图占用户图上哪一块：左、上、宽、高，都是图的几成
uniform vec3 from;
uniform vec3 shot = vec3(0.5952, 1.75, 0.6576);
uniform sampler2D wave : filter_linear_mipmap, repeat_enable; // 水往哪边歪：RG 细的，BA 宽的。横着拉长
uniform sampler2D mirror : filter_linear, repeat_disable, hint_default_black;
uniform mat4 mirror_view;
uniform vec3 deep = vec3(0.0006, 0.0009, 0.0015); // 水自己的颜色
uniform vec2 steep = vec2(0.075, 0.055); // 往旁边歪、往前后歪多陡
uniform float glass = 1.95; // 折射率：越大，低头看也越照得见
uniform float mirror_gain = 1.0;
uniform vec3 tint = vec3(0.92, 0.99, 1.15); // 倒影偏一点蓝
uniform float skin_gain = 1.0;
uniform vec4 needle = vec4(0.05, -19.6, 5.2, 0.0); // 白针立在哪（x、z）、最粗几米
uniform vec4 reef = vec4(-11.8, 11.3, -10.5, 3.7); // 两边的碎蜡滩：左边从哪往左、右边从哪往右、z、多高
uniform vec3 hall = vec3(-39.0, 43.0, -120.0); // 两岸和对岸在哪（左 x、右 x、z）：别的倒影都当是从这三面墙上来的
uniform vec3 share = vec3(1.0, 0.42, 0.55); // 白针、蜡滩、两岸的城各映出几成
uniform vec4 beat = vec4(7.0, 0.0, 0.0, 0.0); // 几秒荡开一圈；针尖的 x、z；那圈亮多少
uniform vec4 drops[6]; // 人踩出来的水圈：x、z、过了几秒、多强
uniform vec3 foam = vec3(0.10, 0.115, 0.135);
uniform float flow = 1.0;
uniform sampler2D puff : filter_linear_mipmap, repeat_enable; // 雾的花
uniform float veil = 0.0; // 人走起来的时候，人身后水面上那层薄雾最浓盖住几成
uniform vec3 veil_col = vec3(0.066, 0.080, 0.100);
uniform vec4 veil_band = vec4(4.0, -4.6, -26.0, -75.0); // 从哪儿（z）慢慢起、到哪儿浓、哪儿开始淡、淡没
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = 0.0;
varying vec3 world;
const int TAPS = 6;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float girth(float h) { // 白针在 h 米高的地方半径多少，连边上的冰棱
	return min(0.03 + h * (0.095 + 0.0135 * h), needle.z);
}

float hill(float x) { // 两边的蜡滩多高：尖上矮，空壳那儿高
	return mix(1.2, reef.w, smoothstep(13.0, 14.3, abs(x)));
}

vec2 lean(vec2 p, float t, float lod) { // 两层细波对着飘，抖得才不像整张图在挪
	vec4 a = textureLod(wave, p / 6.0 + vec2(0.021, 0.034) * t, lod), b = textureLod(wave, p / 9.3 + vec2(-0.017, 0.022) * t + 0.37, lod - 0.6);
	return ((a.rg + b.rg - 1.0) + (a.ba + b.ba - 1.0) * 0.8) * steep;
}

float fresnel(float c) {
	float g = sqrt(glass * glass - 1.0 + c * c);
	float a = (g - c) / (g + c);
	float b = (c * (g + c) - 1.0) / (c * (g - c) + 1.0);
	return 0.5 * a * a * (1.0 + b * b);
}

// 从水面 at 朝 r 反射出去，该朝倒影镜头的哪个方向取，和映出几成。倒影是从一个点拍的，近的东西和远的东西挪得不一样多：先看会不会打中白针、两边的蜡滩，都不中再按两岸算
vec4 look_up(vec3 at, vec3 r, vec3 low) {
	float z = min(r.z, -0.001);
	float t = (needle.y - at.z) / z;
	vec3 q = at + r * t;
	if (t > 0.0 && abs(q.x - needle.x) < girth(q.y)) {
		return vec4(q - low, share.x * mix(0.62, 1.55, smoothstep(5.5, 14.0, length(at - low))));
	}
	t = (reef.z - at.z) / z;
	q = at + r * t;
	bool hit = t > 0.0 && (q.x < reef.x || q.x > reef.y) && q.y < hill(q.x);
	if (!hit) {
		t = max(min((hall.z - at.z) / z, ((r.x < 0.0 ? hall.x : hall.y) - at.x) / (abs(r.x) < 0.0001 ? 0.0001 : r.x)), 0.5);
		q = at + r * t;
	}
	vec3 look = q - low;
	look.y = max(look.y, -low.y + 0.004 * length(look)); // 贴着水边的，别取到岸底下去
	float s = (needle.y - low.z) / min(look.z, -0.001);
	if (s > 0.0 && s < 1.0) { // 要取的地方在倒影里正好被白针挡着：往旁边让开
		float side = low.x + look.x * s - needle.x;
		float g = girth(max(low.y + look.y * s, 0.0)) * 1.1 + 0.05;
		look.x += (abs(side) < g ? (side < 0.0 ? -g : g) - side : 0.0) / s;
	}
	s = (reef.z - low.z) / min(look.z, -0.001);
	float x = low.x + look.x * s;
	if (!hit && s > 0.0 && s < 1.0 && (x < reef.x || x > reef.y)) { // 被蜡滩挡着的：滩后头的水从滩底下取，滩前头的往湖心让
		if (at.z < reef.z) {
			look.y = min(look.y, (water - low.y - 0.03) / s);
		} else if (low.y + look.y * s < hill(x) + 0.15) {
			look.x -= (max(x - reef.y + 0.15, 0.0) + min(x - reef.x - 0.15, 0.0)) / s;
		}
	}
	return vec4(look, hit ? share.y : share.z);
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 low = vec3(eye.x, 2.0 * water - eye.y, eye.z);
	vec3 d = normalize(world - eye);
	float t = (clock < 0.0 ? TIME : clock) * flow;

	vec2 push = vec2(0.0); // 脚踩出来的一圈圈
	float ring = 0.0;
	for (int i = 0; i < 6; i++) {
		if (drops[i].w > 0.0) {
			vec2 o = world.xz - drops[i].xy;
			float l = length(o);
			float e = l - drops[i].z * 0.95;
			float a = drops[i].w * exp(-drops[i].z * 1.5) * exp(-e * e * 26.0) * smoothstep(0.0, 0.12, l);
			push += o / max(l, 0.02) * a * cos(e * 21.0) * 0.10;
			ring += a * smoothstep(0.45, 1.0, cos(e * 21.0));
		}
	}

	// 倒影：一个像素在远处盖住好几道波，顺着视线分几份取
	vec2 along = dFdy(world.xz);
	float lod = log2(max(max(length(dFdx(world.xz)), length(along) / float(TAPS) * 0.8) * float(textureSize(wave, 0).x) / 6.0, 1.0)); // 一份盖住多长，波就抹到多平，远处才不出一片麻点
	float jitter = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	vec3 seen = vec3(0.0);
	for (int i = 0; i < TAPS; i++) {
		vec2 at = world.xz + along * ((float(i) + jitter) / float(TAPS) - 0.5);
		vec2 s = lean(at, t, lod) + push;
		vec3 n = normalize(vec3(s.x, 1.0, s.y));
		vec3 r = reflect(d, n);
		r.y = max(r.y, 0.002);
		vec4 look = look_up(world, r, low);
		vec4 q = mirror_view * vec4(low + look.xyz, 1.0);
		vec2 uv = clamp(q.xy / q.w * 0.5 + 0.5, vec2(0.002), vec2(0.998));
		seen += to_linear(texture(mirror, vec2(uv.x, 1.0 - uv.y)).rgb) * fresnel(clamp(-dot(d, n), 0.0, 1.0)) * look.w;
	}
	vec3 c = deep + seen / float(TAPS) * mirror_gain * tint;

	// 蜡皮上的亮线
	vec3 q = world - from;
	vec2 at = vec2(0.5 + shot.x * q.x / -q.z, shot.z - shot.x * shot.y * q.y / -q.z);
	vec3 line = to_linear(texture(skin, (at - box.xy) / box.zw, -0.7).rgb) * smoothstep(5.0, 9.5, from.z - world.z); // 水皮是从 from 那里投下来的，投到它脚边就拉成一道道，淡掉
	float r = length((world.xz - beat.yz) * vec2(1.0, 0.62));
	float age = fract(t / beat.x);
	float wide = 0.9 + age * 2.6;
	float pulse = exp(-pow((r - age * 21.0) / wide, 2.0)) * (1.0 - age) * smoothstep(0.0, 0.06, age); // 一圈亮从针尖荡出去，走到哪，哪儿的线亮一下
	c += line * skin_gain * (1.0 + beat.w * pulse) + foam * ring * 0.3;
	if (veil > 0.0) { // 人身后水面上一缕缕薄雾。花按离镜头多远（取对数）铺，近处和天边看着才一样碎；离白针近的被它照亮，皮上的亮线从雾里透出来一半
		float far = max(from.z - world.z, 0.5);
		vec2 o = vec2(world.x / (6.1 * pow(far, 0.36)) + t * 0.010, log(far) * 1.4);
		float n = texture(puff, o + 0.05 * texture(puff, o * 0.7 - t * 0.003).rg).r * 0.62 + texture(puff, o * vec2(2.1, 2.7) + vec2(t * 0.006, 0.37)).r * 0.38;
		float k = smoothstep(veil_band.x, veil_band.y, world.z + (texture(puff, vec2(world.x / 40.0 + t * 0.002, 0.18)).r - 0.42) * 15.0); // 边上伸进来几条，不是一条直线
		float m = veil * smoothstep(0.72 - 0.60 * k, 1.22 - 0.60 * k, n) * (1.0 - smoothstep(-veil_band.z, -veil_band.w, -world.z)); // 近的一边不是一起淡掉，是碎开
		c = mix(c, veil_col * (0.42 + 1.30 * smoothstep(0.28, 0.68, n) + 1.7 * exp(-r / 4.5)), m) + line * m * 0.45;
	}
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
