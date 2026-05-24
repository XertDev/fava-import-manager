<script lang="ts">
    import type {ReviewPosting} from "../../../types/review";
    import {fimButton} from "../../../common/styles";

    let {
        posting = $bindable(),
        accounts,
        onDelete,
    }: {
        posting: ReviewPosting,
        accounts: string[],
        onDelete: () => void,
    } = $props();
</script>

<div class="fim-review-posting">
    <input
        list="accounts"
        bind:value={posting.account}
        placeholder="Account"
    />

    <input
        bind:value={posting.amount}
        placeholder="Amount"
    />

    <button
        type="button"
        onclick={onDelete}
    >
        -
    </button>
</div>

<datalist id="accounts">
    {#each accounts as account}
        <option value={account}></option>
    {/each}
</datalist>

<style>
    .fim-review-posting {
        display: grid;
        grid-template-columns: 1fr 15em 2.5em;
        gap: 0.5em;
        margin: 0.5em 0;
    }
</style>