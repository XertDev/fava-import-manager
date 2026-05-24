import { defineConfig } from 'vite'
import { svelte } from '@sveltejs/vite-plugin-svelte'
import {viteSingleFile} from "vite-plugin-singlefile";

// https://vite.dev/config/
export default defineConfig({
    plugins: [
        svelte(),
        {
            name: "wrap-html",
            apply: "build",
            transformIndexHtml(html) {
                return `{% raw %}\n${html}\n{% endraw %}`;
            }
        },
        viteSingleFile({ removeViteModuleLoader: true })
    ],
    build: {
        outDir: '../src/fava_import_manager/templates',
    },
})
