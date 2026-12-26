// 地底几间共用：颜色换算、雾、把细纹贴到石头上。
// 兼容模式里 ALBEDO 要的是显示值（sRGB），Forward+ 里是线性值。这里都按线性算，最后换一次。
vec3 to_srgb(vec3 c) {
	return mix(1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, 12.92 * c, lessThan(c, vec3(0.0031308)));
}

vec3 to_linear(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

// 兼容模式自己还要用近似公式来回换一遍，最暗的地方会被压黑，先垫回去；再撒一点颗粒，暗的渐变不出条带
vec3 finish(vec3 c, bool srgb, vec2 at) {
	if (!srgb) {
		return c;
	}
	vec3 s = to_srgb(c);
	s += 0.030 * exp(-11.0 * s) * step(0.0005, s);
	return s + (fract(52.9829189 * fract(dot(at, vec2(0.06711056, 0.00583715)))) - 0.5) / 255.0;
}

// pack.py 把三个 0..1 的数和最高的一个字节（1..126）挤进一个小数里，这儿拆开
vec4 unpack(float w) {
	uint u = floatBitsToUint(w);
	return vec4(vec3(float(u & 255u), float((u >> 8u) & 255u), float((u >> 16u) & 255u)) / 255.0, (float(u >> 24u) - 1.0) / 125.0);
}

// ---------- 雾 ----------
uniform vec3 fog_low = vec3(0.0060, 0.0080, 0.0115); // 贴着水的雾什么颜色
uniform vec3 fog_high = vec3(0.0095, 0.0115, 0.0150); // 高处的
uniform vec2 fog_band = vec2(0.0, 30.0); // 从多高到多高慢慢换过去
uniform vec2 fog_far = vec2(40.0, 90.0); // 多远开始、再走多远浓到一半
uniform float fog_top = 1.0; // 最浓盖住几成
uniform float farther = 0.0; // 雾里当它再远几米：远塔、石帘为了走路时错得开，摆得比图上近，雾照图上的远近算
uniform float fog_reach = 0.0; // 0：照东西自己多高算；几米：远过这么多米的，按抬头多高算（天、远山、远塔和雾接得上）
uniform vec3 fog_glow = vec3(0.0); // 天边有亮的地方，那边的雾多亮
uniform vec3 fog_glow_dir = vec3(0.0, 0.0, -1.0);
uniform float fog_glow_wide = 0.05;
uniform vec4 pool = vec4(0.0); // 贴着水面的一层薄雾：多浓（每米）、厚几米、从离镜头多远开始有、水面多高
uniform vec3 pool_col = vec3(0.012, 0.015, 0.020);
uniform float dim = 1.0;

// ---------- 灯边上的雾 ----------
// 雾里有灯，视线从灯旁边经过的那一段会亮起来：离灯越近越亮，挡在灯前头的东西就成了剪影。灯钉在场景里（stage.gd 的 glow 每帧挑十六盏）
uniform vec4 haze[16]; // 灯在哪、多亮；负的是冷光；比 -1 还小的是贴着路的一溜薄雾（多浓 = -1 减去它），散不远，只衬人
uniform vec3 haze_col = vec3(1.0, 0.93, 0.80);
uniform vec3 haze_cold = vec3(0.80, 0.92, 1.10);
uniform float haze_on = 0.0;
uniform float haze_far = 4.5; // 离灯几米淡到三分之一
uniform float haze_wide = 2.6; // 冷光散得比灯火远几倍

vec3 lamps_in_fog(vec3 u, float far, vec3 eye, bool all) { // all 假：只要贴着路的那溜薄雾。照用户的图投上去的东西用，灯和远处的雾图上已经有了
	vec3 sum = vec3(0.0);
	float bank = 0.0;
	for (int i = 0; i < 16; i++) {
		float w = haze[i].w;
		if (w == 0.0) {
			break;
		}
		vec3 q = haze[i].xyz - eye;
		float t = dot(q, u); // 视线上离灯最近的地方在多远
		bool low = w < -0.5; // 淡到零的时候正好是 -1，写成 < -1.0 会被当成一盏很亮的冷光，闪一下
		if (!low && !all) {
			continue;
		}
		float size = w > 0.0 ? 0.35 : (low ? 1.1 : 2.2);
		float fade = w > 0.0 ? haze_far : haze_far * (low ? 0.7 : haze_wide);
		float h = sqrt(max(dot(q, q) - t * t, 0.0) + size * size);
		float a = (atan((far - t) / h) + atan(t / h)) / h * exp(-h / fade);
		if (low) {
			bank += max(-1.0 - w, 0.0) * max(a, 0.0);
		} else {
			sum += (w > 0.0 ? haze_col : haze_cold) * abs(w) * max(a, 0.0);
		}
	}
	sum += haze_cold * 0.11 * (1.0 - exp(-bank / 0.11)); // 镜头顺着路看过去时好几团薄雾排成一线：封个顶，不然会亮成一盏灯
	return sum * haze_on;
}

vec3 airy(vec3 c, vec3 p, vec3 eye) {
	vec3 d = p - eye;
	float far = length(d);
	float f = (1.0 - exp2(-max(far + farther - fog_far.x, 0.0) / fog_far.y)) * fog_top;
	float tall = fog_reach > 0.0 ? eye.y + d.y * min(1.0, fog_reach / far) : p.y;
	vec3 thick = mix(fog_low, fog_high, smoothstep(fog_band.x, fog_band.y, tall));
	if (fog_glow.g > 0.0) {
		thick += fog_glow * exp((dot(d / far, fog_glow_dir) - 1.0) / fog_glow_wide);
	}
	c = mix(c, thick, f);
	if (pool.x > 0.0) { // 顺着视线，在那一薄层里走了多少米
		float a = max(eye.y - pool.w, 0.01), b = max(p.y - pool.w, 0.0);
		float h = (b - a) / pool.y;
		float k = exp(-a / pool.y) * (abs(h) < 0.01 ? 1.0 - 0.5 * h : (1.0 - exp(-h)) / h) * far;
		c = mix(c, pool_col, (1.0 - exp(-pool.x * k)) * smoothstep(pool.z, pool.z + 25.0, far));
	}
	if (haze_on > 0.0) {
		c += lamps_in_fog(d / far, far, eye, true);
	}
	return c;
}

vec3 misty(vec3 c, vec3 p, vec3 eye) {
	vec3 d = p - eye;
	float far = length(d);
	return haze_on > 0.0 ? c + lamps_in_fog(d / far, far, eye, false) : c;
}

// ---------- 细纹 ----------
// 同一张图只要大的起伏：故意取糊几档。湿蜡的高光只跟它走，不会碎成一片亮点
vec3 roll(sampler2D tex, vec3 p, vec3 n, float tile, float turn, float blur) {
	vec3 w = pow(abs(n), vec3(6.0));
	w /= w.x + w.y + w.z;
	vec3 q = p / tile + turn;
	vec3 o = vec3(0.0);
	if (w.x > 0.02) {
		vec2 s = texture(tex, vec2(q.z, -q.y), blur).rg * 2.0 - 1.0;
		o += w.x * vec3(0.0, -s.y, s.x);
	}
	if (w.y > 0.02) {
		vec2 s = texture(tex, q.xz, blur).rg * 2.0 - 1.0;
		o += w.y * vec3(s.x, 0.0, s.y);
	}
	if (w.z > 0.02) {
		vec2 s = texture(tex, vec2(q.x, -q.y), blur).rg * 2.0 - 1.0;
		o += w.z * vec3(s.x, -s.y, 0.0);
	}
	return o * 2.0;
}

// 从三个方向把一张四边接得上的图贴上去。返回 (凹凸往哪边歪, 深浅)，line 是发白的棱
vec3 dress(sampler2D tex, vec3 p, vec3 n, float tile, float turn, out vec2 look) {
	vec3 w = pow(abs(n), vec3(6.0));
	w /= w.x + w.y + w.z;
	vec3 q = p / tile + turn;
	vec3 o = vec3(0.0);
	look = vec2(0.0);
	if (w.x > 0.02) {
		vec4 t = texture(tex, vec2(q.z, -q.y));
		vec2 s = t.rg * 2.0 - 1.0;
		o += w.x * vec3(0.0, -s.y, s.x);
		look += w.x * t.ba;
	}
	if (w.y > 0.02) {
		vec4 t = texture(tex, q.xz);
		vec2 s = t.rg * 2.0 - 1.0;
		o += w.y * vec3(s.x, 0.0, s.y);
		look += w.y * t.ba;
	}
	if (w.z > 0.02) {
		vec4 t = texture(tex, vec2(q.x, -q.y));
		vec2 s = t.rg * 2.0 - 1.0;
		o += w.z * vec3(s.x, -s.y, 0.0);
		look += w.z * t.ba;
	}
	return o * 2.0;
}
