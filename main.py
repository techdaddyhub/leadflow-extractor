"""
LeadFlow Email Extractor & Intelligence Suite - Desktop Application Entry Point
Hardened for standalone Windows (.exe) packaging with DLL/Qt plugin isolation,
crash logging, and native Windows error reporting.
"""

import logging
import multiprocessing
import os
import sys
import tempfile
import threading
import traceback
from pathlib import Path
from typing import Optional


def _ensure_std_streams() -> None:
    """Prevent AttributeError when libraries write to stdout/stderr under --noconsole."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")


def _configure_windows_frozen_env() -> None:
    """
    Isolate bundled Qt6 plugins and DLL search paths in PyInstaller Windows builds.
    Prevents silent startup crashes caused by conflicting global QT_PLUGIN_PATH
    (e.g., from Anaconda, Wireshark, Qt Creator) or missing DLL search dirs.
    """
    if not getattr(sys, "frozen", False):
        return

    meipass = getattr(sys, "_MEIPASS", None)
    base_dir = Path(meipass) if meipass else Path(sys.executable).resolve().parent

    # Strip conflicting external Qt environment variables from the host machine
    for var in ("QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH", "QML2_IMPORT_PATH"):
        os.environ.pop(var, None)

    qt_plugins_candidates = [
        base_dir / "PyQt6" / "Qt6" / "plugins",
        base_dir / "Qt6" / "plugins",
    ]
    for plugins_dir in qt_plugins_candidates:
        if plugins_dir.is_dir():
            os.environ["QT_PLUGIN_PATH"] = str(plugins_dir)
            platforms_dir = plugins_dir / "platforms"
            if platforms_dir.is_dir():
                os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(platforms_dir)
            break

    # Register bundled DLL directories on Windows (Python 3.8+)
    if sys.platform == "win32" and hasattr(os, "add_dll_directory"):
        dll_candidates = [
            base_dir,
            base_dir / "PyQt6" / "Qt6" / "bin",
            base_dir / "Qt6" / "bin",
        ]
        for dll_dir in dll_candidates:
            if dll_dir.is_dir():
                try:
                    os.add_dll_directory(str(dll_dir))
                except OSError:
                    pass


def _setup_logging() -> Path:
    """Initializes persistent startup and runtime logging."""
    log_candidates = []
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        log_candidates.append(Path(local_app_data) / "LeadFlow" / "logs" / "leadflow.log")
    try:
        log_candidates.append(Path.home() / "LeadFlow" / "logs" / "leadflow.log")
    except Exception:
        pass
    log_candidates.append(Path(tempfile.gettempdir()) / "LeadFlow" / "leadflow.log")

    log_path = log_candidates[-1]
    for candidate in log_candidates:
        try:
            candidate.parent.mkdir(parents=True, exist_ok=True)
            with open(candidate, "a", encoding="utf-8"):
                pass
            log_path = candidate
            break
        except OSError:
            continue

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.FileHandler(log_path, encoding="utf-8")],
        force=True,
    )
    return log_path


def _show_fatal_error(title: str, details: str, log_path: Optional[Path] = None) -> None:
    """Displays a visible native error dialog on Windows so crashes are never silent."""
    message = details
    if log_path is not None:
        message = f"{details}\n\nDiagnostic log saved to:\n{log_path}"

    if sys.platform == "win32":
        try:
            import ctypes

            MB_OK = 0x00000000
            MB_ICONERROR = 0x00000010
            ctypes.windll.user32.MessageBoxW(None, message, title, MB_OK | MB_ICONERROR)
            return
        except Exception:
            pass

    try:
        sys.stderr.write(f"\n[{title}]\n{message}\n")
        sys.stderr.flush()
    except Exception:
        pass


# Ensure root directory is in sys.path when running from source
BASE_DIR = Path(__file__).resolve().parent
if not getattr(sys, "frozen", False) and str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


def main() -> int:
    multiprocessing.freeze_support()
    _ensure_std_streams()
    self_test = "--self-test" in sys.argv

    if self_test and "QT_QPA_PLATFORM" not in os.environ:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"

    _configure_windows_frozen_env()
    log_path = _setup_logging()
    logger = logging.getLogger("leadflow.main")
    logger.info(
        "Starting LeadFlow (frozen=%s, platform=%s, python=%s, self_test=%s)",
        getattr(sys, "frozen", False),
        sys.platform,
        sys.version.split()[0],
        self_test,
    )

    def _handle_uncaught_exception(exc_type, exc_value, exc_tb) -> None:
        formatted = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        logger.critical("Uncaught exception:\n%s", formatted)
        if not self_test:
            _show_fatal_error(
                "LeadFlow Startup / Runtime Error",
                f"LeadFlow encountered an unexpected error:\n\n{exc_type.__name__}: {exc_value}",
                log_path,
            )

    sys.excepthook = _handle_uncaught_exception
    threading.excepthook = lambda args: _handle_uncaught_exception(
        args.exc_type, args.exc_value, args.exc_traceback
    )

    try:
        # Enable crisp Windows taskbar app identification
        if sys.platform == "win32":
            try:
                import ctypes

                myappid = "leadflow.intelligence.extractor.suite.1.1"
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
            except Exception as e:
                logger.warning("Could not set Windows AppUserModelID: %s", e)

        from PyQt6.QtCore import QTimer
        from PyQt6.QtGui import QIcon
        from PyQt6.QtWidgets import QApplication

        from src.app.main_window import MainWindow
        from src.utils.config import get_resource_path

        qt_args = [arg for arg in sys.argv if arg != "--self-test"]
        app = QApplication(qt_args)
        app.setApplicationName("LeadFlow Email Extractor & Intelligence Suite")
        app.setOrganizationName("LeadFlow Intelligence")

        icon_path = get_resource_path("assets", "icon.ico")
        if icon_path.exists():
            app.setWindowIcon(QIcon(str(icon_path)))
        else:
            logger.warning("Application icon not found at %s", icon_path)

        window = MainWindow()
        window.show()

        if self_test:
            from src.utils.config import DEFAULT_COLUMNS

            assert window.tab_widget.count() == 5, "Expected 5 main tabs"
            assert window.table.columnCount() == len(DEFAULT_COLUMNS), "Unexpected lead columns count"
            assert window.combo_industry_vertical.count() == 12, "Expected Custom + 11 industry verticals"
            logger.info("Self-test passed cleanly.")
            QTimer.singleShot(250, app.quit)
            rc = app.exec()
            window.close()
            return rc

        return app.exec()

    except Exception as exc:
        formatted = traceback.format_exc()
        logger.critical("Fatal startup failure:\n%s", formatted)
        if not self_test:
            _show_fatal_error(
                "LeadFlow Failed to Start",
                f"LeadFlow could not start on this machine:\n\n{type(exc).__name__}: {exc}",
                log_path,
            )
        else:
            sys.stderr.write(formatted + "\n")
            sys.stderr.flush()
        return 1


if __name__ == "__main__":
    sys.exit(main())
