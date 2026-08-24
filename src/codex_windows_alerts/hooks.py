import copy
import getpass
import json
import os
import subprocess
import typing
from pathlib import Path
from typing import Literal, Never

# TODO: Use codex-rs/core/config.schema.json with TOML config
from codex_windows_alerts.server import PORT
from models import CodexHooksConfiguration

type Platform = Literal["WSL", "Windows"]


def assert_never(arg: Never) -> Never:
    raise AssertionError("Expected code to be unreachable")


def generate_codex_config(platform: Platform) -> CodexHooksConfiguration:
    match platform:
        case "Windows":
            command = (
                r"""powershell.exe -NoProfile -NonInteractive -Command '$data=[Console]::In.ReadToEnd(); """
                r"""$client=[Net.Sockets.TcpClient]::new(); """
                r"""try { $connect=$client.ConnectAsync("127.0.0.1",__PORT__); """
                r"""if (-not $connect.Wait(2000)) { throw "Connection timed out" }; """
                r"""$bytes=[Text.Encoding]::UTF8.GetBytes($data); """
                r"""$stream=$client.GetStream(); """
                r"""$stream.Write($bytes,0,$bytes.Length); """
                r"""$client.Client.Shutdown([Net.Sockets.SocketShutdown]::Send) } finally { $client.Dispose() }'"""
            ).replace("__PORT__", str(PORT))
        case "WSL":
            command = rf"nc -N -w 2 127.0.0.1 {PORT}"
        case _:
            assert_never(platform)
    return {
        "hooks": {
            "PermissionRequest": [
                {
                    "hooks": [
                        {
                            "type": "command",
                            "command": command,
                        }
                    ]
                }
            ],
            "Stop": [{"hooks": [{"type": "command", "command": command}]}],
            "PreToolUse": [
                {
                    "matcher": "request_user_input",
                    "hooks": [
                        {
                            "type": "command",
                            "command": command,
                        }
                    ],
                }
            ],
        }
    }


def merge_codex_hooks(
    existing: CodexHooksConfiguration, desired: CodexHooksConfiguration
) -> CodexHooksConfiguration:
    new = copy.deepcopy(existing)
    for hook, matcher_groups in desired["hooks"].items():
        if hook in new["hooks"]:
            existing_matcher_groups = new["hooks"][hook]  # type: ignore
            if not matcher_groups[0] in existing_matcher_groups:
                existing_matcher_groups.append(matcher_groups[0])
        else:
            new["hooks"][hook] = matcher_groups
    return new


class InstallHooksResult(typing.NamedTuple):
    config_path: Path
    is_modified: bool
    username: str


def install_hooks(platform: Platform) -> InstallHooksResult:
    if platform == "WSL":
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
    elif platform == "Windows":
        codex_config_path = Path(r"~\.codex\hooks.json").expanduser().resolve()
        username = getpass.getuser()
    else:
        assert_never(platform)

    if not codex_config_path.parent.exists():
        raise FileNotFoundError("Codex directory must exist")

    # Create new codex config or patch the existing one
    desired_codex_config = generate_codex_config(platform)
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


def main():
    """Generate hooks for ~/.codex/hooks.json; make sure to approve them in codex UI or TUI."""
    command = r"nc -N -w 2 127.0.0.1 8888"
    json_dump = json.dumps(
        {
            "description": "Optional lifecycle hooks for this workspace.",
            "hooks": {
                "PermissionRequest": [
                    {
                        "hooks": [
                            {
                                "type": "command",
                                "command": command,
                            }
                        ]
                    }
                ],
                "Stop": [{"hooks": [{"type": "command", "command": command}]}],
                "PreToolUse": [
                    {
                        "matcher": "request_user_input",
                        "hooks": [
                            {
                                "type": "command",
                                "command": command,
                            }
                        ],
                    }
                ],
            },
        },
        indent=2,
    )
    with open("./hooks.json", "w") as f:
        f.write(json_dump)
