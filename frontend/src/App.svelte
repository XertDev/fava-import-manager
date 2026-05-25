<script lang="ts">
    import SelectPage from "./steps/select/SelectPage.svelte";
    import ReviewPage from "./steps/review/ReviewPage.svelte";
    import ProcessingPage from "./steps/ProcessingPage.svelte";
    import {onMount} from "svelte";
    import type {ReviewInput, ReviewData} from "./types/review";
    import CompletedPage from "./steps/CompletedPage.svelte";

    const Step = {
      SELECT: 'select',
      PROCESSING: 'processing',
      REVIEW: 'review',
      COMPLETED: 'completed'
  }


  let currentStep = $state(Step.PROCESSING);

  let reviewState = $state<ReviewData|null>(null);
  let accounts = $state<string[]>([]);

  onMount(async () => {
      await pollUntilFinished();
  })

  async function handleAnalyze(files: File[]) {
    currentStep = Step.PROCESSING;

    const form = new FormData();
    for (const file of files) {
        form.append('file', file, file.name);
    }

    try {
        const uploadResponse = await fetch('upload', {
            method: 'POST',
            body: form,
        })

        if (uploadResponse.ok) {
            await pollUntilFinished();
        } else {
            currentStep = Step.SELECT;
            console.error('Upload failed:', uploadResponse.statusText);
        }
    } catch (error) {
        currentStep = Step.SELECT;
        console.error('Error during upload:', error);
    }
  }

  async function loadAutocompleteData() {
    const response = await fetch('accounts');
    if (response.ok) {
        accounts = await response.json();
    } else {
        console.error('Failed to load autocomplete data:', response.statusText);
    }
  }

  async function loadReviewData() {
      const response = await fetch('review');
      if (response.ok) {
          const reviewInput = await response.json() as ReviewInput;
          reviewState = {
              ...reviewInput,
              entries: reviewInput.entries.map(entry => ({
                  ...entry,
                  duplicate: !!entry.meta && "__duplicate__" in entry.meta,
              }))
          };
      } else {
          console.error('Failed to load review data:', response.statusText);
      }
  }

  async function pollUntilFinished() {
      while (true) {
          await new Promise(resolve => setTimeout(resolve, 1000));

          const response = await fetch('status');
          if (response.status === 200) {
              const data = await response.json();
              if (data.state === "AWAITING_REVIEW") {
                  await loadAutocompleteData();
                  await loadReviewData();
                  currentStep = Step.REVIEW;
                  return;
              } else if (data.state === "DONE") {
                  currentStep = Step.COMPLETED;
                  return;
              } else if (!(["UPLOADING", "PROCESSING", "SAVING"].includes(data.state))) {
                  currentStep = Step.SELECT;
                  return;
              }
          }
      }
  }

  async function handleReviewReset() {
      currentStep = Step.PROCESSING;

      await pollUntilFinished()
  }

  async function handleReviewSkip() {
      currentStep = Step.PROCESSING;

      await fetch("review-skip", {
          body: JSON.stringify({
              file_index: reviewState.file_index
          }),
          headers: {
              'Content-Type': 'application/json'
          },
          method: "POST"
      });

      await pollUntilFinished();
  }

  async function handleReviewSave(review: ReviewData) {
      currentStep = Step.PROCESSING;

      await fetch("review-save", {
          body: JSON.stringify({
              file_index: review.file_index,
              entries: review.entries
                  .filter(entry => !entry.duplicate)
                  .map(({duplicate, ...entry}) => entry),
          }),
          headers: {
              'Content-Type': 'application/json'
          },
          method: "POST"
      });

      await pollUntilFinished();
  }

  async function handleFinish() {
      await fetch("finish", {
          method: "POST"
      });

      await pollUntilFinished();
  }
</script>

<h2>Fava Import Manager</h2>

{#if currentStep === Step.SELECT}
    <SelectPage onAnalyze={handleAnalyze}/>
{:else if currentStep === Step.PROCESSING}
    <ProcessingPage />
{:else if currentStep === Step.COMPLETED}
    <CompletedPage
        onFinish={handleFinish}
    />
{:else if currentStep === Step.REVIEW}
    <ReviewPage
            data={reviewState}
            accounts={accounts}
            onSave={handleReviewSave}
            onReset={handleReviewReset}
            onSkipped={handleReviewSkip}
    />
{/if}


