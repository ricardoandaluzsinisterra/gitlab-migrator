# GitLab to GitHub Migration Tool

A comprehensive Python script that migrates repositories from a self-hosted GitLab instance to GitHub.com, preserving git history, tags, branches, and optionally issues and wiki content.

## Features

- **Complete Repository Migration**: Preserves full git history, all branches, and tags
- **Metadata Preservation**: Migrates repository descriptions and settings
- **Optional Issue Migration**: Transfer issues from GitLab to GitHub
- **Dry Run Mode**: Preview migrations without making changes
- **Progress Tracking**: Beautiful progress bars and detailed reporting
- **Error Handling**: Robust retry logic and comprehensive error reporting
- **Rate Limiting**: Respects API limits for both GitLab and GitHub
- **Verification**: Validates successful migration by comparing repositories

## Prerequisites

- Python 3.8 or higher
- Git installed and configured
- GitLab Personal Access Token with appropriate permissions
- GitHub Personal Access Token with repository permissions

## Installation

You can run this tool either with Docker (recommended) or directly with Python.

### Option 1: Docker Installation (Recommended)

Docker provides a clean, isolated environment and avoids Python dependency issues.

1. Clone or download this repository:
```bash
git clone <repository-url>
cd gitlab-to-github-migration
```

2. Run the Docker setup script:
```bash
./docker-setup.sh
```

3. Edit the `.env` file with your configuration (the script will create it for you)

### Option 2: Direct Python Installation

If you prefer to run directly with Python:

1. Clone or download this repository:
```bash
git clone <repository-url>
cd gitlab-to-github-migration
```

2. Create a virtual environment (recommended):
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Copy the example configuration file:
```bash
cp .env.example .env
```

5. Edit `.env` with your configuration (see Configuration section below)

## Configuration

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `GITLAB_URL` | URL of your GitLab instance | `https://gitlab.company.com` |
| `GITLAB_TOKEN` | GitLab Personal Access Token | `glpat-xxxxxxxxxxxxxxxxxxxx` |
| `GITHUB_TOKEN` | GitHub Personal Access Token | `ghp_xxxxxxxxxxxxxxxxxxxx` |
| `GITHUB_USERNAME` | Your GitHub username | `myusername` |
| `GITLAB_USER_OR_GROUP` | GitLab user/group to migrate from | `myuser` or `mygroup` |
| `MIGRATION_TYPE` | Type of migration: `user` or `group` | `user` |

### Optional Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DRY_RUN` | `false` | Preview migration without making changes |
| `MIGRATE_ISSUES` | `false` | Migrate issues from GitLab to GitHub |
| `MIGRATE_WIKI` | `false` | Enable wiki migration (if supported) |
| `SKIP_FORKS` | `true` | Skip forked repositories |
| `PRIVATE_REPOS` | `true` | Create private repositories on GitHub |
| `RATE_LIMIT_DELAY` | `1` | Delay between API calls (seconds) |
| `MAX_RETRIES` | `3` | Maximum retry attempts for failed requests |
| `WORK_DIR` | `./temp_clones` | Directory for temporary repository clones |

## Setting Up API Tokens

### GitLab Personal Access Token

1. Go to your GitLab instance: `https://your-gitlab-instance/profile/personal_access_tokens`
2. Create a new token with the following scopes:
   - `api` - Full API access
   - `read_user` - Read user information
   - `read_repository` - Read repository data
3. Copy the token and add it to your `.env` file as `GITLAB_TOKEN`

### GitHub Personal Access Token

1. Go to GitHub Settings: https://github.com/settings/tokens
2. Click "Generate new token" → "Generate new token (classic)"
3. Select the following scopes:
   - `repo` - Full control of private repositories
   - `delete_repo` - Delete repositories (optional, for cleanup)
4. Copy the token and add it to your `.env` file as `GITHUB_TOKEN`

## Usage

### Docker Usage (Recommended)

```bash
# Run a dry-run to preview what will be migrated
docker-compose run --rm gitlab-migrator python migrate.py --dry-run

# Run the actual migration
docker-compose run --rm gitlab-migrator python migrate.py

# For interactive debugging
docker-compose run --rm gitlab-migrator bash
```

### Direct Python Usage

```bash
# Activate virtual environment (if using one)
source venv/bin/activate

# Run a dry-run to preview what will be migrated
python migrate.py --dry-run

# Run the actual migration
python migrate.py
```

### Command Line Options

```bash
python migrate.py --help

Options:
  --dry-run           Preview the migration without making any changes
  --config-file FILE  Path to .env configuration file
  --version          Show version information
  -h, --help         Show help message
```

### Example Workflow

#### With Docker:
1. **Setup**:
```bash
./docker-setup.sh
```

2. **Test Configuration**:
```bash
docker-compose run --rm gitlab-migrator python migrate.py --dry-run
```

3. **Review the preview** and ensure all repositories you want to migrate are listed

4. **Run the migration**:
```bash
docker-compose run --rm gitlab-migrator python migrate.py
```

5. **Review the migration report** in the `./reports` directory

#### With Direct Python:
1. **Test Configuration**:
```bash
python migrate.py --dry-run
```

2. **Review the preview** and ensure all repositories you want to migrate are listed

3. **Run the migration**:
```bash
python migrate.py
```

4. **Review the migration report** that's automatically generated

## What Gets Migrated

### ✅ Supported

- **Git Repository Data**:
  - Complete commit history
  - All branches
  - All tags
  - Repository metadata (name, description)

- **Repository Settings**:
  - Visibility (public/private)
  - Issues enabled/disabled
  - Wiki enabled/disabled

- **Optional Features**:
  - Issues (with `MIGRATE_ISSUES=true`)
  - Basic repository statistics

### ❌ Not Supported

- Merge requests/Pull requests
- CI/CD pipelines
- GitLab-specific features (snippets, etc.)
- User permissions and team access
- Webhooks and integrations
- Wiki content (placeholder for future implementation)

## Migration Process

The tool follows this process for each repository:

1. **Fetch Repository List**: Gets all repositories from the specified GitLab user/group
2. **Filter Repositories**: Applies filters (skip forks, empty repos, etc.)
3. **Create GitHub Repository**: Creates the target repository with proper settings
4. **Clone from GitLab**: Creates a mirror clone with all branches and tags
5. **Push to GitHub**: Pushes all refs to the new GitHub repository
6. **Migrate Issues** (optional): Transfers issues with proper attribution
7. **Verify Migration**: Compares local and remote to ensure completeness
8. **Cleanup**: Removes temporary cloned repositories
9. **Generate Report**: Creates detailed migration report

## Output and Reporting

The tool provides:

- **Real-time Progress**: Beautiful progress bars showing migration status
- **Detailed Console Output**: Color-coded status messages and error reporting
- **Migration Report**: JSON report saved as `migration_report_YYYYMMDD_HHMMSS.json`
- **Summary Tables**: Success/failure statistics with detailed breakdowns

### Sample Report Structure

```json
{
  "migration_date": "2024-01-15T10:30:00",
  "summary": {
    "total": 10,
    "successful": 9,
    "failed": 1
  },
  "results": [
    {
      "repo_name": "my-project",
      "success": true,
      "github_url": "https://github.com/username/my-project.git",
      "branches_count": 3,
      "tags_count": 5,
      "commits_count": 142,
      "issues_migrated": 8,
      "duration_seconds": 45.2
    }
  ]
}
```

## Troubleshooting

### Common Issues

**Authentication Errors**:
- Verify your tokens have the correct permissions
- Check that tokens haven't expired
- Ensure GitLab URL is correct and accessible

**Rate Limiting**:
- Increase `RATE_LIMIT_DELAY` in your configuration
- The tool automatically handles rate limits, but you can be more conservative

**Git Clone Failures**:
- Ensure you have Git installed and configured
- Check that the work directory is writable
- Verify network connectivity to both GitLab and GitHub

**Repository Already Exists**:
- The tool will attempt to use existing repositories
- Use `--dry-run` to preview what will happen
- Consider cleaning up GitHub repositories first if needed

### Getting Help

1. Run with `--dry-run` to identify issues before making changes
2. Check the console output for detailed error messages
3. Review the generated migration report for failure details
4. Ensure all prerequisites are met and tokens are valid

## Security Considerations

- **Token Security**: Never commit your `.env` file with real tokens
- **Repository Visibility**: By default, creates private repositories on GitHub
- **Temporary Files**: Cloned repositories are stored temporarily and cleaned up
- **Network Security**: All communication uses HTTPS

## Limitations

- **Large Repositories**: Very large repositories may take significant time
- **API Rate Limits**: Subject to GitLab and GitHub API rate limits
- **Network Dependency**: Requires stable internet connection
- **Disk Space**: Needs temporary space for repository clones

## Contributing

This tool is designed to be modular and extensible. Key areas for contribution:

- Additional migration features (merge requests, CI/CD configurations)
- Support for other Git hosting platforms
- Enhanced error recovery mechanisms
- Performance optimizations for large-scale migrations

## License

[Add your license information here]

## Version History

- **v1.0.0**: Initial release with core migration functionality
