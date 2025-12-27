# Bazel Dependency Scan Report

Scanned 1 file(s)

- Total dependencies found: 2
- Dependencies needing updates: 0


## WORKSPACE
**Path:** `c:\DEV\SOURCES\metadata\WORKSPACE`

| Dependency | Current | Latest | Status | Line |
|------------|---------|--------|--------|------|
| bazel_skylib | 1.7.1 | 1.7.1 | ✅ Up to date | 5 |
| protobuf | 33.2 | 33.2 | ✅ Up to date | 14 |

---

## Example with Updates Needed

Imagine if the WORKSPACE had older versions:

# Bazel Dependency Scan Report

Scanned 1 file(s)

- Total dependencies found: 2
- Dependencies needing updates: 2


## WORKSPACE
**Path:** `/path/to/project/WORKSPACE`

| Dependency | Current | Latest | Status | Line |
|------------|---------|--------|--------|------|
| bazel_skylib | 1.0.2 | 1.7.1 | 🔴 Update Available | 5 |
| protobuf | 4.25.6 | 33.2 | 🔴 Update Available | 14 |

### Recommended Updates for WORKSPACE

#### bazel_skylib (1.0.2 → 1.7.1)

```starlark
http_archive(
    name = "bazel_skylib",
    urls = [
        "https://mirror.bazel.build/github.com/bazelbuild/bazel-skylib/releases/download/1.7.1/bazel-skylib-1.7.1.tar.gz",
        "https://github.com/bazelbuild/bazel-skylib/releases/download/1.7.1/bazel-skylib-1.7.1.tar.gz",
    ],
)
```

#### protobuf (4.25.6 → 33.2)

```starlark
http_archive(
    name = "com_google_protobuf",
    strip_prefix = "protobuf-33.2",
    url = "https://github.com/protocolbuffers/protobuf/archive/v33.2.zip",
)
```

---

## Usage

### Scan Current Directory
```bash
python3 bazel_dep_gen.py --scan .
```

### Scan Specific Project
```bash
python3 bazel_dep_gen.py --scan /path/to/project
```

### Save Report to File
```bash
python3 bazel_dep_gen.py --scan . --output dependency_report.md
```
