import json
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from rich.console import Console
from rich.progress import Progress, TaskID, SpinnerColumn, TextColumn, BarColumn, TimeRemainingColumn
from rich.table import Table
from rich.panel import Panel

from config import MigrationConfig
from gitlab_client import GitLabClient
from github_client import GitHubClient
from git_operations import GitOperations

console = Console()

@dataclass
class MigrationResult:
    """Result of a single repository migration."""
    repo_name: str
    gitlab_id: int
    success: bool
    error_message: Optional[str] = None
    github_url: Optional[str] = None
    branches_count: int = 0
    tags_count: int = 0
    commits_count: int = 0
    issues_migrated: int = 0
    duration_seconds: float = 0.0

class MigrationEngine:
    """Main engine for orchestrating GitLab to GitHub migration."""
    
    def __init__(self, config: MigrationConfig, auto_confirm: bool = False):
        self.config = config
        self.auto_confirm = auto_confirm
        self.gitlab_client = GitLabClient(
            config.gitlab_url,
            config.gitlab_token,
            config.rate_limit_delay,
            config.max_retries
        )
        self.github_client = GitHubClient(
            config.github_token,
            config.rate_limit_delay,
            config.max_retries
        )
        self.git_ops = GitOperations(config.work_dir)
        self.results: List[MigrationResult] = []
    
    def test_connections(self) -> bool:
        """Test connections to both GitLab and GitHub."""
        console.print("[bold blue]Testing API connections...[/bold blue]")
        
        gitlab_ok = self.gitlab_client.test_connection()
        github_ok = self.github_client.test_connection()
        
        if gitlab_ok and github_ok:
            console.print("[green]✓ All connections successful[/green]")
            return True
        else:
            console.print("[red]✗ Connection tests failed[/red]")
            return False
    
    def get_repositories_to_migrate(self) -> List[Dict[str, Any]]:
        """Get list of repositories to migrate from GitLab."""
        console.print("[bold blue]Fetching repositories from GitLab...[/bold blue]")
        
        if self.config.migration_type == 'group':
            repos = self.gitlab_client.get_group_projects(self.config.gitlab_user_or_group)
        else:
            repos = self.gitlab_client.get_user_projects(self.config.gitlab_user_or_group)
        
        # Filter repositories based on configuration
        filtered_repos = []
        for repo in repos:
            # Skip forks if configured
            if self.config.skip_forks and repo.get('forked_from_project'):
                console.print(f"[yellow]Skipping fork: {repo['name']}[/yellow]")
                continue
            
            # Check if repository has any content
            if repo.get('empty_repo', False):
                console.print(f"[yellow]Skipping empty repository: {repo['name']}[/yellow]")
                continue
            
            filtered_repos.append(repo)
        
        console.print(f"[blue]Found {len(filtered_repos)} repositories to migrate[/blue]")
        return filtered_repos
    
    def preview_migration(self, repos: List[Dict[str, Any]]) -> None:
        """Show a preview of what will be migrated."""
        console.print("\n[bold green]Migration Preview[/bold green]")
        
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Repository", style="cyan")
        table.add_column("Visibility", style="yellow")
        table.add_column("Last Activity", style="green")
        table.add_column("Default Branch", style="blue")
        
        for repo in repos[:10]:  # Show first 10 repositories
            visibility = "Private" if repo.get('visibility') == 'private' else "Public"
            last_activity = repo.get('last_activity_at', 'Unknown')
            if last_activity and last_activity != 'Unknown':
                last_activity = last_activity.split('T')[0]  # Just the date
            default_branch = repo.get('default_branch', 'main')
            
            table.add_row(
                repo['name'],
                visibility,
                last_activity,
                default_branch
            )
        
        if len(repos) > 10:
            table.add_row("...", "...", "...", "...")
            table.add_row(f"({len(repos) - 10} more repositories)", "", "", "")
        
        console.print(table)
        console.print()
    
    def migrate_repository(self, repo: Dict[str, Any]) -> MigrationResult:
        """Migrate a single repository from GitLab to GitHub."""
        start_time = time.time()
        repo_name = repo['name']
        result = MigrationResult(
            repo_name=repo_name,
            gitlab_id=repo['id'],
            success=False  # Initialize as False, will be set to True on successful completion
        )
        
        try:
            console.print(f"\n[bold cyan]Migrating: {repo_name}[/bold cyan]")
            
            # Step 1: Create GitHub repository
            if not self.config.dry_run:
                github_repo = self.github_client.create_repository(
                    name=repo_name,
                    description=repo.get('description', ''),
                    private=self.config.private_repos,
                    has_issues=self.config.migrate_issues,
                    has_wiki=self.config.migrate_wiki
                )
                
                if not github_repo:
                    result.success = False
                    result.error_message = "Failed to create GitHub repository"
                    return result
                
                result.github_url = github_repo['clone_url']
            else:
                console.print(f"[yellow]DRY RUN: Would create repository {repo_name}[/yellow]")
                result.github_url = f"https://github.com/{self.config.github_username}/{repo_name}.git"
            
            # Step 2: Clone from GitLab
            if not self.config.dry_run:
                repo_path = self.git_ops.clone_repository(
                    repo['http_url_to_repo'],
                    repo_name,
                    self.config.gitlab_token
                )
                
                if not repo_path:
                    result.success = False
                    result.error_message = "Failed to clone from GitLab"
                    return result
                
                # Get repository info
                repo_info = self.git_ops.get_repository_info(repo_path)
                result.branches_count = len(repo_info.get('branches', []))
                result.tags_count = len(repo_info.get('tags', []))
                result.commits_count = repo_info.get('commit_count', 0)
                
                console.print(f"[green]Repository info: {result.branches_count} branches, {result.tags_count} tags, {result.commits_count} commits[/green]")
            else:
                console.print(f"[yellow]DRY RUN: Would clone repository from {repo['http_url_to_repo']}[/yellow]")
            
            # Step 3: Push to GitHub
            if not self.config.dry_run:
                push_success = self.git_ops.push_to_github(
                    repo_path,
                    result.github_url,
                    self.config.github_token
                )
                
                if not push_success:
                    result.success = False
                    result.error_message = "Failed to push to GitHub"
                    return result
                
                # Step 4: Verify migration
                verification_success = self.git_ops.verify_migration(
                    repo_path,
                    result.github_url,
                    self.config.github_token
                )
                
                if not verification_success:
                    console.print("[yellow]⚠ Migration verification failed, but repository was pushed[/yellow]")
            else:
                console.print(f"[yellow]DRY RUN: Would push to {result.github_url}[/yellow]")
            
            # Step 5: Migrate issues (if enabled)
            if self.config.migrate_issues and not self.config.dry_run:
                issues = self.gitlab_client.get_project_issues(repo['id'])
                for issue in issues:
                    github_issue = self.github_client.create_issue(
                        repo_name,
                        issue['title'],
                        f"*Migrated from GitLab*\n\n{issue.get('description', '')}",
                        owner=self.config.github_username
                    )
                    if github_issue:
                        result.issues_migrated += 1
                
                console.print(f"[green]Migrated {result.issues_migrated} issues[/green]")
            elif self.config.migrate_issues:
                console.print(f"[yellow]DRY RUN: Would migrate issues[/yellow]")
            
            # Step 6: Cleanup
            if not self.config.dry_run:
                self.git_ops.cleanup_repository(repo_name)
            
            result.success = True
            console.print(f"[green]✓ Successfully migrated: {repo_name}[/green]")
            
        except Exception as e:
            result.success = False
            result.error_message = str(e)
            console.print(f"[red]✗ Failed to migrate {repo_name}: {e}[/red]")
        
        finally:
            result.duration_seconds = time.time() - start_time
        
        return result
    
    def run_migration(self) -> bool:
        """Run the complete migration process."""
        console.print(f"\n[bold green]Starting GitLab to GitHub Migration[/bold green]")
        
        # Show configuration summary
        config_table = Table(show_header=False)
        config_table.add_column("Setting", style="cyan")
        config_table.add_column("Value", style="yellow")
        
        config_summary = self.config.get_summary()
        for key, value in config_summary.items():
            if 'token' not in key.lower():  # Don't show tokens
                config_table.add_row(key.replace('_', ' ').title(), str(value))
        
        console.print(Panel(config_table, title="Configuration", border_style="blue"))
        
        # Test connections
        if not self.test_connections():
            return False
        
        # Get repositories
        repos = self.get_repositories_to_migrate()
        if not repos:
            console.print("[red]No repositories found to migrate[/red]")
            return False
        
        # Show preview
        self.preview_migration(repos)
        
        if self.config.dry_run:
            console.print("[yellow]Running in DRY RUN mode - no actual changes will be made[/yellow]")
        
        # Confirm before proceeding (unless dry run or auto-confirm)
        if not self.config.dry_run and not self.auto_confirm:
            confirm = input(f"\nProceed with migrating {len(repos)} repositories? (y/N): ")
            if confirm.lower() != 'y':
                console.print("[yellow]Migration cancelled by user[/yellow]")
                return False
        elif not self.config.dry_run and self.auto_confirm:
            console.print(f"[blue]Auto-confirming migration of {len(repos)} repositories...[/blue]")
        
        # Run migration with progress tracking
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console
        ) as progress:
            
            task = progress.add_task("Migrating repositories...", total=len(repos))
            
            for repo in repos:
                result = self.migrate_repository(repo)
                self.results.append(result)
                progress.advance(task)
        
        # Generate and show final report
        self.generate_report()
        
        # Cleanup
        if not self.config.dry_run:
            self.git_ops.cleanup_all()
        
        return True
    
    def generate_report(self) -> None:
        """Generate and display migration report."""
        successful = [r for r in self.results if r.success]
        failed = [r for r in self.results if not r.success]
        
        console.print(f"\n[bold green]Migration Complete![/bold green]")
        console.print(f"[green]✓ Successful: {len(successful)}[/green]")
        console.print(f"[red]✗ Failed: {len(failed)}[/red]")
        
        if successful:
            success_table = Table(title="Successful Migrations", show_header=True, header_style="bold green")
            success_table.add_column("Repository")
            success_table.add_column("Branches")
            success_table.add_column("Tags")
            success_table.add_column("Commits")
            success_table.add_column("Issues")
            success_table.add_column("Duration")
            
            for result in successful:
                success_table.add_row(
                    result.repo_name,
                    str(result.branches_count),
                    str(result.tags_count),
                    str(result.commits_count),
                    str(result.issues_migrated),
                    f"{result.duration_seconds:.1f}s"
                )
            
            console.print(success_table)
        
        if failed:
            failed_table = Table(title="Failed Migrations", show_header=True, header_style="bold red")
            failed_table.add_column("Repository")
            failed_table.add_column("Error")
            
            for result in failed:
                failed_table.add_row(result.repo_name, result.error_message or "Unknown error")
            
            console.print(failed_table)
        
        # Save detailed report to file
        report_data = {
            'migration_date': datetime.now().isoformat(),
            'config': self.config.get_summary(),
            'summary': {
                'total': len(self.results),
                'successful': len(successful),
                'failed': len(failed)
            },
            'results': [
                {
                    'repo_name': r.repo_name,
                    'gitlab_id': r.gitlab_id,
                    'success': r.success,
                    'error_message': r.error_message,
                    'github_url': r.github_url,
                    'branches_count': r.branches_count,
                    'tags_count': r.tags_count,
                    'commits_count': r.commits_count,
                    'issues_migrated': r.issues_migrated,
                    'duration_seconds': r.duration_seconds
                }
                for r in self.results
            ]
        }
        
        report_filename = f"migration_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_filename, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        console.print(f"\n[blue]Detailed report saved to: {report_filename}[/blue]")
