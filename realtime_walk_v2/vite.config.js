// 站点直接使用仓库中已烘焙的场景。重建前端时保留模型、光照和署名。
export default {
  base: './',
  publicDir: false,
  define: { __WALK_VERSION__: JSON.stringify('8ff315b8261a9342') },
  build: { outDir: 'dist_web', emptyOutDir: false, assetsInlineLimit: 0 },
};
