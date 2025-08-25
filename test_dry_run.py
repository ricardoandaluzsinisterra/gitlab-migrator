#!/usr/bin/env python3
"""
Test script for dry-run functionality

This script tests the migration tool in dry-run mode to ensure
all components work correctly without making actual changes.
"""

import os
import sys
from pathlib import Path

# Add the current directory to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from config import MigrationConfig
from migration_engine import MigrationEngine
from rich.console import Console

console = Console()

def test_dry_run():
    """Test the migration tool in dry-run mode."""
    
    console.print("[bold blue]Testing GitLab to GitHub Migration Tool - Dry Run[/bold blue]\n")
    
    # Set up minimal test configuration
    test_config = {
        'GITLAB_URL': 'https://gitlab.example.com',
        'GITLAB_TOKEN': 'test_gitlab_token',
        'GITHUB_TOKEN': 'test_github_token', 
        'GITHUB_USERNAME': 'testuser',
        'GITLAB_USER_OR_GROUP': 'testgroup',
        'MIGRATION_TYPE': 'group',
        'DRY_RUN': 'true'
    }
    
    # Set environment variables for test
    for key, value in test_config.items():
        os.environ[key] = value
    
    try:
        # Test configuration loading
        console.print("[yellow]1. Testing configuration loading...[/yellow]")
        config = MigrationConfig()
        
        if config.validate():
            console.print("[green]✓ Configuration validation passed[/green]")
        else:
            console.print("[red]✗ Configuration validation failed[/red]")
            return False
        
        # Test migration engine initialization
        console.print("[yellow]2. Testing migration engine initialization...[/yellow]")
        engine = MigrationEngine(config)
        console.print("[green]✓ Migration engine initialized successfully[/green]")
        
        # Test configuration summary
        console.print("[yellow]3. Testing configuration summary...[/yellow]")
        summary = config.get_summary()
        console.print(f"[green]✓ Configuration summary generated ({len(summary)} settings)[/green]")
        
        # Note: We can't test API connections without real tokens,
        # but we can verify the structure is correct
        console.print("[yellow]4. Testing API client initialization...[/yellow]")
        
        # Test that clients can be created (they won't connect without real tokens)
        if hasattr(engine, 'gitlab_client') and hasattr(engine, 'github_client'):
            console.print("[green]✓ API clients initialized[/green]")
        else:
            console.print("[red]✗ API clients not properly initialized[/red]")
            return False
        
        console.print("\n[bold green]All dry-run tests passed![/bold green]")
        console.print("[blue]The migration tool structure is working correctly.[/blue]")
        console.print("[yellow]Note: Actual API testing requires valid tokens and network access.[/yellow]")
        
        return True
        
    except Exception as e:
        console.print(f"[red]Test failed with error: {e}[/red]")
        import traceback
        console.print(f"[red]{traceback.format_exc()}[/red]")
        return False
    
    finally:
        # Clean up test environment variables
        for key in test_config.keys():
            if key in os.environ:
                del os.environ[key]

if __name__ == "__main__":
    success = test_dry_run()
    sys.exit(0 if success else 1)
