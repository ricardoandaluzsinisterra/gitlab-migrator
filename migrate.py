#!/usr/bin/env python3
"""
GitLab to GitHub Migration Tool

This script migrates repositories from a self-hosted GitLab instance to GitHub.com,
preserving git history, tags, branches, and optionally issues and wiki content.

Usage:
    python migrate.py [--dry-run] [--config-file CONFIG_FILE]

Environment Variables Required:
    GITLAB_URL              - URL of your GitLab instance (e.g., https://gitlab.company.com)
    GITLAB_TOKEN            - GitLab Personal Access Token with 'api' scope
    GITHUB_TOKEN            - GitHub Personal Access Token with 'repo' scope
    GITHUB_USERNAME         - Your GitHub username
    GITLAB_USER_OR_GROUP    - GitLab user/group to migrate from
    MIGRATION_TYPE          - 'user' or 'group' (default: user)

Optional Environment Variables:
    DRY_RUN                 - 'true' to preview without making changes (default: false)
    MIGRATE_ISSUES          - 'true' to migrate issues (default: false)
    MIGRATE_WIKI            - 'true' to migrate wiki (default: false)
    SKIP_FORKS              - 'true' to skip forked repositories (default: true)
    PRIVATE_REPOS           - 'true' to create private repos on GitHub (default: true)
    RATE_LIMIT_DELAY        - Delay between API calls in seconds (default: 1)
    MAX_RETRIES             - Maximum retry attempts for failed requests (default: 3)
    WORK_DIR                - Directory for temporary clones (default: ./temp_clones)
"""

import sys
import argparse
from pathlib import Path

from config import MigrationConfig
from migration_engine import MigrationEngine
from rich.console import Console

console = Console()

def main():
    """Main entry point for the migration script."""
    parser = argparse.ArgumentParser(
        description="Migrate repositories from GitLab to GitHub",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview migration without making changes'
    )
    parser.add_argument(
        '--auto-confirm',
        action='store_true',
        help='Automatically confirm migration without user prompt'
    )
    
    parser.add_argument(
        '--config-file',
        type=str,
        help='Path to .env configuration file (default: .env in current directory)'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='GitLab to GitHub Migration Tool v1.0.0'
    )
    
    args = parser.parse_args()
    
    # Load configuration
    try:
        config = MigrationConfig()
        
        # Override dry-run if specified via command line
        if args.dry_run:
            config.dry_run = True
        
        # Validate configuration
        if not config.validate():
            console.print("[red]Configuration validation failed. Please check your environment variables.[/red]")
            console.print("\n[yellow]Required environment variables:[/yellow]")
            console.print("  GITLAB_URL")
            console.print("  GITLAB_TOKEN")
            console.print("  GITHUB_TOKEN")
            console.print("  GITHUB_USERNAME")
            console.print("  GITLAB_USER_OR_GROUP")
            console.print("\n[blue]See --help for more information about configuration.[/blue]")
            sys.exit(1)
        
    except Exception as e:
        console.print(f"[red]Failed to load configuration: {e}[/red]")
        sys.exit(1)
    
    # Initialize and run migration engine
    try:
        engine = MigrationEngine(config, auto_confirm=args.auto_confirm)
        success = engine.run_migration()
        
        if success:
            console.print("\n[bold green]Migration completed successfully![/bold green]")
            sys.exit(0)
        else:
            console.print("\n[bold red]Migration failed![/bold red]")
            sys.exit(1)
    
    except KeyboardInterrupt:
        console.print("\n[yellow]Migration cancelled by user[/yellow]")
        sys.exit(130)
    
    except Exception as e:
        console.print(f"\n[red]Unexpected error during migration: {e}[/red]")
        import traceback
        console.print(f"[red]{traceback.format_exc()}[/red]")
        sys.exit(1)

if __name__ == "__main__":
    main()
