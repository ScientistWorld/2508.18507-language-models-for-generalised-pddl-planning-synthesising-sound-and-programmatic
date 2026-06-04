# Available at setup time due to pyproject.toml
from glob import glob

from pybind11.setup_helpers import Pybind11Extension, build_ext
from setuptools import setup

# Read version from numplan/__version__.py file
exec(open("numplan/__version__.py").read())

# Debug mode
_DEBUG = False

# Compiler flags
if _DEBUG:
    COMPILER_FLAGS = ["-O2", "-g", "-DDEBUGMODE"]
else:
    COMPILER_FLAGS = ["-O3"]

files = [glob("src/*.cpp"), glob("src/**/*.cpp"), glob("src/**/**/*.cpp")]

ext_module = Pybind11Extension(
    "_numplan",
    # Sort input source files if you glob sources to ensure bit-for-bit
    # reproducible builds (https://github.com/pybind/python_example/pull/53)
    sorted([f for file_group in files for f in file_group]),
    define_macros=[("WLPLAN_VERSION", __version__)],
)
ext_module._add_cflags(COMPILER_FLAGS)

setup(
    name="numplan",
    version=__version__,
    author="Dillon Z. Chen",
    author_email="dillon.chen1@gmail.com",
    description="Lifted Numeric Planning",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    packages=["numplan", "_numplan"],
    package_data={"_numplan": ["py.typed", "*.pyi", "**/*.pyi"]},
    ext_modules=[ext_module],
    cmdclass={"build_ext": build_ext},
    project_urls={"GitHub": "https://github.com/DillonZChen/lmplan"},
    license="MIT License",
    python_requires=">=3.10",
    install_requires=[],
)
