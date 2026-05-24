<script lang="ts">
    import ReviewList from "./components/ReviewList.svelte";

    import type { ReviewResult } from "../../types/review";
    import ImportFailed from "./components/ImportFailed.svelte";
    import ImporterNotFound from "./components/ImporterNotFound.svelte";

    let {
        result,
        accounts,
        onSave,
        onReset,
        onSkipped
    }: {
        result: ReviewResult,
        accounts: string[],
        onSave: (result: ReviewResult) => void,
        onReset: () => void
        onSkipped: () => void
    } = $props();
</script>

{#if result.file.failed}
    <ImportFailed
        file={result.file}
        {onSkipped}
    />

{:else if !result.file.identified}
    <ImporterNotFound
        file={result.file}
        {onSkipped}
    />
{:else}
    <ReviewList
        {result}
        {accounts}
        {onSave}
        {onReset}
        {onSkipped}
    />
{/if}
