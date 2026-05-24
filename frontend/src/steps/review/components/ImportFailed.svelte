<script lang="ts">
    import type {ReviewFile} from "../../../types/review";
    import {fimStateCard} from "../../../common/styles";
    import {fimReviewActions, fimReviewFilename} from "./styles";

    let {
        file,
        onSkipped
    }: {
        file: ReviewFile,
        onSkipped: () => void
    } = $props();
</script>

<h3>Import failed</h3>

<div class="{fimStateCard}">
    <p>
        An error occured while processing:
    </p>

    <p class="{fimReviewFilename}">
        {file.name}
    </p>

    {#if file.failure_reason}
        <pre class="fim-review-failure-reason">
            {file.failure_reason}
        </pre>
    {/if}
</div>

<div class="{fimReviewActions}">
    <button
            onclick={onSkipped}
    >
        Skip
    </button>
</div>

<style>
    .fim-review-failure-reason {
        text-align: left;
        overflow: auto;
    }
</style>