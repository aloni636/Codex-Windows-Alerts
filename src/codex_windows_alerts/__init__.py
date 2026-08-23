import logging

from codex_windows_alerts.app import App

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


def main():
    app = App()
    app.run()

if __name__ == "__main__":
    main()
