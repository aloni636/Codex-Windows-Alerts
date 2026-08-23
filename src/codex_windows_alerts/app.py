import asyncio
import sys
import threading
import time
from logging import getLogger
from pathlib import Path

import pystray
from PIL import Image

from codex_windows_alerts.server import run_server

log = getLogger(__name__)


def is_bundled():
    """See https://pyinstaller.org/en/stable/runtime-information.html#run-time-information"""
    return getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")


class App:
    @staticmethod
    def resolve_icon_path() -> Path:
        if is_bundled():
            # Path(__file__).resolve() parent dir resolves to module name
            # --add-data destination dir must therefore match to the module name
            return Path(__file__).resolve().with_name("codex-color.png")
        return Path("./assets/codex-color.png")

    def __init__(self) -> None:
        self.stop_event: asyncio.Event = asyncio.Event()
        self.loop = asyncio.new_event_loop()
        self.is_server_running: bool = False
        self.is_application_running: bool = False

        app_icon_path = App.resolve_icon_path()
        log.info(f"Application icon is set to: {app_icon_path!r}")
        self.icon = pystray.Icon(
            "codex-windows-alerts",
            Image.open(app_icon_path),
            "Codex Alerts",
            pystray.Menu(
                # TODO: Add Setup hooks: WSL | Setup hooks: Windows
                pystray.MenuItem(
                    "Mute",
                    action=lambda: self.toggle_server(),
                    checked=lambda _: not self.is_server_running,
                ),
                pystray.MenuItem(
                    "Exit",
                    action=lambda: self.stop(),
                ),
            ),
        )

    def toggle_server(self, target_running_state: bool | None = None):
        if (
            target_running_state is not None
            and target_running_state == self.is_server_running
        ):
            log.info(f"Toggling server but state is already {target_running_state!r}")
            return

        if self.is_server_running:
            log.info("Shutting down server")
            self.loop.call_soon_threadsafe(self.stop_event.set)
            self.asyncio_thread.join(timeout=3)
            if self.asyncio_thread.is_alive():
                log.debug("entering server thread timeout block")
                raise TimeoutError("Server thread did not stop")
        else:
            log.info("Starting up server")
            self.loop.call_soon_threadsafe(self.stop_event.clear)
            self.asyncio_thread = threading.Thread(
                target=self.asyncio_thread_callable,
                name="asyncio_thread_callable",
                daemon=True,
            )
            self.asyncio_thread.start()
            # TODO: thread safe message passing for server exceptions

        self.is_server_running = not self.is_server_running
        self.icon.update_menu()
        log.info(
            f"Finished toggle_server with server state set to {self.is_server_running!r}"
        )

    def asyncio_thread_callable(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(run_server(self.stop_event))

    def run(self):
        self.is_application_running = True
        try:
            self.toggle_server(target_running_state=True)
            # run_detached() allows pressing ctrl-c and raising KeyboardInterrupt to exit
            self.icon.run_detached()
            while True:
                time.sleep(0.25)
                if not self.is_application_running:
                    break
        finally:
            self.stop()

    def stop(self):
        log.info("Stopping application")
        self.toggle_server(target_running_state=False)
        self.icon.stop()
        self.is_application_running = False


def main():
    app = App()
    app.run()
