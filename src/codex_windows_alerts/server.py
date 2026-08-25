import asyncio
import json
import re
from asyncio import StreamReader, StreamWriter
from logging import getLogger
from pathlib import Path

import aiofiles
import win11toast

from models import (
    PermissionRequestCommandInput,
    PreToolUseCommandInput,
    StopCommandInput,
)

log = getLogger(__name__)

# A random port which doesn't collide with this list:
# https://en.wikipedia.org/wiki/List_of_TCP_and_UDP_port_numbers
PORT = 30842


async def handle_echo(reader: StreamReader, writer: StreamWriter):
    try:
        data = await reader.read(-1)
        addr = writer.get_extra_info("peername")
    finally:
        writer.close()
        await writer.wait_closed()

    message = data.decode()

    log.info(
        f"Received message from {addr!r}: "
        + (
            message
            if len(message) < 100
            else f"{message[:100]} ... ({len(message) - 100} more characters)"
        )
    )

    payload: (
        PermissionRequestCommandInput | StopCommandInput | PreToolUseCommandInput
    ) = json.loads(message)

    subject = ""
    body = payload["hook_event_name"]
    match payload["hook_event_name"]:
        case "PreToolUse":
            subject = "User input"
            questions_count = len(payload["tool_input"]["questions"])
            body = f"Codex is asking {questions_count} question{'s' if questions_count > 1 else ''}."
        case "PermissionRequest":
            subject = "Permission request"
            body = f"Codex is trying to use '{payload['tool_name']}'."

        case "Stop":
            subject = "Finished"
            body = "Codex finished working."
    title = "Codex" + ("" if subject == "" else f": {subject}")
    await win11toast.toast_async(title=title, body=body)


async def run_server(stop_event: asyncio.Event | None = None):
    wslconfig_path = Path(r"~/.wslconfig").expanduser().resolve()
    async with aiofiles.open(wslconfig_path, "r") as f:
        wslconfig = await f.read()
        re_match = re.search(r"(?mu)networkingMode\s*=\s*mirrored", wslconfig)
        if re_match is None:
            raise RuntimeError("WSL networking mode must be set to mirrored")

    # TODO: handle multiple application instances raising this error:
    # OSError: [Errno 10048] error while attempting to bind on address
    # ('127.0.0.1', 12345): [winerror 10048] only one usage of each socket
    # address (protocol/network address/port) is normally permitted
    server = await asyncio.start_server(handle_echo, "127.0.0.1", PORT)
    addrs = ", ".join(str(sock.getsockname()) for sock in server.sockets)
    log.info(f"Serving on {addrs}")

    async with server:
        if stop_event is None:
            await server.start_serving()
            return

        serve_task = asyncio.create_task(server.serve_forever())

        log.debug("awaiting for stop event")
        await stop_event.wait()
        log.debug("stop event set to true, trying to cancel serve_task")
        serve_task.cancel()
        log.debug("cancel request successful, proceeding to awaiting serve_task")
        try:
            await serve_task
        except asyncio.CancelledError:
            pass
        log.debug("serve_task awaited successfully")


def main():
    asyncio.run(run_server())
