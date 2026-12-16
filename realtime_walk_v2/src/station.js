import * as THREE from 'three';
import { decodeGeometry } from './webGeometry.js';
import { decodeLighting } from './webLighting.js';

const web = import.meta.env.MODE === 'web';

export const stationViews = [
  { key: 'northV2', title: '北梯与筒拱', pos: [0.55, 1.64, 77.30], yawDeg: 183, pitchDeg: 10,
    caption: '从下往上看两段踏步、石板接缝和拱顶，再沿台阶上楼。' },
  { key: 'hallV2', title: '右列三根石柱', pos: [3.4, 1.64, 53.20], yawDeg: 55, pitchDeg: 21,
    caption: '沿右列向前走，观察三只柱头各自的明暗和石材反射。' },
  { key: 'southV2', title: '胸像与拱墙', pos: [1.22, 1.64, -75.64], yawDeg: -30, pitchDeg: 34,
    caption: '仰看面部和肩线，按 F 飞行可近看领口和基座。' },
].map((view) => ({ ...view, zone: '建筑细部' }));

const transferZones = new Set(['transfer_lower', 'gallery', 'incline', 'upper']);
const names = {
  north: '北端前厅', south: '南端拱墙', platform: '站台', track: '轨行区', hall: '中厅柱廊',
  transfer_lower: '换乘下厅', gallery: '花砖通廊', incline: '四带斜井', upper: '换乘上厅', reuse: '石阶与胸像',
};

async function read(assetUrl, path) {
  const file = web ? path.replace(/\.gz$/, '') : path;
  const url = assetUrl('./station/' + file);
  // 个别本机连接复用失败时，单独重取这个分块。
  const response = await fetch(url).catch(() => fetch(url, { cache: 'reload' }));
  if (!response.ok) throw new Error('未能读取 ' + url);
  if (file.endsWith('.json')) return response.json();
  if (web && file.startsWith('geometry/')) return decodeGeometry(await response.arrayBuffer());
  if (web && file.endsWith('.rgb16')) return decodeLighting(await response.arrayBuffer());
  const stream = response.body.pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).arrayBuffer();
}

function lightTexture(buffer, [width, height], renderer) {
  const rgb = new Uint16Array(buffer);
  if (rgb.length !== width * height * 3) throw new Error('光照图尺寸不符');
  const rgba = new Uint16Array(width * height * 4);
  for (let i = 0, j = 0; i < rgb.length; i += 3, j += 4) {
    rgba[j] = rgb[i];
    rgba[j + 1] = rgb[i + 1];
    rgba[j + 2] = rgb[i + 2];
    rgba[j + 3] = 0x3c00;
  }
  const texture = new THREE.DataTexture(rgba, width, height, THREE.RGBAFormat, THREE.HalfFloatType);
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.channel = 1;
  texture.needsUpdate = true;
  // 图集只读。传入显存后释放 CPU 侧副本，避免多占约 2.5 GiB。
  renderer.initTexture(texture);
  texture.image.data = null;
  return texture;
}

function bounds(entry) {
  return new THREE.Box3(new THREE.Vector3(...entry.min), new THREE.Vector3(...entry.max));
}

function colorAttribute(array) {
  const attr = new THREE.BufferAttribute(array, 3);
  attr.isFloat16BufferAttribute = true;
  return attr;
}

// 数组分别按 4 字节对齐。原型只读几何，光照来自各实例自身所在的批次。
function attributes(bytes, entry, base) {
  const { count, indices, offset, key } = entry;
  const geometry = new THREE.BufferGeometry();
  let cursor = offset;
  function take(Type, length) {
    const array = new Type(bytes, cursor, length);
    cursor = (cursor + array.byteLength + 3) & ~3;
    return array;
  }
  if (base) {
    for (const [name, attr] of Object.entries(base.attributes)) geometry.setAttribute(name, attr);
    geometry.setIndex(base.index);
  } else {
    geometry.setAttribute('position', new THREE.BufferAttribute(take(Float32Array, count * 3), 3));
    geometry.setAttribute('normal', new THREE.BufferAttribute(take(Int16Array, count * 3), 3, true));
    geometry.setAttribute('uv', new THREE.BufferAttribute(take(Float32Array, count * 2), 2));
  }
  if (key === 'corner') geometry.setAttribute('color', colorAttribute(take(Uint16Array, count * 3)));
  else if (key) geometry.setAttribute('uv1', new THREE.BufferAttribute(take(Float32Array, count * 2), 2));
  if (!base) {
    const Type = count <= 65535 ? Uint16Array : Uint32Array;
    geometry.setIndex(new THREE.BufferAttribute(take(Type, indices), 1));
  }
  geometry.boundingBox = base ? base.boundingBox : bounds(entry);
  geometry.boundingSphere = geometry.boundingBox.getBoundingSphere(new THREE.Sphere());
  return geometry;
}

function reusedGeometry(buffer, entry) {
  const { key, offset, count, indices } = entry;
  const corner = key === 'corner';
  const stride = corner ? 11 : 10;
  const rows = new Float32Array(buffer, offset, count * stride);
  const data = new THREE.InterleavedBuffer(rows, stride);
  const geo = new THREE.BufferGeometry();
  geo.setIndex(new THREE.BufferAttribute(new Uint32Array(buffer, offset + rows.byteLength, indices), 1));
  geo.setAttribute('position', new THREE.InterleavedBufferAttribute(data, 3, 0));
  geo.setAttribute('normal', new THREE.InterleavedBufferAttribute(data, 3, 3));
  geo.setAttribute('uv', new THREE.InterleavedBufferAttribute(data, 2, 6));
  geo.setAttribute(corner ? 'color' : 'uv1', new THREE.InterleavedBufferAttribute(data, corner ? 3 : 2, 8));
  geo.computeBoundingBox();
  return geo;
}

export async function loadStation({ assetUrl, renderer, scene, library, bindEnv,
  configureMaterial, reflector, isFloorMaterial, progress }) {
  const fetchPart = (path) => read(assetUrl, path);
  const [model, lights, lod, decal, arch] = await Promise.all(
    ['geometry', 'lighting', 'lod', 'decal', 'arch'].map((dir) => fetchPart(dir + '/index.json'))
  );
  if ([model, lod, decal, arch].some(data => data.plan_id !== lights.plan_id)) {
    throw new Error('模型和光照的计划编号不同');
  }
  const mainHall = new THREE.Group();
  const corridor = new THREE.Group();
  const lowerHall = new THREE.Group();
  mainHall.name = '站台层与北前厅';
  lowerHall.name = '换乘下厅与纪念章厅';
  corridor.name = '换乘通道与上厅';
  const textures = new Map();
  const materials = new Map();
  const bases = new Map();
  const levels = [];
  const stats = { plan: model.plan_id, triangles: 0, chunks: 0, materials: 0, lightmaps: 0,
    boundWithLm: 0, cornerMeshes: 0, boundWithoutLm: 0 };

  function place(group, zone, entry, geo, indices) {
    const { key, material, matrix } = entry;
    const box = entry.min ? bounds(entry) : geo.boundingBox;
    const center = box.getCenter(new THREE.Vector3());
    const corner = key === 'corner';
    const cacheKey = [material, key, bindEnv.key(center, zone)].join('|');
    if (!materials.has(cacheKey)) {
      const source = library.get(material);
      if (!source) throw new Error('缺少材质 ' + material);
      if (!corner && !textures.has(key)) throw new Error('缺少光照图 ' + key);
      const mat = configureMaterial(source, corner ? null : textures.get(key), corner);
      bindEnv(mat, center, zone);
      materials.set(cacheKey, mat);
      stats.materials = materials.size;
    }
    const mesh = new THREE.Mesh(geo, materials.get(cacheKey));
    mesh.name = [zone, material, key].join(' · ');
    mesh.matrixAutoUpdate = false;
    if (matrix) mesh.matrix.fromArray(matrix);
    if (isFloorMaterial(material)) reflector.registerFloorMesh(mesh);
    if (indices) levels.push({ geo, box, near: geo.index, mid: indices[0] || geo.index, far: indices[1] || indices[0] || geo.index });
    if (corner) stats.cornerMeshes++;
    else stats.boundWithLm++;
    stats.triangles += geo.index.count / 3;
    group.add(mesh);
  }

  async function geometryFile(file) {
    const records = lod.files[file];
    const [bytes, reduced] = await Promise.all([fetchPart('geometry/' + file), records && fetchPart('lod/' + file)]);
    function indices(entry) {
      const Type = entry.count <= 65535 ? Uint16Array : Uint32Array;
      return records?.[entry.offset]?.map((level) => level &&
        new THREE.BufferAttribute(new Type(reduced, level[0], level[1]), 1));
    }
    return { bytes, indices };
  }

  async function loadRegion(transfer, report) {
    const chunks = model.chunks.filter(c => transferZones.has(c.zone) === transfer);
    const maps = Object.keys(lights.maps).filter(k => transferZones.has(k.split('/')[0]) === transfer);
    const group = transfer ? corridor : mainHall;
    // 部署版压紧顶点时已合并花砖补丁。
    const tiles = transfer && !web ? await fetchPart('tiles/index.json') : null;
    if (tiles && tiles.plan_id !== model.plan_id) throw new Error('花砖光照与模型不匹配');
    const tileBuffer = tiles ? await fetchPart('tiles/' + tiles.file) : null;
    const prototypes = new Map();
    for (const chunk of chunks) {
      for (const { base } of chunk.groups) {
        if (!base || bases.has(base)) continue;
        const file = model.bases[base].file;
        if (!prototypes.has(file)) prototypes.set(file, new Set());
        prototypes.get(file).add(base);
      }
    }
    const count = maps.length + chunks.length + prototypes.size;
    let completed = 0;
    async function pool(tasks, process) {
      let next = 0;
      await Promise.all(Array.from({ length: 4 }, async () => {
        while (next < tasks.length) {
          const label = await process(tasks[next++]);
          completed++;
          report(label + ' · ' + completed + ' / ' + count, completed / count);
        }
      }));
    }
    await pool(maps, async (key) => {
      const bytes = await fetchPart('lighting/' + key + '.rgb16.gz');
      textures.set(key, lightTexture(bytes, lights.maps[key], renderer));
      stats.lightmaps = textures.size;
      return '载入光照 · ' + names[key.split('/')[0]];
    });
    await pool([...prototypes], async ([file, ids]) => {
      const data = await geometryFile(file);
      for (const id of ids) {
        const entry = model.bases[id];
        bases.set(id, { geometry: attributes(data.bytes, entry), indices: data.indices(entry) });
      }
      return '装配重复构件';
    });
    await pool(chunks, async (chunk) => {
      const data = await geometryFile(chunk.file);
      if (data.bytes.byteLength !== chunk.decoded) throw new Error('网格长度不符 ' + chunk.file);
      for (const entry of chunk.groups) {
        if (entry.material === decal.material) {
          const data = await fetchPart('decal/' + decal.file);
          place(group, chunk.zone, decal.group, attributes(data, decal.group));
          continue;
        }
        const base = bases.get(entry.base);
        const geo = attributes(data.bytes, entry, base?.geometry);
        const patch = tiles?.files[chunk.file]?.[entry.offset];
        if (patch) {
          if (patch[1] !== entry.count || entry.key !== 'corner') throw new Error('花砖面角未对齐');
          geo.setAttribute('color', colorAttribute(new Uint16Array(tileBuffer, patch[0], patch[1] * 3)));
        }
        // 从旧图集中精确剔除反向拱面，避免两层几何争抢深度。
        const removed = arch.drop[chunk.file]?.[entry.offset];
        if (removed) {
          const src = geo.index.array;
          const kept = new src.constructor(src.length);
          let next = 0, length = 0;
          for (let i = 0; i < removed.length; i += 2) {
            const start = removed[i] * 3;
            if (start < next) throw new Error('拱墙面索引顺序错误');
            kept.set(src.subarray(next, start), length);
            length += start - next;
            next = start + removed[i + 1] * 3;
          }
          if (next > src.length) throw new Error('拱墙面索引越界');
          kept.set(src.subarray(next), length);
          const size = length + src.length - next;
          if (!size) continue;
          geo.setIndex(new THREE.BufferAttribute(kept.subarray(0, size), 1));
        }
        const container = chunk.zone === 'transfer_lower' ? lowerHall : group;
        place(container, chunk.zone, entry, geo, removed ? null : base ? base.indices : data.indices(entry));
      }
      stats.chunks++;
      return '装配模型 · ' + names[chunk.zone];
    });
    if (transfer) {
      const [archTexture, archBuffer] = await Promise.all([
        fetchPart('arch/arch.rgb16.gz'), fetchPart('arch/arch.bin.gz'),
      ]);
      textures.set('arch', lightTexture(archTexture, arch.size, renderer));
      stats.lightmaps = textures.size;
      for (const entry of arch.groups) {
        place(lowerHall, entry.zone, entry, attributes(archBuffer, entry));
      }
      scene.add(lowerHall);
    } else {
      const buffer = await fetchPart('lighting/reuse.bin.gz');
      for (const entry of lights.groups) place(group, entry.zone, entry, reusedGeometry(buffer, entry));
    }
    scene.add(group);
    group.updateMatrixWorld(true);
  }
  await loadRegion(true, progress);
  return {
    stats,
    loadMainHall: (report) => loadRegion(false, report),
    update(position, flying) {
      // 站厅和主斜井由实体楼板隔开。下厅贯通两侧，飞行时允许穿出建筑。
      mainHall.visible = flying || (position.y < 13 && position.x < 22);
      corridor.visible = flying || position.y < -1 || position.y > 10 || position.x > 13;
      for (const { geo, box, near, mid, far } of levels) {
        const distance = box.distanceToPoint(position);
        geo.setIndex(distance < 15 ? near : distance < 44 ? mid : far);
      }
    },
  };
}
