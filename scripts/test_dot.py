"""Kiểm thử tích vô hướng trên dữ liệu cố định, chạy qua python scripts/run.py test."""
import csv
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

DATA = Path(__file__).resolve().parents[1] / "experiments/testcases"
THREADS = {"seq": (1,), "reduction": (1, 3, 8), "blocks": (1, 3, 8)}

# Dữ liệu lỗi cố định. Ghi vào tệp tạm để không trộn với dữ liệu hợp lệ.
INVALID = [
    ("Tệp rỗng", ""),
    ("Kích thước âm", "-1"),
    ("Kích thước không nguyên", "1.5 2 3"),
    ("Thiếu phần tử", "2 1 2 3"),
    ("Thừa phần tử", "1 2 3 4"),
    ("Phần tử không phải số", "1 x 2"),
    ("Giá trị NaN", "1 nan 2"),
    ("Giá trị vô cực", "1 inf 2"),
    ("Tràn kết quả", "1 1e308 1e308"),
]


DESCRIPTIONS = [
    "Số nguyên dương",  # TC01
    "Số âm, số thực và số 0",  # TC02
    "Hai vectơ rỗng",  # TC03
    "Một phần tử",  # TC04
    "Hai vectơ toàn 0",  # TC05
    "Một vectơ toàn 0",  # TC06
    "Hai vectơ trực giao",  # TC07
    "Hai vectơ giống nhau",  # TC08
    "Hai vectơ toàn số âm",  # TC09
    "Kết quả âm",  # TC10
    "Tích thập phân",  # TC11
    "Số rất nhỏ",  # TC12
    "Tích vượt số nguyên 32 bit",  # TC13
    "Triệt tiêu số lớn",  # TC14
    "Chỉ phần tử đầu đóng góp",  # TC15
    "Chỉ phần tử cuối đóng góp",  # TC16
    "8 phần tử cho 8 luồng",  # TC17
    "Chia 3 dư 1",  # TC18
    "Chia 3 dư 2",  # TC19
    "Chia hết cho 3 và 8",  # TC20
    "Khoảng trắng và xuống dòng",  # TC21
    "Kiểm tra mọi vị trí bằng lũy thừa 2",  # TC22
    "Vectơ dài cố định",  # TC23
]


def load_cases():
    for i, label in enumerate(DESCRIPTIONS, 1):
        case_id = f"TC{i:02}"
        path = DATA / f"{case_id}.txt"
        lines = path.read_text(encoding="ascii").splitlines()
        if not lines or not lines[-1].startswith("# Expected:"):
            raise ValueError(f"{path.name} thiếu dòng # Expected:")
        expected = lines[-1].split(":", 1)[1].strip()
        if not math.isfinite(float(expected)):
            raise ValueError(f"{path.name} có đáp án không hợp lệ")
        yield case_id, label, "file", path, int(lines[0]), expected

    # Kiểm tra riêng dữ liệu sinh trong RAM, không cần tệp đầu vào.
    yield "TC24", "Dãy tuần hoàn trong RAM", "gen", "10003", 10003, "92"


def check(row, threads, source, n, expected):
    actual = row["value"]
    # Với kết quả rất nhỏ khác 0, không để sai số tuyệt đối che mất lỗi trả về 0.
    tolerance = 1e-12 if expected == 0 else 0.0
    if not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=tolerance):
        return f"mong đợi {expected}, nhận {actual}"
    if row["threads"] != threads or row["n"] != n:
        return "Sai kích thước hoặc số luồng cấu hình"

    times = (row["init_ms"], row["io_ms"], row["compute_ms"])
    if (row["io_ms"] > 0) != (source == "file"):
        return "Sai thời gian I/O"
    if min(times) < 0 or not math.isclose(
            sum(times), row["total_ms"], abs_tol=1e-9):
        return "Sai các thành phần thời gian"
    return None


def error_cases(mode, path):
    for label, content in INVALID:
        path.write_text(content, encoding="ascii")
        yield label, [mode, "1", "file", path]
    yield "Tệp không tồn tại", [mode, "1", "file", path.parent / "missing.txt"]
    yield "Không có luồng", [mode, "0", "gen", "1"]
    yield "Quá số luồng", [mode, "257", "gen", "1"]
    yield "Quá kích thước", [mode, "1", "gen", "100000001"]
    yield "Nguồn dữ liệu sai", [mode, "1", "other", "1"]
    yield "Thuật toán không tồn tại", ["other", "1", "gen", "1"]
    if mode == "seq":
        yield "Tuần tự nhiều luồng", [mode, "2", "gen", "1"]


def run_tests(exe, selected="all"):
    modes = list(THREADS) if selected == "all" else [selected]
    cases = list(load_cases())
    rows = []
    print("TC01–TC23 đọc experiments/testcases/TCxx.txt. TC24 dùng dãy cố định trong RAM.")
    for mode in modes:
        print(f"\n[{mode}] Số luồng {THREADS[mode]}")
        for case_id, label, source, value, n, expected in cases:
            status = []
            for p in THREADS[mode]:
                cmd = [exe, mode, str(p), source, value]
                actual = ""
                try:
                    output = subprocess.check_output(cmd, timeout=10, stderr=subprocess.PIPE)
                    row = json.loads(output)
                    actual = row["value"]
                    error = check(row, p, source, n, float(expected))
                except subprocess.CalledProcessError as exc:
                    error = exc.stderr.decode(errors="replace").strip() or str(exc)
                except (subprocess.TimeoutExpired, ValueError, KeyError) as exc:
                    error = str(exc)
                verdict = "PASS" if error is None else "FAIL"
                rows.append([case_id, mode, p, expected, actual, verdict, label, error])
                status.append(f"{p}:{verdict}" + (f" ({error})" if error else ""))
            print(f"{case_id}  {label:<40} {'  '.join(status)}")

        with TemporaryDirectory() as folder:
            errors = error_cases(mode, Path(folder) / "invalid input.txt")
            for index, (label, args) in enumerate(errors, 1):
                case_id = f"ER{index:02}"
                try:
                    result = subprocess.run([exe, *args], capture_output=True, timeout=10)
                    ok = result.returncode == 1 and result.stderr.startswith(b"Error:")
                    actual = result.stderr.decode(errors="replace").strip() or f"exit {result.returncode}"
                except subprocess.TimeoutExpired:
                    ok, actual = False, "Timeout"
                verdict = "PASS" if ok else "FAIL"
                rows.append([case_id, mode, args[1], "Error", actual, verdict, label, ""])
                print(f"{case_id}  {label:<40} {verdict}")

    # Mỗi lần chạy lưu đúng các thuật toán đã chọn.
    path = DATA.parent / "results" / "data" / "correctness.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["case", "mode", "threads", "expected", "actual", "status", "description", "detail"])
        writer.writerows(rows)

    passed = sum(row[5] == "PASS" for row in rows)
    print(f"\nĐạt {passed}/{len(rows)} lượt, lỗi {len(rows) - passed}.")
    print("[Đã lưu] experiments/results/data/correctness.csv")
    return passed == len(rows)
