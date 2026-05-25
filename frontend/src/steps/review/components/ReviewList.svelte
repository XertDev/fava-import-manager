<script lang="ts">
    import ReviewEntryEditor from "./ReviewEntryEditor.svelte";

    import type {ReviewData, ReviewTransaction} from "../../../types/review";
    import {fimButton} from "../../../common/styles";
    import {fimReviewActions} from "./styles";

    let {
        data,
        accounts,
        onSave,
        onReset,
        onSkipped,
    }: {
        data: ReviewData,
        accounts: string[],
        onSave: (result: ReviewData) => void,
        onReset: () => void,
        onSkipped: () => void,
    } = $props();

    let saving = $state(false);

    let sortField = $state<"date" | "payee" | "narration">("date");
    let sortDirection = $state<"asc" | "desc">("desc");

    const sortedEntries = $derived.by(() => {
        return [...data.entries].sort((lhs, rhs) => {
            const lhsValue = lhs[sortField];
            const rhsValue = rhs[sortField];

            if (lhsValue < rhsValue) {
                return sortDirection === 'asc' ? -1 : 1;
            }
            if (lhsValue > rhsValue) {
                return sortDirection === 'asc' ? 1 : -1;
            }

            return 0;
        })
    });


    let selectedEntry = $state<ReviewTransaction | null>(null);

    function toggleSort(
        field: "date" | "payee" | "narration"
    ) {
        if (sortField == field) {
            sortDirection =
                sortDirection === "asc"
                    ? "desc"
                    : "asc";
        } else {
            sortField = field;
            sortDirection = "asc";
        }
    }

    function requiresReview(entry: ReviewTransaction): boolean {
        const hasValidAccounts = entry.postings.every(
            posting => accounts.includes(posting.account)
        );

        const hasMinimumOnePostingWithAmount = entry.postings.some(
            posting => posting.amount !== null
        );

        return (
            !hasValidAccounts ||
            !hasMinimumOnePostingWithAmount
        )
    }

    async function save() {
        saving = true;
        try {
            await onSave(data);
        } finally {
            saving = false;
        }
    }
</script>

<h3>
    Review transactions ({data.file_index+1}/{data.total_files})
</h3>

<div class="fim-review-layout">
    <div class="fim-review-editor">
        {#if selectedEntry}
            <ReviewEntryEditor
                    entry={selectedEntry}
                    {accounts}
            />
        {/if}
    </div>

    <table class="fim-review-table">
        <thead>
            <tr>
                <th
                        class="fim-review-header-sortable"
                        onclick={() => toggleSort("date")}
                >
                    Date
                </th>
                <th
                        class="fim-review-header-sortable"
                        onclick={() => toggleSort("payee")}
                >
                    Payee
                </th>
                <th
                        class="fim-review-header-sortable"
                        onclick={() => toggleSort("narration")}
                >
                    Narration
                </th>
                <th>Status</th>
                <th>Duplicate</th>
            </tr>
        </thead>
        <tbody>
            {#each sortedEntries as entry, index}
                <tr
                    class="fim-review-entry"
                    class:selected={entry === selectedEntry}
                    onclick={() => selectedEntry = entry}
                >
                    <td>{entry.date}</td>
                    <td>{entry.payee}</td>
                    <td>{entry.narration}</td>
                    <td
                        class="fim-review-header-centered"
                    >
                        {requiresReview(entry) ? '⚠' : '✓'}
                    </td>
                    <td
                        class="fim-review-header-centered"
                    >
                        {entry.duplicate ? '⚠' : '✓'}
                    </td>
                </tr>
            {/each}
        </tbody>
    </table>
</div>

<div class="{fimReviewActions}">
    <button
            type="button"
            onclick={() => onReset()}
    >
        Reset changes
    </button>
    <button
            onclick={onSkipped}
    >
        Skip
    </button>
    <button
            class="{fimButton} primary"
            disabled={saving}
            onclick={save}
    >
        {saving ? "Saving..." : "Save"}
    </button>
</div>

<style>
    .fim-review-table {
        width: 100%;
    }

    .fim-review-header-sortable {
        cursor: pointer;
    }

    .fim-review-header-centered {
        text-align: center;
    }

    .fim-review-entry {
        cursor: pointer;
    }

    .fim-review-entry.selected {
        background: var(--table-border);
        border: 3px dotted var(--text-color);
    }
</style>