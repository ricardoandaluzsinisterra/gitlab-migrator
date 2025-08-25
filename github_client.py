import requests
import time
from typing import List, Dict, Any, Optional
from rich.console import Console

console = Console()

class GitHubClient:
    """Client for interacting with GitHub API."""
    
    def __init__(self, token: str, rate_limit_delay: int = 1, max_retries: int = 3):
        self.token = token
        self.rate_limit_delay = rate_limit_delay
        self.max_retries = max_retries
        self.api_url = "https://api.github.com"
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'token {token}',
            'Accept': 'application/vnd.github.v3+json',
            'Content-Type': 'application/json'
        })
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Optional[requests.Response]:
        """Make API request with retry logic and rate limiting."""
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        
        for attempt in range(self.max_retries):
            try:
                response = self.session.request(method, url, **kwargs)
                
                # Check rate limiting
                remaining = int(response.headers.get('X-RateLimit-Remaining', 0))
                if remaining < 10:  # Conservative rate limiting
                    reset_time = int(response.headers.get('X-RateLimit-Reset', 0))
                    current_time = int(time.time())
                    wait_time = max(reset_time - current_time, 60)
                    console.print(f"[yellow]Approaching rate limit. Waiting {wait_time} seconds...[/yellow]")
                    time.sleep(wait_time)
                
                if response.status_code == 403 and 'rate limit' in response.text.lower():
                    reset_time = int(response.headers.get('X-RateLimit-Reset', 0))
                    current_time = int(time.time())
                    wait_time = max(reset_time - current_time, 60)
                    console.print(f"[yellow]Rate limited. Waiting {wait_time} seconds...[/yellow]")
                    time.sleep(wait_time)
                    continue
                
                if response.status_code >= 400:
                    console.print(f"[red]GitHub API Error {response.status_code}: {response.text}[/red]")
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
    
    def create_repository(self, name: str, description: str = "", private: bool = True, 
                         has_issues: bool = True, has_wiki: bool = True) -> Optional[Dict[str, Any]]:
        """Create a new repository on GitHub."""
        data = {
            'name': name,
            'description': description,
            'private': private,
            'has_issues': has_issues,
            'has_wiki': has_wiki,
            'auto_init': False  # We'll push the existing repo
        }
        
        response = self._make_request('POST', '/user/repos', json=data)
        
        if response and response.status_code == 201:
            repo_data = response.json()
            console.print(f"[green]✓ Created repository: {repo_data['full_name']}[/green]")
            return repo_data
        elif response and response.status_code == 422:
            # Repository might already exist
            error_data = response.json()
            if 'already exists' in error_data.get('message', '').lower():
                console.print(f"[yellow]Repository {name} already exists[/yellow]")
                # Try to get the existing repository
                return self.get_repository(name)
        
        console.print(f"[red]Failed to create repository: {name}[/red]")
        return None
    
    def get_repository(self, repo_name: str, owner: str = None) -> Optional[Dict[str, Any]]:
        """Get repository information."""
        if owner is None:
            # Get authenticated user
            user_response = self._make_request('GET', '/user')
            if not user_response:
                return None
            owner = user_response.json().get('login')
        
        response = self._make_request('GET', f'/repos/{owner}/{repo_name}')
        
        if response and response.status_code == 200:
            return response.json()
        
        return None
    
    def update_repository(self, repo_name: str, description: str = None, 
                         private: bool = None, has_issues: bool = None,
                         has_wiki: bool = None, owner: str = None) -> bool:
        """Update repository settings."""
        if owner is None:
            user_response = self._make_request('GET', '/user')
            if not user_response:
                return False
            owner = user_response.json().get('login')
        
        data = {}
        if description is not None:
            data['description'] = description
        if private is not None:
            data['private'] = private
        if has_issues is not None:
            data['has_issues'] = has_issues
        if has_wiki is not None:
            data['has_wiki'] = has_wiki
        
        if not data:
            return True  # Nothing to update
        
        response = self._make_request('PATCH', f'/repos/{owner}/{repo_name}', json=data)
        
        if response and response.status_code == 200:
            console.print(f"[green]✓ Updated repository settings: {repo_name}[/green]")
            return True
        
        console.print(f"[red]Failed to update repository: {repo_name}[/red]")
        return False
    
    def create_issue(self, repo_name: str, title: str, body: str = "", 
                    labels: List[str] = None, owner: str = None) -> Optional[Dict[str, Any]]:
        """Create an issue in the repository."""
        if owner is None:
            user_response = self._make_request('GET', '/user')
            if not user_response:
                return None
            owner = user_response.json().get('login')
        
        data = {
            'title': title,
            'body': body
        }
        
        if labels:
            data['labels'] = labels
        
        response = self._make_request('POST', f'/repos/{owner}/{repo_name}/issues', json=data)
        
        if response and response.status_code == 201:
            issue_data = response.json()
            console.print(f"[green]✓ Created issue: {title}[/green]")
            return issue_data
        
        console.print(f"[red]Failed to create issue: {title}[/red]")
        return None
    
    def get_repository_exists(self, repo_name: str, owner: str = None) -> bool:
        """Check if a repository exists."""
        if owner is None:
            user_response = self._make_request('GET', '/user')
            if not user_response:
                return False
            owner = user_response.json().get('login')
        
        response = self._make_request('GET', f'/repos/{owner}/{repo_name}')
        return response is not None and response.status_code == 200
    
    def delete_repository(self, repo_name: str, owner: str = None) -> bool:
        """Delete a repository (use with caution!)."""
        if owner is None:
            user_response = self._make_request('GET', '/user')
            if not user_response:
                return False
            owner = user_response.json().get('login')
        
        response = self._make_request('DELETE', f'/repos/{owner}/{repo_name}')
        
        if response and response.status_code == 204:
            console.print(f"[green]✓ Deleted repository: {repo_name}[/green]")
            return True
        
        console.print(f"[red]Failed to delete repository: {repo_name}[/red]")
        return False
    
    def get_rate_limit_status(self) -> Dict[str, Any]:
        """Get current rate limit status."""
        response = self._make_request('GET', '/rate_limit')
        
        if response and response.status_code == 200:
            return response.json()
        
        return {}
    
    def test_connection(self) -> bool:
        """Test the GitHub API connection."""
        try:
            response = self._make_request('GET', '/user')
            if response and response.status_code == 200:
                user_data = response.json()
                console.print(f"[green]✓ Connected to GitHub as: {user_data.get('login', 'Unknown')}[/green]")
                
                # Show rate limit info
                rate_limit = self.get_rate_limit_status()
                if rate_limit:
                    core_limit = rate_limit.get('resources', {}).get('core', {})
                    remaining = core_limit.get('remaining', 0)
                    limit = core_limit.get('limit', 0)
                    console.print(f"[blue]Rate limit: {remaining}/{limit} requests remaining[/blue]")
                
                return True
            else:
                console.print("[red]✗ Failed to connect to GitHub API[/red]")
                return False
        except Exception as e:
            console.print(f"[red]✗ GitHub connection error: {e}[/red]")
            return False
