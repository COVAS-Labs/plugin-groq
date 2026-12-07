# Delete dist if it already exists
if (Test-Path "dist") {
    Remove-Item -Recurse -Force "dist"
}

# Create dist
New-Item "dist" -ItemType Directory

# The plugin only uses libraries bundled with COVAS:NEXT (openai, httpx, numpy), so no deps folder is needed.
$artifacts = "cn-plugin-groq.py", "groq_helpers.py", "manifest.json", "__init__.py"

$compress = @{
LiteralPath = $artifacts
CompressionLevel = "Fastest"
DestinationPath = "dist\cn-plugin-groqPlugin.zip"
}
Compress-Archive @compress
