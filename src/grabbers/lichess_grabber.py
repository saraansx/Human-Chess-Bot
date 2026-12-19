import re
import time

from selenium.webdriver.common.by import By

from grabbers.grabber import Grabber

class LichessGrabber(Grabber):
    def __init__(self, chrome_url, chrome_session_id):
        super().__init__(chrome_url, chrome_session_id)
        self.tag_name = None
        self._current_game_id = None

    def reset_moves_list(self):
        self.moves_list = {}
        self.tag_name = None
        self._current_game_id = None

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
                elems = self.chrome.find_elements(By.CSS_SELECTOR, ".main-board cg-container")
                if elems:
                    self._board_elem = elems[0]
                    return
            except Exception:
                pass
            self._board_elem = None
            time.sleep(0.2)

    def is_white(self):
        try:
            val = self.chrome.execute_script(
                "const w = document.querySelector('.main-board .cg-wrap');"
                "if (!w) return null;"
                "return w.className.includes('orientation-white') ? true : "
                "(w.className.includes('orientation-black') ? false : null);"
            )
            return val
        except Exception:
            return None

    def is_game_over(self):
        try:
            return bool(self.chrome.execute_script(
                "return !!(document.querySelector('.result-wrap')"
                " || document.querySelector('.puzzle__feedback.after')"
                " || document.querySelector('.analyse__moves .result'));"
            ))
        except Exception:
            return False

    def is_game_puzzles(self):
        try:
            return bool(self.chrome.execute_script(
                "return !!document.querySelector('main.puzzle, .puzzle__moves');"
            ))
        except Exception:
            return False

    def get_move_list(self):
        js = """
            const clean = (s) => (s || '').replace(/\\s+/g, ' ').trim();
            let els = null;
            const puzzle = document.querySelector('.puzzle__moves');
            const roundApp = document.querySelector('.round__app');
            const analyse = document.querySelector('.analyse__moves');
            if (puzzle) {
                els = [...puzzle.querySelectorAll('move')];
            } else if (roundApp) {
                els = [...roundApp.querySelectorAll('aux8, l4x')];
                if (!els.length) els = [...roundApp.querySelectorAll('move')];
            } else if (analyse) {
                els = [...analyse.querySelectorAll('.tview2-column > move')].filter(e =>
                    !e.classList.contains('empty') && !e.classList.contains('comp'));
                if (!els.length) els = [...analyse.querySelectorAll('move')].filter(e =>
                    !e.classList.contains('empty') && !e.classList.contains('comp'));
            } else {
                return null;
            }
            return els.map(e => clean((e.querySelector('san') || e).textContent));
        """
        try:
            raw = self.chrome.execute_script(js)
        except Exception:
            return None
        if raw is None:
            return None

        moves = []
        for text in raw:
            if not text or text in ("...", "\u2026", "\u2013"):
                continue
            move = re.sub(r"[^a-zA-Z0-9+-]", "", text)
            if move:
                moves.append(move)
        self.moves_list = {i: m for i, m in enumerate(moves)}
        return moves

    def click_puzzle_next(self):
        try:
            self.chrome.execute_script(
                "const b = document.querySelector('.puzzle__feedback.after .continue')"
                " || document.querySelector('.puzzle__controls button[data-act=\"next\"]:not([disabled])')"
                " || document.querySelector('.puzzle__controls button[data-act=\"last\"]:not([disabled])');"
                "if (b) { b.click(); return true; }"
                "return false;"
            )
        except Exception:
            pass

    def get_clock_seconds(self, is_white):
        want = "white" if is_white else "black"
        js = """
            const want = arguments[0];
            const sels = [
                '.rclock-' + want + ' .time',
                '.rclock-' + want,
                '.clock-' + want + ' .time',
                '.clock.' + want + ' .time',
                '.clock-' + want,
                '.clock.' + want,
                '.rclock-' + want + ' time'
            ];
            for (const sel of sels) {
                for (const el of document.querySelectorAll(sel)) {
                    const t = ((el.textContent || el.innerText || '') + '').replace(/\\s+/g, '');
                    const m = t.match(/(?:(\\d+):)?(\\d+):(\\d{2})(?:\\.(\\d))?/);
                    if (m) {
                        const h = parseInt(m[1] || '0', 10);
                        const mi = parseInt(m[2], 10);
                        const s = parseInt(m[3], 10);
                        const tenth = m[4] ? parseInt(m[4], 10) / 10 : 0;
                        return h * 3600 + mi * 60 + s + tenth;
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
