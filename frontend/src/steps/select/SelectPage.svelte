<script lang="ts">
    import DropZone from "./components/DropZone.svelte";
    import {fimButton, fimContainer} from "../../common/styles";
    import FileQueue from "./components/FileQueue.svelte";

    let files = $state<File[]>([]);

    let { onAnalyze }: {
        onAnalyze: (files: File[]) => void;
    } = $props();

    function addFiles(newFiles: File[]) {
        console.log(newFiles);
        files.push(...newFiles);
    }

    function removeFile(index: number) {
        files.splice(index, 1);
    }

    function clearFiles() {
        files.length = 0;
    }

    function handleAnalyze() {
        onAnalyze(files);
    }
</script>

<section class={fimContainer}>
    <DropZone onFiles={(e) => addFiles(e)} />
    <FileQueue files={files} onRemove={removeFile} />
    <div>
        <button
                class={fimButton}
                onclick={clearFiles}
        >
            Clear
        </button>
        <button
                class="{fimButton} primary"
                disabled={files.length === 0}
                onclick={handleAnalyze}
        >
            Analyze
        </button>
    </div>
</section>