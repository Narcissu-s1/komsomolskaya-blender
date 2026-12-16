// 文件前部是每个通道的线性半精度还原表，随后为 WebP 编码的光照值。
export async function decodeLighting(buffer) {
  const table = new Uint16Array(buffer, 0, 3 * 256);
  const blob = new Blob([new Uint8Array(buffer, table.byteLength)], { type: 'image/webp' });
  const image = await createImageBitmap(blob, { colorSpaceConversion: 'none' });
  const { width, height } = image;
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d', { willReadFrequently: true });
  ctx.drawImage(image, 0, 0);
  image.close();
  const pixels = ctx.getImageData(0, 0, width, height).data;
  canvas.width = 0;
  const rgb = new Uint16Array(width * height * 3);
  for (let i = 0, j = 0; i < pixels.length; i += 4, j += 3) {
    rgb[j] = table[pixels[i]];
    rgb[j + 1] = table[256 + pixels[i + 1]];
    rgb[j + 2] = table[512 + pixels[i + 2]];
  }
  return rgb.buffer;
}
