shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// 湿路面：石板、石缝是画好的一张俯视图；水光现照现算——顺着看过去的方向弹起来，先碰到街面的屋（灯、亮窗），碰不到就是天。
uniform sampler2D plan : filter_linear_mipmap_anisotropic, repeat_enable;      // 颜色 + 多湿
uniform vec4 plan_box = vec4(-14.0, 68.0, -9.2, 6.2);                          // 左右、前后（往里为正）
uniform sampler2D scroll : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 box = vec4(-14.0, 68.0, -3.6, 14.6);
uniform sampler2D lo : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D hi : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 sky_box = vec4(-92.0, 162.0, -22.0, 44.0);
uniform float sky_x = 0.0;                                                     // 天要是跟着镜头走，这儿填镜头现在在哪
uniform float sky_z = -230.0;                                                  // 天挂多远
uniform vec3 sky_y = vec3(0.0, 24.0, 30.0);                                    // 水里照见天的哪一段：从多高起、往上到哪、压得多扁
uniform float tilt = 0.055;
uniform float plane = -1.0;
uniform float facade = 1.35;         // 屋的正脸在人后头多远
uniform float wet_all = 1.0;
uniform vec4 veil = vec4(0.0);           // 雾气罩在水面上：什么颜色、多厚。黑屋照进水洼里就不会黑得像油
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;                 // 一小块笔触，四边接得上，平均是 0.5

varying vec3 at;
varying vec3 up;
varying vec3 own;
varying float top;                   // 立着的面：上沿有多高

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up = NORMAL;
	own = COLOR.rgb;
	top = CUSTOM0.x;
}

vec3 sky_at(vec2 p, float lod) {
	p.y = sky_y.x + sky_y.y * (1.0 - exp(-max(p.y - at.y, 0.0) / sky_y.z));      // 天顶压着黑云，水里只照得见黑云底下那一片光
	vec2 uv = vec2((p.x - sky_x - sky_box.x) / (sky_box.y - sky_box.x), (sky_box.w - p.y) / (sky_box.w - sky_box.z));
	return mix(textureLod(lo, uv, lod).rgb, textureLod(hi, uv, lod).rgb, 0.55);
}

vec4 street_at(vec2 p, float lod) {
	float y = facade - plane - 2.0;
	vec2 uv = vec2((p.x - box.x) / (box.y - box.x), (box.w - (p.y * cos(tilt) + y * sin(tilt))) / (box.w - box.z));
	return textureLod(scroll, uv, lod);
}

void fragment() {
	float into = -at.z + plane;
	vec4 g = texture(plan, vec2((at.x - plan_box.x) / (plan_box.y - plan_box.x), (plan_box.w - into) / (plan_box.w - plan_box.z)));
	vec3 col = g.rgb;
	if (up.y <= 0.7) {
		// 立着的面：路沿、台阶的踢面。俯视图上这儿只有一条线，拉开来是竖道子，所以只取抹开的颜色，自己蹭笔触、开石缝；上沿接一线天光
		vec2 side = texture(grain, vec2(at.x + at.z, at.y) * 0.42).rg;
		vec3 calm = textureLod(plan, vec2((at.x - plan_box.x) / (plan_box.y - plan_box.x), (plan_box.w - into) / (plan_box.w - plan_box.z)), 5.0).rgb;
		float seam = smoothstep(0.012, 0.03, abs(fract((at.x + at.z) / 1.35 + 0.37) - 0.5) * 1.35);
		float lip = smoothstep(0.075, 0.01, top - at.y);
		col = calm * (0.13 + 0.30 * side.r) * mix(0.55, 1.0, seam) + calm * lip * (0.30 + 0.45 * side.r);
	}
	if (up.y > 0.7) {
		vec3 eye = normalize(at - CAMERA_POSITION_WORLD);
		float rough = (g.r + g.g + g.b) * 0.333 - 0.35;
		vec3 ray = normalize(vec3(eye.x + rough * 0.02, -eye.y, eye.z));
		vec3 sum = vec3(0.0);
		for (int i = 0; i < 5; i++) {
			float k = float(i);
			vec3 q = normalize(vec3(ray.x, ray.y * (0.7 + 0.45 * k), ray.z));
			float t = (-facade - at.z) / q.z;
			vec2 r = at.xy + q.xy * max(t, 0.0);
			float h = r.y - at.y;
			r.y = at.y + sqrt(h * h + 0.16);                             // 墙根往上半尺以内照见的是路自己，画里那儿是一条亮的，会在水里切出一道横线；往上让一让
			vec4 s = street_at(r, 2.0 + k * 0.6);
			float o = smoothstep(0.90, 0.995, s.a);
			vec3 sky = sky_at(at.xy + q.xy * ((sky_z - at.z) / q.z), 3.0 + k * 0.4);
			vec3 got = mix(s.rgb, sky, o);
			sum += got;
		}
		vec3 mirror = mix(sum / 5.0, veil.rgb, veil.a);
		float wet = clamp(g.a * wet_all, 0.0, 1.0);
		float rub = 0.55 + 0.9 * clamp(rough * 1.6 + 0.5, 0.0, 1.0);
		col = mix(col, mirror * rub, wet);
	}
	ALBEDO = col;
}
