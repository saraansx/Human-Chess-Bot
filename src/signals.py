from PyQt6.QtCore import QObject, pyqtSignal

class GUISignals(QObject):

    status_changed = pyqtSignal(str, str)

    eval_updated = pyqtSignal(str, str, str, str, str)

    single_move = pyqtSignal(str)
    multiple_moves = pyqtSignal(list)
    clear_moves = pyqtSignal()

    error_occurred = pyqtSignal(str, str)

    bot_started = pyqtSignal()
    bot_stopped = pyqtSignal()
    browser_opened = pyqtSignal()
    browser_closed = pyqtSignal()

    restart_requested = pyqtSignal()

    download_progress = pyqtSignal(int, str)
    download_complete = pyqtSignal(str)

    key_start_pressed = pyqtSignal()
    key_stop_pressed = pyqtSignal()

    remote_start_requested = pyqtSignal()
    remote_stop_requested = pyqtSignal()
    remote_browser_requested = pyqtSignal()
    remote_start_game_requested = pyqtSignal()
    remote_end_requested = pyqtSignal()
    remote_settings_requested = pyqtSignal(dict)
    remote_url_ready = pyqtSignal(str)
    remote_status_changed = pyqtSignal(str)
    remote_error = pyqtSignal(str)
    remote_clients_changed = pyqtSignal(int)
