<script lang="ts">
    import {fimStateCard} from "../common/styles";
    import {fimReviewActions} from "./review/components/styles";

    let {
        onFinish
    }: {
        onFinish: () => void;
    } = $props();
</script>

<h3>Import completed</h3>

<div class="{fimStateCard}">
    <p>
        Operation completed.
    </p>
</div>

<div class="{fimReviewActions}">
    <button
            onclick={onFinish}
    >
        Finish
    </button>
</div>