"""Thí nghiệm bổ sung trên Windows 64-bit, máy có một nhóm bộ xử lý."""
import ctypes as ct
import random
import sys

from benchmark import OUT, save, summarize, environment, save_environment, measure_trial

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


def benchmark_cores(execute, flags, repeat=10):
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
    OUT.mkdir(parents=True, exist_ok=True)
    save_environment("cores", info)
    save("cores_raw.csv", rows)
    summary = summarize_cores(rows)
    save("cores_summary.csv", summary)
    print(f"Đã lưu {OUT / 'cores_summary.csv'}")


def summarize_cores(rows):
    summary = []
    for count in sorted({r["cores"] for r in rows}):
        group = [r for r in rows if r["cores"] == count]
        for row in summarize(group):
            row.pop("efficiency")
            row["core_efficiency"] = None if row["mode"] == "seq" else row["speedup"] / count
            summary.append(dict(cores=count, mask=group[0]["mask"], **row))
    return summary
