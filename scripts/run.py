"""Điểm vào chung. Chạy python scripts/run.py -h để xem các lệnh."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "build" / ("dot.exe" if os.name == "nt" else "dot")
FLAGS = ["-std=c++17", "-Icommon", "-O3", "-march=native", "-fopenmp", "-Wall", "-Wextra", "-Wpedantic"]


def build():
    compiler = shutil.which("g++")
    if not compiler:
        raise SystemExit("Không tìm thấy g++ trong PATH.")
    # Để GCC và chương trình dùng đúng DLL của cùng bộ công cụ MSYS2.
    os.environ["PATH"] = str(Path(compiler).parent) + os.pathsep + os.environ["PATH"]
    EXE.parent.mkdir(exist_ok=True)
    sources = [
        "common/main.cpp",
        "sequential/dot.cpp",
        "parallel/reduction.cpp",
        "parallel/blocks.cpp",
    ]
    subprocess.run([compiler, *FLAGS, *sources, "-o", EXE], cwd=ROOT, check=True)


def execute(mode, threads, source, value, repeat):
    cmd = [EXE, mode, str(threads), source, str(value)]
    if repeat:
        cmd.append(str(repeat))
    first = json.loads(subprocess.check_output(cmd, text=True, timeout=120))
    samples = first.pop("samples", [])
    if len(samples) != repeat or first["threads"] != threads:
        raise ValueError("Sai số lượt đo hoặc số luồng cấu hình")
    for sample in [first, *samples]:
        if sample["value"] != first["value"] or sample["compute_ms"] <= 0:
            raise ValueError(f"Kết quả hoặc thời gian không hợp lệ: {sample}")
    return first, samples


def main():
    parser = argparse.ArgumentParser(description="Dot Product | MI4364")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("build", help="Biên dịch C++")
    test = commands.add_parser("test", help="Kiểm thử trên dữ liệu cố định")
    test.add_argument("mode", nargs="?", default="all",
                      choices=["all", "seq", "reduction", "blocks"],
                      help="Chọn thuật toán, mặc định chạy cả ba")
    cores = commands.add_parser("cores", help="Đo theo số lõi vật lý trên Windows")
    cores.add_argument("--repeat", type=int, default=10)
    bench = argparse.ArgumentParser(add_help=False)
    bench.add_argument("--sizes", nargs="+", type=int, default=[100_000, 2_000_000, 32_000_000])
    bench.add_argument("--threads", nargs="+", type=int, default=[1, 2, 4, 6, 8, 12])
    bench.add_argument("--repeat", type=int, default=10)
    commands.add_parser("bench", parents=[bench], help="Đo khởi tạo, đọc tệp, tính toán và tổng thời gian")
    commands.add_parser("all", parents=[bench], help="Kiểm thử, đo hiệu năng rồi vẽ biểu đồ")
    args = parser.parse_args()

    if args.action in ("bench", "cores", "all"):
        if not 5 <= args.repeat <= 1_000_000:
            parser.error("Cần từ 5 đến 1.000.000 lượt đo sau warm-up.")
    if args.action in ("bench", "all"):
        from importlib.util import find_spec
        if find_spec("matplotlib") is None:
            parser.error("Cần cài Matplotlib bằng lệnh python -m pip install matplotlib")
        if len(set(args.sizes)) < 3:
            parser.error("Cần ít nhất 3 kích thước khác nhau, mỗi cấu hình ít nhất 5 lần.")
        if not all(1 <= n <= 100_000_000 for n in args.sizes):
            parser.error("Kích thước phải thuộc [1, 100000000].")
        if not all(1 <= p <= 256 for p in args.threads):
            parser.error("Số luồng phải thuộc [1, 256].")

    build()
    # Nếu kiểm thử thất bại, dừng trước khi ghi kết quả đo.
    if args.action in ("test", "all"):
        from test_dot import run_tests
        selected = args.mode if args.action == "test" else "all"
        if not run_tests(EXE, selected):
            raise SystemExit(1)
    if args.action in ("bench", "all"):
        from benchmark import benchmark
        benchmark(execute, FLAGS, sorted(set(args.sizes)), sorted(set(args.threads)), args.repeat)
    if args.action in ("cores", "all"):
        from cores import benchmark_cores
        benchmark_cores(execute, FLAGS, args.repeat)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode) from error
