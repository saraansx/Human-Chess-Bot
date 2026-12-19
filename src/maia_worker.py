import sys
import json
import random
import os
import chess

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
    max_times = {"bullet": 4.0, "blitz": 8.0, "rapid": 10.0}

    time_scale = time_scales.get(time_control, 1.0)
    min_time = min_times.get(time_control, 0.4)
    max_time = max_times.get(time_control, 12.0)

    if random.random() < 0.05:
        long_ranges = {"bullet": (1.5, 3.5), "blitz": (4.0, 8.0), "rapid": (4.0, 10.0)}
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

def _maia3_save_root() -> str:
    if getattr(sys, "frozen", False):
        project_dir = os.path.dirname(os.path.abspath(sys.executable))
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_dir = os.path.dirname(script_dir)
    return os.path.join(project_dir, "maia3_models")

def _load_maia3(time_control: str, use_gpu: bool):
    import torch
    from maia3.uci import parse_args, load_model
    from maia3.utils import get_all_possible_moves

    device = "cuda" if (use_gpu and torch.cuda.is_available()) else "cpu"
    ckpt = os.path.join(_maia3_save_root(), "maia3-79m.pt")
    if not os.path.exists(ckpt):
        from huggingface_hub import hf_hub_download
        os.makedirs(os.path.dirname(ckpt), exist_ok=True)
        ckpt = hf_hub_download(
            repo_id="UofTCSSLab/Maia3-79M",
            filename="maia3-79m.pt",
            local_dir=os.path.dirname(ckpt),
        )
    cfg = parse_args([
        "--model", "maia3-79m",
        "--checkpoint-path", ckpt,
        "--device", device,
        "--temperature", "0",
    ])
    model = load_model(cfg)
    all_moves = get_all_possible_moves()
    move_dict = {m: i for i, m in enumerate(all_moves)}
    print(f"Maia-3 79M loaded: device={device}", file=sys.stderr, flush=True)
    return model, cfg, move_dict, all_moves

def _infer_maia3(model, cfg, move_dict, all_moves, board, elo_self, elo_oppo, base=0.0, inc=0.0, clk_left=0.0):
    import torch
    from collections import deque
    from torch.amp import autocast
    from maia3.dataset import get_historical_tokens, get_legal_moves_mask, tokenize_board
    from maia3.utils import mirror_move

    legal_mask = get_legal_moves_mask(board, move_dict)
    if not bool(legal_mask.any()):
        return {}, 0.5

    positions = []
    replay = board.copy()
    for _ in range(cfg.history):
        positions.append(tokenize_board(replay))
        if not replay.move_stack:
            break
        replay.pop()
    history = deque(reversed(positions), maxlen=cfg.history)
    tokens = get_historical_tokens(history, cfg, base=base, inc=inc, clk_left_before=clk_left, clk_ponder=0.0)
    tokens = tokens.unsqueeze(0).to(cfg.device)
    self_t = torch.tensor([elo_self], dtype=torch.long, device=cfg.device)
    oppo_t = torch.tensor([elo_oppo], dtype=torch.long, device=cfg.device)
    with torch.no_grad():
        with autocast("cuda", enabled=cfg.use_amp and cfg.device.startswith("cuda")):
            logits_move, logits_value, _ = model(tokens, self_t, oppo_t)
        masked = logits_move.float().masked_fill(~legal_mask.to(cfg.device), float("-inf"))
        probs = torch.softmax(masked, dim=-1)[0].cpu().tolist()
        value_probs = torch.softmax(logits_value.float(), dim=-1)[0].cpu().tolist()
    win_prob = value_probs[0] + 0.5 * value_probs[1]

    ranked = sorted(
        ((all_moves[i], probs[i]) for i in range(len(probs)) if probs[i] > 0.0),
        key=lambda item: item[1],
        reverse=True,
    )
    moves = {}
    for uci, prob in ranked:
        move_uci = uci if board.turn == chess.WHITE else mirror_move(uci)
        moves[move_uci] = prob
    return moves, win_prob

def main():

    init_line = sys.stdin.readline().strip()
    if not init_line:
        print(json.dumps({"error": "No initialization parameters received"}), flush=True)
        return

    try:
        init_params = json.loads(init_line)
        elo = init_params.get("elo", 1500)
        time_control = init_params.get("time_control", "blitz")
        use_gpu = bool(init_params.get("use_gpu", True))
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"Invalid init JSON: {e}"}), flush=True)
        return

    try:
        maia3_model_obj, maia3_cfg, maia3_move_dict, maia3_all_moves = _load_maia3(time_control, use_gpu)
    except Exception as e:
        print(json.dumps({"error": f"Failed to load Maia-3: {e}"}), flush=True)
        return

    print(json.dumps({"status": "ready"}), flush=True)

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
            elo_oppo = request.get("elo_oppo", elo_self)
            move_count = request.get("move_count", 0)

            if move_count < last_move_count - 2 or (last_move_count > 5 and move_count <= 2):
                print(f"New game detected (move {last_move_count} -> {move_count}), resetting think state", file=sys.stderr, flush=True)
                reset_think_state()
            last_move_count = move_count

            board = chess.Board(fen)
            moves = request.get("moves") or []
            if moves:
                try:
                    replay = chess.Board()
                    for uci in moves:
                        replay.push_uci(uci)
                    if replay.fen() == board.fen():
                        board = replay
                except Exception:
                    pass

            if board.is_game_over():
                print(json.dumps({"error": "Game is over, no moves available"}), flush=True)
                continue

            legal_moves = list(board.legal_moves)
            if not legal_moves:
                print(json.dumps({"error": "No legal moves available"}), flush=True)
                continue

            candidates = []
            probs, win_prob = _infer_maia3(
                maia3_model_obj, maia3_cfg, maia3_move_dict, maia3_all_moves,
                board, elo_self, elo_oppo
            )
            for uci, prob in probs.items():
                candidates.append((chess.Move.from_uci(uci), prob))
                if len(candidates) >= 3:
                    break
            current_elo = elo_self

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

            if alts and move_count >= 12 and state.total_moves >= 10 and random.random() < smooth_chance:
                chosen = random.choice(alts[:2])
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
                "win_prob": win_prob
            }), flush=True)

        except json.JSONDecodeError as e:
            print(json.dumps({"error": f"Invalid request JSON: {e}"}), flush=True)
        except Exception as e:
            print(json.dumps({"error": f"Inference error: {e}"}), flush=True)

if __name__ == "__main__":
    main()
