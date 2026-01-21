"""Git repository analysis module."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

from git import Repo
from git.exc import InvalidGitRepositoryError


@dataclass
class FileChange:
    """Represents a single file change in git."""

    path: str
    change_type: str  # 'added', 'modified', 'deleted', 'renamed'
    additions: int = 0
    deletions: int = 0
    diff: str = ""


@dataclass
class GitAnalysis:
    """Complete analysis of git repository state."""

    repo_path: str
    current_branch: str
    staged_files: List[FileChange]
    unstaged_files: List[FileChange]
    untracked_files: List[str]
    total_additions: int
    total_deletions: int
    change_summary: Dict[str, int] = field(default_factory=dict)
    file_types: Dict[str, int] = field(default_factory=dict)
    affected_directories: List[str] = field(default_factory=list)


class GitAnalyzer:
    """Analyzes git repository state and changes."""

    # Map git change types to human-readable names
    CHANGE_TYPE_MAP = {
        "A": "added",
        "M": "modified",
        "D": "deleted",
        "R": "renamed",
        "C": "copied",
        "T": "type_changed",
    }

    # File patterns for inferring change types
    DOCS_PATTERNS = {".md", ".rst", ".txt", ".adoc"}
    TEST_PATTERNS = {"test_", "_test", "tests/", "spec/"}
    CONFIG_PATTERNS = {".yaml", ".yml", ".json", ".toml", ".ini", ".cfg"}

    def __init__(self, repo_path: str = "."):
        """Initialize analyzer with repository path."""
        try:
            self.repo = Repo(repo_path, search_parent_directories=True)
            self.repo_path = self.repo.working_dir
        except InvalidGitRepositoryError as e:
            raise ValueError(f"Not a valid git repository: {repo_path}") from e

    def analyze(self) -> GitAnalysis:
        """Perform complete git analysis."""
        staged = self.get_staged_changes()
        unstaged = self.get_unstaged_changes()
        untracked = list(self.repo.untracked_files)

        # Calculate totals
        total_additions = sum(f.additions for f in staged)
        total_deletions = sum(f.deletions for f in staged)

        # Build change summary
        change_summary: Dict[str, int] = {}
        for f in staged:
            change_summary[f.change_type] = change_summary.get(f.change_type, 0) + 1

        # Build file types summary
        file_types: Dict[str, int] = {}
        for f in staged:
            ext = Path(f.path).suffix or "no_ext"
            file_types[ext] = file_types.get(ext, 0) + 1

        # Get affected directories
        affected_dirs = list(
            set(str(Path(f.path).parent) for f in staged if Path(f.path).parent.name)
        )

        return GitAnalysis(
            repo_path=str(self.repo_path),
            current_branch=self._get_current_branch(),
            staged_files=staged,
            unstaged_files=unstaged,
            untracked_files=untracked,
            total_additions=total_additions,
            total_deletions=total_deletions,
            change_summary=change_summary,
            file_types=file_types,
            affected_directories=sorted(affected_dirs),
        )

    def _get_current_branch(self) -> str:
        """Get current branch name safely."""
        try:
            return self.repo.active_branch.name
        except TypeError:
            # Detached HEAD state
            try:
                return f"HEAD@{self.repo.head.commit.hexsha[:7]}"
            except ValueError:
                # No commits yet
                return "main"

    def get_staged_changes(self) -> List[FileChange]:
        """Get all staged changes with diffs."""
        changes = []

        # Get diff between HEAD and index (staged changes)
        try:
            diffs = self.repo.index.diff("HEAD")
        except Exception:
            # No commits yet - compare against empty tree
            diffs = self.repo.index.diff(None)

        for diff in diffs:
            change_type = self._get_change_type(diff)
            file_path = diff.b_path or diff.a_path

            # Get the actual diff content
            diff_text = self.get_file_diff(file_path)
            additions, deletions = self._count_diff_lines(diff_text)

            changes.append(
                FileChange(
                    path=file_path,
                    change_type=change_type,
                    additions=additions,
                    deletions=deletions,
                    diff=diff_text,
                )
            )

        # Also check for new files in index
        # Check if repo has any commits yet
        try:
            head_commit = self.repo.head.commit
            has_commits = True
        except ValueError:
            # No commits yet - all indexed files are new
            has_commits = False

        for item in self.repo.index.entries:
            file_path = item[0]
            if not any(c.path == file_path for c in changes):
                # Check if this is a newly added file
                is_new_file = False
                if not has_commits:
                    # No commits yet, so all files are new
                    is_new_file = True
                else:
                    try:
                        head_commit.tree[file_path]
                    except KeyError:
                        # File doesn't exist in HEAD, so it's newly added
                        is_new_file = True

                if is_new_file:
                    diff_text = self.get_file_diff(file_path)
                    additions, _ = self._count_diff_lines(diff_text)
                    changes.append(
                        FileChange(
                            path=file_path,
                            change_type="added",
                            additions=additions,
                            deletions=0,
                            diff=diff_text,
                        )
                    )

        return changes

    def get_unstaged_changes(self) -> List[FileChange]:
        """Get unstaged changes."""
        changes = []

        # Get diff between index and working tree
        diffs = self.repo.index.diff(None)

        for diff in diffs:
            change_type = self._get_change_type(diff)
            file_path = diff.b_path or diff.a_path

            changes.append(
                FileChange(
                    path=file_path,
                    change_type=change_type,
                    additions=0,
                    deletions=0,
                    diff="",
                )
            )

        return changes

    def _get_change_type(self, diff) -> str:
        """Determine change type from diff object."""
        if diff.new_file:
            return "added"
        elif diff.deleted_file:
            return "deleted"
        elif diff.renamed_file:
            return "renamed"
        else:
            return "modified"

    def get_file_diff(self, file_path: str) -> str:
        """Get diff content for specific file."""
        try:
            return self.repo.git.diff("--staged", "--", file_path)
        except Exception:
            return ""

    def _count_diff_lines(self, diff_text: str) -> tuple[int, int]:
        """Count additions and deletions from diff text."""
        additions = 0
        deletions = 0

        for line in diff_text.split("\n"):
            if line.startswith("+") and not line.startswith("+++"):
                additions += 1
            elif line.startswith("-") and not line.startswith("---"):
                deletions += 1

        return additions, deletions

    def has_staged_changes(self) -> bool:
        """Check if there are any staged changes."""
        return len(self.get_staged_changes()) > 0

    def get_change_context(self) -> str:
        """Generate human-readable summary of changes."""
        analysis = self.analyze()

        if not analysis.staged_files:
            return "No staged changes"

        parts = []

        # Summarize by change type
        for change_type, count in analysis.change_summary.items():
            parts.append(f"{count} {change_type}")

        # Summarize by file type
        type_summary = []
        for ext, count in sorted(
            analysis.file_types.items(), key=lambda x: x[1], reverse=True
        )[:3]:
            type_summary.append(f"{count} {ext} file{'s' if count > 1 else ''}")

        # Add directory info
        if analysis.affected_directories:
            dirs = ", ".join(analysis.affected_directories[:3])
            if len(analysis.affected_directories) > 3:
                dirs += f" (+{len(analysis.affected_directories) - 3} more)"
            parts.append(f"in {dirs}")

        summary = ", ".join(parts)
        if type_summary:
            summary += f" ({', '.join(type_summary)})"

        return summary

    def infer_change_type(self, files: List[FileChange] | None = None) -> str:
        """Infer type of change (feat, fix, refactor, docs, etc.)."""
        if files is None:
            files = self.get_staged_changes()

        if not files:
            return "chore"

        paths = [f.path.lower() for f in files]
        diffs = " ".join(f.diff.lower() for f in files)

        # Check for docs changes
        if all(Path(p).suffix in self.DOCS_PATTERNS for p in paths):
            return "docs"

        # Check for test changes
        if all(any(pattern in p for pattern in self.TEST_PATTERNS) for p in paths):
            return "test"

        # Check for config/chore changes
        if all(Path(p).suffix in self.CONFIG_PATTERNS for p in paths):
            return "chore"

        # Check diff content for clues
        if "fix" in diffs or "bug" in diffs or "error" in diffs:
            return "fix"

        # Check if all files are added (likely a feature)
        if all(f.change_type == "added" for f in files):
            return "feat"

        # Check if mostly modifications with no new files
        if all(f.change_type == "modified" for f in files):
            return "refactor"

        # Default to feat for mixed changes
        return "feat"

    def extract_affected_features(self) -> List[str]:
        """Extract feature/module names from changed file paths."""
        analysis = self.analyze()
        features = set()

        for file in analysis.staged_files:
            path = Path(file.path)
            parts = path.parts

            # Skip common directories
            skip = {"src", "lib", "app", "tests", "test", "__pycache__"}

            for part in parts[:-1]:  # Exclude filename
                if part not in skip and not part.startswith("."):
                    features.add(part)
                    break  # Just get the first meaningful directory

        return sorted(features) if features else ["general"]
