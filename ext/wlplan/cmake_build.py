#!/usr/bin/env python

import argparse
import subprocess


exec(open("wlplan/__version__.py").read())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("installation_path", type=str)
    args = parser.parse_args()

    # Detect MinGW and use it if available
    import shutil
    import os
    cmake_args = ["cmake", "-S", ".", "-B", "build", f"-DWLPLAN_VERSION={__version__}"]
    if os.name == "nt" and shutil.which("gcc") and shutil.which("g++"):
        # Use MinGW Makefiles on Windows if MinGW is available
        cmake_args += ["-G", "MinGW Makefiles"]
        if shutil.which("gcc"):
            cmake_args += ["-DCMAKE_C_COMPILER=gcc"]
        if shutil.which("g++"):
            cmake_args += ["-DCMAKE_CXX_COMPILER=g++"]
        make_path = shutil.which("mingw32-make") or shutil.which("make")
        if make_path:
            cmake_args += [f"-DCMAKE_MAKE_PROGRAM={make_path}"]
    
    subprocess.check_call(cmake_args)
    subprocess.check_call(["cmake", "--build", "build", "-j32"])
    subprocess.check_call(["cmake", "--install", "build", "--prefix", args.installation_path])


if __name__ == "__main__":
    main()
