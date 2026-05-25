<script lang="ts">
    import PostingEditor from "./PostingEditor.svelte";
    import type {ReviewTransaction} from "../../../types/review";

    let {
        entry = $bindable(),
        accounts
    }: {
        entry: ReviewTransaction,
        accounts: string[]
    } = $props();

    function addPosting() {
        entry.postings.push({
            meta: null,
            account: "",
            amount: ""
        });
    }

    function removePosting(index: number) {
        entry.postings.splice(index, 1);
    }
</script>

<div
        class="fim-review-entry-editor"
>
    <div
            class="fim-review-entry-editor-header"
    >
        <input
                type="date"
                bind:value={entry.date}
        />

        <input
                bind:value={entry.payee}
                placeholder="Payee"
        />

        <input
                bind:value={entry.narration}
                placeholder="Narration"
        />
        <label class="fim-duplicate-checkbox">
            <input
                    type="checkbox"
                    bind:checked={entry.duplicate}
            />

            Duplicate
        </label>
    </div>
    <div class="fim-posting-editor">
        <div class="fim-posting-header">
            <div>Account</div>
            <div>Amount</div>
            <div></div>
        </div>
        {#each entry.postings as _, index}
            <PostingEditor
                    bind:posting={entry.postings[index]}
                    {accounts}
                    onDelete={() => removePosting(index)}
            />
        {/each}
    </div>



    <button
            class="fim-add-posting"
            type="button"
            onclick={addPosting}
    >
        + Add posting
    </button>
</div>

<style>
    .fim-review-entry-editor {
        display: flex;
        flex-direction: column;
    }

    .fim-review-entry-editor-header {
        display: grid;
        grid-template-columns: 10em 18em 1fr;
        gap: 0.5em;
    }

    .fim-posting-editor {
        margin-top: 1em;
    }

    .fim-posting-header {
        display: grid;
        grid-template-columns: 1fr 15em 2.5em;
        gap: 0.5em;
    }

    .fim-add-posting {
        margin-top: 0.5em;
        margin-bottom: 1em;
        max-width: 10em;
    }
</style>