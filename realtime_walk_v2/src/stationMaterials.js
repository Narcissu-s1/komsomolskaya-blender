import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

// 独立材质库仅包含 glTF 材质和内嵌 WebP，不需要旧车站的显示模型或 Draco 解码。
export async function loadStationMaterials(assetUrl, renderer) {
  const { parser } = await new GLTFLoader().loadAsync(assetUrl('./station/materials/library.glb'));
  const materials = await parser.getDependencies('material');
  const library = new Map();
  const anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  for (const [index, material] of materials.entries()) {
    const record = parser.json.materials[index];
    // 显示网格没有切线。与 GLTFLoader.assignFinalMaterial 的导数切线分支一致。
    if (material.normalMap) material.normalScale.y *= -1;
    for (const [key, texture] of [
      [record.pbrMetallicRoughness.baseColorTexture, material.map],
      [record.pbrMetallicRoughness.metallicRoughnessTexture, material.roughnessMap],
      [record.normalTexture, material.normalMap],
      [record.emissiveTexture, material.emissiveMap],
    ]) {
      if (key && !texture) throw new Error('贴图解码失败 ' + record.name);
      if (texture) texture.anisotropy = anisotropy;
    }
    library.set(record.name, material);
  }
  return library;
}
