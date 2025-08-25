import requests
import time
from typing import List, Dict, Any, Optional
from urllib.parse import urljoin
from rich.console import Console

console = Console()

class GitLabClient:
    """Client for interacting with GitLab API."""
    
    def __init__(self, gitlab_url: str, token: str, rate_limit_delay: int = 1, max_retries: int = 3):
        self.base_url = gitlab_url.rstrip('/')
        self.api_url = f"{self.base_url}/api/v4"
        self.token = token
        self.rate_limit_delay = rate_limit_delay
        self.max_retries = max_retries
        self.session = requests.Session()
        self.session.headers.update({
            'Private-Token': token,
            'Content-Type': 'application/json'
        })
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Optional[requests.Response]:
        """Make API request with retry logic and rate limiting."""
        url = urljoin(self.api_url + '/', endpoint.lstrip('/'))
        
        for attempt in range(self.max_retries):
            try:
                response = self.session.request(method, url, **kwargs)
                
                if response.status_code == 429:  # Rate limited
                    wait_time = int(response.headers.get('Retry-After', self.rate_limit_delay * 2))
                    console.print(f"[yellow]Rate limited. Waiting {wait_time} seconds...[/yellow]")
                    time.sleep(wait_time)
                    continue
                
                if response.status_code >= 400:
                    console.print(f"[red]API Error {response.status_code}: {response.text}[/red]")
                    if attempt == self.max_retries - 1:
                        return None
                    time.sleep(self.rate_limit_delay * (attempt + 1))
                    continue
                
                # Rate limiting for successful requests
                time.sleep(self.rate_limit_delay)
                return response
                
            except requests.exceptions.RequestException as e:
                console.print(f"[red]Request error: {e}[/red]")
                if attempt == self.max_retries - 1:
                    return None
                time.sleep(self.rate_limit_delay * (attempt + 1))
        
        return None
    
    def get_user_projects(self, username: str) -> List[Dict[str, Any]]:
        """Get all projects for a specific user."""
        projects = []
        page = 1
        per_page = 100
        
        console.print(f"[blue]Fetching projects for user: {username}[/blue]")
        
        while True:
            response = self._make_request(
                'GET', 
                f'/users/{username}/projects',
                params={
                    'page': page,
                    'per_page': per_page,
                    'simple': False,
                    'membership': True,
                    'order_by': 'name',
                    'sort': 'asc'
                }
            )
            
            if not response:
                break
            
            page_projects = response.json()
            if not page_projects:
                break
            
            projects.extend(page_projects)
            console.print(f"[green]Fetched {len(page_projects)} projects (page {page})[/green]")
            
            # Check if there are more pages
            if len(page_projects) < per_page:
                break
            
            page += 1
        
        console.print(f"[blue]Total projects found: {len(projects)}[/blue]")
        return projects
    
    def get_group_projects(self, group_id: str) -> List[Dict[str, Any]]:
        """Get all projects for a specific group."""
        projects = []
        page = 1
        per_page = 100
        
        console.print(f"[blue]Fetching projects for group: {group_id}[/blue]")
        
        while True:
            response = self._make_request(
                'GET',
                f'/groups/{group_id}/projects',
                params={
                    'page': page,
                    'per_page': per_page,
                    'simple': False,
                    'include_subgroups': True,
                    'order_by': 'name',
                    'sort': 'asc'
                }
            )
            
            if not response:
                break
            
            page_projects = response.json()
            if not page_projects:
                break
            
            projects.extend(page_projects)
            console.print(f"[green]Fetched {len(page_projects)} projects (page {page})[/green]")
            
            # Check if there are more pages
            if len(page_projects) < per_page:
                break
            
            page += 1
        
        console.print(f"[blue]Total projects found: {len(projects)}[/blue]")
        return projects
    
    def get_project_tags(self, project_id: int) -> List[Dict[str, Any]]:
        """Get all tags for a project."""
        tags = []
        page = 1
        per_page = 100
        
        while True:
            response = self._make_request(
                'GET',
                f'/projects/{project_id}/repository/tags',
                params={'page': page, 'per_page': per_page}
            )
            
            if not response:
                break
            
            page_tags = response.json()
            if not page_tags:
                break
            
            tags.extend(page_tags)
            
            if len(page_tags) < per_page:
                break
            
            page += 1
        
        return tags
    
    def get_project_branches(self, project_id: int) -> List[Dict[str, Any]]:
        """Get all branches for a project."""
        branches = []
        page = 1
        per_page = 100
        
        while True:
            response = self._make_request(
                'GET',
                f'/projects/{project_id}/repository/branches',
                params={'page': page, 'per_page': per_page}
            )
            
            if not response:
                break
            
            page_branches = response.json()
            if not page_branches:
                break
            
            branches.extend(page_branches)
            
            if len(page_branches) < per_page:
                break
            
            page += 1
        
        return branches
    
    def get_project_issues(self, project_id: int) -> List[Dict[str, Any]]:
        """Get all issues for a project."""
        issues = []
        page = 1
        per_page = 100
        
        while True:
            response = self._make_request(
                'GET',
                f'/projects/{project_id}/issues',
                params={
                    'page': page,
                    'per_page': per_page,
                    'state': 'all'
                }
            )
            
            if not response:
                break
            
            page_issues = response.json()
            if not page_issues:
                break
            
            issues.extend(page_issues)
            
            if len(page_issues) < per_page:
                break
            
            page += 1
        
        return issues
    
    def test_connection(self) -> bool:
        """Test the GitLab API connection."""
        try:
            response = self._make_request('GET', '/user')
            if response and response.status_code == 200:
                user_data = response.json()
                console.print(f"[green]✓ Connected to GitLab as: {user_data.get('name', 'Unknown')}[/green]")
                return True
            else:
                console.print("[red]✗ Failed to connect to GitLab API[/red]")
                return False
        except Exception as e:
            console.print(f"[red]✗ GitLab connection error: {e}[/red]")
            return False
