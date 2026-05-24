<script lang="ts">
    import SelectPage from './steps/select/SelectPage.svelte';
    import {onMount} from "svelte";
    import type {ReviewResult} from "./types/review";
    import ReviewPage from "./steps/review/ReviewPage.svelte";
    import ProcessingPage from "./steps/ProcessingPage.svelte";

    const Step = {
      SELECT: 'select',
      PROCESSING: 'processing',
      REVIEW: 'review',
      SAVING: 'saving',
  }


  let currentStep = $state(Step.PROCESSING);

  let reviewState = $state<ReviewResult|null>(null);
  let accounts = $state<string[]>([]);

  onMount(async () => {
      await pollUntilReview();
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
            await pollUntilReview();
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
          reviewState = await response.json();
      } else {
          console.error('Failed to load review data:', response.statusText);
      }
  }

  async function pollUntilReview() {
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
              } else if (data.state !== 'UPLOADING' && data.state !== 'PROCESSING') {
                  currentStep = Step.SELECT;
                  return;
              }
          }
      }
  }

  async function handleReviewReset() {
      currentStep = Step.PROCESSING;

      await pollUntilReview()
  }

  async function handleReviewSave(review: ReviewResult) {
      console.log(review);
  }
</script>

<h2>Fava Import Manager</h2>

{#if currentStep === Step.SELECT}
    <SelectPage onAnalyze={handleAnalyze}/>
{:else if currentStep === Step.PROCESSING}
    <ProcessingPage />
{:else if currentStep === Step.REVIEW}
    <ReviewPage
            result={reviewState}
            accounts={accounts}
            onSave={handleReviewSave}
            onReset={handleReviewReset}
    />
{/if}


