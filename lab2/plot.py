#!/usr/bin/env python3
"""
Читает data/<набор>/timings.csv и Time_*.json, строит:
    report/results.md      - таблица времён, ускорения, эффективности
    report/speedup.png     - графики ускорения (полное и только расчёта) + идеальная линия y = p
    report/breakdown.png   - из чего складывается время (рассылка / расчёт / редукция)

Для каждой комбинации (программа, число процессов) берётся МИНИМУМ по всем запускам.

Запуск: python plot.py
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
# Наборы для Части 2 (матрица) и Части 1 (скалярное произведение)
TRANS_SETS = ["1000x1000", "1001x1000"]
DOT_SETS = ["dot_1000000", "dot_1000001"]
PROCS = [2, 4]
PROGS = {"trans": "Scatterv + Reduce (A.T @ x)", "dot": "Scatterv + Reduce (a * a)"}
COLORS = ["tab:blue", "tab:orange"]
FIELDS = ("t_dist", "t_comp", "t_reduce", "t_total")


def load_trans(name):
    d = HERE / "data" / name
    t_seq = json.loads((d / "Time_trans.json").read_text())["t_seq"]
    best = {}
    with open(d / "timings.csv", newline="") as f:
        for r in csv.DictReader(f):
            p = int(r["procs"])
            if p not in PROCS:
                continue
            row = {"t_dist": float(r["t_dist"]), "t_comp": float(r["t_comp"]),
                   "t_reduce": float(r["t_reduce"]), "t_total": float(r["t_total_min"])}
            cur = best.setdefault((r["program"], p), dict(row))
            for k in FIELDS:
                cur[k] = min(cur[k], row[k])
    return t_seq, best


def load_dot(name):
    d = HERE / "data" / name
    t_seq = json.loads((d / "Time_dot.json").read_text())["t_seq"]
    best = {}
    with open(d / "timings.csv", newline="") as f:
        for r in csv.DictReader(f):
            p = int(r["procs"])
            if p not in PROCS:
                continue
            row = {"t_dist": float(r["t_dist"]), "t_comp": float(r["t_comp"]),
                   "t_reduce": float(r["t_reduce"]), "t_total": float(r["t_total_min"])}
            cur = best.setdefault((r["program"], p), dict(row))
            for k in FIELDS:
                cur[k] = min(cur[k], row[k])
    return t_seq, best


def main():
    data = {}
    for s in TRANS_SETS:
        try:
            data[s] = ("trans", load_trans(s))
        except FileNotFoundError as e:
            print(f"Пропускаю {s}: {e}")
    for s in DOT_SETS:
        try:
            data[s] = ("dot", load_dot(s))
        except FileNotFoundError as e:
            print(f"Пропускаю {s}: {e}")
    if not data:
        raise SystemExit("Нет данных. Сначала выполни run_all.sh")

    out = HERE / "report"
    out.mkdir(exist_ok=True)

    # ---------- таблица ----------
    lines = ["| Часть | Набор | Программа | p | T_seq, мс | Рассылка, мс | Расчёт, мс | Редукция, мс | "
             "T_par, мс | Ускорение полное | Эффективность |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s, (kind, (t_seq, best)) in data.items():
        for prog, pname in PROGS.items():
            if prog != kind:
                continue
            for p in PROCS:
                r = best.get((prog, p))
                if not r:
                    continue
                sp = t_seq / r["t_total"]
                lines.append(
                    f"| {kind.upper()} | {s} | {pname} | {p} | {t_seq*1e3:.3f} | {r['t_dist']*1e3:.3f} | "
                    f"{r['t_comp']*1e3:.3f} | {r['t_reduce']*1e3:.3f} | {r['t_total']*1e3:.3f} | "
                    f"{sp:.3f} | {sp/p:.3f} |")
    lines += ["", "T_seq - последовательная версия на одном процессе (1 поток BLAS). Для каждого столбца взят минимум "
              "по запускам, поэтому сумма фаз может немного отличаться от T_par.",
              "Ускорение полное = T_seq / T_par. Эффективность = ускорение / p."]
    (out / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))

    # ---------- графики ускорения ----------
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    titles = ["Полное ускорение (рассылка + расчёт + редукция)",
              "Ускорение только расчёта (локальная часть)"]
    for ax, key, title in zip(axes, ("t_total", "t_comp"), titles):
        for color, (s, (kind, (t_seq, best))) in zip(COLORS, data.items()):
            prog = kind
            ps = [p for p in PROCS if (prog, p) in best]
            ax.plot(ps, [t_seq / best[(prog, p)][key] for p in ps], "-o", color=color,
                    label=f"{s}, {PROGS[prog]}")
        ax.plot(PROCS, PROCS, "k:", label="идеал y = p")
        ax.axhline(1.0, color="gray", lw=0.8)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log", base=2)
        ax.set_xticks(PROCS)
        ax.set_xticklabels(PROCS)
        ax.set_yticks([0.125, 0.25, 0.5, 1, 2, 4])
        ax.set_yticklabels(["1/8", "1/4", "1/2", "1", "2", "4"])
        ax.set_xlabel("число процессов p")
        ax.set_ylabel("Speedup = T_seq / T_par")
        ax.set_title(title, fontsize=10)
        ax.grid(True, which="both", alpha=0.3)
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "speedup.png", dpi=150)

    # ---------- структура времени (только Часть 2, Scatterv + Reduce) ----------
    trans_data = {s: v for s, v in data.items() if v[0] == "trans"}
    if trans_data:
        fig, axes = plt.subplots(1, len(trans_data), figsize=(5 * len(trans_data), 4), squeeze=False)
        for ax, (s, (kind, (t_seq, best))) in zip(axes[0], trans_data.items()):
            ps = [p for p in PROCS if ("trans", p) in best]
            d = [best[("trans", p)]["t_dist"] * 1e3 for p in ps]
            c = [best[("trans", p)]["t_comp"] * 1e3 for p in ps]
            g = [best[("trans", p)]["t_reduce"] * 1e3 for p in ps]
            x = range(len(ps))
            ax.bar(x, d, label="Scatterv A и x")
            ax.bar(x, c, bottom=d, label="локальный расчёт A.T @ x_part")
            ax.bar(x, g, bottom=[a + b for a, b in zip(d, c)], label="Reduce (MPI.SUM)")
            ax.axhline(t_seq * 1e3, color="k", ls="--", label="T_seq")
            ax.set_xticks(list(x))
            ax.set_xticklabels(ps)
            ax.set_xlabel("p")
            ax.set_ylabel("мс")
            ax.set_title(s)
        axes[0][0].legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(out / "breakdown.png", dpi=150)

    print(f"\nСохранено: {out/'results.md'}, {out/'speedup.png'}, {out/'breakdown.png'}")


if __name__ == "__main__":
    main()
