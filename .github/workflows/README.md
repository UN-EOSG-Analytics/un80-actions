# GitHub Actions Workflows

This directory contains the GitHub Actions workflows for the UN80 Actions project.

## Workflows

### `process_actions_data.yml` - Process raw JSON data

**Triggers:**

- Manual dispatch via GitHub Actions UI
- Push to `main` branch that changes `data/input/actions_raw.json`

**Purpose:**

- Processes raw data files using Python scripts
- Commits processed data back to the repository with message: "chore: automated data processing [GitHub Actions]"

**Flow:**

1. Checks out the repository
2. Sets up Python environment with `uv`
3. Runs `python/prepare_actions_data.py` to process data
4. Commits and pushes changes (if any)

Blank export rows are removed before validation. Non-empty records and dashboard counts are validated before the processed data is written.

---

### `nextjs_to_github_pages.yml` - Deploy Next.js to GitHub Pages

**Triggers:**

- Push to `main` branch, except pushes that only change `data/input/actions_raw.json`
- Sucessful completion of "Process raw JSON data" workflow
- Manual dispatch via GitHub Actions UI

**Purpose:**

- Builds the Next.js application
- Deploys the static site to GitHub Pages

**Flow:**

1. Checks out the repository
2. Installs Node.js dependencies
3. Builds the Next.js application with static export
4. Uploads and deploys to GitHub Pages

**Conditional Logic:**

- **Skips** raw-data-only pushes and failed data-processing runs, avoiding deployment of stale processed data
- **Runs** if:
  - Manually dispatched, OR
  - Triggered by `process_actions_data.yml` workflow completion (and it succeeded), OR
  - Triggered by a push that changes other files

---

## Complete Flow

### When data is updated (daily automated flow):

1. **Power Automate** pushes `data/input/actions_raw.json` via GitHub REST API with commit message containing "automated data update" (runs daily)
2. **`process_actions_data.yml`** is triggered and runs to process the raw data
3. **`process_actions_data.yml`** commits processed data to `public/data/actions.json` with message "chore: automated data processing [GitHub Actions]"
4. **`nextjs_to_github_pages.yml`** is triggered after processing completes successfully and deploys the updated site

### When code is updated:

1. **Developer** pushes code changes
2. **`nextjs_to_github_pages.yml`** runs directly and deploys the updated site
3. **`process_actions_data.yml`** runs only if the raw data changed

### Manual triggers:

Both workflows can be triggered manually from the GitHub Actions UI for testing or on-demand updates.
