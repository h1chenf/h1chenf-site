shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
#include "res://rooms/twolook/light.gdshaderinc"
// 湿路面：石板自己被照到多少是算好的一张俯视图；水光现照现算——顺着看过去的方向弹起来，先碰街面的屋，碰不到就是天，灯在水里拖成一道。
// 加法都在线性亮度里做，最后才换成屏幕上的数，暗处不会发灰。
uniform sampler2D plan : filter_linear_mipmap_anisotropic, repeat_enable;      // 颜色 + 照得见多少倒影
uniform vec4 plan_box = vec4(-14.0, 68.0, -9.2, 6.2);                          // 左右、前后（往里为正）
uniform sampler2D scroll : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 box = vec4(-14.0, 68.0, -3.6, 14.6);
uniform sampler2D sky : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 sky_box = vec4(-134.6, 134.6, -48.4, 60.1);
uniform float sky_x = 0.0;                                                     // 天跟着镜头走：镜头现在在哪
uniform float sky_z = -352.0;
uniform vec2 sky_band = vec2(-6.0, 14.0);                                      // 水里照见天的哪一段（米）
uniform float tilt = 0.055;
uniform float plane = -1.0;
uniform float facade = 1.35;         // 屋的正脸在人后头多远
uniform float shine = 1.0;           // 倒影有多亮
uniform float streak = 1.0;          // 灯在水里那一道有多亮

varying vec3 at;
varying vec3 up;
varying float top;                   // 立着的面：上沿有多高

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up = NORMAL;
	top = CUSTOM0.x;
}

vec3 sky_at(float x, float k, float lod) {
	vec2 uv = vec2((x - sky_x - sky_box.x) / (sky_box.y - sky_box.x), (sky_box.w - mix(sky_band.x, sky_band.y, k)) / (sky_box.w - sky_box.z));
	return lin(textureLod(sky, uv, lod).rgb);
}

vec4 street_at(vec2 p, float lod) {
	float y = facade - plane - 2.0;
	vec2 uv = vec2((p.x - box.x) / (box.y - box.x), (box.w - (p.y * cos(tilt) + y * sin(tilt))) / (box.w - box.z));
	vec4 c = textureLod(scroll, uv, lod);
	return vec4(lin(c.rgb), c.a);
}

void fragment() {
	float into = -at.z + plane;
	vec2 on = vec2((at.x - plan_box.x) / (plan_box.y - plan_box.x), (plan_box.w - into) / (plan_box.w - plan_box.z));
	vec4 g = texture(plan, on);
	vec3 col = lin(g.rgb);
	vec3 calm = lin(textureLod(plan, on, 4.0).rgb);
	if (up.y <= 0.7) {
		// 立着的面：路沿、台阶的踢面。比顶面暗，上沿接一线光
		float seam = smoothstep(0.012, 0.03, abs(fract((at.x + at.z) / 1.35 + 0.37) - 0.5) * 1.35);
		float lip = smoothstep(0.060, 0.008, top - at.y);
		col = calm * (0.16 * mix(0.5, 1.0, seam) + 0.75 * lip);
	} else {
		vec3 eye = normalize(at - CAMERA_POSITION_WORLD);
		float rough = dot(g.rgb - textureLod(plan, on, 4.0).rgb, vec3(0.333)) * 2.2;
		vec3 ray = vec3(eye.x + rough * 0.03, -eye.y, eye.z);
		vec3 sum = vec3(0.0);
		for (int i = 0; i < 5; i++) {
			float k = float(i) / 4.0;
			vec3 q = normalize(vec3(ray.x, ray.y * (0.7 + 1.8 * k), ray.z));
			vec2 r = at.xy + q.xy * max((-facade - at.z) / q.z, 0.0) + vec2((k - 0.5) * 0.30 * (0.4 + k) + rough * 0.5 * k, 0.0);
			float h = r.y - at.y;
			r.y = at.y + sqrt(h * h + 0.16);                             // 墙根往上半尺以内照见的是路自己，往上让一让
			vec4 s = street_at(r, 3.6 + k * 2.6);
			sum += mix(s.rgb, sky_at(at.x + q.x * ((sky_z - at.z) / q.z), k, 3.5), smoothstep(0.55, 1.0, s.a));
		}
		float rub = 0.80 + 0.9 * clamp(rough + 0.25, 0.0, 1.0);
		col += sum / 5.0 * rub * shine * g.a;
		for (int i = 0; i < lamps; i++) {
			vec4 l = lamp_at[i];
			vec3 q = normalize(ray);
			vec2 r = at.xy + q.xy * ((l.z - at.z) / min(q.z, -0.01));
			vec2 d = r - l.xy;
			float line_ = 1.0 / (1.0 + d.x * d.x / 0.035 + d.y * d.y / 2.2) + 0.16 / (1.0 + d.x * d.x / 1.1 + d.y * d.y / 7.0);
			col += lin(lamp_col) * line_ * streak * l.w * flame(l.x) * g.a * (0.55 + 0.9 * clamp(rough + 0.4, 0.0, 1.0)) * step(l.z, at.z);
		}
	}
	ALBEDO = scr(col);
}
