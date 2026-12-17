import subprocess
import sys
import os
import json

class MaiaProcess:

    def __init__(self, elo: int = 1500, time_control: str = "blitz"):
        self.process = None
        self.elo = elo
        self.time_control = time_control

    def start(self) -> bool:

        script_dir = os.path.dirname(os.path.abspath(__file__))
        worker_path = os.path.join(script_dir, "maia_worker.py")

        if not os.path.exists(worker_path):
            raise RuntimeError(f"Maia worker script not found: {worker_path}")

        try:
            self.process = subprocess.Popen(
                [sys.executable, worker_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                cwd=script_dir
            )
        except Exception as e:
            raise RuntimeError(f"Failed to start Maia worker: {e}")

        init_params = {
            "elo": self.elo,
            "time_control": self.time_control
        }
        self._send(init_params)

        response = self._receive(timeout=30)
        if response is None:
            stderr = self.process.stderr.read() if self.process.stderr else ""
            self.stop()
            raise RuntimeError(f"Maia worker did not respond. Stderr: {stderr}")

        if "error" in response:
            self.stop()
            raise RuntimeError(f"Maia initialization failed: {response['error']}")

        if response.get("status") != "ready":
            self.stop()
            raise RuntimeError(f"Unexpected response: {response}")

        return True

    def get_move(self, fen: str, elo_self: int, elo_oppo: int, move_count: int = 0) -> tuple:
        if not self.process or self.process.poll() is not None:
            raise RuntimeError("Maia worker is not running")

        request = {
            "fen": fen,
            "elo_self": elo_self,
            "elo_oppo": elo_oppo,
            "move_count": move_count
        }
        self._send(request)

        response = self._receive(timeout=30)
        if response is None:
            raise RuntimeError("Maia worker did not respond")

        if "error" in response:
            raise RuntimeError(f"Maia inference error: {response['error']}")

        return response["move"], response.get("think_time", 1.0)

    def stop(self):
        if self.process:
            try:
                self._send_raw("QUIT\n")
                self.process.wait(timeout=5)
            except:
                self.process.kill()
            finally:
                self.process = None

    def _send(self, data: dict):
        self._send_raw(json.dumps(data) + "\n")

    def _send_raw(self, text: str):
        if self.process and self.process.stdin:
            try:
                self.process.stdin.write(text)
                self.process.stdin.flush()
            except:
                pass

    def _receive(self, timeout: float = 30) -> dict:
        if not self.process or not self.process.stdout:
            return None

        import threading
        import queue
        import time

        result_queue = queue.Queue()
        stop_event = threading.Event()

        def read_lines():
            try:
                while not stop_event.is_set():
                    line = self.process.stdout.readline()
                    if not line:
                        result_queue.put(None)
                        break
                    line = line.strip()
                    if line:
                        result_queue.put(line)

                        if line.startswith('{'):
                            break
            except:
                result_queue.put(None)

        reader = threading.Thread(target=read_lines, daemon=True)
        reader.start()

        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                line = result_queue.get(timeout=1)
                if line is None:
                    return None

                if line.startswith('{'):
                    try:
                        stop_event.set()
                        return json.loads(line)
                    except json.JSONDecodeError:
                        continue

            except queue.Empty:
                continue

        stop_event.set()
        return None

    def __del__(self):
        self.stop()

def initialize_maia(elo: int = 1500, time_control: str = "blitz", device: str = "auto") -> tuple:
    maia = MaiaProcess(elo=elo, time_control=time_control)
    maia.start()
    return maia, None

def get_maia_move(maia_process: MaiaProcess, _prepared, fen: str,
                  elo_self: int, elo_oppo: int, move_count: int = 0) -> tuple:
    return maia_process.get_move(fen, elo_self, elo_oppo, move_count)

def is_maia_available() -> bool:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)

    lc0_path = os.path.join(project_dir, "engines", "lc0", "lc0.exe")
    weights_path = os.path.join(project_dir, "maia_original", "maia_weights", "maia-1500.pb.gz")

    return os.path.exists(lc0_path) and os.path.exists(weights_path)
