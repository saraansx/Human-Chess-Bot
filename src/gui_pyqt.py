import json
import os
import sys
import time

import multiprocess
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QRadioButton, QCheckBox, QSpinBox,
    QButtonGroup, QFileDialog, QMessageBox, QProgressDialog,
    QSizePolicy, QFrame, QScrollArea
)
from PyQt6.QtCore import Qt, QThread, QTimer, pyqtSlot, QSize
from PyQt6.QtGui import QIcon, QFont

from seleniumbase import Driver as UCDriver

from styles import MAIN_STYLESHEET, COLORS
from signals import GUISignals
from widgets import Card, LabeledSlider, MovesTable
from widgets.card import StatusCard
from workers import (
    ProcessCheckerWorker, BrowserCheckerWorker,
    PipeCommunicatorWorker, KeyboardListenerWorker, DownloadWorker
)
from stockfish_bot import StockfishBot
from stockfish_manager import is_stockfish_installed, get_stockfish_path, verify_stockfish
from overlay import run as run_overlay
from web_server import WebServer

class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.running = False
        self.opening_browser = False
        self.browser_open = False
        self.stockfish_path = ""
        self.match_moves = []

        self.chrome = None
        self.chrome_url = None
        self.chrome_session_id = None
        self.stockfish_bot_pipe = None
        self.stockfish_bot_process = None
        self.overlay_process = None
        self.overlay_queue = None
        self.remote_eval = {"eval": "", "wdl": "", "material": "", "bot_acc": "", "opp_acc": ""}
        self.web_server = None

        self.signals = GUISignals()
        self._connect_signals()

        self._settings_timer = QTimer(self)
        self._settings_timer.setSingleShot(True)
        self._settings_timer.setInterval(200)
        self._settings_timer.timeout.connect(self._save_settings)

        self._setup_window()
        self._setup_ui()

        self.web_server = WebServer(self.signals)
        self.remote_timer = QTimer(self)
        self.remote_timer.setInterval(700)
        self.remote_timer.timeout.connect(self._push_remote_state)

        self._load_settings()
        self._connect_autosave()
        self._setup_workers()

        self._check_auto_stockfish()

    def _setup_window(self):
        self.setWindowTitle("PawnBit")
        self.setMinimumSize(860, 600)
        self.resize(1020, 740)

        icon_base = getattr(sys, "_MEIPASS", os.path.dirname(__file__))
        icon_path = os.path.join(icon_base, "assets", "pawn_32x32.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.setStyleSheet(MAIN_STYLESHEET)

        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

    def _setup_ui(self):
        central_widget = QWidget()
        central_widget.setObjectName("centralWidget")
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(12)

        self.status_card = StatusCard()
        main_layout.addWidget(self.status_card)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(12)

        left_column = QVBoxLayout()
        left_column.setSpacing(10)
        self._setup_left_column(left_column)
        content_layout.addLayout(left_column)

        middle_scroll = QScrollArea()
        middle_scroll.setWidgetResizable(True)
        middle_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        middle_scroll.setFrameShape(QFrame.Shape.NoFrame)

        middle_widget = QWidget()
        middle_column = QVBoxLayout(middle_widget)
        middle_column.setSpacing(10)
        middle_column.setContentsMargins(0, 0, 8, 0)
        self._setup_middle_column(middle_column)

        middle_scroll.setWidget(middle_widget)
        middle_scroll.setMinimumWidth(280)
        middle_scroll.setMaximumWidth(340)
        middle_scroll.verticalScrollBar().setValue(0)
        content_layout.addWidget(middle_scroll)

        right_column = QVBoxLayout()
        right_column.setSpacing(10)
        self._setup_right_column(right_column)
        content_layout.addLayout(right_column, 1)

        main_layout.addLayout(content_layout, 1)

    def _setup_left_column(self, layout):

        connection_card = Card("Connection")

        website_label = QLabel("lichess.org")
        website_label.setObjectName("muted")
        connection_card.addWidget(website_label)

        connection_card.addSpacing(6)

        self.browser_btn = QPushButton("Open Browser")
        self.browser_btn.clicked.connect(self._on_open_browser)
        connection_card.addWidget(self.browser_btn)

        self.start_btn = QPushButton("Start")
        self.start_btn.setObjectName("primary")
        self.start_btn.setEnabled(False)
        self.start_btn.clicked.connect(self._on_start_stop)
        connection_card.addWidget(self.start_btn)

        layout.addWidget(connection_card)

        remote_card = Card("Remote Access")

        self.remote_cb = QCheckBox("Enable remote control")
        self.remote_cb.stateChanged.connect(self._on_remote_toggle)
        remote_card.addWidget(self.remote_cb)

        self.remote_status = QLabel("Off")
        self.remote_status.setObjectName("muted")
        remote_card.addWidget(self.remote_status)

        self.remote_url_label = QLabel("")
        self.remote_url_label.setObjectName("muted")
        self.remote_url_label.setWordWrap(True)
        self.remote_url_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        remote_card.addWidget(self.remote_url_label)

        self.remote_copy_btn = QPushButton("Copy Link")
        self.remote_copy_btn.setEnabled(False)
        self.remote_copy_btn.clicked.connect(self._on_copy_remote_url)
        remote_card.addWidget(self.remote_copy_btn)

        self.remote_clients_label = QLabel("")
        self.remote_clients_label.setObjectName("muted")
        remote_card.addWidget(self.remote_clients_label)

        layout.addWidget(remote_card)

        modes_card = Card("Play Modes")

        self.manual_mode_cb = QCheckBox("Manual Mode")
        self.manual_mode_cb.stateChanged.connect(self._on_manual_mode_changed)
        modes_card.addWidget(self.manual_mode_cb)

        self.manual_hint = QLabel("Press 3 to make a move")
        self.manual_hint.setObjectName("muted")
        self.manual_hint.setVisible(False)
        modes_card.addWidget(self.manual_hint)

        self.human_mode_cb = QCheckBox("Human Mode")
        self.human_mode_cb.stateChanged.connect(self._on_human_mode_changed)
        modes_card.addWidget(self.human_mode_cb)

        self.human_mode_hint = QLabel("Uses Maia 3 79M for human-like play")
        self.human_mode_hint.setObjectName("muted")
        self.human_mode_hint.setVisible(False)
        modes_card.addWidget(self.human_mode_hint)

        layout.addWidget(modes_card)

        timing_card = Card("Timing")
        self.latency_slider = LabeledSlider(
            "Mouse Latency",
            min_val=0.0,
            max_val=15.0,
            default_val=0.0,
            step=0.2,
            suffix=" sec"
        )
        timing_card.addWidget(self.latency_slider)
        layout.addWidget(timing_card)

        layout.addStretch()

    def _setup_middle_column(self, layout):

        engine_card = Card("Engine Settings")

        slow_layout = QHBoxLayout()
        slow_label = QLabel("Slow Mover")
        self.slow_mover_spin = QSpinBox()
        self.slow_mover_spin.setRange(10, 1000)
        self.slow_mover_spin.setValue(100)
        slow_layout.addWidget(slow_label)
        slow_layout.addStretch()
        slow_layout.addWidget(self.slow_mover_spin)
        engine_card.addLayout(slow_layout)

        self.skill_slider = LabeledSlider(
            "Skill Level",
            min_val=0,
            max_val=20,
            default_val=20,
            step=1
        )
        engine_card.addWidget(self.skill_slider)

        self.depth_slider = LabeledSlider(
            "Depth",
            min_val=1,
            max_val=20,
            default_val=15,
            step=1
        )
        engine_card.addWidget(self.depth_slider)

        memory_layout = QHBoxLayout()
        memory_label = QLabel("Memory")
        self.memory_spin = QSpinBox()
        self.memory_spin.setRange(16, 16384)
        self.memory_spin.setValue(512)
        memory_unit = QLabel("MB")
        memory_layout.addWidget(memory_label)
        memory_layout.addStretch()
        memory_layout.addWidget(self.memory_spin)
        memory_layout.addWidget(memory_unit)
        engine_card.addLayout(memory_layout)

        threads_layout = QHBoxLayout()
        threads_label = QLabel("CPU Threads")
        self.threads_spin = QSpinBox()
        self.threads_spin.setRange(1, 128)
        self.threads_spin.setValue(1)
        threads_layout.addWidget(threads_label)
        threads_layout.addStretch()
        threads_layout.addWidget(self.threads_spin)
        engine_card.addLayout(threads_layout)

        layout.addWidget(engine_card)

        stockfish_card = Card("Stockfish")

        btn_layout = QHBoxLayout()
        self.select_sf_btn = QPushButton("Select")
        self.select_sf_btn.clicked.connect(self._on_select_stockfish)
        self.download_sf_btn = QPushButton("Auto Download")
        self.download_sf_btn.clicked.connect(self._on_download_stockfish)
        btn_layout.addWidget(self.select_sf_btn)
        btn_layout.addWidget(self.download_sf_btn)
        stockfish_card.addLayout(btn_layout)

        self.stockfish_path_label = QLabel("No Stockfish selected")
        self.stockfish_path_label.setObjectName("muted")
        self.stockfish_path_label.setWordWrap(True)
        stockfish_card.addWidget(self.stockfish_path_label)

        layout.addWidget(stockfish_card)

        self.human_mode_card = Card("Human Mode Settings")

        self.maia_elo_slider = LabeledSlider(
            "Maia ELO",
            min_val=600,
            max_val=2600,
            default_val=1500,
            step=100
        )
        self.human_mode_card.addWidget(self.maia_elo_slider)

        tc_layout = QHBoxLayout()
        tc_label = QLabel("Time Control")
        self.maia_tc_group = QButtonGroup(self)
        self.maia_rapid_radio = QRadioButton("Rapid")
        self.maia_blitz_radio = QRadioButton("Blitz")
        self.maia_rapid_radio.setChecked(True)
        self.maia_tc_group.addButton(self.maia_rapid_radio)
        self.maia_tc_group.addButton(self.maia_blitz_radio)
        tc_layout.addWidget(tc_label)
        tc_layout.addStretch()
        tc_layout.addWidget(self.maia_rapid_radio)
        tc_layout.addWidget(self.maia_blitz_radio)
        self.human_mode_card.addLayout(tc_layout)

        self.maia_gpu_cb = QCheckBox("Use GPU (if available)")
        self.maia_gpu_cb.setChecked(True)
        self.human_mode_card.addWidget(self.maia_gpu_cb)

        self.human_mode_card.setVisible(False)
        layout.addWidget(self.human_mode_card)

        misc_card = Card("Misc")
        self.topmost_cb = QCheckBox("Window stays on top")
        self.topmost_cb.setChecked(True)
        self.topmost_cb.stateChanged.connect(self._on_topmost_changed)
        misc_card.addWidget(self.topmost_cb)
        layout.addWidget(misc_card)

        layout.addStretch()

    def _setup_right_column(self, layout):

        moves_card = Card("Moves")
        moves_card.setSpacing(8)

        self.moves_table = MovesTable()
        self.moves_table.setMinimumWidth(200)
        moves_card.addWidget(self.moves_table, 1)

        self.export_btn = QPushButton("Export PGN")
        self.export_btn.clicked.connect(self._on_export_pgn)
        moves_card.addWidget(self.export_btn)

        layout.addWidget(moves_card)

    def _settings_path(self):
        base = os.path.join(os.path.expanduser("~"), ".pawnbit")
        os.makedirs(base, exist_ok=True)
        return os.path.join(base, "settings.json")

    def _load_settings(self):
        path = self._settings_path()
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return
        if not isinstance(data, dict):
            return

        self.latency_slider.setValue(float(data.get("mouse_latency", 0.0)))
        self.slow_mover_spin.setValue(int(data.get("slow_mover", 100)))
        self.skill_slider.setValue(int(data.get("skill_level", 20)))
        self.depth_slider.setValue(int(data.get("depth", 15)))
        self.memory_spin.setValue(int(data.get("memory", 512)))
        self.threads_spin.setValue(int(data.get("cpu_threads", 1)))
        self.manual_mode_cb.setChecked(bool(data.get("manual_mode", False)))
        self.human_mode_cb.setChecked(bool(data.get("human_mode", False)))
        self.maia_elo_slider.setValue(int(data.get("maia_elo", 1500)))
        if data.get("maia_time_control", "rapid") == "blitz":
            self.maia_blitz_radio.setChecked(True)
        else:
            self.maia_rapid_radio.setChecked(True)
        self.maia_gpu_cb.setChecked(bool(data.get("maia_use_gpu", True)))
        self.topmost_cb.setChecked(bool(data.get("window_on_top", True)))
        self.remote_cb.setChecked(bool(data.get("remote_enabled", False)))

        sf_path = data.get("stockfish_path", "")
        managed_dir = os.path.join(os.path.expanduser("~"), ".pawnbit", "stockfish")
        if os.path.abspath(sf_path).startswith(os.path.abspath(managed_dir)):
            installed = get_stockfish_path()
            if installed and verify_stockfish(installed):
                sf_path = installed
        if sf_path and os.path.exists(sf_path) and verify_stockfish(sf_path):
            self.stockfish_path = sf_path
            self.stockfish_path_label.setText(sf_path)
            self.download_sf_btn.setText("Reinstall")

    def _save_settings(self):
        data = {
            "mouse_latency": round(self.latency_slider.value(), 2),
            "slow_mover": self.slow_mover_spin.value(),
            "skill_level": int(self.skill_slider.value()),
            "depth": int(self.depth_slider.value()),
            "memory": self.memory_spin.value(),
            "cpu_threads": self.threads_spin.value(),
            "manual_mode": self.manual_mode_cb.isChecked(),
            "human_mode": self.human_mode_cb.isChecked(),
            "maia_elo": int(self.maia_elo_slider.value()),
            "maia_time_control": "rapid" if self.maia_rapid_radio.isChecked() else "blitz",
            "maia_use_gpu": self.maia_gpu_cb.isChecked(),
            "window_on_top": self.topmost_cb.isChecked(),
            "remote_enabled": self.remote_cb.isChecked(),
            "stockfish_path": self.stockfish_path,
        }
        try:
            tmp = self._settings_path() + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp, self._settings_path())
        except Exception:
            pass

    def _queue_save_settings(self, *args):
        self._settings_timer.start()

    def _connect_autosave(self):
        self.manual_mode_cb.stateChanged.connect(self._queue_save_settings)
        self.human_mode_cb.stateChanged.connect(self._queue_save_settings)
        self.maia_gpu_cb.stateChanged.connect(self._queue_save_settings)
        self.topmost_cb.stateChanged.connect(self._queue_save_settings)
        self.remote_cb.stateChanged.connect(self._queue_save_settings)
        self.maia_rapid_radio.toggled.connect(self._queue_save_settings)
        self.maia_blitz_radio.toggled.connect(self._queue_save_settings)
        self.latency_slider.valueChanged.connect(self._queue_save_settings)
        self.skill_slider.valueChanged.connect(self._queue_save_settings)
        self.depth_slider.valueChanged.connect(self._queue_save_settings)
        self.maia_elo_slider.valueChanged.connect(self._queue_save_settings)
        self.slow_mover_spin.valueChanged.connect(self._queue_save_settings)
        self.memory_spin.valueChanged.connect(self._queue_save_settings)
        self.threads_spin.valueChanged.connect(self._queue_save_settings)

    def _connect_signals(self):
        self.signals.bot_started.connect(self._on_bot_started)
        self.signals.bot_stopped.connect(self._on_bot_stopped)
        self.signals.browser_closed.connect(self._on_browser_closed)
        self.signals.restart_requested.connect(self._on_restart_requested)

        self.signals.single_move.connect(self._on_single_move)
        self.signals.multiple_moves.connect(self._on_multiple_moves)
        self.signals.clear_moves.connect(self._on_clear_moves)

        self.signals.eval_updated.connect(self._on_eval_updated)
        self.signals.error_occurred.connect(self._on_error)

        self.signals.download_progress.connect(self._on_download_progress)
        self.signals.download_complete.connect(self._on_download_complete)

        self.signals.key_start_pressed.connect(self._on_key_start)
        self.signals.key_stop_pressed.connect(self._on_key_stop)

        self.signals.remote_start_requested.connect(self._on_remote_start)
        self.signals.remote_stop_requested.connect(self._on_remote_stop)
        self.signals.remote_browser_requested.connect(self._on_remote_browser)
        self.signals.remote_start_game_requested.connect(self._on_remote_start_game)
        self.signals.remote_end_requested.connect(self._on_remote_end)
        self.signals.remote_settings_requested.connect(self._on_remote_settings)
        self.signals.remote_url_ready.connect(self._on_remote_url)
        self.signals.remote_status_changed.connect(self._on_remote_status)
        self.signals.remote_error.connect(self._on_remote_error)
        self.signals.remote_clients_changed.connect(self._on_remote_clients)

    def _setup_workers(self):

        self.process_checker_thread = QThread()
        self.process_checker = ProcessCheckerWorker(self.signals)
        self.process_checker.moveToThread(self.process_checker_thread)
        self.process_checker_thread.started.connect(self.process_checker.run)
        self.process_checker_thread.start()

        self.browser_checker_thread = QThread()
        self.browser_checker = BrowserCheckerWorker(self.signals)
        self.browser_checker.moveToThread(self.browser_checker_thread)
        self.browser_checker_thread.started.connect(self.browser_checker.run)
        self.browser_checker_thread.start()

        self.pipe_comm_thread = QThread()
        self.pipe_comm = PipeCommunicatorWorker(self.signals)
        self.pipe_comm.moveToThread(self.pipe_comm_thread)
        self.pipe_comm_thread.started.connect(self.pipe_comm.run)
        self.pipe_comm_thread.start()

        self.keyboard_thread = QThread()
        self.keyboard_listener = KeyboardListenerWorker(self.signals)
        self.keyboard_listener.moveToThread(self.keyboard_thread)
        self.keyboard_thread.started.connect(self.keyboard_listener.run)
        self.keyboard_thread.start()

    def _check_auto_stockfish(self):
        if self.stockfish_path:
            self.stockfish_path_label.setText(self.stockfish_path)
            self.download_sf_btn.setText("Reinstall")
            return
        if is_stockfish_installed():
            path = get_stockfish_path()
            if path and verify_stockfish(path):
                self.stockfish_path = path
                self.stockfish_path_label.setText(f"(Auto) {path}")
                self.download_sf_btn.setText("Reinstall")

    def _on_open_browser(self):
        if self.opening_browser:
            return

        self.opening_browser = True
        self.browser_btn.setEnabled(False)
        self.browser_btn.setText("Opening...")

        profile_dir = os.path.join(os.path.expanduser("~"), ".pawnbit", "chrome_profile")
        os.makedirs(profile_dir, exist_ok=True)

        try:

            self.chrome = UCDriver(
                uc=True,
                headless=False,
                chromium_arg=f"--user-data-dir={profile_dir}",
            )
        except Exception as e:
            self.opening_browser = False
            self.browser_btn.setEnabled(True)
            self.browser_btn.setText("Open Browser")
            QMessageBox.critical(
                self, "Error",
                f"Could not open Chrome browser.\nMake sure Google Chrome is installed.\n\n{str(e)}"
            )
            return

        self.chrome.get("https://lichess.org")
        try:
            self.chrome.fullscreen_window()
        except Exception:
            self.chrome.maximize_window()

        executor = self.chrome.command_executor
        config = getattr(executor, "_client_config", None)
        self.chrome_url = (
            getattr(config, "remote_server_addr", None)
            or getattr(executor, "_url", None)
            or getattr(executor, "url", None)
        )
        if not self.chrome_url:
            self.opening_browser = False
            self.browser_btn.setEnabled(True)
            self.browser_btn.setText("Open Browser")
            QMessageBox.critical(self, "Error", "Could not read the browser session URL.")
            return
        self.chrome_session_id = self.chrome.session_id

        self.browser_btn.setText("Browser Open")
        self.start_btn.setEnabled(True)
        self.browser_open = True
        self.opening_browser = False

        self.browser_checker.set_chrome(self.chrome)
        self.keyboard_listener.set_browser_open(True)

    def _on_start_stop(self):
        print(f"[DEBUG] Start/Stop clicked. running={self.running}")
        if self.running:
            self._stop_bot()
        else:
            self._start_bot()

    def _start_bot(self):
        print("[DEBUG] _start_bot called")

        self.match_moves = []
        self.moves_table.clear_moves()
        self.status_card.reset()
        self.remote_eval = {"eval": "", "wdl": "", "material": "", "bot_acc": "", "opp_acc": ""}

        slow_mover = self.slow_mover_spin.value()
        if slow_mover < 10 or slow_mover > 1000:
            QMessageBox.warning(self, "Invalid Value", "Slow Mover must be between 10 and 1000")
            return

        if not self.stockfish_path:
            QMessageBox.warning(self, "No Stockfish", "Please select or download Stockfish first.")
            return

        self.start_btn.setText("Starting...")
        self.start_btn.setEnabled(False)

        parent_conn, child_conn = multiprocess.Pipe()
        self.stockfish_bot_pipe = parent_conn
        self.overlay_queue = multiprocess.Queue()

        self.stockfish_bot_process = StockfishBot(
            pipe=child_conn,
            overlay_queue=self.overlay_queue,
            chrome_url=self.chrome_url,
            chrome_session_id=self.chrome_session_id,
            stockfish_path=self.stockfish_path,
            enable_manual_mode=self.manual_mode_cb.isChecked(),
            mouse_latency=self.latency_slider.value(),
            slow_mover=slow_mover,
            skill_level=int(self.skill_slider.value()),
            stockfish_depth=int(self.depth_slider.value()),
            memory=self.memory_spin.value(),
            cpu_threads=self.threads_spin.value(),
            enable_human_mode=self.human_mode_cb.isChecked(),
            maia_elo=int(self.maia_elo_slider.value()),
            maia_time_control="rapid" if self.maia_rapid_radio.isChecked() else "blitz",
            maia_use_gpu=self.maia_gpu_cb.isChecked()
        )
        self.stockfish_bot_process.start()

        self.overlay_process = multiprocess.Process(
            target=run_overlay,
            args=(self.overlay_queue,)
        )
        self.overlay_process.start()

        self.process_checker.set_process(self.stockfish_bot_process)
        self.pipe_comm.set_pipe(self.stockfish_bot_pipe)

        self.running = True

    def _stop_bot(self):
        print("[DEBUG] _stop_bot called")

        if self.overlay_process and self.overlay_process.is_alive():
            self.overlay_process.kill()
            self.overlay_process = None

        if self.stockfish_bot_pipe:
            try:
                self.stockfish_bot_pipe.send("DELETE")
            except (BrokenPipeError, OSError):
                pass

        if self.stockfish_bot_process and self.stockfish_bot_process.is_alive():
            self.stockfish_bot_process.kill()
            self.stockfish_bot_process = None

        if self.stockfish_bot_pipe:
            try:
                self.stockfish_bot_pipe.close()
            except Exception:
                pass
            self.stockfish_bot_pipe = None

        self.process_checker.set_process(None)
        self.pipe_comm.set_pipe(None)

        self.running = False
        self.start_btn.setText("Start")
        self.start_btn.setObjectName("primary")
        self.start_btn.setEnabled(True)
        self.start_btn.style().unpolish(self.start_btn)
        self.start_btn.style().polish(self.start_btn)

        self.status_card.reset()
        print(f"[DEBUG] _stop_bot completed. running={self.running}")

    def _on_manual_mode_changed(self, state):
        self.manual_hint.setVisible(state == Qt.CheckState.Checked.value)

    def _on_human_mode_changed(self, state):
        is_enabled = state == Qt.CheckState.Checked.value
        self.human_mode_hint.setVisible(is_enabled)
        self.human_mode_card.setVisible(is_enabled)

        self.skill_slider.setEnabled(not is_enabled)
        self.depth_slider.setEnabled(not is_enabled)

    def _on_topmost_changed(self, state):
        self.setWindowFlag(
            Qt.WindowType.WindowStaysOnTopHint,
            state == Qt.CheckState.Checked.value
        )
        self.show()

    def _on_select_stockfish(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Stockfish Executable",
            "",
            "All Files (*)"
        )
        if path:
            self.stockfish_path = path
            self.stockfish_path_label.setText(path)
            self._queue_save_settings()

    def _on_download_stockfish(self):
        self.download_sf_btn.setEnabled(False)
        self.download_sf_btn.setText("Downloading...")

        self.progress_dialog = QProgressDialog(
            "Downloading Stockfish...", None, 0, 100, self
        )
        self.progress_dialog.setWindowTitle("Downloading")
        self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress_dialog.setAutoClose(False)
        self.progress_dialog.setAutoReset(False)
        self.progress_dialog.show()

        self.download_thread = QThread()
        self.download_worker = DownloadWorker(self.signals)
        self.download_worker.moveToThread(self.download_thread)
        self.download_thread.started.connect(self.download_worker.run)
        self.download_thread.start()

    def _on_export_pgn(self):
        if not self.moves_table.get_moves():
            QMessageBox.information(self, "No Moves", "No moves to export.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export PGN",
            "game.pgn",
            "PGN Files (*.pgn);;All Files (*)"
        )
        if path:
            try:
                with open(path, 'w') as f:
                    f.write(self.moves_table.get_pgn())
                QMessageBox.information(self, "Exported", f"PGN saved to {path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save PGN:\n{str(e)}")

    @pyqtSlot()
    def _on_bot_started(self):
        self.running = True
        self.start_btn.setText("Stop")
        self.start_btn.setObjectName("danger")
        self.start_btn.setEnabled(True)
        self.start_btn.style().unpolish(self.start_btn)
        self.start_btn.style().polish(self.start_btn)

        self.status_card.set_status("Running", True)

    @pyqtSlot()
    def _on_bot_stopped(self):
        self._stop_bot()

    @pyqtSlot()
    def _on_browser_closed(self):
        self.browser_open = False
        self.keyboard_listener.set_browser_open(False)
        self.browser_btn.setText("Open Browser")
        self.browser_btn.setEnabled(True)
        self.start_btn.setEnabled(False)
        self.chrome = None

        if self.running:
            self._stop_bot()

    @pyqtSlot()
    def _on_restart_requested(self):
        if self.stockfish_bot_pipe:
            try:
                self.stockfish_bot_pipe.send("DELETE")
            except (BrokenPipeError, OSError):
                pass

    @pyqtSlot(str)
    def _on_single_move(self, move: str):
        self.match_moves.append(move)
        self.moves_table.add_move(move)

    @pyqtSlot(list)
    def _on_multiple_moves(self, moves: list):
        self.match_moves = moves
        self.moves_table.set_moves(moves)

    @pyqtSlot()
    def _on_clear_moves(self):
        self.match_moves = []
        self.moves_table.clear_moves()
        self.remote_eval = {"eval": "", "wdl": "", "material": "", "bot_acc": "", "opp_acc": ""}

    @pyqtSlot(str, str, str, str, str)
    def _on_eval_updated(self, eval_str: str, wdl_str: str, material_str: str,
                         bot_acc: str, opp_acc: str):
        self.status_card.set_eval(eval_str)
        self.status_card.set_wdl(wdl_str)
        self.status_card.set_material(material_str)
        self.status_card.set_bot_accuracy(bot_acc)
        self.status_card.set_opponent_accuracy(opp_acc)
        self.remote_eval = {
            "eval": eval_str,
            "wdl": wdl_str,
            "material": material_str,
            "bot_acc": bot_acc,
            "opp_acc": opp_acc,
        }

    @pyqtSlot(str, str)
    def _on_error(self, title: str, message: str):
        QMessageBox.critical(self, title, message)
        if self.running:
            self._stop_bot()

    @pyqtSlot(int, str)
    def _on_download_progress(self, percent: int, message: str):
        if hasattr(self, 'progress_dialog'):
            self.progress_dialog.setValue(percent)
            self.progress_dialog.setLabelText(message)

    @pyqtSlot(str)
    def _on_download_complete(self, path: str):
        if hasattr(self, 'progress_dialog'):
            self.progress_dialog.close()

        if hasattr(self, 'download_thread'):
            self.download_thread.quit()
            self.download_thread.wait()

        if path:
            self.stockfish_path = path
            self.stockfish_path_label.setText(f"(Auto) {path}")
            self.download_sf_btn.setText("Reinstall")
            self._queue_save_settings()
            QMessageBox.information(self, "Success", "Stockfish installed successfully!")
        else:
            QMessageBox.critical(
                self, "Error",
                "Failed to download Stockfish.\nPlease try again or download manually."
            )
            self.download_sf_btn.setText("Auto Download")

        self.download_sf_btn.setEnabled(True)

    @pyqtSlot()
    def _on_key_start(self):
        if not self.running and self.browser_open:
            self._start_bot()

    @pyqtSlot()
    def _on_key_stop(self):
        if self.running:
            self._stop_bot()

    @pyqtSlot(int)
    def _on_remote_toggle(self, state):
        enabled = state == Qt.CheckState.Checked.value
        if enabled:
            self.remote_status.setText("Starting...")
            self.remote_url_label.setText("")
            self.remote_clients_label.setText("")
            self.remote_copy_btn.setEnabled(False)
            self.web_server.start()
            self.remote_timer.start()
            self._push_remote_state()
        else:
            self.remote_timer.stop()
            self.web_server.stop()
            self.remote_status.setText("Off")
            self.remote_url_label.setText("")
            self.remote_clients_label.setText("")
            self.remote_copy_btn.setEnabled(False)

    @pyqtSlot()
    def _on_copy_remote_url(self):
        url = self.remote_url_label.text().strip()
        if url.startswith("http"):
            QApplication.clipboard().setText(url)

    @pyqtSlot(str)
    def _on_remote_url(self, url: str):
        self.remote_url_label.setText(url)
        self.remote_copy_btn.setEnabled(True)
        self.remote_status.setText("Online")

    @pyqtSlot(str)
    def _on_remote_status(self, text: str):
        if self.remote_cb.isChecked():
            self.remote_status.setText(text)

    @pyqtSlot(str)
    def _on_remote_error(self, message: str):
        if not self.remote_cb.isChecked():
            return
        self.remote_status.setText("Tunnel error")
        self.remote_url_label.setText(message)
        self.remote_copy_btn.setEnabled(False)

    @pyqtSlot(int)
    def _on_remote_clients(self, count: int):
        if count <= 0:
            self.remote_clients_label.setText("No remote devices")
        elif count == 1:
            self.remote_clients_label.setText("1 device connected")
        else:
            self.remote_clients_label.setText(f"{count} devices connected")

    @pyqtSlot()
    def _on_remote_start(self):
        if self.running:
            self.web_server.set_notice("Already running")
            return
        if not self.browser_open:
            self.web_server.set_notice("Open the browser first")
            return
        if not self.stockfish_path:
            self.web_server.set_notice("No Stockfish selected on the PC")
            return
        self.web_server.set_notice("Bot starting")
        self._start_bot()

    @pyqtSlot()
    def _on_remote_stop(self):
        if not self.running:
            self.web_server.set_notice("Already stopped")
            return
        self.web_server.set_notice("Bot stopped")
        self._stop_bot()

    @pyqtSlot()
    def _on_remote_browser(self):
        if self.browser_open:
            self.web_server.set_notice("Browser already open")
            return
        if self.opening_browser:
            self.web_server.set_notice("Browser is opening")
            return
        self.web_server.set_notice("Opening browser on the PC")
        self._on_open_browser()

    @pyqtSlot()
    def _on_remote_start_game(self):
        if not self.browser_open or self.chrome is None:
            self.web_server.set_notice("Open the browser first")
            return
        if self.running:
            self.web_server.set_notice("Bot already running")
            return
        try:
            self.chrome.get("https://lichess.org/")
        except Exception:
            self.web_server.set_notice("Could not reach Lichess in the browser")
            return
        if self.chrome is None:
            self.web_server.set_notice("Browser closed")
            return
        clicked = False
        deadline = time.time() + 20.0
        js = (
            "const tile = document.querySelector('.lpool[data-id=\"10+0\"]');"
            "if (tile) { tile.click(); return true; }"
            "return false;"
        )
        while time.time() < deadline:
            try:
                if self.chrome.execute_script(js):
                    clicked = True
                    break
            except Exception:
                pass
            QApplication.processEvents()
            time.sleep(0.5)
        if not clicked:
            self.web_server.set_notice("10+0 Rapid tile not found")
            return
        self.web_server.set_notice("Queued 10+0 Rapid. Waiting for game...")
        self._start_bot()

    @pyqtSlot()
    def _on_remote_end(self):
        if self.web_server is not None:
            self.web_server.set_notice("Closing everything on the PC...")
        QTimer.singleShot(450, self._remote_end_all)

    def _remote_end_all(self):
        if self.running:
            self._stop_bot()
        if self.chrome is not None:
            try:
                self.chrome.quit()
            except Exception:
                pass
            self.chrome = None
            self.browser_open = False
        self.close()
        QApplication.quit()

    @pyqtSlot(dict)
    def _on_remote_settings(self, data: dict):
        try:
            if "mouse_latency" in data:
                self.latency_slider.setValue(max(0.0, min(15.0, float(data["mouse_latency"]))))
            if "slow_mover" in data:
                self.slow_mover_spin.setValue(int(data["slow_mover"]))
            if "skill_level" in data:
                self.skill_slider.setValue(int(data["skill_level"]))
            if "depth" in data:
                self.depth_slider.setValue(int(data["depth"]))
            if "memory" in data:
                self.memory_spin.setValue(int(data["memory"]))
            if "cpu_threads" in data:
                self.threads_spin.setValue(int(data["cpu_threads"]))
            if "manual_mode" in data:
                self.manual_mode_cb.setChecked(bool(data["manual_mode"]))
            if "human_mode" in data:
                self.human_mode_cb.setChecked(bool(data["human_mode"]))
            if "maia_elo" in data:
                self.maia_elo_slider.setValue(max(600, min(2600, int(data["maia_elo"]))))
            if data.get("maia_time_control") == "blitz":
                self.maia_blitz_radio.setChecked(True)
            elif data.get("maia_time_control") == "rapid":
                self.maia_rapid_radio.setChecked(True)
            if "maia_use_gpu" in data:
                self.maia_gpu_cb.setChecked(bool(data["maia_use_gpu"]))
            self._queue_save_settings()
            self._push_remote_state()
            if self.running:
                self.web_server.set_notice("Settings saved. Restart the bot to apply.")
            else:
                self.web_server.set_notice("Settings saved")
        except Exception:
            self.web_server.set_notice("Settings update failed")

    def _push_remote_state(self):
        if self.web_server is None:
            return
        self.web_server.state = {
            "running": self.running,
            "browser_open": self.browser_open,
            "eval": self.remote_eval["eval"],
            "wdl": self.remote_eval["wdl"],
            "material": self.remote_eval["material"],
            "bot_acc": self.remote_eval["bot_acc"],
            "opp_acc": self.remote_eval["opp_acc"],
            "moves": list(self.match_moves),
            "settings": {
                "mouse_latency": round(float(self.latency_slider.value()), 1),
                "slow_mover": self.slow_mover_spin.value(),
                "skill_level": int(self.skill_slider.value()),
                "depth": int(self.depth_slider.value()),
                "memory": self.memory_spin.value(),
                "cpu_threads": self.threads_spin.value(),
                "manual_mode": self.manual_mode_cb.isChecked(),
                "human_mode": self.human_mode_cb.isChecked(),
                "maia_elo": int(self.maia_elo_slider.value()),
                "maia_time_control": "rapid" if self.maia_rapid_radio.isChecked() else "blitz",
                "maia_use_gpu": self.maia_gpu_cb.isChecked(),
            },
        }

    def closeEvent(self, event):
        self._save_settings()

        self.remote_timer.stop()
        if self.web_server is not None:
            self.web_server.stop()

        self.process_checker.stop()
        self.browser_checker.stop()
        self.pipe_comm.stop()
        self.keyboard_listener.stop()

        self.process_checker_thread.quit()
        self.browser_checker_thread.quit()
        self.pipe_comm_thread.quit()
        self.keyboard_thread.quit()

        self.process_checker_thread.wait(1000)
        self.browser_checker_thread.wait(1000)
        self.pipe_comm_thread.wait(1000)
        self.keyboard_thread.wait(1000)

        if self.running:
            self._stop_bot()

        if self.chrome:
            try:
                self.chrome.quit()
            except Exception:
                pass

        event.accept()

def main():
    import multiprocessing
    multiprocessing.freeze_support()

    if "--maia-worker" in sys.argv:
        if sys.stdout is None:
            try:
                sys.stdout = os.fdopen(os.dup(1), "w", encoding="utf-8", buffering=1)
            except Exception:
                sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            try:
                sys.stderr = os.fdopen(os.dup(2), "w", encoding="utf-8", buffering=1)
            except Exception:
                sys.stderr = open(os.devnull, "w", encoding="utf-8")
        import maia_worker
        maia_worker.main()
        return

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    font = QFont("Segoe UI", 10)
    app.setFont(font)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
