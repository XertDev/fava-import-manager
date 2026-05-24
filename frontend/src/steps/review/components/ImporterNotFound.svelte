<script lang="ts">
    import type { ReviewFile } from "../../../types/review";
    import {fimStateCard} from "../../../common/styles";
    import {fimReviewActions, fimReviewFilename} from "./styles";

    let {
        file,
        onSkipped
    }: {
        file: ReviewFile,
        onSkipped: () => void,
    } = $props();
</script>

<h3>Importer not found</h3>

<div class="{fimStateCard}">
    <p>
        No importer could be identified for:
    </p>
    <p class="{fimReviewFilename}">
        {file.name}
    </p>

    <p>
        The file was uploaded successfully, but none of the configured importers recognized it.
    </p>
</div>

<div class="{fimReviewActions}">
    <button
            onclick={onSkipped}
    >
        Skip
    </button>
</div>