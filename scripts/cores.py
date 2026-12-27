"""Thí nghiệm bổ sung trên Windows 64-bit, máy có một nhóm bộ xử lý."""
import ctypes as ct
import random
import statistics
import sys

from benchmark import OUT, save, bandwidth_gbps, environment, save_environment, measure_trial

THREADS = 4
N = 32_000_000


def physical_cores(api):
    # Windows trả một mặt nạ cho mỗi lõi, gồm tất cả CPU logic của lõi đó.
    # Không giả định hai chỉ số CPU kề nhau thuộc cùng một lõi.
    class Entry(ct.Structure):
        _fields_ = [("mask", ct.c_size_t), ("relationship", ct.c_int),
                    ("detail", ct.c_ulonglong * 2)]

    size = ct.c_ulong()
    api.GetLogicalProcessorInformation(None, ct.byref(size))
    entries = (Entry * (size.value // ct.sizeof(Entry)))()
    if not api.GetLogicalProcessorInformation(entries, ct.byref(size)):
        raise ct.WinError()
    return [e.mask for e in entries if e.relationship == 0]


def benchmark_cores(execute, flags, repeat=7):
    if sys.platform != "win32" or ct.sizeof(ct.c_void_p) != 8:
        print("Skipping core benchmark: Requires 64-bit Windows and 64-bit Python")
        return
    api = ct.windll.kernel32
    cores = physical_cores(api)
    if len(cores) < 6:
        print("Skipping core benchmark: Requires at least 6 physical cores")
        return
    # Chỉ tiến trình Python này và các tiến trình dot.exe con chịu giới hạn.
    # Không chỉnh cấu hình Windows hay tiến trình khác.
    handle = ct.c_void_p(-1)
    original, system = ct.c_size_t(), ct.c_size_t()
    if not api.GetProcessAffinityMask(handle, ct.byref(original), ct.byref(system)):
        raise ct.WinError()
    info = environment(flags, repeat)
    info["input"] = "Vectors generated in RAM in each process. init_ms includes generation."
    info["cores"] = dict(n=N, counts=[2, 4, 6], parallel_threads=THREADS)
    rows = []
    rng = random.Random(4364)
    # Giữ nguyên số luồng khi thay đổi tập lõi được phép dùng.
    configs = [(count, mode, 1 if mode == "seq" else THREADS)
               for count in info["cores"]["counts"] for mode in ("seq", "reduction", "blocks")]
    try:
        for trial in range(1, repeat + 1):
            rng.shuffle(configs)
            for count, mode, threads in configs:
                mask = sum(cores[:count])
                if mask & original.value != mask:
                    raise RuntimeError("Some cores are already restricted")
                if not api.SetProcessAffinityMask(handle, ct.c_size_t(mask)):
                    raise ct.WinError()
                info["openmp"], row = measure_trial(
                    execute, trial, mode, threads, N, cores=count, mask=hex(mask))
                rows.append(row)
    finally:
        if not api.SetProcessAffinityMask(handle, original):
            raise ct.WinError()
    OUT.mkdir(exist_ok=True)
    save_environment("cores", info)
    save("cores_raw.csv", rows)
    summary = summarize_cores(rows)
    save("cores_summary.csv", summary)
    print("Lõi  Phiên bản    Trung vị (ms)   Speedup   Hiệu suất/lõi    GB/s")
    for r in summary:
        eff = r["core_efficiency"]
        label = f"{eff:.1%}" if eff is not None else "—"
        print(f"{r['cores']:>3}  {r['mode']:<10} {r['compute_median_ms']:>13.4f}"
              f" {r['speedup']:>9.2f}x {label:>14} {r['bandwidth_GB_s']:>9.2f}")
    plot_cores(summary)


def summarize_cores(rows):
    summary = []
    for count in sorted({r["cores"] for r in rows}):
        group = [r for r in rows if r["cores"] == count]
        # So với tuần tự trên cùng tập lõi được phép sử dụng.
        baseline = statistics.median(r["compute_ms"] for r in group if r["mode"] == "seq")
        for mode in ("seq", "reduction", "blocks"):
            samples = [r for r in group if r["mode"] == mode]
            times = [r["compute_ms"] for r in samples]
            first = samples[0]
            mid = statistics.median(times)
            speedup = baseline / mid
            summary.append(dict(cores=count, mask=first["mask"], mode=mode, n=first["n"],
                                threads=first["threads"], trials=len(times),
                                compute_median_ms=mid, min_ms=min(times), max_ms=max(times),
                                speedup=speedup, core_efficiency=None if mode == "seq" else speedup / count,
                                bandwidth_GB_s=bandwidth_gbps(first["n"], mid)))
    return summary


def plot_cores(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter
    from benchmark import INK, MODES

    fig, axes = plt.subplots(1, 3, figsize=(14, 5.2))
    counts = sorted({r["cores"] for r in rows})
    metrics = [("compute_median_ms", "Thời gian tính (ms)"), ("speedup", "Tăng tốc (lần)"),
               ("core_efficiency", "Hiệu suất theo lõi")]
    for ax, (key, title) in zip(axes, metrics):
        modes = MODES if key == "compute_median_ms" else MODES[1:]
        width = .84 / len(modes)
        for j, (mode, label, color) in enumerate(modes):
            group = sorted((r for r in rows if r["mode"] == mode), key=lambda r: r["cores"])
            x = [i + (j-(len(modes)-1)/2)*width for i in range(len(counts))]
            values = [r[key] for r in group]
            bars = ax.bar(x, values, width*.93, color=color, label=label)
            if key == "compute_median_ms":
                errors = [[r[key]-r["min_ms"] for r in group], [r["max_ms"]-r[key] for r in group]]
                ax.errorbar(x, values, yerr=errors, fmt="none", capsize=4, color="#142331", lw=1.5)
                for pos, r in zip(x, group):
                    ax.annotate(f"{r[key]:.1f}", (pos, r[key]/2), xytext=(0, 0),
                                textcoords="offset points", ha="center", va="center", color="white", weight="bold", fontsize=9)
            else:
                labels = [f"{v:.2f}×" if key == "speedup" else f"{v:.1%}" for v in values]
                ax.bar_label(bars, labels=labels, padding=4, fontsize=10)
        ax.set_title(title, color=INK, weight="bold", pad=12)
        ax.set_xticks(range(len(counts)), counts)
        ax.set_xlabel("Số lõi vật lý")
        ax.set_ylim(0, ax.get_ylim()[1]*1.12)
        ax.grid(axis="y", color="#dbe4ec")
        ax.set_axisbelow(True)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0)
    axes[1].axhline(1, color="#334155", ls="--", lw=1.3)
    axes[2].yaxis.set_major_formatter(PercentFormatter(1))
    fig.suptitle(f"{N // 1_000_000} triệu phần tử  |  {THREADS} luồng cho mỗi bản song song  |  Tuần tự dùng 1 luồng",
                 weight="bold", color=INK, fontsize=16)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(.5, .91), ncol=3, frameon=False)
    fig.subplots_adjust(left=.04, right=.99, top=.75, bottom=.19, wspace=.21)
    fig.text(.5, .04, "Thời gian là trung vị kèm min–max.  |  Mốc 1× là tuần tự trên cùng tập lõi.  |  Hiệu suất theo lõi = Tăng tốc / số lõi được phép dùng.", ha="center", color=INK)
    fig.savefig(OUT / "cores.png", dpi=160)
    plt.close(fig)
