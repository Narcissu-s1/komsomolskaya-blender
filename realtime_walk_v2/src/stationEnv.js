import * as THREE from 'three';
import { decodeLighting } from './webLighting.js';

// 用局部包围盒修正近处镜面上的视差。斜井的盒子沿扶梯坡向旋转。
// 越过盒边或材质越粗糙，逐步回到原来的远场反射，避免在相邻空间拉长亮点。
const direction = 'vec4 envMapColor = textureLod( envMap, envMapRotation * reflectVec,';
const envShader = `
  uniform vec3 probeCenter, probeMin, probeMax;
  uniform mat3 probeBasis;
` + THREE.ShaderChunk.envmap_physical_pars_fragment.replace(direction, `
  vec3 point = cameraPosition - (vec4(vViewPosition, 0.0) * viewMatrix).xyz;
  vec3 localPoint = probeBasis * (point - probeCenter);
  vec3 ray = probeBasis * reflectVec;
  vec3 side = step(vec3(0.0), ray);
  vec3 bound = mix(probeMin, probeMax, side);
  vec3 hit = (bound - localPoint) * (2.0 * side - 1.0) / max(abs(ray), vec3(1e-6));
  float travel = max(0.0, min(hit.x, min(hit.y, hit.z)));
  vec3 outside = max(max(probeMin - localPoint, localPoint - probeMax), vec3(0.0));
  float fade = max(smoothstep(0.0, 1.5, length(outside)), smoothstep(0.3, 0.85, roughness));
  vec3 projected = point - probeCenter + travel * reflectVec;
  reflectVec = normalize(mix(normalize(projected), reflectVec, fade));
  ${direction}`);

async function loadProbe(url, [width, height], pmrem) {
  const response = await fetch(url);
  if (!response.ok) throw new Error('反射环境加载失败 ' + url);
  const rgb = new Uint16Array(import.meta.env.MODE === 'web'
    ? await decodeLighting(await response.arrayBuffer())
    : await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  if (rgb.length !== width * height * 3) throw new Error('反射环境尺寸不符 ' + url);
  const rgba = new Uint16Array(width * height * 4);
  for (let i = 0, j = 0; i < rgb.length; i += 3, j += 4) {
    rgba[j] = rgb[i];
    rgba[j + 1] = rgb[i + 1];
    rgba[j + 2] = rgb[i + 2];
    rgba[j + 3] = 0x3c00;
  }
  const input = new THREE.DataTexture(rgba, width, height, THREE.RGBAFormat, THREE.HalfFloatType);
  input.mapping = THREE.EquirectangularReflectionMapping;
  input.magFilter = input.minFilter = THREE.LinearFilter;
  input.needsUpdate = true;
  const target = pmrem.fromEquirectangular(input);
  input.dispose();
  return target;
}

export async function loadStationEnv(assetUrl, renderer) {
  const response = await fetch(assetUrl('./station/probes/manifest.json'));
  if (!response.ok) throw new Error('全站反射清单加载失败');
  const { size, probes } = await response.json();
  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  // 限制同时解压的全景数量，转换完成就释放源纹理。
  for (let i = 0; i < probes.length; i += 3) {
    await Promise.all(probes.slice(i, i + 3).map(async (probe) => {
      probe.target = await loadProbe(assetUrl(probe.file), size, pmrem);
      probe.center = new THREE.Vector3(...probe.center);
      const basis = new THREE.Matrix3();
      if (probe.basis) basis.set(...probe.basis.flat());
      probe.uniforms = {
        probeCenter: { value: probe.center },
        probeMin: { value: new THREE.Vector3(...probe.low) },
        probeMax: { value: new THREE.Vector3(...probe.high) },
        probeBasis: { value: basis },
      };
    }));
  }
  pmrem.dispose();

  function select(center, zone) {
    // 两侧轨道和中厅间仅隔一排石柱，先分清所在一侧再比较纵向距离。
    if (zone === 'platform') zone = Math.abs(center.x) >= 5.5 ? 'track' : 'hall';
    if (zone === 'track') return probes.find((p) => p.key === (center.x < 0 ? 'west' : 'east'));
    // 纪念章厅在统计中也归入下厅，但位于花砖通廊的另一端。
    if (zone === 'transfer_lower' && center.x > 40) zone = 'gallery';
    let nearest, distance = Infinity;
    for (const probe of probes) {
      if (!probe.zones.includes(zone)) continue;
      const d = center.distanceToSquared(probe.center);
      if (d < distance) {
        nearest = probe;
        distance = d;
      }
    }
    if (!nearest) throw new Error('未知反射分区 ' + zone);
    return nearest;
  }

  function bind(material, center, zone) {
    if (!material.isMeshStandardMaterial) return;
    const probe = select(center, zone);
    material.envMap = probe.target.texture;
    material.envMapRotation.y = Math.PI / 2;
    const compile = material.onBeforeCompile;
    const key = material.customProgramCacheKey();
    material.customProgramCacheKey = () => key + ':stationEnv';
    material.onBeforeCompile = (shader, renderer) => {
      compile.call(material, shader, renderer);
      Object.assign(shader.uniforms, probe.uniforms);
      shader.fragmentShader = shader.fragmentShader.replace('#include <envmap_physical_pars_fragment>', envShader);
    };
  }
  bind.key = (center, zone) => select(center, zone).key;
  bind.dispose = () => probes.forEach((probe) => probe.target.dispose());
  return bind;
}
