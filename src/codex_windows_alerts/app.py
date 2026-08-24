import asyncio
import sys
import threading
import time
from logging import getLogger
from pathlib import Path

import pystray
import win11toast
from PIL import Image

from codex_windows_alerts.hooks import Platform, install_hooks
from codex_windows_alerts.server import PORT, run_server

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
        self.status_bar = ""

        app_icon_path = App.resolve_icon_path()
        log.info(f"Application icon is set to: {app_icon_path!r}")
        self.icon = pystray.Icon(
            "codex-windows-alerts",
            Image.open(app_icon_path),
            "Codex Alerts",
            pystray.Menu(
                pystray.MenuItem(lambda _: self.status_bar, action=None, enabled=False),
                pystray.MenuItem(
                    "Install hooks: WSL",
                    action=lambda: self._install_hooks("WSL"),
                ),
                pystray.MenuItem(
                    "Install hooks: Windows",
                    action=lambda: self._install_hooks("Windows"),
                ),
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

    def _install_hooks(self, platform: Platform):
        try:
            path, is_modified, username = install_hooks(platform)
            body = f"Hooks already installed for {username} in {platform}."
            # print is the default of on_click and is a no-op placeholder
            on_click = print
            if is_modified:
                log.info(f"Installed hooks for {platform}")
                body = (
                    f"Installed hooks successfully for user {username} in {platform};"
                    "\nmake sure to approve them in Codex settings."
                )
                on_click = path.as_uri()
            log.info(
                f"Installed hooks for {platform}"
                + ("" if is_modified else "; config unchanged")
            )
            win11toast.notify(
                title="Codex: Hooks",
                body=body,
                on_click=on_click,
            )
        except Exception:
            log.exception(f"Failed to install hooks for platform {platform}")
            win11toast.notify(
                title="Codex: Hooks",
                body=f"Failed to install hooks for {platform}",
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
            self.icon.title = "Codex Alerts: Mute"
            self.status_bar = f"Released port {PORT}"
        else:
            log.info("Starting up server")
            self.loop.call_soon_threadsafe(self.stop_event.clear)
            self.asyncio_thread = threading.Thread(
                target=self.asyncio_thread_callable,
                name="asyncio_thread_callable",
                daemon=True,
            )
            self.asyncio_thread.start()
            self.icon.title = "Codex Alerts: Listening"
            self.status_bar = f"Attached to port {PORT}"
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
