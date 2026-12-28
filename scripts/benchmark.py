"""Đo theo số luồng và dùng chung quy trình đo từng lượt với cores.py."""
from array import array
from collections import defaultdict
import csv
from datetime import datetime
import json
from importlib.metadata import version
import os
from pathlib import Path
import platform
import random
import statistics
from tempfile import TemporaryDirectory
import subprocess

RESULTS = Path(__file__).resolve().parents[1] / "experiments/results"
OUT = RESULTS / "data"


def environment(flags, repeat):
    info = dict(date=datetime.now().astimezone().isoformat(), os=platform.platform(),
                python=platform.python_version(), flags=flags, logical_cpus=os.cpu_count(),
                compiler=subprocess.check_output(["g++", "--version"], text=True).splitlines()[0],
                cpu=platform.processor(), omp_env={k: v for k, v in os.environ.items()
                                                   if k.startswith("OMP_")})
    info["matplotlib"] = version("matplotlib")
    info["timing"] = dict(warmup=1, repeat=repeat, full_processes=repeat, shuffle_seed=4364,
                          scope="Each process runs one warm-up and one timed computation. "
                                "total_ms excludes warm-up and elapsed_ms includes it.")
    if os.name == "nt":
        command = """
        $ErrorActionPreference='Stop'
        $cpu=Get-CimInstance Win32_Processor
        @{cpu=$cpu.Name; physical_cores=$cpu.NumberOfCores;
          ram_bytes=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory;
          gpu=(Get-CimInstance Win32_VideoController).Name} | ConvertTo-Json
        """
        try:
            info.update(json.loads(subprocess.check_output(
                ["powershell", "-NoProfile", "-Command", command], timeout=20)))
        except (OSError, subprocess.SubprocessError, ValueError):
            print("Please record CPU, RAM and GPU manually.")
    return info


def save_environment(section, info):
    # Chạy riêng bench hoặc cores chỉ cập nhật phần tương ứng.
    path = OUT / "environment.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data[section] = info
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def save(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def bandwidth_gbps(n, compute_ms):
    # Hai vector double, mỗi phần tử đọc 8 byte. 1 GB = 10^9 byte.
    return 16 * n / (compute_ms * 1_000_000)


def summarize(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["n"], r["mode"], r["threads"]].append(r)

    summary = []
    order = {"seq": 0, "reduction": 1, "blocks": 2}
    for n, mode, p in sorted(groups, key=lambda k: (k[0], order[k[1]], k[2])):
        samples = groups[n, mode, p]
        times = [r["compute_ms"] for r in samples]
        median = statistics.median(times)
        baseline = statistics.median(r["compute_ms"] for r in groups[n, "seq", 1])
        speedup = baseline / median
        row = dict(n=n, mode=mode, threads=p, trials=len(times),
                   speedup=speedup, efficiency=speedup / p, bandwidth_GB_s=bandwidth_gbps(n, median))
        row["total_speedup"] = (statistics.median(r["total_ms"] for r in groups[n, "seq", 1])
                                / statistics.median(r["total_ms"] for r in samples))
        for part in ("init", "io", "compute", "total", "warmup", "elapsed"):
            values = [r[part + "_ms"] for r in samples]
            q1, _, q3 = statistics.quantiles(values, method="inclusive")
            row[f"{part}_iqr_ms"] = q3 - q1
            for stat, fn in [("mean", statistics.mean), ("median", statistics.median),
                             ("min", min), ("max", max)]:
                row[f"{part}_{stat}_ms"] = fn(values)
        summary.append(row)
    return summary


def write_vectors(path, n):
    # Cùng công thức với generate() trong C++. Ghi theo khối để tiết kiệm RAM.
    # Mỗi khối là bội của chu kỳ nên có thể lặp lại mà không lệch chỉ số.
    with path.open("wb") as file:
        for period in (range(-15, 16), [7 * i % 23 - 11 for i in range(23)]):
            block = array("d", period) * 4096
            count, tail = divmod(n, len(block))
            for _ in range(count):
                block.tofile(file)
            block[:tail].tofile(file)


def measure_trial(execute, trial, mode, threads, n, path=None, **config):
    # Mỗi tiến trình tính hai lần, lần đầu để warm-up, lần sau để so sánh.
    source, value = ("gen", n) if path is None else ("bin", path)
    first, samples = execute(mode, threads, source, value, 1)
    # Tổng của mỗi chu kỳ 31 × 23 bằng 0, chỉ cần kiểm tra phần dư.
    expected = sum((i % 31 - 15) * (7 * i % 23 - 11) for i in range(n % (31 * 23)))
    if first["n"] != n or first["value"] != expected or (first["io_ms"] > 0) != (source == "bin"):
        raise ValueError((mode, n, threads, expected, first))

    sample = samples[0]
    total = first["init_ms"] + first["io_ms"] + sample["compute_ms"]
    measured = dict(trial=trial, **config, mode=mode, n=n, threads=threads,
                    init_ms=first["init_ms"], io_ms=first["io_ms"],
                    warmup_ms=first["compute_ms"], total_ms=total, **sample)
    return first["openmp"], measured


def benchmark(execute, flags, sizes, threads, repeat):
    info = environment(flags, repeat)
    info["input"] = "Shared binary file per size, x then y (native doubles). OS cache enabled. File creation and one pre-read per size excluded."
    info.update(sizes=sizes, threads=threads)
    configs = [("seq", 1)] + [(m, p) for m in ("reduction", "blocks") for p in threads]
    rows = []
    rng = random.Random(4364)
    for n in sizes:
        print(f"[Đo hiệu năng] n = {n:,}, {repeat} lần mỗi cấu hình", flush=True)
        # Tạo một tệp trước khi đo, dùng chung cho mọi thuật toán và lần lặp.
        with TemporaryDirectory() as folder:
            path = Path(folder) / "vectors.bin"
            write_vectors(path, n)
            # Đọc trước toàn bộ tệp một lần, ngoài thời gian đo. Mỗi lượt vẫn tự đọc lại.
            with path.open("rb") as file:
                buffer = bytearray(1024 * 1024)
                while file.readinto(buffer):
                    pass
            for trial in range(1, repeat + 1):
                rng.shuffle(configs)
                for mode, p in configs:
                    info["openmp"], row = measure_trial(execute, trial, mode, p, n, path)
                    rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    save("threads_raw.csv", rows)
    summary = summarize(rows)
    save("threads_summary.csv", summary)
    save_environment("threads", info)

    from plots import plot_threads
    plot_threads(summary, RESULTS / "plots")
    print(f"Đã lưu dữ liệu và biểu đồ trong {RESULTS}")
