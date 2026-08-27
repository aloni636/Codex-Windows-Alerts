from codex_windows_alerts.hooks.shared import generate_codex_config, merge_codex_hooks
from models.codex_hooks import CodexHooksConfiguration

DESIRED_CODEX_CONFIG = generate_codex_config("WSL")


def make_config() -> CodexHooksConfiguration:
    return {
        "description": "Existing user configuration that must be preserved.",
        "hooks": {
            # Existing desired event with a different group: the desired group should be
            # appended without changing this group or either of its command hooks.
            "PermissionRequest": [
                {
                    "hooks": [
                        {"type": "command", "command": "existing-permission-hook"},
                        {"type": "command", "command": "another-permission-hook"},
                    ]
                }
            ],
            # Exact desired group: it should be recognized and not added a second time.
            "PreToolUse": [DESIRED_CODEX_CONFIG["hooks"]["PreToolUse"][0]],  # type: ignore
            # Unrelated event: it should survive the merge unchanged.
            "SessionStart": [
                {
                    "matcher": "startup",
                    "hooks": [{"type": "command", "command": "existing-session-hook"}],
                }
            ],
            # Stop is intentionally omitted: the desired Stop event should be added.
        },
    }


def test_config_merge():
    existing = make_config()

    first = merge_codex_hooks(existing, DESIRED_CODEX_CONFIG)
    second = merge_codex_hooks(first, DESIRED_CODEX_CONFIG)

    assert first["description"] == existing["description"]  # type: ignore
    assert first["hooks"]["PermissionRequest"] == [  # type: ignore
        *existing["hooks"]["PermissionRequest"],  # type: ignore
        *DESIRED_CODEX_CONFIG["hooks"]["PermissionRequest"],  # type: ignore
    ]
    assert (
        first["hooks"]["PreToolUse"]  # type: ignore
        == existing["hooks"]["PreToolUse"]  # type: ignore
    )
    assert (
        first["hooks"]["SessionStart"]  # type: ignore
        == existing["hooks"]["SessionStart"]  # type: ignore
    )
    assert (
        first["hooks"]["Stop"]  # type: ignore
        == DESIRED_CODEX_CONFIG["hooks"]["Stop"]  # type: ignore
    )
    assert existing == make_config()
    assert second == first


# TODO: Test file swapping
