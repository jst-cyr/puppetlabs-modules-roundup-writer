"""Where the published posts live: one subfolder of posts/ per article type.

`posts_root` below is the `posts/` directory itself (what every `--posts-dir`
option takes). File names do not change, only the folder they sit in.
"""

from pathlib import Path
from typing import Union

ROUNDUP_DIRNAME = "puppetlabs-modules-roundup"
NEW_MODULES_DIRNAME = "new-modules-on-puppet-forge"


class PostsFolderError(FileNotFoundError):
    """A posts folder the caller needs is missing."""


def roundup_posts_dir(posts_root: Union[Path, str]) -> Path:
    return Path(posts_root) / ROUNDUP_DIRNAME


def new_modules_posts_dir(posts_root: Union[Path, str]) -> Path:
    return Path(posts_root) / NEW_MODULES_DIRNAME


def require_dir(folder: Path) -> Path:
    """Return `folder`, or raise a clear error if it isn't there (there is no fallback to a flat posts/)."""
    if not folder.is_dir():
        raise PostsFolderError(
            f"posts folder not found: {folder}. --posts-dir must be the posts/ directory that contains "
            f"'{ROUNDUP_DIRNAME}/' and '{NEW_MODULES_DIRNAME}/'")
    return folder
