# Building on Windows with Git Bash/MSYS2

## Problem
The build script needs `make` to compile the planner, but it's not available in Git Bash by default.

## Solution Options

### Option 1: Install make via MSYS2 (Recommended)

1. Open **MSYS2 MSYS** terminal (not Git Bash)
   - Look for "MSYS2 MSYS" in your Start menu
   - Or navigate to `C:\msys64` and run `msys2_shell.cmd -msys`

2. Install make:
   ```bash
   pacman -S make
   ```

3. Go back to Git Bash and try building again:
   ```bash
   cd ext/planners/scorpion
   python build.py
   ```

### Option 2: Use Visual Studio Developer Command Prompt

1. Open **"Developer Command Prompt for VS"** or **"Developer PowerShell for VS"** from Start menu
2. Navigate to the project:
   ```cmd
   cd C:\Users\91900\Downloads\wl-goose-implementation-main\wl-goose-implementation-main\ext\planners\scorpion
   ```
3. Run the build:
   ```cmd
   python build.py
   ```

### Option 3: Use MSYS2 MINGW64 Terminal Directly (Recommended after installing make)

Since you installed `make` in MSYS2 MINGW64, the easiest approach is to run the build from there:

1. Open **MSYS2 MINGW64** terminal (the same one where you ran `pacman -S make`)
2. Navigate to the project and build:
   ```bash
   cd /c/Users/91900/Downloads/wl-goose-implementation-main/wl-goose-implementation-main/ext/planners/scorpion
   python build.py
   ```

This terminal has all the necessary tools (gcc, g++, make) in the correct PATH.

## After Building

Once the build completes successfully, you can run benchmarks:
```bash
cd ../../..  # Back to project root
python report/scripts/benchmark_runner.py
```

