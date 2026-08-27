# visit: https://github.com/openai/codex/tree/main/codex-rs/hooks/schema/generated
$hooksUrl = "https://raw.githubusercontent.com/openai/codex/refs/heads/main/codex-rs/hooks/schema/generated"
$schemas = [ordered]@{
    'permission_request_command_input.py' = "${hooksUrl}/permission-request.command.input.schema.json"
    'stop_command_input.py'               = "${hooksUrl}/stop.command.input.schema.json"
    'pre_tool_use_command_input.py'       = "${hooksUrl}/pre-tool-use.command.input.schema.json"
    'codex_hooks.py'                      = "https://gist.githubusercontent.com/Nick2bad4u/5e292b76df83830b0a2192cb2f22d470/raw/7a52ff6da9539f70206b3947fc1bb54359c878b7/codex-hooks.schema.json"
    'dev_container_base.py'                = "https://raw.githubusercontent.com/devcontainers/spec/refs/heads/main/schemas/devContainer.base.schema.json"
}

foreach ($module in $schemas.Keys) {
    $schemaUrl = $schemas[$module]
    $schemaName = Split-Path $schemaUrl -Leaf
    curl --output-dir $env:TEMP -O $schemaUrl

    uv run datamodel-codegen `
        --input "$env:TEMP/$schemaName" `
        --input-file-type jsonschema `
        --output "src/models/$module" `
        --output-model-type typing.TypedDict `
        --formatters ruff-format
    
    Remove-Item $env:TEMP/$schemaName
}