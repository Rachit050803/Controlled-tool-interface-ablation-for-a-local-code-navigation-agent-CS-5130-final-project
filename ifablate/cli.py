"""Command line: validate, smoke, bench, run, select-c6, evaluate."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .config import CONDITIONS, RunConfig, get_conditions


def _add_model_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--model", required=True, help="MLX model path or Hugging Face repo id")
    p.add_argument("--temperature", type=float, default=RunConfig.temperature)
    p.add_argument("--top-p", type=float, default=RunConfig.top_p)
    p.add_argument("--max-new-tokens", type=int, default=RunConfig.max_new_tokens)
    p.add_argument("--no-prompt-cache", action="store_true")
    p.add_argument("--thinking", action="store_true", help="enable the model's thinking mode (default off)")


def _backend(args):
    from .backends import MLXBackend
    return MLXBackend(args.model, args.temperature, args.top_p, args.max_new_tokens,
                      use_prompt_cache=not args.no_prompt_cache, enable_thinking=args.thinking)


def _run_cfg(args) -> RunConfig:
    return RunConfig(max_steps=args.max_steps, max_new_tokens=args.max_new_tokens,
                     temperature=args.temperature, top_p=args.top_p)


def cmd_validate(args) -> int:
    from .tasks import load_tasks, validate_paths
    tasks = load_tasks(args.tasks)
    problems = validate_paths(tasks, Path(args.tasks).parent)
    counts = {}
    for t in tasks:
        counts[(t.split, t.type)] = counts.get((t.split, t.type), 0) + 1
    print(f"{len(tasks)} tasks: " + ", ".join(f"{s}/{ty}={n}" for (s, ty), n in sorted(counts.items())))
    tags = {}
    for t in tasks:
        for g in t.tags:
            tags[(t.split, g)] = tags.get((t.split, g), 0) + 1
    if tags:
        print("tags: " + ", ".join(f"{s}/{g}={n}" for (s, g), n in sorted(tags.items())))
    for p in problems:
        print("PROBLEM:", p)
    return 1 if problems else 0


def cmd_smoke(args) -> int:
    """One episode with the transcript printed: check tool-call parsing and caching."""
    from .agent import run_episode
    from .grading import grade
    from .interface import Renderer
    from .logging_utils import EventLogger
    from .tasks import expand_cmd, load_tasks, sandbox
    from .tools import Workspace

    task = next(t for t in load_tasks(args.tasks) if t.id == args.task_id)
    cfg = get_conditions([args.condition], args.c6)[args.condition]
    backend, run_cfg = _backend(args), _run_cfg(args)

    class Printer(EventLogger):
        def log(self, event, **f):
            super().log(event, **f)
            if event == "model_turn":
                print(f"\n--- step {f['step']} | prompt {f['prompt_tokens']} tok, prefilled {f['prefill_tokens']}, "
                      f"generated {f['completion_tokens']}, {f['seconds']}s ---\n{f['text']}")
            elif event == "observation":
                print(f"--- observation{' (ERROR)' if f['is_error'] else ''} ---\n{f['text'][:2000]}")
            elif event in ("parse_error", "context_overflow", "backend_error"):
                print(f"--- {event}: {f}")

    with sandbox(task, Path(args.tasks).parent) as root, Printer(Path(args.log)) as ev:
        ws = Workspace(root, Renderer(cfg), expand_cmd(task.visible_test_cmd), run_cfg.test_timeout_s)
        res = run_episode(task, ws, backend, run_cfg, args.seed, ev)
        g = grade(task, res.answer, root, Path(args.tasks).parent)
    print("\n=== result ===")
    print(json.dumps({**res.to_dict(), "success": g.success, "grade": g.detail,
                      "cache_resets": getattr(backend, "cache_resets", None)}, indent=2))
    return 0


def cmd_bench(args) -> int:
    """Measure prefill and decode speed, then estimate grid run time."""
    backend = _backend(args)
    filler = " ".join(["def function_name(argument): return argument + 1"] * (args.prompt_tokens // 10))
    msgs = [{"role": "user", "content": filler + "\nWrite a long explanation of recursion."}]
    backend.start_episode(0)
    g = backend.generate(msgs, None)
    prefill_tps = g.prefill_tokens / max(g.seconds, 1e-9)  # includes decode time; rough lower bound
    backend.start_episode(0)
    t0 = time.perf_counter()
    g2 = backend.generate([{"role": "user", "content": "Write a long explanation of recursion."}], None)
    decode_tps = g2.completion_tokens / max(time.perf_counter() - t0, 1e-9)
    per_step = args.gen_per_step / decode_tps + args.obs_per_step / prefill_tps
    est = args.episodes * args.steps * per_step
    print(f"prefill ~{prefill_tps:.0f} tok/s (lower bound), decode ~{decode_tps:.1f} tok/s")
    print(f"estimate: {args.episodes} episodes x {args.steps} steps x {per_step:.1f}s/step "
          f"= {est / 3600:.1f} h (with prompt caching working; plus test-run time for fix tasks)")
    return 0


def cmd_run(args) -> int:
    from .runner import run_grid
    from .tasks import load_tasks, validate_paths
    tasks = load_tasks(args.tasks, args.split)
    if args.task_ids:
        keep = set(args.task_ids.split(","))
        tasks = [t for t in tasks if t.id in keep]
    problems = validate_paths(tasks, Path(args.tasks).parent)
    if problems:
        print("\n".join(problems))
        return 1
    conditions = get_conditions(args.conditions.split(","), args.c6)
    seeds = [int(s) for s in args.seeds.split(",")]
    run_grid(tasks, conditions, seeds, _backend(args), _run_cfg(args), Path(args.tasks).parent, args.out,
             args.tasks, order_seed=args.order_seed, limit=args.limit)
    return 0


def cmd_select_c6(args) -> int:
    from .evaluation import write_c6
    spec = write_c6(args.runs, args.out)
    print(json.dumps(spec, indent=2))
    return 0


def cmd_evaluate(args) -> int:
    from .evaluation import write_report
    contrasts = [tuple(c.split(":")) for c in args.contrasts.split(",")] if args.contrasts else None
    path = write_report(args.runs, contrasts, args.n_boot, args.tags.split(",") if args.tags else ())
    print(path.read_text())
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ifablate", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("validate", help="check the task file and paths")
    p.add_argument("--tasks", required=True)
    p.set_defaults(fn=cmd_validate)

    p = sub.add_parser("smoke", help="run one episode and print the transcript")
    p.add_argument("--tasks", required=True)
    p.add_argument("--task-id", required=True)
    p.add_argument("--condition", default="C0", choices=sorted(CONDITIONS) + ["C6"])
    p.add_argument("--c6")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--max-steps", type=int, default=RunConfig.max_steps)
    p.add_argument("--log", default="smoke_events.jsonl")
    _add_model_args(p)
    p.set_defaults(fn=cmd_smoke)

    p = sub.add_parser("bench", help="measure speed and estimate grid time")
    p.add_argument("--prompt-tokens", type=int, default=4000)
    p.add_argument("--episodes", type=int, default=630)
    p.add_argument("--steps", type=float, default=12)
    p.add_argument("--gen-per-step", type=float, default=150)
    p.add_argument("--obs-per-step", type=float, default=600)
    _add_model_args(p)
    p.set_defaults(fn=cmd_bench)

    p = sub.add_parser("run", help="run a condition x task x seed grid (resumable)")
    p.add_argument("--tasks", required=True)
    p.add_argument("--split", choices=["dev", "test"], required=True)
    p.add_argument("--conditions", default="C0,C1,C2,C3,C4,C5")
    p.add_argument("--c6")
    p.add_argument("--seeds", default="0,1,2")
    p.add_argument("--task-ids", help="comma-separated subset (for pilots)")
    p.add_argument("--out", required=True)
    p.add_argument("--max-steps", type=int, default=RunConfig.max_steps)
    p.add_argument("--order-seed", type=int, default=0)
    p.add_argument("--limit", type=int, help="run at most this many new episodes")
    _add_model_args(p)
    p.set_defaults(fn=cmd_run)

    p = sub.add_parser("select-c6", help="choose the combined condition from DEV results")
    p.add_argument("--runs", required=True)
    p.add_argument("--out", default="c6.json")
    p.set_defaults(fn=cmd_select_c6)

    p = sub.add_parser("evaluate", help="write report/ with tables and contrasts")
    p.add_argument("--runs", required=True)
    p.add_argument("--contrasts", help="e.g. C1:C0,C2:C0 (default: every condition vs C0)")
    p.add_argument("--tags", help="tags to split results by, e.g. beyond_100_lines")
    p.add_argument("--n-boot", type=int, default=10000)
    p.set_defaults(fn=cmd_evaluate)
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
