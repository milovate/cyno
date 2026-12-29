import { resolve } from 'node:path';
import { defineConfig } from 'vite';

export default defineConfig({
  build: {
    rollupOptions: {
      input: {
        home: resolve(__dirname, 'index.html'),
        blog: resolve(__dirname, 'blog/index.html'),
        homepagePicture: resolve(__dirname, 'blog/pre-spice-mass/index.html'),
      },
    },
  },
});
