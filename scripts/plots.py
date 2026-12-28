"""Vẽ biểu đồ từ kết quả đo theo số luồng."""
NAMES = {"seq": "Tuần tự", "reduction": "Reduction", "blocks": "Blocks"}
INK = "#18324a"


def number(value, digits=4):
    return f"{value:.{digits}f}".replace(".", ",")


def size(n):
    return f"{n:,}".replace(",", " ")


def finish(plt, fig, title, filename, columns, note=""):
    fig.suptitle(title, fontsize=17, weight="bold", color=INK, y=.97)
    fig.legend(*fig.axes[0].get_legend_handles_labels(), loc="upper center",
               bbox_to_anchor=(.5, .91), ncol=columns, frameon=False, fontsize=11)
    for ax in fig.axes:
        ax.grid(axis="y", color="#dbe4ec")
        ax.set_axisbelow(True)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=7, colors=INK)
    fig.subplots_adjust(left=.075, right=.98, bottom=.16, top=.73, wspace=.24)
    if note:
        fig.text(.5, .035, note, ha="center", color=INK)
    fig.savefig(filename, dpi=165, bbox_inches="tight", pad_inches=.2)
    plt.close(fig)


def plot_threads(rows, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter, MaxNLocator

    out.mkdir(parents=True, exist_ok=True)
    data = {(r["n"], r["mode"], r["threads"]): r for r in rows}
    sizes = sorted({n for n, _, _ in data})
    threads = sorted({p for _, m, p in data if m != "seq"})
    ref = 6 if 6 in threads else max(threads)
    for key, title, unit in [("speedup", "Hệ số tăng tốc", "Speedup (lần)"),
                             ("efficiency", "Hiệu suất song song", "Hiệu suất (%)")]:
        fig, axes = plt.subplots(1, 2, sharey=True, figsize=(12, 5.5))
        for ax, mode in zip(axes, ("reduction", "blocks")):
            ax.set_title(NAMES[mode], color=INK, weight="bold", pad=12)
            for i, n in enumerate(sizes):
                values = [data[n, mode, p][key] for p in threads]
                ax.plot(threads, values, marker="os^D"[i % 4], lw=2.2,
                        color=("#1665a4", "#ce621a", "#008576", "#7651ac")[i % 4],
                        label=f"n = {size(n)}")
            ax.set_xticks(threads)
            ax.set_xlabel("Số luồng", labelpad=8)
            if key == "speedup":
                ax.axhline(1, ls="--", color="#65778a", lw=1.2, zorder=1)
            else:
                ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        axes[0].set_ylabel(unit)
        axes[0].set_ylim(bottom=0)
        finish(plt, fig, title, out / (key + ".png"), min(4, len(sizes)))

    # Các kích thước chênh nhau hơn hai bậc độ lớn, dùng trục riêng cho mỗi nhóm.
    fig, axes = plt.subplots(1, len(sizes), figsize=(4.4 * len(sizes), 5.6))
    for ax, n in zip(axes, sizes):
        group = [data[n, m, 1 if m == "seq" else ref] for m in NAMES]
        totals = [0.] * 3
        for part, label, color in [("compute", "Tính toán", "#14578a"),
                                   ("init", "Khởi tạo", "#93bbd4"), ("io", "Đọc tệp", "#e59a51")]:
            values = [r[part + "_mean_ms"] for r in group]
            ax.bar(range(3), values, bottom=totals, width=.65, label=label, color=color)
            totals = [a + b for a, b in zip(totals, values)]
        for pos, total in enumerate(totals):
            ax.annotate(number(total, 2), (pos, total), xytext=(0, 5),
                        textcoords="offset points", ha="center", color=INK, weight="bold")
        ax.set_xticks(range(3), list(NAMES.values()))
        ax.set_title(f"n = {size(n)}", color=INK, weight="bold", pad=12)
        ax.set_ylim(0, max(totals) * 1.18)
        ax.yaxis.set_major_locator(MaxNLocator(5))
    axes[0].set_ylabel("Thời gian trung bình (ms)")
    finish(plt, fig, "Thành phần thời gian", out / "time_components.png", 3,
           f"Trung bình {rows[0]['trials']} lượt, loại thời gian làm nóng. "
           f"Hai bản song song dùng {ref} luồng. Mỗi nhóm có thang thời gian riêng.")
