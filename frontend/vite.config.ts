import { defineConfig } from 'vite'
import { svelte } from '@sveltejs/vite-plugin-svelte'

import fs from 'node:fs'
import path from 'node:path'

// https://vite.dev/config/
export default defineConfig({
    plugins: [
        svelte(),
        {
            name: 'move-css',
            apply: 'build',

            writeBundle(options, bundle) {
                for (const file of Object.values(bundle)) {
                    if (file.type !== 'asset') continue
                    if (!file.fileName.endsWith('.css')) continue

                    const sourcePath = path.join(
                        options.dir!,
                        file.fileName
                    )

                    const targetPath =
                        '../src/fava_import_manager/templates/style.css'

                    fs.mkdirSync(path.dirname(targetPath), {
                        recursive: true,
                    })

                    fs.renameSync(sourcePath, targetPath)

                    console.log(`Moved ${sourcePath} -> ${targetPath}`)
                }
            },
        },
    ],
    build: {
        outDir: '../src/fava_import_manager',
        emptyOutDir: false,

        lib: {
            entry: './src/main.ts',
            formats: ['esm'],
            fileName: () => 'FavaImportManager.js',
            name: 'FavaImportManager',
        },

        cssCodeSplit: false,
        rollupOptions: {
            plugins: [
                {
                    name: "wrap-css",
                    generateBundle(_, bundle) {
                        for (const file of Object.values(bundle)) {
                            if (file.type === 'asset' && file.fileName.endsWith('.css')) {
                                file.source =
                                    `{% raw %}\n${file.source}\n{% endraw %}`;
                            }
                        }
                    }
                },
            ],
            output: {
                codeSplitting: false,
            },
        },
    },
})
