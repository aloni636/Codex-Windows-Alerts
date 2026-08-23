# visit: https://github.com/openai/codex/tree/main/codex-rs/hooks/schema/generated
$schemas = @(
    "permission-request.command.input.schema.json"
    "stop.command.input.schema.json"
    "pre-tool-use.command.input.schema.json"
)

$baseUrl = "https://raw.githubusercontent.com/openai/codex/refs/heads/main/codex-rs/hooks/schema/generated"

foreach ($schema in $schemas) {
    curl --output-dir $env:TEMP -O "$baseUrl/$schema"

    $module = ((
        $schema -replace '\.schema\.json$', ''
    ) -replace '[.-]', '_') + '.py'

    uv run datamodel-codegen `
        --input "$env:TEMP/$schema" `
        --input-file-type jsonschema `
        --output "src/models/$module" `
        --output-model-type typing.TypedDict `
        --formatters ruff-format
    
    rm $env:TEMP/$schema
}