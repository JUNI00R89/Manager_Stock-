import { defineConfig } from 'vite'
import path from 'path'
import fs from 'fs'
import crypto from 'crypto'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'

// Escribe dist/sw.js con la lista de archivos de esta compilación, para que la web abra sin internet.
function offlineShell() {
  return {
    name: 'offline-shell',
    apply: 'build' as const,
    writeBundle(options: { dir?: string }, bundle: Record<string, unknown>) {
      const outDir = options.dir || path.resolve(__dirname, 'dist')
      const files = [...Object.keys(bundle), ...fs.readdirSync(path.resolve(__dirname, 'public'))]
        .filter(file => !file.endsWith('.map'))
        .map(file => '/' + file.replaceAll('\\', '/'))
        .sort()
      const version = crypto.createHash('sha1').update(files.join(',')).digest('hex').slice(0, 12)
      const worker = fs.readFileSync(path.resolve(__dirname, 'src/serviceWorker.js'), 'utf-8')
        .replace('self.__PRECACHE__', JSON.stringify(files))
        .replace('self.__VERSION__', JSON.stringify(version))
      fs.writeFileSync(path.join(outDir, 'sw.js'), worker)
    },
  }
}

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    offlineShell(),
  ],
  resolve: {
    alias: {
      // Alias @ to the src directory
      '@': path.resolve(__dirname, './src'),
    },
  },

  // File types to support raw imports. Never add .css, .tsx, or .ts files to this.
  assetsInclude: ['**/*.svg', '**/*.csv'],
})
