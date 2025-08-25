#!/usr/bin/env python3
"""
Single Repository Migration Script

This script migrates a single repository from GitLab to GitHub.
Useful for retrying failed migrations or migrating specific repositories.
"""

import sys
import argparse
from config import MigrationConfig
from migration_engine import MigrationEngine
from rich.console import Console

console = Console()

def main():
    """Main entry point for single repository migration."""
    parser = argparse.ArgumentParser(
        description="Migrate a single repository from GitLab to GitHub"
    )
    
    parser.add_argument(
        'repo_name',
        help='Name of the repository to migrate (case-sensitive)'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview migration without making changes'
    )
    
    args = parser.parse_args()
    
    # Load configuration
    try:
        config = MigrationConfig()
        
        # Override dry-run if specified
        if args.dry_run:
            config.dry_run = True
        
        # Validate configuration
        if not config.validate():
            console.print("[red]Configuration validation failed.[/red]")
            sys.exit(1)
        
    except Exception as e:
        console.print(f"[red]Failed to load configuration: {e}[/red]")
        sys.exit(1)
    
    # Initialize migration engine
    try:
        engine = MigrationEngine(config, auto_confirm=True)
        
        # Test connections
        if not engine.test_connections():
            console.print("[red]API connection test failed[/red]")
            sys.exit(1)
        
        # Get all repositories
        repos = engine.get_repositories_to_migrate()
        
        # Find the specific repository
        target_repo = None
        for repo in repos:
            if repo['name'].lower() == args.repo_name.lower():
                target_repo = repo
                break
        
        if not target_repo:
            console.print(f"[red]Repository '{args.repo_name}' not found[/red]")
            console.print(f"[yellow]Available repositories:[/yellow]")
            for repo in repos:
                console.print(f"  - {repo['name']}")
            sys.exit(1)
        
        console.print(f"[green]Found repository: {target_repo['name']}[/green]")
        
        # Migrate the single repository
        console.print(f"\n[bold blue]Migrating single repository: {target_repo['name']}[/bold blue]")
        
        result = engine.migrate_repository(target_repo)
        
        # Show result
        if result.success:
            console.print(f"\n[bold green]✓ Successfully migrated: {target_repo['name']}[/bold green]")
            console.print(f"[blue]GitHub URL: {result.github_url}[/blue]")
            console.print(f"[blue]Commits: {result.commits_count}[/blue]")
            console.print(f"[blue]Tags: {result.tags_count}[/blue]")
            console.print(f"[blue]Duration: {result.duration_seconds:.1f}s[/blue]")
        else:
            console.print(f"\n[bold red]✗ Failed to migrate: {target_repo['name']}[/bold red]")
            console.print(f"[red]Error: {result.error_message}[/red]")
            sys.exit(1)
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Migration cancelled by user[/yellow]")
        sys.exit(130)
    
    except Exception as e:
        console.print(f"\n[red]Unexpected error: {e}[/red]")
        import traceback
        console.print(f"[red]{traceback.format_exc()}[/red]")
        sys.exit(1)

if __name__ == "__main__":
    main()
