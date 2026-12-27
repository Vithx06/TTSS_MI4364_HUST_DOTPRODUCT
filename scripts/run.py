"""Điểm vào chung. Chạy python scripts/run.py -h để xem các lệnh."""
import argparse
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


def main():
    parser = argparse.ArgumentParser(description="Dot Product | MI4364")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("build", help="Biên dịch C++")
    test = commands.add_parser("test", help="Kiểm thử trên dữ liệu cố định")
    test.add_argument("mode", nargs="?", default="all",
                      choices=["all", "seq", "reduction", "blocks"],
                      help="Chọn thuật toán, mặc định chạy cả ba")
    args = parser.parse_args()
    build()
    if args.action == "test":
        from test_dot import run_tests
        if not run_tests(EXE, args.mode):
            raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode) from error
