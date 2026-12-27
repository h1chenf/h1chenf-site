// 近处的东西怎么晃：灯笼吊着摆，树越高动得越多，藤越往下摆得越开，板桥当中轻轻荡。颜色和外头那圈线都用这一份，才不会错开。
// v 没动的时候在哪；hang 前三个是挂点，第四个是怎么晃：1 灯笼 1.5 挂在板桥上的灯笼 2 树干 2.5 叶子 3 藤 4 板桥，0 不动。
float bridge_dip(float x, float t, float gust) {
	float k = 1.0 - pow(clamp(abs(x - 0.5) / 13.5, 0.0, 1.0), 2.0);
	return k * 0.035 * gust * sin(t * 0.7 + x * 0.18);
}

float lantern_angle(vec3 hang, float t, float gust) {
	float ph = hang.x * 1.7 + hang.z * 0.9;
	return 0.055 * gust * (0.62 * sin(t * 1.25 + ph) + 0.38 * sin(t * 2.17 + ph * 1.7));
}

float gust_at(float x, float t) {
	return 0.6 + 0.4 * sin(t * 0.31 + x * 0.11);
}

vec3 sway(vec3 v, vec4 hang, float t) {
	float w = hang.w;
	if (w < 0.5) {
		return v;
	}
	vec3 d = v - hang.xyz;
	if (w < 1.75) {
		float gust = gust_at(hang.x, t);
		float a = lantern_angle(hang.xyz, t, gust);
		vec3 o = hang.xyz + vec3(cos(a) * d.x - sin(a) * d.y, sin(a) * d.x + cos(a) * d.y, d.z + 0.5 * a * d.y);
		o.y += w > 1.25 ? bridge_dip(hang.x, t, gust_at(hang.x, t)) : 0.0;
		return o;
	}
	float gust = gust_at(v.x, t);
	if (w < 2.75) {
		float k = clamp((v.y - 1.5) / 8.0, 0.0, 1.0);
		vec3 o = v;
		o.x += k * k * 0.16 * gust * (sin(t * 0.55) + 0.35 * sin(t * 1.23 + v.y * 0.3));
		if (w > 2.25) {
			o.xy += 0.012 * gust * vec2(sin(t * 2.3 + v.x * 5.0 - v.z * 3.0), sin(t * 2.9 + v.x * 4.0 - v.y * 6.0));
		}
		return o;
	}
	if (w < 3.5) {
		return v + vec3(-min(d.y, 0.0) * 0.035 * gust * sin(t * 0.9 + hang.x * 3.0), 0.0, 0.0);
	}
	return v + vec3(0.0, bridge_dip(v.x, t, gust), 0.0);
}
