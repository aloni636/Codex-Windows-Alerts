import copy

from codex_windows_alerts.server import PORT
from codex_windows_alerts.utils import assert_never

# TODO: Use codex-rs/core/config.schema.json with TOML config
from models import CodexHooksConfiguration

from .types import Target


def generate_codex_config(
    target: Target,
) -> CodexHooksConfiguration:
    match target:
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
        # TODO: Detect capability and raise if command isn't available
        case "WSL":
            command = rf"timeout 2 bash -c 'cat >/dev/tcp/127.0.0.1/{PORT}'"
        case "Devcontainer":
            # https://docs.docker.com/desktop/features/networking/networking-how-tos/
            command = rf"timeout 2 bash -c 'cat >/dev/tcp/host.docker.internal/{PORT}'"
        case _:
            assert_never(target)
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
