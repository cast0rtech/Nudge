"""
Build script to compile ZeitTrack / Nudge into a standalone portable Windows application using PyInstaller.
"""

import os
import subprocess
import shutil
import sys

def build():
    root_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(root_dir)

    print("Building ZeitTrack Portable Executable for Windows...")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--name", "ZeitTrack-NFC",
        "--add-data", f"src{os.pathsep}src",
        "main.py"
    ]

    print("Running command:", " ".join(cmd))
    res = subprocess.run(cmd)
    if res.returncode != 0:
        print("Build failed with code:", res.returncode)
        sys.exit(res.returncode)

    dist_dir = os.path.join(root_dir, "dist", "ZeitTrack-NFC")
    print(f"Build succeeded! Portable app generated in: {dist_dir}")

    # Create portable launcher .bat inside dist
    bat_content = "@echo off\r\nstart \"\" \"%~dp0ZeitTrack-NFC.exe\"\r\n"
    with open(os.path.join(dist_dir, "Iniciar_ZeitTrack.bat"), "w", encoding="utf-8") as f:
        f.write(bat_content)

    print("Created Iniciar_ZeitTrack.bat launcher.")

if __name__ == "__main__":
    build()
