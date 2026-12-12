#version 430
// 以真实表面为参照，只从原始帧中取样，防止连续反馈产生拖影。
layout(local_size_x=16, local_size_y=16) in;
layout(binding=0) uniform sampler2DArray history;
layout(rgba8, binding=0) writeonly uniform image2D result;
uniform mat4 camera[WINDOW];
uniform int center;
uniform int count;

void main() {
    ivec2 pixel = ivec2(gl_GlobalInvocationID.xy);
    ivec2 size = imageSize(result);
    vec2 uv = (vec2(pixel) + .5) / vec2(size);
    vec4 current = texelFetch(history, ivec3(pixel, center % WINDOW), 0);
    vec3 color = current.rgb;
    float depth = current.a;
    if (depth <= 0.) {
        imageStore(result, pixel, vec4(color, 1.));
        return;
    }
    vec4 target = vec4((uv * 2. - 1.) * depth, depth, 1.);
    vec3 total = color;
    float votes = 1.;
    int radius = WINDOW / 2;
    for (int dt = -radius; dt <= radius; dt++) {
        int n = center + dt;
        if (dt == 0 || n < 0 || n >= count) continue;
        vec4 clip = camera[dt + radius] * target;
        if (clip.w < .045) continue;
        vec2 coord = clip.xy / clip.w * .5 + .5;
        if (any(greaterThan(abs(coord - .5), vec2(.4997)))) continue;
        vec4 sampleColor = textureLod(history, vec3(coord, float(n % WINDOW)), 0.);
        // 深度不连续处和新显露的墙面，拒绝前景与背景相互串色。
        float dz = abs(sampleColor.a - clip.w) / max(clip.w, 1.);
        float visibility = 1. - smoothstep(.002, .009, dz);
        // 高光、玻璃及反射随视点移动，色差大时保留本帧。
        vec3 diff = abs(sampleColor.rgb - color);
        float delta = max(max(diff.x, diff.y), diff.z);
        float trust = 1. - smoothstep(.046, .155, delta);
        float weight = visibility * trust * exp(-float(dt * dt) / 54.);
        total += sampleColor.rgb * weight;
        votes += weight;
    }
    imageStore(result, pixel, vec4(total / votes, 1.));
}
