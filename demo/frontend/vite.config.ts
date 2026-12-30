import { defineConfig } from "vite";
export default defineConfig({
  base: "./",
  build: {
    assetsInlineLimit: 200000,
    cssCodeSplit: false,
    reportCompressedSize: false,
  },
});
