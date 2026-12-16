import { DataUtils } from 'three';

// 先还原原始分组和偏移，再交给原有几何加载器，保证补丁和实例引用仍然有效。
export async function decodeGeometry(buffer) {
  const signature = new Uint8Array(buffer);
  if (signature[0] === 31 && signature[1] === 139) {
    const stream = new Response(buffer).body.pipeThrough(new DecompressionStream('gzip'));
    buffer = await new Response(stream).arrayBuffer();
  }
  const bytes = new Uint8Array(buffer);
  const view = new DataView(buffer);
  let pos = 0;
  function nextInt() {
    const value = view.getUint32(pos, true);
    pos += 4;
    return value;
  }
  const result = new ArrayBuffer(nextInt());
  const groups = nextInt();
  const block = nextInt();
  let offset;
  function reserve(Type, length) {
    const arr = new Type(result, offset, length);
    offset = (offset + arr.byteLength + 3) & ~3;
    return arr;
  }
  function restore(arr, dim, scale) {
    const width = bytes[pos++];
    const length = arr.length;
    let src = pos;
    pos += length * width;
    for (let channel = 0; channel < dim; channel++) {
      let last = 0;
      for (let i = channel; i < length; i += dim, src++) {
        let value = bytes[src];
        if (width >= 2) value |= bytes[src + length] << 8;
        if (width >= 3) value |= bytes[src + 2 * length] << 16;
        if (width >= 4) value |= bytes[src + 3 * length] << 24;
        last += (value >>> 1) ^ -(value & 1);
        const scaled = last * scale;
        arr[i] = scale === 256 && scaled === 32768 ? 32767 : scaled;
      }
    }
  }
  const lut = Float32Array.from({ length: 256 }, (_, i) => (2 ** (i / 16) - 1) / 1000);
  function restoreColor(count) {
    const scale = view.getFloat32(pos, true);
    pos += 4;
    const red = pos + count;
    const blue = red + Math.ceil(count / block);
    const native = typeof Float16Array !== 'undefined';
    const rgb = reserve(native ? Float16Array : Uint16Array, 3 * count);
    let target = 0;
    for (let i = 0, group = 0; i < count; i += block, group++) {
      const r = bytes[red + group] / 64;
      const b = bytes[blue + group] / 64;
      const g = Math.max(0, 3 - r - b);
      const end = Math.min(count, i + block);
      for (let j = i; j < end; j++) {
        const y = lut[bytes[pos++]] * scale;
        rgb[target++] = native ? y * r : DataUtils.toHalfFloat(y * r);
        rgb[target++] = native ? y * g : DataUtils.toHalfFloat(y * g);
        rgb[target++] = native ? y * b : DataUtils.toHalfFloat(y * b);
      }
    }
    pos = blue + Math.ceil(count / block);
  }
  for (let group = 0; group < groups; group++) {
    offset = nextInt();
    const count = nextInt();
    const indices = nextInt();
    const flags = bytes[pos++];
    const instance = flags & 1;
    if (!instance) {
      restore(reserve(Float32Array, count * 3), 3, 1 / 8192);
      restore(reserve(Int16Array, count * 3), 3, 256);
      const uv = reserve(Float32Array, count * 2);
      if (!(flags & 8)) restore(uv, 2, 1 / 4096);
    }
    if (flags & 2) restoreColor(count);
    else if (flags & 4) restore(reserve(Float32Array, count * 2), 2, 1 / 32768);
    if (!instance) restore(reserve(count <= 65535 ? Uint16Array : Uint32Array, indices), 1, 1);
  }
  if (pos !== bytes.length) throw new Error('几何分块长度不符');
  return result;
}
