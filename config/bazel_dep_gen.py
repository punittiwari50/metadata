#!/usr/bin/env python3
"""
Universal Bazel Dependency Generator

Scans any Bazel project and generates updated http_archive configurations
for dependencies hosted on GitHub.

Usage:
    python3 bazel_dep_gen.py --scan /path/to/project
    python3 bazel_dep_gen.py --scan . --output report.md
    python3 bazel_dep_gen.py --generate github.com/org/repo --version 1.0.0
"""

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def parse_github_url(url: str) -> Optional[Tuple[str, str]]:
    """Extract org/repo from GitHub URL."""
    patterns = [
        r'github\.com/([^/]+/[^/]+)',
        r'githubusercontent\.com/([^/]+/[^/]+)',
    ]
    for pattern in patterns:
        if match := re.search(pattern, url):
            repo = match.group(1).rstrip('.git').rstrip('/')
            # Remove version/tag/archive parts
            repo = re.sub(r'/(releases|archive|download)/.*', '', repo)
            return tuple(repo.split('/', 1))
    return None


def get_latest_release(org: str, repo: str) -> Optional[str]:
    """Fetch latest release version from GitHub API."""
    try:
        url = f"https://api.github.com/repos/{org}/{repo}/releases/latest"
        with urllib.request.urlopen(url) as response:
            data = json.loads(response.read().decode())
            return data.get("tag_name", "").lstrip("v")
    except Exception as e:
        print(f"Error fetching latest release for {org}/{repo}: {e}", file=sys.stderr)
        return None


def calculate_sha256(url: str) -> Optional[str]:
    """Download file and calculate SHA256 checksum."""
    try:
        print(f"Calculating checksum for {url.split('/')[-1]}...", file=sys.stderr)
        with urllib.request.urlopen(url) as response:
            return hashlib.sha256(response.read()).hexdigest()
    except Exception as e:
        print(f"Error calculating checksum: {e}", file=sys.stderr)
        return None


def check_url_exists(url: str) -> bool:
    """Check if URL is accessible (not 404)."""
    try:
        req = urllib.request.Request(url, method='HEAD')
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status == 200
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        return None  # Other error, uncertain
    except Exception:
        return None  # Network error, uncertain


def get_all_releases(org: str, repo: str) -> List[str]:
    """Fetch all release versions from GitHub API."""
    try:
        url = f"https://api.github.com/repos/{org}/{repo}/releases"
        with urllib.request.urlopen(url) as response:
            data = json.loads(response.read().decode())
            return [r.get("tag_name", "").lstrip("v") for r in data if r.get("tag_name")]
    except Exception as e:
        print(f"Error fetching releases for {org}/{repo}: {e}", file=sys.stderr)
        return []


def find_working_version(org: str, repo: str, current_version: str, url_template: str) -> Optional[str]:
    """Find nearest working version if current URL is 404."""
    print(f"Finding working version for {org}/{repo}...", file=sys.stderr)
    
    # Get all releases
    releases = get_all_releases(org, repo)
    if not releases:
        return None
    
    # Try current version first
    if current_version in releases:
        test_url = url_template.replace(current_version, current_version)
        if check_url_exists(test_url):
            return current_version
    
    # Try newer versions (prefer same or newer)
    try:
        current_parts = [int(x) for x in current_version.split('.')]
    except:
        current_parts = None
    
    # Sort releases by version (newest first)
    def version_key(v):
        try:
            return tuple(int(x) for x in v.split('.'))
        except:
            return (0,)
    
    sorted_releases = sorted(releases, key=version_key, reverse=True)
    
    # Try versions >= current version first
    for version in sorted_releases:
        try:
            version_parts = [int(x) for x in version.split('.')]
            if current_parts and version_parts < current_parts:
                continue  # Skip older versions in first pass
        except:
            continue
        
        test_url = url_template.replace(current_version, version)
        if check_url_exists(test_url):
            return version
    
    # If no newer version works, try same version
    for version in sorted_releases:
        if version == current_version:
            test_url = url_template.replace(current_version, version)
            if check_url_exists(test_url):
                return version
    
    return None


def generate_http_archive_from_url(
    name: str, 
    url: str, 
    version: Optional[str] = None,
    with_checksum: bool = True
) -> Optional[str]:
    """Generate http_archive from a GitHub URL."""
    
    # Parse GitHub repo
    parsed = parse_github_url(url)
    if not parsed:
        print(f"Error: Not a valid GitHub URL: {url}", file=sys.stderr)
        return None
    
    org, repo = parsed
    
    # Get version
    if not version:
        print(f"Fetching latest version for {org}/{repo}...", file=sys.stderr)
        version = get_latest_release(org, repo)
        if not version:
            return None
        print(f"Latest version: {version}", file=sys.stderr)
    
    # Try different URL formats and find one that works
    url_formats = [
        f"https://github.com/{org}/{repo}/archive/v{version}.zip",
        f"https://github.com/{org}/{repo}/archive/v{version}.tar.gz",
        f"https://github.com/{org}/{repo}/releases/download/{version}/{repo}-{version}.tar.gz",
        f"https://github.com/{org}/{repo}/releases/download/v{version}/{repo}-{version}.tar.gz",
    ]
    
    new_url = None
    for test_url in url_formats:
        if check_url_exists(test_url):
            new_url = test_url
            print(f"Found working URL: {test_url}", file=sys.stderr)
            break
    
    if not new_url:
        print(f"Warning: Could not find working URL, using default format", file=sys.stderr)
        new_url = url_formats[0]  # Default to archive format
    
    # Detect strip_prefix
    strip_prefix = None
    if '/archive/' in new_url:
        strip_prefix = f"{repo}-{version}"
    
    # Build configuration
    lines = [
        "http_archive(",
        f'    name = "{name}",',
    ]
    
    # Add checksum
    if with_checksum:
        if sha256 := calculate_sha256(new_url):
            lines.append(f'    sha256 = "{sha256}",')
        else:
            print(f"Warning: Checksum calculation failed, omitting sha256", file=sys.stderr)
    
    # Add strip_prefix
    if strip_prefix:
        lines.append(f'    strip_prefix = "{strip_prefix}",')
    
    # Add URL
    lines.append(f'    url = "{new_url}",')
    lines.append(")")
    
    return "\n".join(lines)


class DependencyInfo:
    """Detected dependency information."""
    def __init__(self, name: str, url: str, version: Optional[str], file_path: str, line_num: int, full_block: str):
        self.name = name
        self.url = url
        self.version = version
        self.file_path = file_path
        self.line_num = line_num
        self.full_block = full_block
        self.latest_version = None
        self.needs_update = False
        self.org = None
        self.repo = None
        self.existing_sha256 = None
        self.calculated_sha256 = None
        self.checksum_valid = None
        self.url_exists = None  # True/False/None (unknown)
        self.fixed_version = None  # Version that fixes 404
        self.fix_attempted = False
        
        # Parse GitHub info
        if parsed := parse_github_url(url):
            self.org, self.repo = parsed
        
        # Extract existing SHA256 from block
        if match := re.search(r'sha256\s*=\s*"([a-fA-F0-9]{64})"', full_block):
            self.existing_sha256 = match.group(1)


def validate_checksum(dep: DependencyInfo) -> bool:
    """Validate if existing SHA256 checksum is correct."""
    if not dep.existing_sha256:
        return None  # No checksum to validate
    
    if not dep.url:
        return None
    
    # Calculate actual checksum
    print(f"Validating checksum for {dep.name}...", file=sys.stderr)
    calculated = calculate_sha256(dep.url)
    
    if calculated:
        dep.calculated_sha256 = calculated
        dep.checksum_valid = (calculated.lower() == dep.existing_sha256.lower())
        return dep.checksum_valid
    
    return None


def check_and_fix_404(dep: DependencyInfo) -> bool:
    """Check if URL is 404 and attempt to fix by finding working version."""
    dep.fix_attempted = True
    
    # Check if URL exists
    print(f"Checking URL for {dep.name}...", file=sys.stderr)
    dep.url_exists = check_url_exists(dep.url)
    
    if dep.url_exists is False:  # Confirmed 404
        print(f"404 detected for {dep.name}, attempting to fix...", file=sys.stderr)
        
        if dep.org and dep.repo and dep.version:
            # Try to find working version
            working_version = find_working_version(dep.org, dep.repo, dep.version, dep.url)
            
            if working_version and working_version != dep.version:
                dep.fixed_version = working_version
                print(f"Found working version: {working_version}", file=sys.stderr)
                return True
            elif working_version == dep.version:
                # Same version works, might be temporary issue
                dep.url_exists = True
                return True
        
        print(f"Could not find working version for {dep.name}", file=sys.stderr)
        return False
    
    return dep.url_exists is True


def detect_workspace_deps(file_path: str) -> List[DependencyInfo]:
    """Detect all http_archive dependencies in WORKSPACE file."""
    deps = []
    
    try:
        with open(file_path) as f:
            content = f.read()
            lines = content.split('\n')
        
        i = 0
        while i < len(lines):
            if re.search(r'http_archive\s*\(', lines[i]):
                start_line = i
                name = url = version = None
                block_lines = []
                
                # Collect entire http_archive block
                depth = 0
                for j in range(i, len(lines)):
                    line = lines[j]
                    block_lines.append(line)
                    
                    depth += line.count('(') - line.count(')')
                    
                    # Extract name
                    if m := re.search(r'name\s*=\s*"([^"]+)"', line):
                        name = m.group(1)
                    
                    # Extract URL (from url or urls field)
                    if m := re.search(r'url[s]?\s*=\s*["\[]([^"\]]+)', line):
                        url = m.group(1).strip('"').strip("'")
                    
                    # Extract version from URL
                    if url and (m := re.search(r'/(?:v)?(\d+\.\d+(?:\.\d+)?)', url)):
                        version = m.group(1)
                    
                    if depth == 0:
                        break
                
                if name and url and 'github.com' in url:
                    full_block = '\n'.join(block_lines)
                    deps.append(DependencyInfo(name, url, version, file_path, start_line + 1, full_block))
                
                i = j + 1
            else:
                i += 1
    
    except Exception as e:
        print(f"Error reading {file_path}: {e}", file=sys.stderr)
    
    return deps


def scan_project(path: str) -> Dict[str, List[DependencyInfo]]:
    """Scan Bazel project for dependencies."""
    path = Path(path).resolve()
    results = {}
    
    # Check WORKSPACE files
    for ws in ['WORKSPACE', 'WORKSPACE.bazel']:
        ws_path = path / ws
        if ws_path.exists():
            if deps := detect_workspace_deps(str(ws_path)):
                results[str(ws_path)] = deps
            break
    
    return results


def check_updates(deps: List[DependencyInfo]) -> None:
    """Check for available updates."""
    for dep in deps:
        if dep.org and dep.repo:
            if latest := get_latest_release(dep.org, dep.repo):
                dep.latest_version = latest
                dep.needs_update = dep.version and dep.version != latest


def generate_report(results: Dict[str, List[DependencyInfo]], validate_checksums: bool = False, check_404: bool = False) -> str:
    """Generate markdown scan report."""
    lines = [
        "# Bazel Dependency Scan Report\n",
        f"Scanned {len(results)} file(s)\n",
    ]
    
    total = sum(len(deps) for deps in results.values())
    updates = sum(1 for deps in results.values() for d in deps if d.needs_update)
    
    summary_lines = [f"- Total dependencies: {total}", f"- Updates available: {updates}"]
    
    if validate_checksums:
        invalid_checksums = sum(1 for deps in results.values() for d in deps if d.checksum_valid is False)
        summary_lines.append(f"- Invalid checksums: {invalid_checksums}")
    
    if check_404:
        not_found = sum(1 for deps in results.values() for d in deps if d.url_exists is False)
        fixed = sum(1 for deps in results.values() for d in deps if d.fixed_version)
        unfixable = sum(1 for deps in results.values() for d in deps if d.url_exists is False and not d.fixed_version)
        summary_lines.extend([
            f"- 404 errors found: {not_found}",
            f"- Auto-fixed: {fixed}",
            f"- Unfixable: {unfixable}",
        ])
    
    lines.extend(summary_lines)
    lines.append("\n")
    
    for file_path, deps in results.items():
        lines.extend([
            f"\n## {os.path.basename(file_path)}",
            f"**Path:** `{file_path}`\n",
        ])
        
        # Table header
        header_cols = ["Name", "Repository", "Current", "Latest"]
        if check_404:
            header_cols.append("URL Status")
        if validate_checksums:
            header_cols.append("Checksum")
        header_cols.extend(["Status", "Line"])
        
        lines.append("| " + " | ".join(header_cols) + " |")
        lines.append("|" + "|".join(["------"] * len(header_cols)) + "|")
        
        for dep in deps:
            status = "🔴 Update" if dep.needs_update else "✅ OK"
            repo_name = f"{dep.org}/{dep.repo}" if dep.org else "Unknown"
            
            row = [
                dep.name,
                repo_name,
                dep.version or 'Unknown',
                dep.latest_version or '...',
            ]
            
            if check_404:
                if dep.fixed_version:
                    url_status = f"🔧 Fixed ({dep.fixed_version})"
                elif dep.url_exists is False:
                    url_status = "❌ 404"
                elif dep.url_exists is True:
                    url_status = "✅ OK"
                else:
                    url_status = "⚠️ Unknown"
                row.append(url_status)
            
            if validate_checksums:
                checksum_status = "❌ Invalid" if dep.checksum_valid is False else (
                    "✅ Valid" if dep.checksum_valid else "⚠️ None"
                )
                row.append(checksum_status)
            
            row.extend([status, str(dep.line_num)])
            lines.append("| " + " | ".join(row) + " |")
        
        # Add 404 fixes section
        if check_404:
            fixed_deps = [d for d in deps if d.fixed_version]
            if fixed_deps:
                lines.append(f"\n### 🔧 Auto-Fixed 404 Errors\n")
                for dep in fixed_deps:
                    lines.extend([
                        f"#### {dep.name}\n",
                        f"- **Original version**: {dep.version}",
                        f"- **Fixed version**: {dep.fixed_version}",
                        f"- **Original URL**: {dep.url}\n",
                        "```starlark",
                        generate_http_archive_from_url(
                            dep.name, dep.url, dep.fixed_version, with_checksum=False
                        ) or "",
                        "```\n",
                    ])
            
            unfixable = [d for d in deps if d.url_exists is False and not d.fixed_version]
            if unfixable:
                lines.append(f"\n### ❌ Unfixable 404 Errors\n")
                for dep in unfixable:
                    lines.extend([
                        f"#### {dep.name}\n",
                        f"- **Version**: {dep.version}",
                        f"- **URL**: {dep.url}",
                        f"- **Issue**: No working version found\n",
                    ])
        
        # Add checksum issues
        if validate_checksums:
            invalid = [d for d in deps if d.checksum_valid is False]
            if invalid:
                lines.append(f"\n### ⚠️ Checksum Issues\n")
                for dep in invalid:
                    lines.extend([
                        f"#### {dep.name}\n",
                        f"- **Expected**: `{dep.existing_sha256}`",
                        f"- **Calculated**: `{dep.calculated_sha256}`",
                        f"- **URL**: {dep.url}\n",
                    ])
        
        # Add upgrade configs
        if outdated := [d for d in deps if d.needs_update]:
            lines.append(f"\n### Recommended Updates\n")
            for dep in outdated:
                lines.extend([
                    f"#### {dep.name} ({dep.version} → {dep.latest_version})\n",
                    "```starlark",
                    generate_http_archive_from_url(
                        dep.name, dep.url, dep.latest_version, with_checksum=False
                    ) or "",
                    "```\n",
                ])
    
    return "\n".join(lines)
    """Generate markdown scan report."""
    lines = [
        "# Bazel Dependency Scan Report\n",
        f"Scanned {len(results)} file(s)\n",
    ]
    
    total = sum(len(deps) for deps in results.values())
    updates = sum(1 for deps in results.values() for d in deps if d.needs_update)
    
    if validate_checksums:
        invalid_checksums = sum(
            1 for deps in results.values() 
            for d in deps if d.checksum_valid is False
        )
        lines.extend([
            f"- Total dependencies: {total}",
            f"- Updates available: {updates}",
            f"- Invalid checksums: {invalid_checksums}\n",
        ])
    else:
        lines.extend([
            f"- Total dependencies: {total}",
            f"- Updates available: {updates}\n",
        ])
    
    for file_path, deps in results.items():
        lines.extend([
            f"\n## {os.path.basename(file_path)}",
            f"**Path:** `{file_path}`\n",
        ])
        
        # Table header
        if validate_checksums:
            lines.extend([
                "| Name | Repository | Current | Latest | Checksum | Status | Line |",
                "|------|------------|---------|--------|----------|--------|------|",
            ])
        else:
            lines.extend([
                "| Name | Repository | Current | Latest | Status | Line |",
                "|------|------------|---------|--------|--------|------|",
            ])
        
        for dep in deps:
            status = "🔴 Update" if dep.needs_update else "✅ OK"
            repo_name = f"{dep.org}/{dep.repo}" if dep.org else "Unknown"
            
            if validate_checksums:
                checksum_status = "❌ Invalid" if dep.checksum_valid is False else (
                    "✅ Valid" if dep.checksum_valid else "⚠️ None"
                )
                lines.append(
                    f"| {dep.name} | {repo_name} | {dep.version or 'Unknown'} | "
                    f"{dep.latest_version or '...'} | {checksum_status} | {status} | {dep.line_num} |"
                )
            else:
                lines.append(
                    f"| {dep.name} | {repo_name} | {dep.version or 'Unknown'} | "
                    f"{dep.latest_version or '...'} | {status} | {dep.line_num} |"
                )
        
        # Add checksum issues
        if validate_checksums:
            invalid = [d for d in deps if d.checksum_valid is False]
            if invalid:
                lines.append(f"\n### ⚠️ Checksum Issues\n")
                for dep in invalid:
                    lines.extend([
                        f"#### {dep.name}\n",
                        f"- **Expected**: `{dep.existing_sha256}`",
                        f"- **Calculated**: `{dep.calculated_sha256}`",
                        f"- **URL**: {dep.url}\n",
                    ])
        
        # Add upgrade configs
        if outdated := [d for d in deps if d.needs_update]:
            lines.append(f"\n### Recommended Updates\n")
            for dep in outdated:
                lines.extend([
                    f"#### {dep.name} ({dep.version} → {dep.latest_version})\n",
                    "```starlark",
                    generate_http_archive_from_url(
                        dep.name, dep.url, dep.latest_version, with_checksum=False
                    ) or "",
                    "```\n",
                ])
    
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Universal Bazel dependency scanner and generator")
    parser.add_argument("--scan", metavar="PATH", help="Scan project directory")
    parser.add_argument("--output", metavar="FILE", help="Output file for scan report")
    parser.add_argument("--generate", metavar="REPO", help="Generate config for GitHub repo (org/repo)")
    parser.add_argument("--name", help="Archive name for --generate")
    parser.add_argument("--version", help="Specific version")
    parser.add_argument("--no-checksum", action="store_true", help="Skip checksum calculation")
    parser.add_argument("--validate", action="store_true", help="Validate existing SHA256 checksums")
    parser.add_argument("--fix-404", action="store_true", help="Check for 404 errors and attempt to fix")
    
    args = parser.parse_args()
    
    if args.generate:
        # Generate single dependency
        name = args.name or args.generate.split('/')[-1]
        url = f"https://github.com/{args.generate}"
        
        config = generate_http_archive_from_url(
            name, url, args.version, not args.no_checksum
        )
        
        if config:
            print("\n" + "="*60)
            print("Generated Configuration:")
            print("="*60)
            print(config)
            print("="*60)
            return 0
        return 1
    
    if args.scan:
        print(f"Scanning: {args.scan}", file=sys.stderr)
        results = scan_project(args.scan)
        
        if not results:
            print("No dependencies found", file=sys.stderr)
            return 1
        
        print("Checking updates...", file=sys.stderr)
        for deps in results.values():
            check_updates(deps)
        
        # Check and fix 404 errors if requested
        if args.fix_404:
            print("Checking for 404 errors...", file=sys.stderr)
            for deps in results.values():
                for dep in deps:
                    check_and_fix_404(dep)
        
        # Validate checksums if requested
        if args.validate:
            print("Validating checksums...", file=sys.stderr)
            for deps in results.values():
                for dep in deps:
                    validate_checksum(dep)
        
        report = generate_report(results, validate_checksums=args.validate, check_404=args.fix_404)
        
        if args.output:
            Path(args.output).write_text(report)
            print(f"Report: {args.output}")
        else:
            print("\n" + report)
        return 0
    
    parser.print_help()
    return 1
    parser = argparse.ArgumentParser(description="Universal Bazel dependency scanner and generator")
    parser.add_argument("--scan", metavar="PATH", help="Scan project directory")
    parser.add_argument("--output", metavar="FILE", help="Output file for scan report")
    parser.add_argument("--generate", metavar="REPO", help="Generate config for GitHub repo (org/repo)")
    parser.add_argument("--name", help="Archive name for --generate")
    parser.add_argument("--version", help="Specific version")
    parser.add_argument("--no-checksum", action="store_true", help="Skip checksum calculation")
    parser.add_argument("--validate", action="store_true", help="Validate existing SHA256 checksums")
    
    args = parser.parse_args()
    
    if args.generate:
        # Generate single dependency
        name = args.name or args.generate.split('/')[-1]
        url = f"https://github.com/{args.generate}"
        
        config = generate_http_archive_from_url(
            name, url, args.version, not args.no_checksum
        )
        
        if config:
            print("\n" + "="*60)
            print("Generated Configuration:")
            print("="*60)
            print(config)
            print("="*60)
            return 0
        return 1
    
    if args.scan:
        print(f"Scanning: {args.scan}", file=sys.stderr)
        results = scan_project(args.scan)
        
        if not results:
            print("No dependencies found", file=sys.stderr)
            return 1
        
        print("Checking updates...", file=sys.stderr)
        for deps in results.values():
            check_updates(deps)
        
        # Validate checksums if requested
        if args.validate:
            print("Validating checksums...", file=sys.stderr)
            for deps in results.values():
                for dep in deps:
                    validate_checksum(dep)
        
        report = generate_report(results, validate_checksums=args.validate)
        
        if args.output:
            Path(args.output).write_text(report)
            print(f"Report: {args.output}")
        else:
            print("\n" + report)
        return 0
    
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
