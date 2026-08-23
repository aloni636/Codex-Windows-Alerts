import json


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
