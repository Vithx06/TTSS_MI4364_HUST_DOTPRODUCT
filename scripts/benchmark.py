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

OUT = Path(__file__).resolve().parents[1] / "experiments/results"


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
                   compute_median_ms=median, min_ms=min(times), max_ms=max(times),
                   speedup=speedup, efficiency=speedup / p, bandwidth_GB_s=bandwidth_gbps(n, median))
        # Biểu đồ thời gian dùng cùng các lượt cho cả trung vị và trung bình.
        for part in ("init", "io", "compute", "total", "warmup", "elapsed"):
            values = [r[part + "_ms"] for r in samples]
            for stat, fn in [("mean", statistics.mean), ("median", statistics.median),
                             ("min", min), ("max", max)]:
                row[f"full_{part}_{stat}_ms"] = fn(values)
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
    OUT.mkdir(exist_ok=True)
    save("threads_raw.csv", rows)
    summary = summarize(rows)
    save("threads_summary.csv", summary)
    save_environment("threads", info)
    print(f"\n{repeat} lượt độc lập mỗi cấu hình (ms). Tổng trung bình không gồm warm-up.")
    print("Cấu hình          Trung vị   Tăng tốc  Hiệu suất   |   Khởi tạo TB    I/O TB   Tính TB   Tổng TB")
    for r in summary:
        if r["mode"] == "seq":
            print(f"n = {r['n']:,}")
        print(f"{r['mode']:<10} {r['threads']:>3}   {r['compute_median_ms']:>10.4f} "
              f"{r['speedup']:>8.2f}x {r['efficiency']:>10.1%}    | "
              f"{r['full_init_mean_ms']:>10.4f} {r['full_io_mean_ms']:>10.4f} "
              f"{r['full_compute_mean_ms']:>9.4f} {r['full_total_mean_ms']:>9.4f}")
    print("[Đã lưu] experiments/results/  threads_raw.csv, threads_summary.csv, environment.json", flush=True)
    plot_threads(summary)
    plot_times(summary)


INK = "#17354b"
MODES = [("seq", "Tuần tự", "#64748b"), ("reduction", "Reduction", "#12639b"),
         ("blocks", "Blocks", "#bc4823")]


def plot_threads(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter, MaxNLocator

    sizes = sorted({r["n"] for r in rows})
    metrics = [("speedup", "Tăng tốc (lần)"),
               ("efficiency", "Hiệu suất"),
               ("bandwidth_GB_s", "Băng thông hiệu dụng\n(GB/s)")]
    fig, axes = plt.subplots(3, len(sizes), figsize=(4.35*len(sizes), 8.3),
                             sharex="col", sharey="row", squeeze=False)
    fig.subplots_adjust(left=.09, right=.98, top=.83, bottom=.10, hspace=.25, wspace=.13)
    fig.text(.05, .935, "Hiệu năng theo số luồng", fontsize=19, weight="bold", color=INK)
    for col, n in enumerate(sizes):
        group = [r for r in rows if r["n"] == n]
        seq = next(r for r in group if r["mode"] == "seq")
        threads = sorted({r["threads"] for r in group if r["mode"] != "seq"})
        axes[0, col].set_title(f"n = {n:,}".replace(",", " "), color=INK, weight="bold", pad=12)
        for ax, (key, _) in zip(axes[:, col], metrics):
            # Vòng tròn rỗng và dấu cộng vẫn phân biệt được khi hai điểm trùng nhau.
            for (mode, label, color), style in zip(MODES[1:], ("o-", "+--")):
                data = sorted((r for r in group if r["mode"] == mode), key=lambda r: r["threads"])
                ax.plot(threads, [r[key] for r in data], style, color=color, label=label,
                        lw=2, markersize=8, markerfacecolor="white", markeredgewidth=1.7)
            if key != "efficiency":
                ax.axhline(seq[key], color=MODES[0][2], ls=(0, (5, 4)), lw=1.4,
                           label="Tuần tự", zorder=1.8)
            ax.set_xticks(threads)
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0, pad=6, colors="#415468")
            ax.grid(axis="y", color="#dfe7ef")
            ax.set_axisbelow(True)
    for i, (key, title) in enumerate(metrics):
        ax = axes[i, 0]
        ax.set_ylim(0, 1.12 * max(r[key] for r in rows))
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
        ax.set_ylabel(title, color=INK, weight="bold", labelpad=9)
    axes[1, 0].yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="center right",
               bbox_to_anchor=(.985, .945), ncol=3, frameon=False, fontsize=11)
    fig.supxlabel("Số luồng", y=.025, color=INK, weight="bold")
    fig.savefig(OUT / "performance.png", dpi=160)
    plt.close(fig)


def plot_times(rows):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    sizes = sorted({r["n"] for r in rows})
    count = rows[0]["trials"]
    height = 1.9 + len(sizes) * (1 + .26*len(rows)/len(sizes))
    fig, axes = plt.subplots(len(sizes), 2, figsize=(14, height), squeeze=False)
    fig.subplots_adjust(left=.155, right=.98, top=1-1.4/height, bottom=.8/height, hspace=.38, wspace=.12)
    fig.text(.03, 1-.35/height, f"Thời gian tích vô hướng  |  {count} lượt sau warm-up", weight="bold", fontsize=18, color=INK)
    parts = [("compute", "Tính toán", "#12639b"), ("init", "Khởi tạo", "#97b7ca"), ("io", "Đọc tệp", "#df803b")]
    handles = [Line2D([], [], marker="o", color=INK, label="Trung vị và min–max")]
    handles += [Patch(color=c, label=label) for _, label, c in parts]
    handles.append(Line2D([], [], marker="|", ls="", ms=13, color="black", label="Trung vị tính"))
    fig.legend(handles=handles, ncol=5, loc="upper left", bbox_to_anchor=(.02, 1-.44/height), frameon=False)
    for i, n in enumerate(sizes):
        left, right = axes[i]
        # Ghép hai thuật toán cùng số luồng trên hai dòng liền nhau.
        group = sorted((r for r in rows if r["n"] == n),
                       key=lambda r: (r["mode"] != "seq", r["threads"], r["mode"] == "blocks"))
        seq = group[0]["compute_median_ms"]
        left.axvline(seq, color="#566875", ls="--", lw=1.3)
        names = {key: label for key, label, _ in MODES}
        labels = []
        for y, r in enumerate(group):
            mode = r["mode"]
            name = names[mode]
            labels.append(name if mode == "seq" else f"{name}  |  {r['threads']}")
            mid = r["compute_median_ms"]
            left.errorbar(mid, y, xerr=[[mid-r["min_ms"]], [r["max_ms"]-mid]], fmt="o",
                          capsize=4, color=INK, ecolor="#7096af", lw=2)
            left.text(1.0, y, f"{mid:.4f}", transform=left.get_yaxis_transform(), ha="right", va="center")
            start = 0
            for part, _, color in parts:
                value = r[f"full_{part}_mean_ms"]
                right.barh(y, value, left=start, color=color, height=.68)
                start += value
            right.plot(mid, y, "|", color="black", markersize=12, markeredgewidth=1.6)
            right.text(1.0, y, f"{start:.3f}", transform=right.get_yaxis_transform(), ha="right", va="center")
            if y % 2 == 1:
                for ax in (left, right):
                    ax.axhspan(y-.5, y+1.5, color="#eff4f8", zorder=-2)
        left.set_title(f"n = {n:,}  |  Trung vị tính (ms)".replace(",", " "), loc="left", color=INK, weight="bold")
        right.set_title("Tổng trung bình (ms)  |  Đã loại warm-up", loc="left", color=INK, weight="bold")
        left.set_yticks(range(len(group)), labels)
        right.set_yticks([])
        for ax in (left, right):
            ax.set_xlim(0, ax.dataLim.xmax * 1.22)
            ax.set_xticks([t for t in ax.get_xticks() if 0 <= t <= ax.get_xlim()[1]*.84])
            ax.set_ylim(len(group)-.5, -.5)
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0, pad=6)
            ax.grid(axis="x", color="#dbe4ec")
            ax.set_axisbelow(True)
    fig.text(.03, .2/height, "Số cạnh thuật toán là số luồng.  |  Nét đứt là mốc tuần tự.  |  Vạch đen bên phải ứng với trung vị bên trái.  |  Mỗi ô có thang thời gian riêng.", color=INK)
    fig.savefig(OUT / "time.png", dpi=150)
    plt.close(fig)
