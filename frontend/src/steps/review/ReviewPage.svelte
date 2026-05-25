<script lang="ts">
    import ReviewList from "./components/ReviewList.svelte";

    import type { ReviewData } from "../../types/review";
    import ImportFailed from "./components/ImportFailed.svelte";
    import ImporterNotFound from "./components/ImporterNotFound.svelte";

    let {
        data,
        accounts,
        onSave,
        onReset,
        onSkipped
    }: {
        data: ReviewData,
        accounts: string[],
        onSave: (result: ReviewData) => void,
        onReset: () => void
        onSkipped: () => void
    } = $props();
</script>

{#if data.file.failed}
    <ImportFailed
        file={data.file}
        {onSkipped}
    />

{:else if !data.file.identified}
    <ImporterNotFound
        file={data.file}
        {onSkipped}
    />
{:else}
    <ReviewList
        {data}
        {accounts}
        {onSave}
        {onReset}
        {onSkipped}
    />
{/if}
