#!/usr/bin/env python3
"""Script to create a GitHub repository for the migration tool."""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import MigrationConfig
from github_client import GitHubClient

def main():
    config = MigrationConfig()
    github_client = GitHubClient(config.github_token)
    
    try:
        result = github_client.create_repository(
            name="gitlab-migrator",
            description="A Python tool for migrating GitLab repositories to GitHub with complete history, tags, and metadata preservation",
            private=False,
            has_issues=True,
            has_wiki=True
        )
        
        if result:
            print(f"✓ Successfully created repository: {result['full_name']}")
            print(f"  Repository URL: {result['html_url']}")
            print(f"  SSH URL: {result['ssh_url']}")
            print(f"  HTTPS URL: {result['clone_url']}")
            return result
        else:
            print("✗ Failed to create repository")
            return None
    except Exception as e:
        print(f"✗ Failed to create repository: {e}")
        return None

if __name__ == "__main__":
    main()
