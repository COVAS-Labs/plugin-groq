#!/bin/bash

# Delete dist if it already exists
if [ -d "dist" ]; then
    rm -rf dist
fi

# Create dist
mkdir dist

# The plugin only uses libraries bundled with COVAS:NEXT (openai, httpx, numpy), so no deps folder is needed.
artifacts=(
    "cn-plugin-groq.py"
    "groq_helpers.py"
    "manifest.json"
    "__init__.py"
)

zip -r -9 "dist/cn-plugin-groq.zip" "${artifacts[@]}"
