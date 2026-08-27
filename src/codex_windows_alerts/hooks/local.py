import getpass
import json
import os
import subprocess
import typing
from pathlib import Path

from codex_windows_alerts.hooks.shared import generate_codex_config, merge_codex_hooks
from codex_windows_alerts.utils import assert_never
from models import CodexHooksConfiguration

from .types import LocalTarget


class InstallHooksResult(typing.NamedTuple):
    config_path: Path
    is_modified: bool
    username: str


def install_local_hooks(target: LocalTarget) -> InstallHooksResult:
    if target == "WSL":
        distro, home, username = subprocess.check_output(
            [
                "wsl.exe",
                "--",
                "sh",
                "-lc",
                r'printf "%s\n%s\n%s" "$WSL_DISTRO_NAME" "$HOME" "$(whoami)"',
            ],
            text=True,
        ).splitlines()
        codex_config_path = Path(
            rf"\\wsl.localhost\{distro}{home.replace('/', '\\')}\.codex\hooks.json"
        )
    elif target == "Windows":
        codex_config_path = Path(r"~\.codex\hooks.json").expanduser().resolve()
        username = getpass.getuser()
    else:
        assert_never(target)

    if not codex_config_path.parent.exists():
        raise FileNotFoundError("Codex directory must exist")

    # Create new codex config or patch the existing one
    desired_codex_config = generate_codex_config(target)
    new_codex_config = desired_codex_config
    is_config_modified = True
    if codex_config_path.exists():
        with open(codex_config_path, "r") as f:
            existing_codex_config: CodexHooksConfiguration = json.load(f)
        new_codex_config: CodexHooksConfiguration = merge_codex_hooks(
            existing_codex_config, desired_codex_config
        )
        is_config_modified = new_codex_config != existing_codex_config

    # Write the new codex config atomically
    tmp_codex_config = codex_config_path.with_name("hooks.json.tmp")
    try:
        with open(tmp_codex_config, "w") as f:
            json.dump(new_codex_config, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        tmp_codex_config.replace(codex_config_path)
        return InstallHooksResult(codex_config_path, is_config_modified, username)
    finally:
        tmp_codex_config.unlink(missing_ok=True)
