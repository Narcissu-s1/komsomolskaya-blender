import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { MeshBVH } from 'three-mesh-bvh';

import { PlanarFloorReflector } from './reflection.js';
import { installSurfaceDetail } from './surfaceDetail.js';
import { loadStation, stationViews } from './station.js';
import { loadStationMaterials } from './stationMaterials.js';
import { loadStationEnv } from './stationEnv.js';
import { WalkPlayer } from './player.js';
import { setupUI } from './ui.js';
import { showIntro } from './intro.js';

const FLOOR_MAT_PREFIXES = ['granite', '铺地', '月台红石', '浅色安全带', '换乘｜下厅铺地', '换乘｜间色条石'];

const BlenderGradeShader = {
  name: 'BlenderGradeShader',
  uniforms: {
    tDiffuse: { value: null },
    tDepth: { value: null },
    uInvProjection: { value: new THREE.Matrix4() },
    uSampleWeight: { value: 1 },
    uSampleAngle: { value: 0 },
    uGrade: { value: new THREE.Vector3(0.86, 1.10, 1.58) },
  },
  vertexShader: /* glsl */ `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`,
  fragmentShader: /* glsl */ `
uniform sampler2D tDiffuse;
uniform sampler2D tDepth;
uniform mat4 uInvProjection;
uniform float uSampleWeight;
uniform float uSampleAngle;
uniform vec3 uGrade;
varying vec2 vUv;
vec3 viewPoint(vec2 uv) {
  float d = textureLod(tDepth, uv, 0.0).x;
  vec4 p = uInvProjection * vec4(vec3(uv, d) * 2.0 - 1.0, 1.0);
  return p.xyz / p.w;
}
// 只在近处强化微小接缝的接触阴影。
float contactShade() {
  vec3 p = viewPoint(vUv);
  vec3 n = normalize(cross(dFdx(p), dFdy(p)));
  if (p.z < -32.0) return 1.0;
  vec2 scale = 0.5 / (-p.z * vec2(uInvProjection[0][0], uInvProjection[1][1]));
  vec2 dir = vec2(cos(uSampleAngle), sin(uSampleAngle));
  float occlusion = 0.0;
  for (int i = 0; i < 16; ++i) {
    float distanceOnScreen = 0.015 + 0.28 * pow((float(i) + 0.5) / 16.0, 1.6);
    vec3 delta = viewPoint(vUv + dir * scale * distanceOnScreen) - p;
    float len = max(length(delta), 0.001);
    float cosine = max((dot(n, delta) - 0.002) / len - 0.08, 0.0);
    occlusion += cosine * (1.0 - smoothstep(0.04, 0.45, len));
    dir = mat2(-0.737369, 0.67549, -0.67549, -0.737369) * dir;
  }
  return 1.0 - min(0.19, occlusion * 0.045) * (1.0 - smoothstep(16.0, 32.0, -p.z));
}
void main() {
  vec4 c = texture2D(tDiffuse, vUv);
  c.rgb *= uGrade * contactShade();
  gl_FragColor = vec4(c.rgb, uSampleWeight);
}
`,
};

const canvas = document.getElementById('viewport');
const loaderOverlay = document.getElementById('loader');
const loaderDetail = document.getElementById('loader-detail');
const loaderProgress = document.getElementById('loader-progress');

const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: false,
  powerPreference: 'high-performance',
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(window.innerWidth, window.innerHeight, false);
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = 0.74;
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x070606);
// 工程全景的水平中心朝向 -Z，Three.js 等距柱状环境图的中心朝向 +X。
scene.environmentRotation.y = Math.PI / 2;

const camera = new THREE.PerspectiveCamera(58, window.innerWidth / window.innerHeight, 0.05, 420);
scene.add(camera);

const reflector = new PlanarFloorReflector(renderer, scene);

const composer = new EffectComposer(renderer);
// 两次交换后下一帧场景仍写入同一张缓冲，只有场景这一步需要多重采样。
composer.readBuffer.samples = Math.min(4, renderer.capabilities.maxSamples);
composer.readBuffer.depthTexture = new THREE.DepthTexture(composer.readBuffer.width, composer.readBuffer.height);
composer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
composer.setSize(window.innerWidth, window.innerHeight);
const renderPass = new RenderPass(scene, camera);
const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(window.innerWidth, window.innerHeight),
  0.075,
  0.22,
  1.80
);
// 只在镜头停稳时累积子像素样本。移动帧权重为 1，不混入上一个视角。
class StationGradePass extends ShaderPass {
  render(renderer, writeBuffer, readBuffer) {
    const autoClear = renderer.autoClear;
    renderer.autoClear = false;
    try {
      super.render(renderer, writeBuffer, readBuffer);
    } finally {
      renderer.autoClear = autoClear;
    }
  }
}
const gradePass = new StationGradePass(BlenderGradeShader);
gradePass.material.transparent = true;
gradePass.material.depthTest = false;
gradePass.material.depthWrite = false;
gradePass.uniforms.tDepth.value = composer.readBuffer.depthTexture;
gradePass.uniforms.uInvProjection.value = camera.projectionMatrixInverse;
const outputPass = new OutputPass();
// 近似主工程的 AgX High Contrast，在 AgX 的对数空间调整对比度。
const agx = THREE.ShaderChunk.tonemapping_pars_fragment.replace(
  'color = agxDefaultContrastApprox( color );',
  `color = (color - 0.5) * 1.36 + 0.5;
   color = mix(vec3(dot(color, vec3(0.2126, 0.7152, 0.0722))), color, 0.95);
   color = agxDefaultContrastApprox(clamp(color, 0.0, 1.0));`
);
outputPass.material.fragmentShader = outputPass.material.fragmentShader.replace(
  '#include <tonemapping_pars_fragment>', agx
);
composer.addPass(renderPass);
composer.addPass(bloomPass);
composer.addPass(gradePass);
composer.addPass(outputPass);

function isFloorMaterial(matName) {
  return FLOOR_MAT_PREFIXES.some((p) => matName.startsWith(p));
}

// 光照图和面角颜色都保存线性漫反射，材质贴图只负责表面属性。
function configureMaterial(baseMat, lightMap, corner) {
  const mat = baseMat.clone();
  const isFloor = isFloorMaterial(mat.name);
  const isGlassWall = mat.name === '玻璃灯壁';
  mat.vertexColors = corner;
  mat.lightMap = lightMap;
  mat.lightMapIntensity = Math.PI;
  mat.customProgramCacheKey = () => `station:${corner}:${isFloor}:${isGlassWall}`;
  mat.onBeforeCompile = (shader) => {
    if (isFloor) {
      shader.uniforms.tReflect = reflector.uniforms.tReflect;
      shader.uniforms.uReflectTexMatrix = reflector.uniforms.uReflectTexMatrix;
      shader.uniforms.uReflectPlaneY = reflector.uniforms.uReflectPlaneY;
      shader.uniforms.uReflectStrength = reflector.uniforms.uReflectStrength;
    }

    let vs = shader.vertexShader;
    let fs = shader.fragmentShader;
    if (corner) {
      fs = fs.replace('#include <color_fragment>', '')
        .replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n irradiance += PI * vColor.rgb;');
    }
    if (lightMap) {
      // 最远使用 8 像素的过滤范围，避免低分辨率 mip 横跨相邻图块。
      const maps = THREE.ShaderChunk.lights_fragment_maps.replace(
        'texture2D( lightMap, vLightMapUv )',
        'textureLod(lightMap, vLightMapUv, clamp(log2(max(1.0, length(fwidth(vLightMapUv) * vec2(textureSize(lightMap, 0))))), 0.0, 3.0))'
      );
      fs = fs.replace('#include <lights_fragment_maps>', maps);
    }
    // 自发光与镜面项保留。阻止探针和附近灯具再次提供漫反射。
    fs = fs.replace('#include <lights_fragment_end>', `
      iblIrradiance = vec3(0.0);
      #include <lights_fragment_end>
      reflectedLight.directDiffuse = vec3(0.0);`);

    if (isFloor) {
      vs = vs
        .replace(
          '#include <common>',
          `#include <common>
uniform mat4 uReflectTexMatrix;
varying vec4 vReflectUv;
varying vec3 vReflectWorldPos;`
        )
        .replace(
          '#include <worldpos_vertex>',
          `#include <worldpos_vertex>
vec4 rWorldPos = vec4( transformed, 1.0 );
#ifdef USE_INSTANCING
  rWorldPos = instanceMatrix * rWorldPos;
#endif
rWorldPos = modelMatrix * rWorldPos;
vReflectWorldPos = rWorldPos.xyz;
vReflectUv = uReflectTexMatrix * rWorldPos;`
        );

      fs = fs
        .replace(
          '#include <common>',
          `#include <common>
uniform sampler2D tReflect;
uniform float uReflectPlaneY;
uniform float uReflectStrength;
varying vec4 vReflectUv;
varying vec3 vReflectWorldPos;`
        )
        .replace(
          '#include <lights_fragment_end>',
          `#include <lights_fragment_end>
float rPlaneMask = 1.0 - smoothstep( 0.03, 0.14, abs( vReflectWorldPos.y - uReflectPlaneY ) );
if ( rPlaneMask > 0.001 && vReflectUv.w > 0.0 ) {
  vec2 rUv = vReflectUv.xy / vReflectUv.w;
  vec2 edge = min(rUv, 1.0 - rUv);
  rPlaneMask *= smoothstep(0.0, 0.035, min(edge.x, edge.y));
  rUv += (geometryNormal - nonPerturbedNormal).xy * 0.065;
  float rNdV = saturate( dot( geometryNormal, geometryViewDir ) );
  // 用石材的粗糙度控制倒影扩散范围，避免一排灯在抛光石板上形成整齐的亮条。
  float spread = material.roughness * (0.08 + 0.12 * rNdV);
  float lod = log2(max(1.0, spread * float(textureSize(tReflect, 0).y)));
  vec3 rColor = textureLod(tReflect, rUv, lod).rgb;
  float rFresnel = 0.045 + 0.955 * pow( 1.0 - rNdV, 5.0 );
  float rGloss = pow( saturate( 1.0 - material.roughness ), 1.45 );
  float rMix = rPlaneMask * saturate( uReflectStrength );
  reflectedLight.indirectSpecular = mix( reflectedLight.indirectSpecular, rColor * rGloss * rFresnel, rMix );
}`
        );
    }

    if (isGlassWall) {
      fs = fs.replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>
float glassRim = pow( saturate( dot( normal, normalize( vViewPosition ) ) ), 0.65 );
totalEmissiveRadiance *= mix( 0.48, 1.15, glassRim );`
      );
    }

    shader.vertexShader = vs;
    shader.fragmentShader = fs;
  };
  installSurfaceDetail(mat);
  mat.needsUpdate = true;
  return mat;
}

function buildMergedBVH(collisionRoot) {
  const geoms = [];
  collisionRoot.updateMatrixWorld(true);
  collisionRoot.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    const g = obj.geometry.clone();
    g.applyMatrix4(obj.matrixWorld);
    const nonIdx = g.index ? g.toNonIndexed() : g;
    for (const attr of Object.keys(nonIdx.attributes)) {
      if (attr !== 'position') nonIdx.deleteAttribute(attr);
    }
    geoms.push(nonIdx);
  });
  const merged = mergeGeometries(geoms, false);
  for (const g of geoms) g.dispose();
  return new MeshBVH(merged);
}

async function main() {
  const assetUrl = (path) => `${path}?v=${__WALK_VERSION__}`;
  const metaResp = await fetch(assetUrl('./assets/station_meta.json'));
  const meta = await metaResp.json();
  meta.viewpoints.push(...stationViews);

  // 应用 Blender 精确白平衡（4690K / Tint +7.5）与曝光 +0.09
  const wp = meta.whitepoint || [1.238323, 0.963045, 0.664108];
  const expScale = Math.pow(2.0, meta.exposure ?? 0.09);
  gradePass.uniforms.uGrade.value.set(
    (1.0 / wp[0]) * expScale,
    (1.0 / wp[1]) * expScale,
    (1.0 / wp[2]) * expScale
  );

  loaderDetail.textContent = '正在读取材质、反射环境和行走路径…';
  loaderProgress.value = 4;
  const dracoLoader = new DRACOLoader();
  dracoLoader.setDecoderPath('./draco/');
  const gltfLoader = new GLTFLoader();
  gltfLoader.setDRACOLoader(dracoLoader);

  const [collision, library, bindEnv] = await Promise.all([
    gltfLoader.loadAsync(assetUrl('./assets/collision.glb')),
    loadStationMaterials(assetUrl, renderer),
    loadStationEnv(assetUrl, renderer),
  ]);
  const bvh = buildMergedBVH(collision.scene);
  dracoLoader.dispose();
  const station = await loadStation({
    assetUrl, renderer, scene, library, bindEnv, configureMaterial, reflector, isFloorMaterial,
    progress(label, fraction) {
      loaderDetail.textContent = label;
      loaderProgress.value = Math.round(10 + 89 * fraction);
    },
  });

  // 8 盏近距动态高光点光池（节制强度以保留 Cycles 阴影立体感）
  const pointLightPool = [];
  for (let i = 0; i < 8; i += 1) {
    const pl = new THREE.PointLight(0xffe3bd, 0, 12.0, 2.0);
    scene.add(pl);
    pointLightPool.push(pl);
  }
  const lightEntries = meta.lights.map((l) => ({
    pos: new THREE.Vector3(l.pos[0], l.pos[1], l.pos[2]),
    color: new THREE.Color(l.color[0], l.color[1], l.color[2]),
    intensity: Math.min(3.0, Math.max(0.5, l.energy * 0.006)),
  }));

  function updateDynamicLights(playerPos) {
    const scored = lightEntries.map((entry, idx) => ({
      idx,
      d2: entry.pos.distanceToSquared(playerPos),
    }));
    scored.sort((a, b) => a.d2 - b.d2);
    for (let i = 0; i < pointLightPool.length; i += 1) {
      const target = lightEntries[scored[i].idx];
      const pl = pointLightPool[i];
      pl.position.copy(target.pos);
      pl.color.copy(target.color);
      // 用第九盏的距离划定渐隐区，避免替换最远一盏时高光突然跳变。
      const limit = scored[pointLightPool.length]?.d2 ?? Infinity;
      pl.intensity = target.intensity * THREE.MathUtils.smoothstep(limit - scored[i].d2, 0, 15);
    }
  }

  const envAnchors = meta.envZones.map((z) => ({
    ...z,
    vec: new THREE.Vector3(z.pos[0], z.pos[1], z.pos[2]),
  }));
  const vpByKey = new Map(meta.viewpoints.map((v) => [v.key, v]));

  const player = new WalkPlayer(camera, canvas, bvh, meta.tour);
  // 四柱厅外侧，面向扶梯。保留菜单中从扶梯口回望四柱的原站位。
  const startVp = vpByKey.get('upper');
  player.teleport([-32.114, 33.101, 43.747], 71.992, -3.264);
  updateDynamicLights(camera.position);
  loaderProgress.value = 100;
  loaderOverlay.hidden = true;

  // 片头遮住主站的下载、装配和首帧渲染，完成后才注册输入。
  let sample = 0;
  const musicEnabled = await showIntro(station.loadMainHall, () => {
    syncViewportSize();
    station.update(camera.position, false);
    camera.updateMatrixWorld();
    gradePass.uniforms.uSampleWeight.value = 1;
    reflector.render(camera);
    composer.render();
  });
  if (renderer.getContext().isContextLost()) return;
  canvas.inert = false;
  document.querySelector('.hud-bar').inert = false;
  player.bindEvents();

  async function visit(vp) {
    player.teleport(vp.pos, vp.yawDeg, vp.pitchDeg);
    updateDynamicLights(camera.position);
    ui.updateHUD(`${vp.zone} · ${vp.title}`, camera.position);
    ui.syncModeButtons();
    return true;
  }

  const ui = setupUI({ player, meta, onSelectViewpoint: visit, musicEnabled });
  ui.updateHUD(`${startVp.zone} · ${startVp.title}`, camera.position);

  const offsets = [
    [0, 0], [0.125, -0.375], [-0.125, 0.375], [-0.375, -0.125], [0.375, 0.125],
    [0.375, -0.125], [-0.375, 0.125], [0.125, 0.375], [-0.125, -0.375],
  ];
  window.__walkApp = {
    async teleport(key) {
      const vp = vpByKey.get(key);
      return vp ? visit(vp) : false;
    },
    setFlyMode(v) {
      player.setFlyMode(v);
      ui.syncModeButtons();
    },
    toggleTour() {
      player.toggleTour();
      ui.syncModeButtons();
    },
    setReflectStrength(v) {
      reflector.uniforms.uReflectStrength.value = v;
      sample = 0;
    },
    setExposure(v) {
      renderer.toneMappingExposure = v;
      sample = 0;
    },
    getState() {
      return {
        pos: camera.position.toArray().map((n) => Number(n.toFixed(3))),
        feet: player.feetPos.toArray().map((n) => Number(n.toFixed(3))),
        yawDeg: Number(THREE.MathUtils.radToDeg(player.yaw).toFixed(2)),
        pitchDeg: Number(THREE.MathUtils.radToDeg(player.pitch).toFixed(2)),
        onGround: player.onGround,
        flyMode: player.flyMode,
        tourActive: player.tourActive,
        transferReady: true,
        mainReady: true,
        ...station.stats,
        accumulatedSamples: sample,
      };
    },
  };

  function syncViewportSize() {
    sample = 0;
    const rect = canvas.parentElement ? canvas.parentElement.getBoundingClientRect() : null;
    const w = Math.max(1, Math.round(rect && rect.width > 0 ? rect.width : window.innerWidth));
    const h = Math.max(1, Math.round(rect && rect.height > 0 ? rect.height : window.innerHeight));
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
    composer.setSize(w, h);
    reflector.setSize(w, h);
  }

  syncViewportSize();
  window.addEventListener('resize', syncViewportSize);
  if (typeof ResizeObserver !== 'undefined' && canvas.parentElement) {
    new ResizeObserver(syncViewportSize).observe(canvas.parentElement);
  }

  let prevTime = performance.now();
  const lastLightPos = new THREE.Vector3().copy(camera.position);
  let lastZoneCheck = 0;
  const lastPose = new THREE.Matrix4();
  let lastFov = 0;
  let lastFlight = false;

  function animate(now) {
    requestAnimationFrame(animate);
    const dt = (now - prevTime) / 1000;
    prevTime = now;

    player.update(dt);

    if (camera.position.distanceToSquared(lastLightPos) > 0.01) {
      lastLightPos.copy(camera.position);
      updateDynamicLights(camera.position);
    }

    if (now - lastZoneCheck > 300) {
      lastZoneCheck = now;
      let nearest = envAnchors[0];
      let minD2 = Infinity;
      for (const a of envAnchors) {
        const d2 = a.vec.distanceToSquared(camera.position);
        if (d2 < minD2) {
          minD2 = d2;
          nearest = a;
        }
      }
      const vp = vpByKey.get(nearest.key);
      const here = camera.position;
      const nearby = stationViews.find((v) => Math.hypot(here.x-v.pos[0], here.y-v.pos[1], here.z-v.pos[2]) < 3);
      if (nearby) ui.updateHUD(nearby.zone + ' · ' + nearby.title, here);
      else if (vp) ui.updateHUD(`${vp.zone} · ${vp.title}`, camera.position);
    }

    camera.updateMatrixWorld();
    if (!camera.matrixWorld.equals(lastPose) || camera.fov !== lastFov ||
        lastFlight !== player.flyMode) {
      sample = 0;
      station.update(camera.position, player.flyMode);
      lastFlight = player.flyMode;
      lastPose.copy(camera.matrixWorld);
      lastFov = camera.fov;
    }
    if (sample >= offsets.length) return;
    const [dx, dy] = offsets[sample];
    if (sample > 0) {
      camera.setViewOffset(canvas.width, canvas.height, dx, dy, canvas.width, canvas.height);
    }
    gradePass.uniforms.uSampleWeight.value = 1 / (sample + 1);
    gradePass.uniforms.uSampleAngle.value = sample * 1.0472;
    reflector.render(camera);
    composer.render();
    if (sample > 0) camera.clearViewOffset();
    sample++;
  }

  requestAnimationFrame(animate);
}

function showError(title, detail) {
  const intro = document.getElementById('station-intro');
  if (intro) intro.hidden = true;
  loaderOverlay.hidden = false;
  document.querySelector('.loader-title').textContent = title;
  loaderDetail.textContent = detail;
  loaderProgress.hidden = true;
  const retry = document.getElementById('intro-retry');
  retry.hidden = false;
  retry.onclick = () => location.reload();
}

canvas.addEventListener('webglcontextlost', () => {
  showError('图形设备连接已中断', '请重新载入车站');
});

main().catch((err) => {
  console.error(err);
  showError('车站加载失败', err.message || String(err));
});
