import * as THREE from 'three';

// 对应 scripts/surfaces.py 的 patina：每米噪声频率、色差、粗糙度跨度、起伏高度（米）。
const finishes = new Map([
  ['雕刻白石', [4.8, 0.034, 0.14, 0.0004]],
  ['plaster', [1.8, 0.123, 0.14, 0.00074]],
  ['yellow', [1.14, 0.086, 0.11, 0.001]],
  ['粉饰', [2.9, 0.06, 0.20, 0.00054]],
  ['bronze', [12, 0.38, 0.244, 0.0003]],
  ['brass', [13, 0.28, 0.203, 0.0003]],
  ['铜锈', [12, 0.51, 0.29, 0.0003]],
  ['steel', [8, 0.15, 0.20, 0.0003]],
  ['iron', [9, 0.36, 0.245, 0.0003]],
]);

const size = 32;
let noiseVolume;

function makeNoiseVolume() {
  // R 为固定随机场，GBA 为三个方向的中心差分。跨边界取样保证平铺接缝连续。
  const data = new Uint8Array(size ** 3 * 4);
  let seed = 311;
  for (let i = 0; i < data.length; i += 4) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    data[i] = seed >>> 24;
  }
  const mask = size - 1;
  const index = (x, y, z) => 4 * ((x & mask) + size * ((y & mask) + size * (z & mask)));
  for (let z = 0; z < size; z++) {
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const i = index(x, y, z);
        data[i + 1] = 128 + (data[index(x + 1, y, z)] - data[index(x - 1, y, z)]) * 0.5;
        data[i + 2] = 128 + (data[index(x, y + 1, z)] - data[index(x, y - 1, z)]) * 0.5;
        data[i + 3] = 128 + (data[index(x, y, z + 1)] - data[index(x, y, z - 1)]) * 0.5;
      }
    }
  }
  const texture = new THREE.Data3DTexture(data, size, size, size);
  texture.wrapS = texture.wrapT = texture.wrapR = THREE.RepeatWrapping;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

const detailFragment = /* glsl */ `
  // 由观察空间还原世界坐标，让弧顶、实例和镜中倒影使用相同的纹理位置。
  vec3 detailPos = cameraPosition - (vec4(vViewPosition, 0.0) * viewMatrix).xyz;
  vec3 patinaUv = detailPos * uFinish.x;
  float broad = texture(uPatinaVolume, patinaUv).r;
  float fine = texture(uPatinaVolume, patinaUv.yzx * 3.73).r;
  float wear = mix(broad, fine, 0.32) * 2.0 - 1.0;
  diffuseColor.rgb *= 1.0 + wear * uFinish.y;
  roughnessFactor = clamp(roughnessFactor + wear * uFinish.z, 0.04, 1.0);

  // 只沿切平面扰动法线，细节随距离经 mipmap 平滑衰减。
  vec3 slope = texture(uPatinaVolume, detailPos * (170.0 / ${size}.0)).gba * 2.0 - 1.0;
  slope = mat3(viewMatrix) * slope;
  slope -= normal * dot(normal, slope);
  normal = normalize(normal - slope * uFinish.w);
`;

export function installSurfaceDetail(mat) {
  const finish = finishes.get(mat.name);
  if (!finish || mat.map || mat.normalMap || mat.bumpMap || mat.roughnessMap) return;
  const [frequency, tint, roughnessRange, height] = finish;
  const params = new THREE.Vector4(frequency / size, tint, roughnessRange * 0.32, height * 0.33 * 170);
  const compile = mat.onBeforeCompile;
  const cacheKey = mat.customProgramCacheKey();
  mat.customProgramCacheKey = () => cacheKey + ':patina';
  mat.onBeforeCompile = (shader, renderer) => {
    compile.call(mat, shader, renderer);
    noiseVolume ??= makeNoiseVolume();
    shader.uniforms.uPatinaVolume = { value: noiseVolume };
    shader.uniforms.uFinish = { value: params };
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform highp sampler3D uPatinaVolume;
        uniform vec4 uFinish;`)
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + detailFragment);
  };
}
