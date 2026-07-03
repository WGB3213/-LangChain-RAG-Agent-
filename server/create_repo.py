import requests
import json
import sys

def create_repo(token):
    url = "https://api.github.com/user/repos"
    data = {
        "name": "EnterpriseQA",
        "description": "Enterprise Knowledge Base Q&A System with RAG",
        "private": False,
        "auto_init": False
    }
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28"
    }
    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        print(f"SUCCESS")
        print(f"Repository created: {result['html_url']}")
        print(f"SSH URL: {result['ssh_url']}")
        return result['ssh_url']
    except requests.exceptions.RequestException as e:
        print(f"ERROR: {e}")
        if response:
            print(f"Response: {response.text}")
        return None

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python create_repo.py <GITHUB_PAT>")
        sys.exit(1)
    token = sys.argv[1]
    ssh_url = create_repo(token)
    if ssh_url:
        print(f"\nRun these commands to push:\n")
        print(f"cd d:\\codex\\EnterpriseQA")
        print(f"git remote set-url origin {ssh_url}")
        print(f"git push -u origin main")