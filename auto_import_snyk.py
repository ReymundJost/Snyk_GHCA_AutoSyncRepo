import requests
import os
import sys
import concurrent.futures
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# --- CONFIGURATION ---
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
GITHUB_ORG_NAME = os.getenv('GITHUB_ORG_NAME')

SNYK_TOKEN = os.getenv('SNYK_TOKEN')
SNYK_ORG_ID = os.getenv('SNYK_ORG_ID')
SNYK_INTEGRATION_ID = os.getenv('SNYK_INTEGRATION_ID')

# TUNING FOR SCALE
# How many imports to trigger in parallel. 
# 5 is safe. 15 is aggressive. 20+ may hit secondary rate limits.
MAX_CONCURRENT_IMPORTS = 5 

# --- CONSTANTS ---
SNYK_API_VERSION = "2025-11-05"
SNYK_REST_URL = f"https://api.snyk.io/rest/orgs/{SNYK_ORG_ID}/targets"
SNYK_IMPORT_URL = f"https://api.snyk.io/v1/org/{SNYK_ORG_ID}/integrations/{SNYK_INTEGRATION_ID}/import"
GITHUB_API_URL = f"https://api.github.com/orgs/{GITHUB_ORG_NAME}/repos"

def get_retry_session():
    """
    Creates a requests Session with automatic retry logic.
    Retries on: 429 (Rate Limit), 500, 502, 503, 504.
    Backoff factor: waits 1s, 2s, 4s, 8s... between retries.
    """
    session = requests.Session()
    retry = Retry(
        total=5, 
        backoff_factor=1, 
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session

# Global session for connection pooling
http = get_retry_session()

def check_config():
    missing = []
    if not GITHUB_TOKEN: missing.append("GITHUB_TOKEN")
    if not GITHUB_ORG_NAME: missing.append("GITHUB_ORG_NAME")
    if not SNYK_TOKEN: missing.append("SNYK_TOKEN")
    if not SNYK_ORG_ID: missing.append("SNYK_ORG_ID")
    if not SNYK_INTEGRATION_ID: missing.append("SNYK_INTEGRATION_ID")
    if missing:
        print(f"❌ Error: Missing environment variables: {', '.join(missing)}")
        sys.exit(1)

def get_all_github_repos():
    print(f"🔍 Fetching repositories from GitHub...")
    headers = {'Authorization': f'token {GITHUB_TOKEN}', 'Accept': 'application/vnd.github.v3+json'}
    repos = {}
    page = 1
    
    while True:
        try:
            url = f"{GITHUB_API_URL}?per_page=100&page={page}"
            response = http.get(url, headers=headers) # Use robust session
            response.raise_for_status()
            data = response.json()
            if not data: break 
            
            for repo in data:
                if not repo['archived']:
                    repos[repo['full_name']] = repo['default_branch']
            
            print(f"   - GitHub Page {page} processed. Found {len(data)} repos.")
            page += 1
        except Exception as e:
            print(f"❌ GitHub API Error: {e}")
            sys.exit(1)
            
    print(f"✅ Total active GitHub repos found: {len(repos)}")
    return repos

def get_all_snyk_targets():
    print(f"🔍 Fetching current targets from Snyk...")
    headers = {'Authorization': f'token {SNYK_TOKEN}', 'Accept': 'application/vnd.api+json'}
    targets = set()
    url = f"{SNYK_REST_URL}?version={SNYK_API_VERSION}&limit=100&exclude_empty=false"
    
    while url:
        try:
            response = http.get(url, headers=headers)
            response.raise_for_status()
            data = response.json()
            
            if 'data' in data:
                for item in data['data']:
                    name = item['attributes'].get('displayName')
                    if name: targets.add(name)
            
            if 'links' in data and 'next' in data['links']:
                next_link = data['links']['next']
                url = next_link if next_link.startswith('http') else f"https://api.snyk.io{next_link}"
            else:
                url = None
        except Exception as e:
            print(f"❌ Snyk API Error: {e}")
            sys.exit(1)

    print(f"✅ Total Snyk targets found: {len(targets)}")
    return targets

def import_single_repo(repo_data):
    """
    Worker function for ThreadPoolExecutor.
    repo_data is a tuple: (repo_name, branch_name)
    """
    repo_name, branch = repo_data
    owner, name = repo_name.split('/')
    
    headers = {
        'Authorization': f'token {SNYK_TOKEN}',
        'Content-Type': 'application/json'
    }
    payload = {
        "target": {
            "owner": owner,
            "name": name,
            "branch": branch 
        }
    }
    
    try:
        # The 'http' session handles the 429 backoff automatically here!
        response = http.post(SNYK_IMPORT_URL, json=payload, headers=headers)
        
        if response.status_code in [200, 201]:
            return f"✅ Imported: {repo_name} ({branch})"
        elif response.status_code == 409:
            return f"⚠️  Exists:   {repo_name}"
        else:
            return f"❌ Failed:   {repo_name} [{response.status_code}] {response.text}"
            
    except Exception as e:
        return f"❌ Error:    {repo_name} - {str(e)}"

def main():
    check_config()
    
    # 1. Fetch Data
    github_repos = get_all_github_repos() 
    snyk_targets = get_all_snyk_targets()
    
    # 2. Diff
    github_repo_names = set(github_repos.keys())
    missing_repo_names = list(github_repo_names - snyk_targets)
    
    if not missing_repo_names:
        print("\n🎉 All GitHub repositories are already in Snyk!")
        return

    print(f"\n⚡ Found {len(missing_repo_names)} repositories missing from Snyk.")
    print(f"🚀 Starting import with {MAX_CONCURRENT_IMPORTS} concurrent threads...")
    
    # Prepare list of tuples for the worker
    import_queue = [(name, github_repos[name]) for name in missing_repo_names]
    
    # 3. Concurrent Execution
    success_count = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_CONCURRENT_IMPORTS) as executor:
        # Submit all tasks
        futures = {executor.submit(import_single_repo, item): item for item in import_queue}
        
        # Process results as they complete
        for i, future in enumerate(concurrent.futures.as_completed(futures), 1):
            result = future.result()
            print(f"[{i}/{len(missing_repo_names)}] {result}")
            if "✅" in result:
                success_count += 1

    print(f"\n🏁 Batch complete. Successfully triggered {success_count} imports.")

if __name__ == "__main__":
    main()