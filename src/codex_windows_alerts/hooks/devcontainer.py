import enum
import json
import subprocess
import typing
from typing import Literal

from codex_windows_alerts.hooks.shared import generate_codex_config, merge_codex_hooks
from models import CodexHooksConfiguration, DevContainerCommon


class Container(typing.TypedDict):
    """Container JSON schema as seen from `docker ps --format '{{json .}}'`"""

    ID: str
    Names: str


class DockerError(enum.IntEnum):
    DOCKER_NOT_AVAILABLE = enum.auto()

    @classmethod
    def from_stderr(cls, stderr: str):
        if "failed to connect to the docker API" in stderr:
            return cls.DOCKER_NOT_AVAILABLE
        raise RuntimeError(f"Unparsable docker error: {stderr}")


def list_running_devcontainers() -> list[Container] | DockerError:
    try:
        running_devcontainers = subprocess.check_output(
            [
                r"docker",
                r"ps",
                r"--no-trunc",
                r"--format",
                r'{ "Names": "{{index .Names}}", "ID": "{{index .ID}}" }',
                r"--filter",
                r"label=devcontainer.local_folder",
            ],
            text=True,
            stderr=subprocess.PIPE,
        ).splitlines()
    except subprocess.CalledProcessError as e:
        return DockerError.from_stderr(e.stderr)
    return [json.loads(devcontainer) for devcontainer in running_devcontainers]


class InstallHooksResult(typing.NamedTuple):
    is_modified: bool
    username: str


# TODO: Implement `method="process"`
def get_remote_user(container_id: str, method: Literal["metadata"] = "metadata") -> str:
    """`remoteUser` is a separate devcontainer entity from `containerUser`.
    While `containerUser` is the default container user,
    `remoteUser` is the user spawning all devcontainer processes.
    Most of the time they are the same, but not always.

    There are two methods to get remote user:
    1. (method="metadata") Parsing devcontainer.metadata JSON with:

       docker inspect --format '{{ index .Config.Labels "devcontainer.metadata" }}' CONTAINER

    [devcontainer.metadata](https://containers.dev/implementors/json_reference/) supports providing
    "an array of json snippets that will be automatically merged with devcontainer.json contents
    (if any) when a container is created"

    2. (method="process") Retrieving `vscode-remote-containers-server` process UID with `ps` or with:
    ```
    for p in /proc/[0-9]*; do
        cmd=$(tr '\0' ' ' < "$p/cmdline" 2>/dev/null) || continue
        echo $cmd
    done
    exit 1
    ```
    """
    devcontainer_metadata: list[DevContainerCommon] = json.loads(
        subprocess.check_output(
            [
                r"docker",
                r"inspect",
                r"--format",
                r'{{ index .Config.Labels "devcontainer.metadata" }}',
                container_id,
            ],
            text=True,
        )
    )
    # get the last "remoteUser" entry if exists
    try:
        remote_user = next(
            (
                item["remoteUser"]
                for item in reversed(devcontainer_metadata)
                if "remoteUser" in item
            ),
        )
    except StopIteration:
        raise KeyError(
            f"remoteUser doesn't exist in devcontainer.metadata for container {container_id}"
        )
    return remote_user


def install_devcontainer_hooks(container_id: str) -> InstallHooksResult:
    remote_user = get_remote_user(container_id)

    # Create new codex config or patch the existing one
    desired_codex_config: CodexHooksConfiguration = generate_codex_config(
        "Devcontainer"
    )
    new_codex_config = desired_codex_config
    is_config_modified = True

    # TODO: Derive $HOME from /etc/passwd into variable using
    #       `get_remote_user_home(remote_user: str)` function
    try:
        existing_codex_config: CodexHooksConfiguration = json.loads(
            subprocess.check_output(
                [
                    r"docker",
                    r"exec",
                    r"--user",
                    remote_user,
                    container_id,
                    r"sh",
                    r"-c",
                    (
                        r"cat "
                        r"$HOME/.codex/hooks.json"
                    ),
                ],
                text=True,
            )
        )
        new_codex_config: CodexHooksConfiguration = merge_codex_hooks(
            existing_codex_config, desired_codex_config
        )
        is_config_modified = new_codex_config != existing_codex_config
    # TODO: Can raise due to other reasons like cat not found, container_id not found etc
    #       Add custom exit codes for each scenario
    except subprocess.CalledProcessError:
        pass
    subprocess.run(
        [
            "docker",
            "exec",
            "-i",  # stream `input` function parameter to STDIN
            "--user",
            remote_user,
            container_id,
            "sh",
            "-c",
            # Write the new codex config atomically with trap based cleanup
            (
                'mkdir -p "$HOME/.codex"; '
                'tmp="$HOME/.codex/hooks.json.tmp.$$"; '
                "trap 'rm -f \"$tmp\"' EXIT; "
                'cat > "$tmp" && '
                'mv "$tmp" "$HOME/.codex/hooks.json"'
            ),
        ],
        input=json.dumps(new_codex_config),
        text=True,
        check=True,
    )
    return InstallHooksResult(is_modified=is_config_modified, username=remote_user)
