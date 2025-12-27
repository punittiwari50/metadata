# Universal Bazel Dependency Generator

A Python utility that scans **any** Bazel project and generates updated `http_archive` configurations for **any** GitHub-based dependency.

## Features

- 🌍 **Universal**: Works with ANY GitHub-based Bazel dependency
- 🔄 **Auto-Detection**: Scans WORKSPACE files and detects all dependencies
- 📊 **Update Checking**: Automatically checks for latest versions
- 🔐 **Checksum Calculation**: Optional SHA256 calculation
- 📝 **Detailed Reports**: Generates comprehensive markdown reports
- ⚡ **No Configuration**: No hardcoded dependencies needed

## How It Works

The tool:
1. Scans your WORKSPACE file for `http_archive` entries
2. Detects GitHub URLs automatically
3. Fetches latest versions from GitHub API
4. Generates updated configurations with new versions
5. Optionally calculates SHA256 checksums

## Installation

No installation required! Just Python 3.6+

```bash
# Make executable
chmod +x bazel_dep_gen.py
```

## Usage

### Scan Any Bazel Project

```bash
# Scan current directory
python3 bazel_dep_gen.py --scan .

# Scan specific project
python3 bazel_dep_gen.py --scan /path/to/project

# Save report to file
python3 bazel_dep_gen.py --scan . --output dependency_report.md
```

### Generate Config for Any GitHub Repo

```bash
# Generate for any GitHub repository
python3 bazel_dep_gen.py --generate protocolbuffers/protobuf --name com_google_protobuf

# Specify version
python3 bazel_dep_gen.py --generate bazelbuild/bazel-skylib --version 1.7.1

# Skip checksum for faster results
python3 bazel_dep_gen.py --generate bazelbuild/rules_java --no-checksum
```

## Scan Mode Output

The scan mode generates a comprehensive markdown report showing:

- **Summary**: Total dependencies found and how many need updates
- **File-by-file breakdown**: Each WORKSPACE/MODULE.bazel file analyzed
- **Dependency table**: Current version, latest version, status, and line number
- **Update recommendations**: Ready-to-use configurations for outdated dependencies

### Example Scan Report

```markdown
# Bazel Dependency Scan Report

Scanned 1 file(s)

- Total dependencies found: 2
- Dependencies needing updates: 1

## WORKSPACE
**Path:** `/path/to/project/WORKSPACE`

| Dependency | Current | Latest | Status | Line |
|------------|---------|--------|--------|------|
| bazel_skylib | 1.0.2 | 1.7.1 | 🔴 Update Available | 5 |
| protobuf | 33.2 | 33.2 | ✅ Up to date | 14 |

### Recommended Updates for WORKSPACE

#### bazel_skylib (1.0.2 → 1.7.1)

\```starlark
http_archive(
    name = "bazel_skylib",
    urls = [
        "https://mirror.bazel.build/github.com/bazelbuild/bazel-skylib/releases/download/1.7.1/bazel-skylib-1.7.1.tar.gz",
        "https://github.com/bazelbuild/bazel-skylib/releases/download/1.7.1/bazel-skylib-1.7.1.tar.gz",
    ],
)
\```
```

## Example Output

```bash
$ python bazel_dep_gen.py protobuf --version 33.2
```

Output:
```starlark
============================================================
Generated Bazel http_archive configuration:
============================================================
http_archive(
    name = "com_google_protobuf",
    sha256 = "4bf076375e4b5fc3c8584ef8a458b1b1c0e74ea5afc383bc56aedca4518aad8e",
    strip_prefix = "protobuf-33.2",
    url = "https://github.com/protocolbuffers/protobuf/archive/v33.2.zip",
)
============================================================
```

## Integration with WORKSPACE

Simply copy the generated output into your `WORKSPACE` file:

```starlark
load("@bazel_tools//tools/build_defs/repo:http.bzl", "http_archive")

# Generated with: python bazel_dep_gen.py protobuf --version 33.2
http_archive(
    name = "com_google_protobuf",
    sha256 = "4bf076375e4b5fc3c8584ef8a458b1b1c0e74ea5afc383bc56aedca4518aad8e",
    strip_prefix = "protobuf-33.2",
    url = "https://github.com/protocolbuffers/protobuf/archive/v33.2.zip",
)
```

## Adding New Dependencies

To add support for a new dependency, edit the `DEPENDENCIES` dictionary in `bazel_dep_gen.py`:

```python
DEPENDENCIES = {
    "your_dep": {
        "repo": "org/repo",
        "archive_name": "your_dep",
        "url_template": "https://github.com/org/repo/archive/v{version}.tar.gz",
        "strip_prefix_template": "repo-{version}",
        "mirror_urls": [],
    },
}
```

## Requirements

- Python 3.6+
- Internet connection (to fetch releases and download archives)

## License

Apache License 2.0
