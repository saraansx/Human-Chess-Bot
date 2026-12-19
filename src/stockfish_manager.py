import os
import platform
import stat
import tarfile
import zipfile
import tempfile
import shutil
import requests

STOCKFISH_VERSION = "sf_19"
STOCKFISH_BASE_URL = f"https://github.com/official-stockfish/Stockfish/releases/download/{STOCKFISH_VERSION}"

STOCKFISH_URLS = {
    "windows": f"{STOCKFISH_BASE_URL}/stockfish-windows-x86-64-universal.zip",
    "windows_sse": f"{STOCKFISH_BASE_URL}/stockfish-windows-x86-64-universal.zip",
    "linux": f"{STOCKFISH_BASE_URL}/stockfish-linux-x86-64-universal.tar.gz",
    "linux_sse": f"{STOCKFISH_BASE_URL}/stockfish-linux-x86-64-universal.tar.gz",
}

def get_stockfish_dir():

    home = os.path.expanduser("~")
    stockfish_dir = os.path.join(home, ".pawnbit", "stockfish")
    return stockfish_dir

def get_stockfish_path():
    stockfish_dir = get_stockfish_dir()

    if platform.system() == "Windows":

        exe_path = os.path.join(stockfish_dir, "stockfish-windows-x86-64-universal.exe")
        if os.path.exists(exe_path):
            return exe_path

        exe_path = os.path.join(stockfish_dir, "stockfish-windows-x86-64-avx2.exe")
        if os.path.exists(exe_path):
            return exe_path

        exe_path = os.path.join(stockfish_dir, "stockfish-windows-x86-64.exe")
        if os.path.exists(exe_path):
            return exe_path

        exe_path = os.path.join(stockfish_dir, "stockfish.exe")
        if os.path.exists(exe_path):
            return exe_path
    else:

        for name in (
            "stockfish-linux-x86-64-universal",
            "stockfish-ubuntu-x86-64-universal",
            "stockfish-ubuntu-x86-64-avx2",
            "stockfish-ubuntu-x86-64",
            "stockfish",
        ):
            exe_path = os.path.join(stockfish_dir, name)
            if os.path.exists(exe_path):
                return exe_path

    return None

def is_stockfish_installed():
    path = get_stockfish_path()
    return path is not None and os.path.exists(path)

def download_stockfish(progress_callback=None):
    stockfish_dir = get_stockfish_dir()

    os.makedirs(stockfish_dir, exist_ok=True)

    system = platform.system()

    if system == "Windows":
        url = STOCKFISH_URLS["windows"]
        fallback_url = STOCKFISH_URLS["windows_sse"]
        archive_ext = ".zip"
    else:
        url = STOCKFISH_URLS["linux"]
        fallback_url = STOCKFISH_URLS["linux_sse"]
        archive_ext = ".tar.gz"

    if progress_callback:
        progress_callback(0, "Starting download...")

    for attempt, download_url in enumerate([url, fallback_url]):
        try:
            if progress_callback:
                progress_callback(5, f"Downloading Stockfish from GitHub...")

            response = requests.get(download_url, stream=True, timeout=60)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0

            with tempfile.NamedTemporaryFile(delete=False, suffix=archive_ext) as tmp_file:
                tmp_path = tmp_file.name
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        tmp_file.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0 and progress_callback:
                            percent = int(5 + (downloaded / total_size) * 70)
                            progress_callback(percent, f"Downloading... {downloaded // 1024}KB / {total_size // 1024}KB")

            if progress_callback:
                progress_callback(75, "Extracting...")

            if archive_ext == ".zip":
                with zipfile.ZipFile(tmp_path, 'r') as zip_ref:
                    zip_ref.extractall(stockfish_dir)
            else:
                with tarfile.open(tmp_path, 'r:*') as tar_ref:
                    tar_ref.extractall(stockfish_dir)

            os.unlink(tmp_path)

            if progress_callback:
                progress_callback(90, "Setting permissions...")

            candidates = []
            for root, dirs, files in os.walk(stockfish_dir):
                for file in files:
                    if file.startswith("stockfish") and not file.endswith(('.txt', '.md', '.1')):
                        candidate = os.path.join(root, file)
                        try:
                            candidates.append((os.path.getmtime(candidate), candidate))
                        except OSError:
                            pass

            stockfish_exe = max(candidates)[1] if candidates else None

            if stockfish_exe:

                final_path = os.path.join(stockfish_dir, os.path.basename(stockfish_exe))
                if stockfish_exe != final_path:
                    shutil.move(stockfish_exe, final_path)
                    stockfish_exe = final_path

                if system != "Windows":
                    os.chmod(stockfish_exe, os.stat(stockfish_exe).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

                for item in os.listdir(stockfish_dir):
                    item_path = os.path.join(stockfish_dir, item)
                    if os.path.isdir(item_path):
                        shutil.rmtree(item_path)

                if progress_callback:
                    progress_callback(100, "Installation complete!")

                return stockfish_exe
            else:
                if progress_callback:
                    progress_callback(0, "Could not find Stockfish executable in archive")
                continue

        except requests.exceptions.RequestException as e:
            if attempt == 0:

                if progress_callback:
                    progress_callback(0, "AVX2 version failed, trying SSE version...")
                continue
            else:
                if progress_callback:
                    progress_callback(0, f"Download failed: {str(e)}")
                return None
        except Exception as e:
            if progress_callback:
                progress_callback(0, f"Installation failed: {str(e)}")
            return None

    return None

def verify_stockfish(path):
    if not path or not os.path.exists(path):
        return False

    try:
        import subprocess
        result = subprocess.run(
            [path, "uci"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return "uciok" in result.stdout
    except Exception:
        return False

if __name__ == "__main__":

    def print_progress(percent, message):
        print(f"[{percent:3d}%] {message}")

    if is_stockfish_installed():
        path = get_stockfish_path()
        print(f"Stockfish already installed at: {path}")
        print(f"Verification: {'OK' if verify_stockfish(path) else 'FAILED'}")
    else:
        print("Stockfish not found. Downloading...")
        path = download_stockfish(print_progress)
        if path:
            print(f"Installed to: {path}")
            print(f"Verification: {'OK' if verify_stockfish(path) else 'FAILED'}")
        else:
            print("Installation failed!")
