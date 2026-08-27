from typing import Literal

type LocalTarget = Literal["Windows", "WSL"]
type DevcontainerTarget = Literal["Devcontainer"]
type Target = LocalTarget | DevcontainerTarget
