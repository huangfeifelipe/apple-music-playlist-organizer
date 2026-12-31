#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/.."
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
export CLANG_MODULE_CACHE_PATH="$out/cache"
xcrun swiftc -target arm64-apple-macos14 -parse-as-library -application-extension -typecheck Shared.swift Player.swift
xcrun swiftc Shared.swift tests/main.swift -o "$out/check"
"$out/check"
