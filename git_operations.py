import os
import shutil
import subprocess
from typing import Optional, List, Dict, Any
from pathlib import Path
from rich.console import Console

console = Console()

class GitOperations:
    """Handle Git operations for repository migration."""
    
    def __init__(self, work_dir: str = "./temp_clones"):
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(exist_ok=True)
    
    def _run_git_command(self, command: List[str], cwd: Optional[str] = None) -> bool:
        """Run a git command and return success status."""
        try:
            result = subprocess.run(
                command,
                cwd=cwd,
                capture_output=True,
                text=True,
                check=True
            )
            return True
        except subprocess.CalledProcessError as e:
            console.print(f"[red]Git command failed: {' '.join(command)}[/red]")
            console.print(f"[red]Error: {e.stderr}[/red]")
            return False
    
    def clone_repository(self, repo_url: str, repo_name: str, gitlab_token: str) -> Optional[str]:
        """Clone a repository with authentication."""
        repo_path = self.work_dir / repo_name
        
        # Remove existing directory if it exists
        if repo_path.exists():
            console.print(f"[yellow]Removing existing clone: {repo_name}[/yellow]")
            shutil.rmtree(repo_path)
        
        # Modify URL to include token for authentication
        if repo_url.startswith('https://'):
            # Insert token into URL for authentication
            url_parts = repo_url.replace('https://', f'https://oauth2:{gitlab_token}@')
        else:
            console.print(f"[red]Unsupported URL format: {repo_url}[/red]")
            return None
        
        console.print(f"[blue]Cloning repository: {repo_name}[/blue]")
        
        # Clone with all branches and tags
        if self._run_git_command([
            'git', 'clone', '--mirror', url_parts, str(repo_path)
        ]):
            console.print(f"[green]✓ Successfully cloned: {repo_name}[/green]")
            return str(repo_path)
        else:
            return None
    
    def push_to_github(self, repo_path: str, github_url: str, github_token: str) -> bool:
        """Push repository to GitHub with all branches and tags."""
        if not os.path.exists(repo_path):
            console.print(f"[red]Repository path does not exist: {repo_path}[/red]")
            return False
        
        # Modify GitHub URL to include token
        if github_url.startswith('https://'):
            url_parts = github_url.replace('https://', f'https://{github_token}@')
        else:
            console.print(f"[red]Unsupported GitHub URL format: {github_url}[/red]")
            return False
        
        console.print(f"[blue]Pushing to GitHub: {github_url}[/blue]")
        
        # Push all refs (branches and tags)
        if self._run_git_command([
            'git', 'push', '--mirror', url_parts
        ], cwd=repo_path):
            console.print(f"[green]✓ Successfully pushed to GitHub[/green]")
            return True
        else:
            console.print(f"[red]Failed to push to GitHub[/red]")
            return False
    
    def get_repository_info(self, repo_path: str) -> Dict[str, Any]:
        """Get information about the cloned repository."""
        if not os.path.exists(repo_path):
            return {}
        
        info = {}
        
        # Get branches
        try:
            result = subprocess.run([
                'git', 'branch', '-r'
            ], cwd=repo_path, capture_output=True, text=True, check=True)
            branches = [line.strip().replace('origin/', '') for line in result.stdout.split('\n') if line.strip() and 'origin/' in line]
            info['branches'] = branches
        except subprocess.CalledProcessError:
            info['branches'] = []
        
        # Get tags
        try:
            result = subprocess.run([
                'git', 'tag', '-l'
            ], cwd=repo_path, capture_output=True, text=True, check=True)
            tags = [line.strip() for line in result.stdout.split('\n') if line.strip()]
            info['tags'] = tags
        except subprocess.CalledProcessError:
            info['tags'] = []
        
        # Get commit count
        try:
            result = subprocess.run([
                'git', 'rev-list', '--all', '--count'
            ], cwd=repo_path, capture_output=True, text=True, check=True)
            info['commit_count'] = int(result.stdout.strip())
        except (subprocess.CalledProcessError, ValueError):
            info['commit_count'] = 0
        
        return info
    
    def verify_migration(self, repo_path: str, github_url: str, github_token: str) -> bool:
        """Verify that the migration was successful by comparing local and remote."""
        # Create a temporary directory to clone from GitHub
        verify_path = self.work_dir / "verification_clone"
        
        if verify_path.exists():
            shutil.rmtree(verify_path)
        
        # Modify GitHub URL to include token
        if github_url.startswith('https://'):
            url_parts = github_url.replace('https://', f'https://{github_token}@')
        else:
            return False
        
        console.print("[blue]Verifying migration...[/blue]")
        
        # Clone the GitHub repository
        if not self._run_git_command([
            'git', 'clone', '--mirror', url_parts, str(verify_path)
        ]):
            console.print("[red]Failed to clone from GitHub for verification[/red]")
            return False
        
        # Compare local and remote repository info
        local_info = self.get_repository_info(repo_path)
        remote_info = self.get_repository_info(str(verify_path))
        
        # Clean up verification clone
        shutil.rmtree(verify_path)
        
        # Compare key metrics
        branches_match = set(local_info.get('branches', [])) == set(remote_info.get('branches', []))
        tags_match = set(local_info.get('tags', [])) == set(remote_info.get('tags', []))
        commits_match = local_info.get('commit_count', 0) == remote_info.get('commit_count', 0)
        
        if branches_match and tags_match and commits_match:
            console.print("[green]✓ Migration verification successful[/green]")
            return True
        else:
            console.print("[yellow]⚠ Migration verification found differences:[/yellow]")
            if not branches_match:
                console.print(f"[yellow]  Branches differ: Local {len(local_info.get('branches', []))} vs Remote {len(remote_info.get('branches', []))}[/yellow]")
            if not tags_match:
                console.print(f"[yellow]  Tags differ: Local {len(local_info.get('tags', []))} vs Remote {len(remote_info.get('tags', []))}[/yellow]")
            if not commits_match:
                console.print(f"[yellow]  Commits differ: Local {local_info.get('commit_count', 0)} vs Remote {remote_info.get('commit_count', 0)}[/yellow]")
            return False
    
    def cleanup_repository(self, repo_name: str) -> bool:
        """Clean up cloned repository directory."""
        repo_path = self.work_dir / repo_name
        
        if repo_path.exists():
            try:
                shutil.rmtree(repo_path)
                console.print(f"[green]✓ Cleaned up: {repo_name}[/green]")
                return True
            except Exception as e:
                console.print(f"[red]Failed to cleanup {repo_name}: {e}[/red]")
                return False
        
        return True
    
    def cleanup_all(self) -> bool:
        """Clean up all cloned repositories."""
        try:
            if self.work_dir.exists():
                shutil.rmtree(self.work_dir)
                console.print("[green]✓ Cleaned up all temporary repositories[/green]")
            return True
        except Exception as e:
            console.print(f"[red]Failed to cleanup work directory: {e}[/red]")
            return False
