#!/bin/bash
# Comprehensive Line Ending Scanner and Fixer
# Scans all .sh files in the project and reports/fixes line ending issues

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo "========================================="
echo "Shell Script Line Ending Scanner"
echo "========================================="
echo ""

# Arrays to store results
declare -a files_with_crlf=()
declare -a files_with_lf=()
declare -a fixed_files=()

# Function to check if file has CRLF line endings
has_crlf() {
    local file="$1"
    if file "$file" | grep -q "CRLF"; then
        return 0
    elif grep -q $'\r' "$file" 2>/dev/null; then
        return 0
    else
        return 1
    fi
}

# Function to fix line endings
fix_line_endings() {
    local file="$1"
    sed -i 's/\r$//' "$file"
    return $?
}

# Find all .sh files in the project
echo "Scanning for shell scripts..."
mapfile -t shell_files < <(find . -name "*.sh" -type f ! -path "*/\.*" ! -path "*/bazel-*" 2>/dev/null)

if [ ${#shell_files[@]} -eq 0 ]; then
    echo "No shell scripts found in the project."
    exit 0
fi

echo "Found ${#shell_files[@]} shell script(s)"
echo ""

# Scan all files
for file in "${shell_files[@]}"; do
    if has_crlf "$file"; then
        files_with_crlf+=("$file")
    else
        files_with_lf+=("$file")
    fi
done

# Display results in table format
echo "========================================="
echo "SCAN RESULTS"
echo "========================================="
echo ""

# Table header
printf "%-60s %-15s %-10s\n" "FILE PATH" "STATUS" "ACTION"
printf "%-60s %-15s %-10s\n" "$(printf '%.0s-' {1..60})" "$(printf '%.0s-' {1..15})" "$(printf '%.0s-' {1..10})"

# Files with correct line endings (LF)
for file in "${files_with_lf[@]}"; do
    printf "%-60s ${GREEN}%-15s${NC} %-10s\n" "$file" "OK (LF)" "None"
done

# Files with Windows line endings (CRLF)
for file in "${files_with_crlf[@]}"; do
    printf "%-60s ${RED}%-15s${NC} %-10s\n" "$file" "CRLF" "Will fix"
done

echo ""
echo "========================================="
echo "SUMMARY"
echo "========================================="
echo "Total files scanned: ${#shell_files[@]}"
echo -e "${GREEN}Files with correct line endings (LF): ${#files_with_lf[@]}${NC}"
echo -e "${RED}Files with Windows line endings (CRLF): ${#files_with_crlf[@]}${NC}"
echo ""

# Fix files if needed
if [ ${#files_with_crlf[@]} -gt 0 ]; then
    echo "========================================="
    echo "FIXING LINE ENDINGS"
    echo "========================================="
    echo ""
    
    for file in "${files_with_crlf[@]}"; do
        echo -n "Fixing $file ... "
        if fix_line_endings "$file"; then
            fixed_files+=("$file")
            echo -e "${GREEN}OK${NC}"
        else
            echo -e "${RED}FAILED${NC}"
        fi
    done
    
    echo ""
    echo "========================================="
    echo "FIX SUMMARY"
    echo "========================================="
    echo -e "${GREEN}Successfully fixed: ${#fixed_files[@]} file(s)${NC}"
    
    if [ ${#fixed_files[@]} -ne ${#files_with_crlf[@]} ]; then
        failed=$((${#files_with_crlf[@]} - ${#fixed_files[@]}))
        echo -e "${RED}Failed to fix: $failed file(s)${NC}"
    fi
else
    echo -e "${GREEN}All shell scripts have correct line endings!${NC}"
fi

echo ""

# Also check and fix Bazel-generated files
echo "========================================="
echo "CHECKING BAZEL-GENERATED FILES"
echo "========================================="
echo ""

bazel_files_fixed=0
if [ -f "bazel-bin/tensorflow_metadata/move_generated_files" ]; then
    echo -n "Checking bazel-bin/tensorflow_metadata/move_generated_files ... "
    if has_crlf "bazel-bin/tensorflow_metadata/move_generated_files"; then
        fix_line_endings "bazel-bin/tensorflow_metadata/move_generated_files"
        echo -e "${YELLOW}Fixed${NC}"
        ((bazel_files_fixed++))
    else
        echo -e "${GREEN}OK${NC}"
    fi
fi

# Check bazel-out directory
if [ -d "bazel-out" ]; then
    while IFS= read -r -d '' file; do
        if has_crlf "$file"; then
            echo -n "Fixing $file ... "
            fix_line_endings "$file"
            echo -e "${YELLOW}Fixed${NC}"
            ((bazel_files_fixed++))
        fi
    done < <(find bazel-out -name "move_generated_files" -type f -print0 2>/dev/null)
fi

if [ $bazel_files_fixed -eq 0 ]; then
    echo -e "${GREEN}No Bazel-generated files needed fixing${NC}"
else
    echo -e "${YELLOW}Fixed $bazel_files_fixed Bazel-generated file(s)${NC}"
fi

echo ""
echo "========================================="
echo "COMPLETE"
echo "========================================="
echo ""
echo "All line ending issues have been resolved!"
echo "You can now run: python3 setup.py bdist_wheel"
