# On-demand AI product review

This workflow is a data-access tool for ChatGPT. It does not call an AI model, does not need an OpenAI API key, and does not connect to the public website.

## How a review is requested

ChatGPT creates a short-lived branch named `ai-review-request/<request-id>` and adds `ai-review/request.json`:

```json
{
  "task": "Review all product and Avito listing descriptions",
  "scope": "all",
  "focus": "Descriptions, titles, accuracy, and buyer usefulness"
}
```

Pushing that request file triggers `.github/workflows/ai-product-review.yml`.

## What the workflow does

1. Checks out the repository tools.
2. Reads the latest `monitoring-data/data/state.json` snapshot.
3. Exports product and Avito fields to `review-input.json`.
4. Uploads the export as a GitHub Actions artifact for 14 days.

The export includes available IDs, titles, descriptions, prices, URLs, categories, status, SKU, image counts, images and attributes. It excludes credentials, OAuth tokens, raw API responses and private account settings.

Only fields actually present in the saved snapshot are exported. If the source API does not return an Avito description or characteristic, the export leaves it empty instead of inventing content.

## What ChatGPT does next

ChatGPT downloads the artifact, audits the current copy, and saves item-level recommendations in `ai-reviews/` as Markdown and JSON. A product review can include the original title and description, strengths, issues, factual gaps, a recommended title, alternative SEO titles, a complete Markdown description, SEO title/description, search phrases, transliteration aliases, confidence, and editorial notes. The Pages builder publishes the newest report as copy-ready cards with rendered formatting and separate actions to copy Markdown, rich HTML for the InSales editor, or the complete SEO package. The dashboard keeps the source description beside the proposed revision. A push of the JSON report triggers a Telegram digest with the number and titles of ready-to-copy drafts. Product listings are never edited automatically.

## Manual fallback

The workflow can also be started from GitHub Actions using `workflow_dispatch`. In that case, the request file is optional and the exporter uses its default task.
