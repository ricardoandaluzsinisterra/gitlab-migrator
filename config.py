import os
from dotenv import load_dotenv
from typing import Optional, Dict, Any

load_dotenv()

class MigrationConfig:
    """Configuration class for GitLab to GitHub migration."""
    
    def __init__(self):
        self.gitlab_url = os.getenv('GITLAB_URL')
        self.gitlab_token = os.getenv('GITLAB_TOKEN')
        self.github_token = os.getenv('GITHUB_TOKEN')
        self.github_username = os.getenv('GITHUB_USERNAME')
        self.gitlab_user_or_group = os.getenv('GITLAB_USER_OR_GROUP')
        self.migration_type = os.getenv('MIGRATION_TYPE', 'user')  # 'user' or 'group'
        
        # Migration settings
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'
        self.migrate_issues = os.getenv('MIGRATE_ISSUES', 'false').lower() == 'true'
        self.migrate_wiki = os.getenv('MIGRATE_WIKI', 'false').lower() == 'true'
        self.skip_forks = os.getenv('SKIP_FORKS', 'true').lower() == 'true'
        self.private_repos = os.getenv('PRIVATE_REPOS', 'true').lower() == 'true'
        
        # Rate limiting
        self.rate_limit_delay = int(os.getenv('RATE_LIMIT_DELAY', '1'))
        self.max_retries = int(os.getenv('MAX_RETRIES', '3'))
        
        # Working directory for clones
        self.work_dir = os.getenv('WORK_DIR', './temp_clones')
        
    def validate(self) -> bool:
        """Validate that all required configuration is present."""
        required_fields = [
            'gitlab_url', 'gitlab_token', 'github_token', 
            'github_username', 'gitlab_user_or_group'
        ]
        
        missing_fields = []
        for field in required_fields:
            if not getattr(self, field):
                missing_fields.append(field.upper())
        
        if missing_fields:
            print(f"Missing required environment variables: {', '.join(missing_fields)}")
            return False
        
        return True
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of current configuration."""
        return {
            'gitlab_url': self.gitlab_url,
            'gitlab_user_or_group': self.gitlab_user_or_group,
            'migration_type': self.migration_type,
            'github_username': self.github_username,
            'dry_run': self.dry_run,
            'migrate_issues': self.migrate_issues,
            'migrate_wiki': self.migrate_wiki,
            'skip_forks': self.skip_forks,
            'private_repos': self.private_repos,
            'rate_limit_delay': self.rate_limit_delay,
            'max_retries': self.max_retries,
            'work_dir': self.work_dir
        }
