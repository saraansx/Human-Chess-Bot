import sys
import json
import random
import os
import chess
import chess.engine

class ThinkTimeState:
    def __init__(self):
        self.previous_think_time = 1.5
        self.consecutive_fast_moves = 0
        self.last_capture_square = None
        self.total_moves = 0
        self.clean_streak = 0

_think_state = ThinkTimeState()

def reset_think_state():
    global _think_state
    _think_state = ThinkTimeState()

def _should_premove(
    move_count: int,
    is_recapture: bool,
    num_legal_moves: int,
    consecutive_fast: int
) -> bool:
    base_premove_prob = 0.2126

    if move_count <= 5:

        phase_modifier = 1.5
    elif move_count <= 10:
        phase_modifier = 1.2
    elif move_count <= 35:

        phase_modifier = 0.5
    else:

        phase_modifier = 1.3

    if is_recapture:
        phase_modifier *= 2.5

    if num_legal_moves == 1:
        phase_modifier *= 3.0
    elif num_legal_moves <= 3:
        phase_modifier *= 1.5

    if consecutive_fast >= 2:
        phase_modifier *= 1.2
    if consecutive_fast >= 4:
        phase_modifier *= 1.3

    adjusted_prob = min(0.75, base_premove_prob * phase_modifier)

    return random.random() < adjusted_prob

def _generate_premove_time() -> float:
    base_reaction = 0.40

    variance = random.expovariate(10)
    return base_reaction + min(variance, 0.35)

def _get_phase_base_time(move_count: int) -> float:
    import math

    if move_count <= 3:

        return 0.5
    elif move_count <= 10:

        progress = (move_count - 3) / 7
        return 0.5 + progress * 1.5
    elif move_count <= 20:

        progress = (move_count - 10) / 10
        return 2.0 + math.sin(progress * math.pi / 2) * 2.0
    elif move_count <= 35:

        progress = (move_count - 20) / 15
        return 4.0 - progress * 2.0
    else:

        moves_into_endgame = move_count - 35
        decay = math.exp(-moves_into_endgame / 15)
        return max(0.8, 2.0 * decay)

def _get_complexity_factor(num_legal_moves: int, is_capture: bool, gives_check: bool) -> float:
    import math

    if num_legal_moves <= 5:
        factor = 0.7
    elif num_legal_moves <= 15:
        factor = 0.85
    elif num_legal_moves <= 30:
        factor = 1.0
    elif num_legal_moves <= 45:
        factor = 1.15
    else:
        factor = 1.3

    if is_capture:
        factor *= 1.05
    if gives_check:
        factor *= 1.1

    return factor

def _get_variability_coeffs(elo: int) -> tuple:
    if elo < 1400:
        return (0.1, 0.91)
    elif elo > 1900:
        return (0.6, 1.36)
    else:

        t = (elo - 1400) / 500
        a = 0.1 + t * 0.5
        b = 0.91 + t * 0.45
        return (a, b)

def _sample_log_normal(mean_time: float, elo: int) -> float:
    import math

    if mean_time <= 0:
        return 0.3

    a, b = _get_variability_coeffs(elo)

    std_dev = a + b * mean_time

    cv = std_dev / mean_time

    sigma_squared = math.log(1 + cv * cv)
    sigma = math.sqrt(sigma_squared)
    mu = math.log(mean_time) - sigma_squared / 2

    return random.lognormvariate(mu, sigma)

def calculate_think_time(
    board: chess.Board,
    move: chess.Move,
    move_count: int,
    num_legal_moves: int,
    elo: int = 1500,
    time_control: str = "blitz"
) -> float:
    global _think_state

    time_scales = {"bullet": 0.4, "blitz": 1.0, "rapid": 2.5}
    min_times = {"bullet": 0.4, "blitz": 0.4, "rapid": 0.4}
    max_times = {"bullet": 5.0, "blitz": 12.0, "rapid": 30.0}

    time_scale = time_scales.get(time_control, 1.0)
    min_time = min_times.get(time_control, 0.4)
    max_time = max_times.get(time_control, 12.0)

    if random.random() < 0.05:
        long_ranges = {"bullet": (1.5, 4.0), "blitz": (5.0, 12.0), "rapid": (5.0, 15.0)}
        lo, hi = long_ranges.get(time_control, (5.0, 12.0))
        think_time = random.uniform(lo, hi)
        _think_state.previous_think_time = think_time
        _think_state.consecutive_fast_moves = 0
        return think_time

    is_recapture = False
    if board.move_stack:
        last_move = board.move_stack[-1]
        if board.is_capture(last_move) and move.to_square == last_move.to_square:
            is_recapture = True

    is_capture = board.is_capture(move)

    board.push(move)
    gives_check = board.is_check()
    board.pop()

    is_castling = board.is_castling(move)

    if _should_premove(move_count, is_recapture, num_legal_moves, _think_state.consecutive_fast_moves):
        premove_time = _generate_premove_time()

        _think_state.previous_think_time = premove_time
        _think_state.consecutive_fast_moves += 1
        return premove_time

    base_time = _get_phase_base_time(move_count)

    complexity = _get_complexity_factor(num_legal_moves, is_capture, gives_check)

    if is_recapture:
        type_modifier = 0.3
    elif is_castling:
        type_modifier = 0.5
    elif num_legal_moves == 1:
        type_modifier = 0.35
    elif num_legal_moves <= 3:
        type_modifier = 0.55
    else:
        type_modifier = 1.0

    mean_time = base_time * complexity * type_modifier * time_scale

    rho = 0.4
    mean_time = rho * _think_state.previous_think_time + (1 - rho) * mean_time

    if _think_state.consecutive_fast_moves >= 3:
        mean_time *= 0.85

    think_time = _sample_log_normal(mean_time, elo)

    think_time = max(min_time, min(max_time, think_time))

    _think_state.previous_think_time = think_time
    if think_time < 0.8:
        _think_state.consecutive_fast_moves += 1
    else:
        _think_state.consecutive_fast_moves = 0

    return think_time

def get_weights_path(elo: int) -> str:

    elo_rounded = round(elo / 100) * 100
    elo_rounded = max(1100, min(1900, elo_rounded))

    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)

    weights_path = os.path.join(
        project_dir, "maia_original", "maia_weights", f"maia-{elo_rounded}.pb.gz"
    )

    return weights_path

def get_lc0_path() -> str:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)

    lc0_path = os.path.join(project_dir, "engines", "lc0", "lc0.exe")

    return lc0_path

def main():

    init_line = sys.stdin.readline().strip()
    if not init_line:
        print(json.dumps({"error": "No initialization parameters received"}), flush=True)
        return

    try:
        init_params = json.loads(init_line)
        elo = init_params.get("elo", 1500)
        time_control = init_params.get("time_control", "blitz")
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid init JSON: {e}"}), flush=True)
        return

    lc0_path = get_lc0_path()
    weights_path = get_weights_path(elo)

    if not os.path.exists(lc0_path):
        print(json.dumps({"error": f"lc0 not found at: {lc0_path}"}), flush=True)
        return

    if not os.path.exists(weights_path):
        print(json.dumps({"error": f"Maia weights not found at: {weights_path}"}), flush=True)
        return

    try:
        print(f"Starting lc0 with weights: {weights_path}", file=sys.stderr, flush=True)

        engine = chess.engine.SimpleEngine.popen_uci(
            [
                lc0_path,
                f"--weights={weights_path}",
                "--threads=1",
                "--backend=blas",
                "--verbose-move-stats"
            ],
            stderr=sys.stderr
        )

        limits = chess.engine.Limit(nodes=1)

        print(json.dumps({"status": "ready"}), flush=True)

    except Exception as e:
        print(json.dumps({"error": f"Failed to start lc0: {e}"}), flush=True)
        return

    current_elo = elo
    last_move_count = -1

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        if line == "QUIT":
            break

        try:
            request = json.loads(line)
            fen = request["fen"]
            elo_self = request.get("elo_self", 1500)
            move_count = request.get("move_count", 0)

            if move_count < last_move_count - 2 or (last_move_count > 5 and move_count <= 2):
                print(f"New game detected (move {last_move_count} -> {move_count}), resetting think state", file=sys.stderr, flush=True)
                reset_think_state()
            last_move_count = move_count

            elo_rounded = round(elo_self / 100) * 100
            elo_rounded = max(1100, min(1900, elo_rounded))

            if elo_rounded != current_elo:

                engine.quit()
                weights_path = get_weights_path(elo_self)
                print(f"Switching to ELO {elo_rounded} weights: {weights_path}", file=sys.stderr, flush=True)

                engine = chess.engine.SimpleEngine.popen_uci(
                    [
                        lc0_path,
                        f"--weights={weights_path}",
                        "--threads=1",
                        "--backend=blas",
                        "--verbose-move-stats"
                    ],
                    stderr=sys.stderr
                )
                current_elo = elo_rounded

            board = chess.Board(fen)

            if board.is_game_over():
                print(json.dumps({"error": "Game is over, no moves available"}), flush=True)
                continue

            legal_moves = list(board.legal_moves)
            if not legal_moves:
                print(json.dumps({"error": "No legal moves available"}), flush=True)
                continue

            infos = engine.analyse(board, limits, multipv=3)
            candidates = []
            for info in infos:
                pv = info.get("pv")
                if not pv:
                    continue
                sc = info.get("score")
                cp = sc.pov(board.turn).score(mate_score=10000) if sc is not None else None
                candidates.append((pv[0], cp))

            if not candidates:
                print(json.dumps({"error": "Engine returned no move"}), flush=True)
                continue

            chosen = candidates[0][0]
            state = _think_state
            state.total_moves += 1

            alts = [c[0] for c in candidates[1:] if c[0] != chosen]
            smooth_chance = 0.12
            if state.clean_streak >= 8:
                smooth_chance = 0.35

            smoothed = False
            if alts and move_count >= 12 and state.total_moves >= 10 and random.random() < smooth_chance:
                chosen = random.choice(alts[:2])
                smoothed = True
                state.clean_streak = 0
                print(f"Accuracy smoothing: picking alternate Maia move {chosen.uci()} (streak was broken)", file=sys.stderr, flush=True)
            else:
                state.clean_streak += 1

            best_move = chosen.uci()

            if best_move == "0000" or (len(best_move) >= 4 and best_move[:2] == best_move[2:4]):

                best_move = legal_moves[0].uci()
                print(f"Engine returned invalid move, using fallback: {best_move}", file=sys.stderr, flush=True)

            num_legal = len(legal_moves)

            chosen_move = chess.Move.from_uci(best_move)
            think_time = calculate_think_time(
                board, chosen_move, move_count, num_legal,
                elo=current_elo, time_control=time_control
            )

            print(json.dumps({
                "move": best_move,
                "think_time": think_time,
                "confidence": 0.0,
                "win_prob": 0.5
            }), flush=True)

        except json.JSONDecodeError as e:
            print(json.dumps({"error": f"Invalid request JSON: {e}"}), flush=True)
        except Exception as e:
            print(json.dumps({"error": f"Inference error: {e}"}), flush=True)

    try:
        engine.quit()
    except:
        pass

if __name__ == "__main__":
    main()
