import re

from selenium.common import NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.common.by import By

from grabbers.grabber import Grabber

class LichessGrabber(Grabber):
    def __init__(self, chrome_url, chrome_session_id):
        super().__init__(chrome_url, chrome_session_id)
        self.supports_mouseless = True
        self.tag_name = None
        self._current_game_id = None

    def reset_moves_list(self):
        self.moves_list = {}
        self.tag_name = None
        self._current_game_id = None
        try:
            self.chrome.execute_script("""
                document.querySelectorAll('[data-processed]').forEach(el => {
                    el.removeAttribute('data-processed');
                });
            """)
        except Exception:
            pass

    def get_current_game_id(self):
        try:
            url = self.chrome.current_url
            if "/training/" in url:
                game_id = url.split("/training/")[-1].split("?")[0].split("/")[0]
                return f"puzzle_{game_id}"

            url_path = url.split("lichess.org/")[-1].split("?")[0].split("#")[0]
            game_id = url_path.split("/")[0]
            if re.fullmatch(r"[A-Za-z0-9]{8}", game_id):
                return f"game_{game_id}"
        except Exception:
            pass
        return None

    def update_board_elem(self):

        while True:
            try:

                self._board_elem = self.chrome.find_element(By.XPATH,
                                                            '//*[@id="main-wrap"]/main/div[1]/div[1]/div/cg-container')
                return
            except NoSuchElementException:
                try:

                    self._board_elem = self.chrome.find_element(By.XPATH, '/html/body/div[2]/main/div[1]/div/cg-container')
                    return
                except NoSuchElementException:
                    self._board_elem = None

    def is_white(self):

        children = self._board_elem.find_elements(By.XPATH, "./*")
        child = [x for x in children if "ranks" in x.get_attribute("class")][0]
        if child.get_attribute("class") == "ranks":
            return True
        else:
            return False

    def is_game_over(self):

        try:

            self.chrome.find_element(By.XPATH, '//*[@id="main-wrap"]/main/aside/div/section[2]')

            return True
        except NoSuchElementException:

            try:

                game_over_window = self.chrome.find_element(By.XPATH, '/html/body/div[2]/main/div[2]/div[3]/div[1]')

                if game_over_window.get_attribute("class") == "complete":
                    return True

                return False
            except NoSuchElementException:
                return False

    def set_moves_tag_name(self):
        if self.is_game_puzzles():
            return False

        move_list_elem = self.get_normal_move_list_elem()

        if move_list_elem is None or move_list_elem == []:
            return False

        try:
            last_child = move_list_elem.find_element(By.XPATH, "*[last()]")
            self.tag_name = last_child.tag_name

            return True
        except NoSuchElementException:
            return False

    def get_move_list(self):

        is_puzzles = self.is_game_puzzles()

        new_game_id = self.get_current_game_id()
        if new_game_id and self._current_game_id and new_game_id != self._current_game_id:
            print(f"[DEBUG] Game ID changed: {self._current_game_id} -> {new_game_id}, resetting moves")
            self.reset_moves_list()
        self._current_game_id = new_game_id

        if is_puzzles:
            move_list_elem = self.get_puzzles_move_list_elem()

            if move_list_elem is None:
                return None
        else:
            move_list_elem = self.get_normal_move_list_elem()

            if move_list_elem is None:
                return None
            if not move_list_elem:
                if self.moves_list:
                    self.reset_moves_list()
                return []
            if self.tag_name is None and self.set_moves_tag_name() is False:
                return []

        try:
            if not is_puzzles:
                all_children = move_list_elem.find_elements(By.CSS_SELECTOR, self.tag_name)
            else:
                all_children = move_list_elem.find_elements(By.CSS_SELECTOR, "move")
        except NoSuchElementException:
            return None

        if self.moves_list and len(all_children) < len(self.moves_list):
            print(f"[DEBUG] Move list shrank ({len(self.moves_list)} -> {len(all_children)}), resetting")
            self.reset_moves_list()
            if not is_puzzles and (self.tag_name is None and self.set_moves_tag_name() is False):
                return []
            try:
                if not is_puzzles:
                    all_children = move_list_elem.find_elements(By.CSS_SELECTOR, self.tag_name)
                else:
                    all_children = move_list_elem.find_elements(By.CSS_SELECTOR, "move")
            except NoSuchElementException:
                return None

        if not self.moves_list:
            children = all_children
        else:
            if not is_puzzles:
                children = move_list_elem.find_elements(By.CSS_SELECTOR, self.tag_name + ":not([data-processed])")
            else:
                children = move_list_elem.find_elements(By.CSS_SELECTOR, "move:not([data-processed])")

        for move_element in children:

            move = re.sub(r"[^a-zA-Z0-9+-]", "", move_element.text)
            if move != "":
                self.moves_list[move_element.id] = move

            self.chrome.execute_script("arguments[0].setAttribute('data-processed', 'true')", move_element)

        return [val for val in self.moves_list.values()]

    def get_puzzles_move_list_elem(self):
        try:

            move_list_elem = self.chrome.find_element(By.XPATH, '/html/body/div[2]/main/div[2]/div[2]/div')

            return move_list_elem
        except NoSuchElementException:
            return None

    def get_normal_move_list_elem(self):
        try:

            move_list_elem = self.chrome.find_element(By.XPATH, '//*[@id="main-wrap"]/main/div[1]/rm6/l4x')

            return move_list_elem
        except NoSuchElementException:
            try:

                self.chrome.find_element(By.XPATH, '//*[@id="main-wrap"]/main/div[1]/rm6')

                return []
            except NoSuchElementException:
                return None

    def is_game_puzzles(self):
        try:

            self.chrome.find_element(By.XPATH, "/html/body/div[2]/main/aside/div[1]/div[1]/div/p[1]")

            return True
        except NoSuchElementException:
            return False

    def click_puzzle_next(self):

        try:
            next_button = self.chrome.find_element(By.XPATH, "/html/body/div[2]/main/div[2]/div[3]/a")
        except NoSuchElementException:
            try:
                next_button = self.chrome.find_element(By.XPATH, '//*[@id="main-wrap"]/main/div[2]/div[3]/div[3]/a[2]')
            except NoSuchElementException:
                return

        self.chrome.execute_script("arguments[0].click();", next_button)

    def click_game_next(self):

        try:
            next_button = self.chrome.find_element(By.XPATH, "//*[contains(text(), 'New opponent')]")
        except NoSuchElementException:
            return
        except StaleElementReferenceException:
            return

        self.chrome.execute_script("arguments[0].click();", next_button)

    def make_mouseless_move(self, move, move_count):
        message = '{"t":"move","d":{"u":"' + move + '","b":1,"a":' + str(move_count) + '}}'
        script = 'lichess.socket.ws.send(JSON.stringify(' + message + '))'
        self.chrome.execute_script(script)

    def get_clock_seconds(self, is_white):
        want = "white" if is_white else "black"
        js = """
            const want = arguments[0];
            const sels = [
                '.clock-' + want + ' .time',
                '.clock.' + want + ' .time',
                '.clock-' + want,
                '.clock.' + want,
                '.rclock-' + want + ' .time'
            ];
            for (const sel of sels) {
                for (const el of document.querySelectorAll(sel)) {
                    const m = (el.innerText || el.textContent || '').match(/(\\d+):(\\d{2})(?:\\.(\\d))?/);
                    if (m) {
                        return parseInt(m[1], 10) * 60 + parseInt(m[2], 10) + (m[3] ? parseInt(m[3], 10) / 10 : 0);
                    }
                }
            }
            return null;
        """
        try:
            val = self.chrome.execute_script(js, want)
            return float(val) if val is not None else None
        except Exception:
            return None
