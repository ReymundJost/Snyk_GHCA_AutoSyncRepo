# GitHub to Snyk Auto-Import Tool

This tool automates the process of keeping your Snyk projects in sync with your GitHub repositories. It identifies active repositories in your GitHub organization that are not currently monitored by Snyk and automatically triggers an import for each one.

## Features

- **Automated Sync:** Fetches all repositories from a specified GitHub organization.
- **Snyk Inventory Check:** Fetches all current targets (repositories) from a specified Snyk organization.
- **Difference Calculation:** Determines which repositories are in GitHub but not in Snyk.
- **Automated Import:** Triggers a Snyk import job for each missing repository.
- **Safety First:**
    - **Archive Filter:** Ignores repositories marked as 'archived' in GitHub to avoid importing read-only code.
    - **Rate Limiting:** Includes a small delay between import calls to prevent API rate-limiting errors from Snyk.
    - **Conflict Handling:** Gracefully handles cases where a repository is already being imported or was recently added.

## Prerequisites

1.  **Python 3:** Ensure you have Python 3 installed.
2.  **Libraries:** Install the required Python library using pip:
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

This script is configured entirely through environment variables. This is a security best practice that avoids hardcoding sensitive tokens in the code.

### How to Find Your IDs

1.  **`SNYK_ORG_ID`**: In the Snyk UI, go to **Settings** > **General** to find your **Organization ID**.
2.  **`SNYK_INTEGRATION_ID`**: Go to **Settings** > **Integrations** > **GitHub Cloud App**. The ID is in the URL of that page (e.g., `.../integrations/YOUR-INTEGRATION-ID-IS-HERE/settings`).

### Setting Environment Variables

You have two options for setting the required variables:

#### Option 1: Create a `.env` File (Recommended)

1.  Rename the `.env.example` file in this directory to `.env`.
2.  Open the `.env` file and fill in the values for each variable.

    ```
    # Snyk Configuration
    SNYK_TOKEN="fa4e...."
    SNYK_ORG_ID="your-org-uuid"
    SNYK_INTEGRATION_ID="your-integration-uuid"

    # GitHub Configuration
    GITHUB_TOKEN="ghp_xxxxxxxxxxxx"
    GITHUB_ORG_NAME="my-company-org"
    ```

The `run.sh` script will automatically load these variables for you.

#### Option 2: Export in Terminal

You can export the variables directly in your terminal session. Remember that these will only persist for the current session.

**Linux / macOS:**
```bash
export GITHUB_TOKEN="ghp_xxxxxxxxxxxx"
export GITHUB_ORG_NAME="my-company-org"
export SNYK_TOKEN="fa4e...."
export SNYK_ORG_ID="your-org-uuid"
export SNYK_INTEGRATION_ID="your-integration-uuid"
```

**Windows (PowerShell):**
```powershell
$env:GITHUB_TOKEN="ghp_xxxxxxxxxxxx"
$env:GITHUB_ORG_NAME="my-company-org"
$env:SNYK_TOKEN="fa4e...."
$env:SNYK_ORG_ID="your-org-uuid"
$env:SNYK_INTEGRATION_ID="your-integration-uuid"
```

## How to Run

The easiest way to run the tool is by using the provided shell script. It ensures that environment variables from a `.env` file are loaded correctly.

```bash
chmod +x run.sh
./run.sh
```

Alternatively, if you have exported your environment variables manually, you can run the Python script directly:

```bash
python auto_import_snyk.py
```
