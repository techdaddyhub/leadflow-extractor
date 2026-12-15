"""
LeadFlow Email Extractor & Intelligence Suite - PyInstaller Build Automation Script
Compiles standalone Windows (.exe) and Portable (.zip) packages with bundled assets,
clean Qt6 plugin packaging, and zero unused C-extension bloat.
"""

import argparse
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import List


HIDDEN_IMPORTS: List[str] = [
    "PyQt6",
    "PyQt6.QtCore",
    "PyQt6.QtGui",
    "PyQt6.QtWidgets",
    "PyQt6.sip",
    "httpx",
    "httpcore",
    "h11",
    "h2",
    "hpack",
    "hyperframe",
    "anyio",
    "anyio._backends._asyncio",
    "sniffio",
    "certifi",
    "idna",
    "bs4",
    "email_validator",
    "tldextract",
    "dns",
    "dns.resolver",
    "dns.rdtypes",
    "dns.rdtypes.ANY",
    "dns.rdtypes.IN",
    "openpyxl",
    "et_xmlfile",
]

COLLECT_DATA: List[str] = [
    "tldextract",
    "certifi",
]

EXCLUDED_MODULES: List[str] = [
    "tkinter",
    "matplotlib",
    "scipy",
    "numpy",
    "pandas",
    "lxml",
    "aiohttp",
    "qasync",
    "PyQt5",
    "PySide6",
    "pytest",
    "unittest",
]


def _build_base_args(root_dir: Path, name: str, onefile: bool, console: bool) -> List[str]:
    icon_file = root_dir / "assets" / "icon.ico"
    assets_dir = root_dir / "assets"
    entry_point = root_dir / "main.py"

    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        f"--name={name}",
        "--onefile" if onefile else "--onedir",
        "--console" if console else "--noconsole",
        "--clean",
        "--noconfirm",
        "--noupx",
    ]

    if icon_file.exists():
        args.append(f"--icon={icon_file}")

    if assets_dir.exists():
        sep = ";" if sys.platform == "win32" else ":"
        args.append(f"--add-data={assets_dir}{sep}assets")

    for pkg in COLLECT_DATA:
        args.append(f"--collect-data={pkg}")

    for hi in HIDDEN_IMPORTS:
        args.append(f"--hidden-import={hi}")

    for mod in EXCLUDED_MODULES:
        args.append(f"--exclude-module={mod}")

    args.append(str(entry_point))
    return args


def _run_pyinstaller(args: List[str], root_dir: Path, label: str) -> None:
    print(f"\n[INFO] Building {label}...")
    print(f"[INFO] Command: {' '.join(args)}\n")
    result = subprocess.run(args, cwd=str(root_dir))
    if result.returncode != 0:
        print(f"\n[ERROR] {label} failed with return code: {result.returncode}")
        sys.exit(result.returncode)


def _zip_directory(source_dir: Path, zip_path: Path) -> None:
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(source_dir.rglob("*")):
            if file_path.is_file():
                arcname = file_path.relative_to(source_dir.parent)
                zf.write(file_path, arcname)


def build(mode: str = "both", console: bool = False) -> None:
    root_dir = Path(__file__).resolve().parent
    dist_dir = root_dir / "dist"
    build_dir = root_dir / "build"
    entry_point = root_dir / "main.py"

    print("=" * 65)
    print("  LeadFlow Intelligence Suite - Windows Packaging Engine")
    print("=" * 65)

    if not entry_point.exists():
        print(f"[ERROR] Entry point {entry_point} not found!")
        sys.exit(1)

    # Clean existing builds
    for folder in (dist_dir, build_dir):
        if folder.exists():
            print(f"[INFO] Cleaning prior {folder.name}/ directory...")
            shutil.rmtree(folder, ignore_errors=True)

    exe_ext = ".exe" if sys.platform == "win32" else ""

    if mode in ("onefile", "both"):
        onefile_args = _build_base_args(
            root_dir=root_dir,
            name="LeadFlow-Extractor",
            onefile=True,
            console=console,
        )
        _run_pyinstaller(onefile_args, root_dir, "Standalone Single-File Executable")

        exe_path = dist_dir / f"LeadFlow-Extractor{exe_ext}"
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            print(f"[SUCCESS] Standalone Binary: {exe_path} ({size_mb:.2f} MB)")
        else:
            print("[ERROR] Standalone executable was not found in dist directory.")
            sys.exit(1)

    if mode in ("onedir", "both"):
        onedir_args = _build_base_args(
            root_dir=root_dir,
            name="LeadFlow-Extractor-Portable",
            onefile=False,
            console=console,
        )
        _run_pyinstaller(onedir_args, root_dir, "Portable Folder Distribution")

        portable_dir = dist_dir / "LeadFlow-Extractor-Portable"
        portable_exe = portable_dir / f"LeadFlow-Extractor-Portable{exe_ext}"
        renamed_exe = portable_dir / f"LeadFlow-Extractor{exe_ext}"
        if portable_exe.exists() and not renamed_exe.exists():
            portable_exe.rename(renamed_exe)

        if portable_dir.is_dir():
            zip_path = dist_dir / "LeadFlow-Extractor-Windows-Portable.zip"
            _zip_directory(portable_dir, zip_path)
            zip_mb = zip_path.stat().st_size / (1024 * 1024)
            print(f"[SUCCESS] Portable Archive:  {zip_path} ({zip_mb:.2f} MB)")
        else:
            print("[ERROR] Portable directory was not created.")
            sys.exit(1)

    print("\n" + "=" * 65)
    print("  ALL REQUESTED BUILDS COMPLETED SUCCESSFULLY!")
    print("=" * 65)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build LeadFlow Windows packages with PyInstaller.")
    parser.add_argument(
        "--mode",
        choices=("onefile", "onedir", "both"),
        default="both",
        help="Build mode: standalone onefile exe, portable onedir zip, or both (default: both).",
    )
    parser.add_argument(
        "--console",
        action="store_true",
        help="Keep console window attached for interactive debugging.",
    )
    args = parser.parse_args()
    build(mode=args.mode, console=args.console)


if __name__ == "__main__":
    main()
