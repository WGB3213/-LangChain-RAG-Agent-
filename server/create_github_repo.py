import requests
import json

# GitHub API to create repository
url = "https://api.github.com/user/repos"

# Data for creating repository
data = {
    "name": "EnterpriseQA",
    "description": "Enterprise Knowledge Base Q&A System with RAG",
    "private": False
}

# Note: You need to replace YOUR_TOKEN with your GitHub Personal Access Token
# Create a token at: https://github.com/settings/tokens
# Token needs: repo scope
token = input("Enter your GitHub Personal Access Token: ")

headers = {
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {token}",
    "X-GitHub-Api-Version": "2022-11-28"
}

try:
    response = requests.post(url, headers=headers, json=data)
    response.raise_for_status()
    result = response.json()
    print(f"Repository created successfully!")
    print(f"Repository URL: {result['html_url']}")
    print(f"SSH URL: {result['ssh_url']}")
except requests.exceptions.RequestException as e:
    print(f"Error creating repository: {e}")
    if response:
        print(f"Response: {response.text}")
