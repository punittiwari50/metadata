#!/bin/bash
# Build script for TensorFlow Metadata wheel package
# This script handles the complete build process including Bazel cache cleanup

set -e  # Exit on error

echo "========================================="
echo "TensorFlow Metadata Wheel Build Script"
echo "========================================="
echo ""

# Check if running on Linux
if [[ "$OSTYPE" != "linux-gnu"* ]]; then
    echo "Warning: This build is optimized for Linux"
fi

# Check for required tools
echo "Checking prerequisites..."
command -v python3 >/dev/null 2>&1 || { echo "Error: python3 is required but not installed."; exit 1; }
command -v bazel >/dev/null 2>&1 || { echo "Error: bazel is required but not installed."; exit 1; }

# Display versions
echo "Python version: $(python3 --version)"
echo "Bazel version: $(bazel --version)"
echo ""

# Clean Bazel cache to ensure fresh build
echo "Cleaning Bazel cache..."
bazel clean --expunge
echo ""

# Ensure source file has correct line endings
echo "Fixing line endings in source files..."
if command -v dos2unix >/dev/null 2>&1; then
    dos2unix tensorflow_metadata/move_generated_files.sh 2>/dev/null || true
else
    # Use sed as fallback
    sed -i 's/\r$//' tensorflow_metadata/move_generated_files.sh 2>/dev/null || true
fi
echo ""

# Build the wheel
echo "Building wheel package..."
python3 setup.py bdist_wheel

# Fix the generated file if it still has Windows line endings
if [ -f "bazel-bin/tensorflow_metadata/move_generated_files" ]; then
    echo "Fixing line endings in generated file..."
    sed -i 's/\r$//' bazel-bin/tensorflow_metadata/move_generated_files
fi
echo ""

# Check if wheel was created
if [ -d "dist" ] && [ "$(ls -A dist/*.whl 2>/dev/null)" ]; then
    echo "========================================="
    echo "Build completed successfully!"
    echo "========================================="
    echo ""
    echo "Wheel file(s) created in dist/:"
    ls -lh dist/*.whl
    echo ""
    echo "To install:"
    echo "  pip install dist/tensorflow_metadata-*.whl"
else
    echo "Error: Wheel file was not created"
    exit 1
fi
