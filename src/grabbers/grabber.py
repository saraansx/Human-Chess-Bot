from abc import ABC, abstractmethod

from utilities import attach_to_session

class Grabber(ABC):
    def __init__(self, chrome_url, chrome_session_id):
        self.chrome = attach_to_session(chrome_url, chrome_session_id)
        self._board_elem = None
        self.moves_list = {}
        self.supports_mouseless = False

    def get_board(self):
        return self._board_elem

    def get_clock_seconds(self, is_white):
        return None

    def reset_moves_list(self):
        self.moves_list = {}

    def get_top_left_corner(self):
        canvas_x_offset = self.chrome.execute_script("return window.screenX + (window.outerWidth - window.innerWidth) / 2 - window.scrollX;")
        canvas_y_offset = self.chrome.execute_script("return window.screenY + (window.outerHeight - window.innerHeight) - window.scrollY;")
        return canvas_x_offset, canvas_y_offset

    @abstractmethod
    def update_board_elem(self):
        pass

    @abstractmethod
    def is_white(self):
        pass

    @abstractmethod
    def is_game_over(self):
        pass

    @abstractmethod
    def get_move_list(self):
        pass

    @abstractmethod
    def is_game_puzzles(self):
        pass

    @abstractmethod
    def click_puzzle_next(self):
        pass

    @abstractmethod
    def make_mouseless_move(self, move, move_count):
        pass
