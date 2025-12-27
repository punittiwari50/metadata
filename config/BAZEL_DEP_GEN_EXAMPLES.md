# Bazel Dependency Generator - Example Outputs

## Example 1: Protobuf 33.2

**Command:**
```bash
python bazel_dep_gen.py protobuf --version 33.2
```

**Output:**
```starlark
http_archive(
    name = "com_google_protobuf",
    sha256 = "4bf076375e4b5fc3c8584ef8a458b1b1c0e74ea5afc383bc56aedca4518aad8e",
    strip_prefix = "protobuf-33.2",
    url = "https://github.com/protocolbuffers/protobuf/archive/v33.2.zip",
)
```

## Example 2: Bazel Skylib 1.7.1

**Command:**
```bash
python bazel_dep_gen.py bazel_skylib --version 1.7.1
```

**Output:**
```starlark
http_archive(
    name = "bazel_skylib",
    sha256 = "bc283cdfcd526a52c3201279cda4bc298652efa898b10b4db0837dc51652756f",
    urls = [
        "https://mirror.bazel.build/github.com/bazelbuild/bazel-skylib/releases/download/1.7.1/bazel-skylib-1.7.1.tar.gz",
        "https://github.com/bazelbuild/bazel-skylib/releases/download/1.7.1/bazel-skylib-1.7.1.tar.gz",
    ],
)
```

## Example 3: Rules Java (Latest)

**Command:**
```bash
python bazel_dep_gen.py rules_java
```

**Output:**
```starlark
http_archive(
    name = "rules_java",
    sha256 = "c7bd858a132c7b8febe040a90fa138c2e3e7f0bce47122ac2ad43906036a276c",
    url = "https://github.com/bazelbuild/rules_java/releases/download/8.3.0/rules_java-8.3.0.tar.gz",
)
```

## Example 4: Fast Mode (No Checksum)

**Command:**
```bash
python bazel_dep_gen.py rules_python --no-checksum
```

**Output:**
```starlark
http_archive(
    name = "rules_python",
    url = "https://github.com/bazelbuild/rules_python/releases/download/1.1.0/rules_python-1.1.0.tar.gz",
)
```

## Usage in WORKSPACE

Copy any generated output directly into your `WORKSPACE` file:

```starlark
workspace(name = "my_project")

load("@bazel_tools//tools/build_defs/repo:http.bzl", "http_archive")

# Generated with: python bazel_dep_gen.py protobuf --version 33.2
http_archive(
    name = "com_google_protobuf",
    sha256 = "4bf076375e4b5fc3c8584ef8a458b1b1c0e74ea5afc383bc56aedca4518aad8e",
    strip_prefix = "protobuf-33.2",
    url = "https://github.com/protocolbuffers/protobuf/archive/v33.2.zip",
)

# Generated with: python bazel_dep_gen.py bazel_skylib --version 1.7.1
http_archive(
    name = "bazel_skylib",
    sha256 = "bc283cdfcd526a52c3201279cda4bc298652efa898b10b4db0837dc51652756f",
    urls = [
        "https://mirror.bazel.build/github.com/bazelbuild/bazel-skylib/releases/download/1.7.1/bazel-skylib-1.7.1.tar.gz",
        "https://github.com/bazelbuild/bazel-skylib/releases/download/1.7.1/bazel-skylib-1.7.1.tar.gz",
    ],
)

load("@com_google_protobuf//:protobuf_deps.bzl", "protobuf_deps")
protobuf_deps()
```
