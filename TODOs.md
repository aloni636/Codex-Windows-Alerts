# TODOs

- [ ] Add version data into the application by modifying an existing
  executable metadata using `uv run pyi-grab_version "~\AppData\Local\Programs\Microsoft VS Code\Code.exe"` ([docs](https://pyinstaller.org/en/stable/usage.html#capturing-windows-version-data)).
- [ ] Figure out how to reduce `type: ignore` by using type generation
- [ ] Add identifier to hooks.
- [ ] Add uninstall hooks method under Uninstall Hooks submenu. 
- [ ] Group all Install Hooks inside a submenu. 
- [ ] Hide Install hooks for already installed platforms.
- [ ] Hide Uninstall hook for hooks which are not installed yet.