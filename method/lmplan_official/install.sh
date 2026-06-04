#!/bin/bash

# Show commands
set -x
# Exit on the first error
set -e

# Build with all threads
export MAKEFLAGS="-j$(nproc)"

# Install dependencies
pip install -r requirements.txt

# Install the package from sources
mkdir -p _numplan
pip install . -v

# Make sure required tools are installed
pip install pybind11-stubgen

# Generate stubs
rm -rf _numplan/*.pyi
pybind11-stubgen _numplan -o .
