<script lang="ts">
    let {
        files,
        onRemove
    }: {
        files: File[],
        onRemove: (index: number) => void
    } = $props();

    function formatSize(bytes: number) {
        const units = ['B', 'KB', 'MB', 'GB'];

        let i = 0;
        let val = bytes;

        while (val >= 1024 && i < units.length - 1) {
            val /= 1024;
            i++;
        }

        return `${val.toFixed(val < 10 && i > 0 ? 1 : 0)} ${units[i]}`;
    }
</script>

<div class="fim-file-queue">
    <h3>Files in queue</h3>

    {#if files.length === 0}
        <div class="fim-file-queue-empty">
            No files in queue.
        </div>
    {:else}
        <table class="fim-file-queue-table">
            <thead>
            <tr>
                <th>Name</th>
                <th>Size</th>
                <th>Actions</th>
            </tr>
            </thead>

            <tbody>
            {#each files as file, index}
                <tr>
                    <td>{file.name}</td>
                    <td>{formatSize(file.size)}</td>
                    <td>
                        <button
                                class="fim-btn"
                                onclick={() => onRemove(index)}
                        >
                            Remove
                        </button>
                    </td>
                </tr>
            {/each}
            </tbody>
        </table>
    {/if}

</div>

<style>
    .fim-file-queue {
        padding: 1.5rem 0;
    }

    .fim-file-queue-empty {
        padding: 0.3rem 0;
    }

    .fim-file-queue-table {
        width: 100%;
        border-collapse: collapse;
    }

    .fim-file-queue-table th, .fim-file-queue-table td {
        padding: 0.5rem 0.75rem;
        border-bottom: 2px solid var(--border-lighter);
        text-align: left;
    }
</style>
