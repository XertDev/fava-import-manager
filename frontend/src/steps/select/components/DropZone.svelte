<script lang="ts">
    let { onFiles }: {
        onFiles: (files: File[]) => void;
    } = $props();

    let isDragging = $state(false);

    function handleFileSelect(event: Event) {
        const input = event.target as HTMLInputElement;

        onFiles(Array.from(input.files!));

        input.value = '';
    }

    function handleDrop(event: DragEvent) {
        event.preventDefault();

        isDragging = false;

        const files = event.dataTransfer?.files;
        if (!files) return;

        onFiles(Array.from(files));
    }

    function handleDragOver(event: DragEvent) {
        event.preventDefault();

        event.dataTransfer.dropEffect = 'copy';
        isDragging = true;
    }

    function handleDragLeave() {
        isDragging = false;
    }

    function handleDragEnter(event: DragEvent) {
        event.preventDefault();

        isDragging = true;
    }
</script>

<label
    class="fim-dropzone"
    class:dragover={isDragging}
    ondrop={handleDrop}
    ondragover={handleDragOver}
    ondragleave={handleDragLeave}
    ondragenter={handleDragEnter}
>
    <span>Drop files here or click to select</span>
    <input
        type="file"
        multiple
        hidden
        onchange={handleFileSelect}
    />
</label>

<style>
    .fim-dropzone {
        display: flex;
        align-items: center;
        justify-content: center;
        max-width: 1100px;
        height: 8rem;

        border-radius: 0.5rem;
        border: 5px dashed var(--border-lighter);

        transition: background 0.2s, border-color 0.2s;
    }

    .fim-dropzone * {
        pointer-events: none;
        user-select: none;
    }

    .fim-dropzone:hover {
        background: var(--background);
    }

    .fim-dropzone.dragover {
        background: var(--background);
        border-color: var(--link-color);
    }
</style>