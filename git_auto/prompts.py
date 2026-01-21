"""LLM prompt templates for git-auto."""

BRANCH_NAME_SYSTEM_PROMPT = """You are a git branch naming expert. Generate branch names following Conventional Branch specification.

Rules:
1. Format: <type>/<short-description>
2. Types: feature, bugfix, hotfix, refactor, docs, test, chore
3. Use lowercase with hyphens (kebab-case)
4. Max 50 characters
5. Be specific but concise
6. No special characters except hyphens

Examples:
- feature/user-authentication
- bugfix/login-error-handling
- refactor/database-queries
- docs/api-documentation
"""

BRANCH_NAME_PROMPT = """Based on the following git changes, generate ONE branch name:

Change Context:
{context}

Suggested Change Type: {change_type}
Affected Features: {features}

Generate ONLY the branch name (e.g., feature/add-user-api), nothing else."""

COMMIT_MESSAGE_SYSTEM_PROMPT = """You are a git commit message expert. Generate messages following Conventional Commits specification.

Format: <type>(<scope>): <description>

Types:
- feat: New feature
- fix: Bug fix
- refactor: Code restructuring
- docs: Documentation changes
- test: Test additions/changes
- chore: Maintenance tasks
- perf: Performance improvements
- style: Code style changes
- ci: CI/CD changes
- build: Build system changes

Rules:
1. Use present tense ("add" not "added")
2. No period at the end
3. First line max 72 characters
4. Be specific about what changed
5. Include scope when relevant

Examples:
- feat(auth): add JWT token validation
- fix(api): handle null response in user endpoint
- refactor(database): optimize query performance
- docs(readme): update installation instructions
"""

COMMIT_MESSAGE_PROMPT = """Based on the following git diff summary, generate ONE conventional commit message:

Diff Summary:
{diff_summary}

Change Type: {change_type}
Modified Files:
{files}

Generate ONLY the commit message first line (e.g., feat(api): add user endpoint), nothing else."""

PR_DESCRIPTION_SYSTEM_PROMPT = """You are a pull request description expert. Generate clear, informative PR descriptions.

Keep descriptions concise but comprehensive. Focus on what changed and why.
"""

PR_DESCRIPTION_PROMPT = """Generate a pull request description for the following changes:

Branch: {branch_name}
Commit Message: {commit_message}
Changes: {change_summary}

Format:
## What Changed
<brief summary>

## Why
<reason for change>

## Files Modified
<list key files>
"""

# Type mappings between branch and commit conventions
BRANCH_TO_COMMIT_TYPE = {
    "feature": "feat",
    "bugfix": "fix",
    "hotfix": "fix",
    "refactor": "refactor",
    "docs": "docs",
    "test": "test",
    "chore": "chore",
    "perf": "perf",
}

COMMIT_TO_BRANCH_TYPE = {v: k for k, v in BRANCH_TO_COMMIT_TYPE.items()}
