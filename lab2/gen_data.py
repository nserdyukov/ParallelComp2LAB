#!/usr/bin/env python3
"""
Генератор тестовых данных для ЛР №2.

Создаёт в папке data/<набор>/ три файла:
    in.dat     - "M N" (для Части 2) или "M" (для Части 1)
    AData.dat  - матрица A (M x N) для Части 2
    xData.dat  - вектор x длины M для Части 2
    aData.dat  - вектор a длины M для Части 1 (в папке dot_<M>)

Примеры:
    python gen_data.py 1000 1000          # Часть 2: матрица 1000x1000, вектор x длины 1000
    python gen_data.py 1001 1000          # Часть 2: M не делится на число процессов
    python gen_data.py --dot 1000000      # Часть 1: вектор a длины 1000000
    python gen_data.py --dot 1000001      # Часть 1: M не делится на число процессов
"""
import argparse
import time
from pathlib import Path

import numpy as np


def write_array(path: Path, data: np.ndarray, binary: bool) -> None:
    if binary:
        data.tofile(path)
    else:
        np.savetxt(path, data, fmt="%.8f")


def main() -> None:
    parser = argparse.ArgumentParser(description="Генератор тестовых данных для ЛР №2")
    parser.add_argument("M", type=int, nargs="?", default=None,
                        help="число строк матрицы (или длина вектора для --dot)")
    parser.add_argument("N", type=int, nargs="?", default=None,
                        help="число столбцов матрицы (для Части 2)")
    parser.add_argument("--dot", action="store_true",
                        help="генерировать только вектор a для Части 1 (скалярное произведение)")
    parser.add_argument("--out", type=Path, default=None,
                        help="папка вывода (по умолчанию data/<M>x<N> или data/dot_<M>)")
    parser.add_argument("--seed", type=int, default=42, help="seed генератора")
    parser.add_argument("--binary", action="store_true",
                        help="писать в бинарном формате float64 вместо текстового")
    args = parser.parse_args()

    if args.dot:
        if args.M is None or args.M <= 0:
            parser.error("для --dot укажите положительное M (длину вектора)")
        M = args.M
        out_dir = args.out or Path(__file__).resolve().parent / "data" / f"dot_{M}"
        out_dir.mkdir(parents=True, exist_ok=True)

        rng = np.random.default_rng(args.seed)
        a = rng.uniform(-1.0, 1.0, size=M)

        (out_dir / "in.dat").write_text(f"{M}\n", encoding="utf-8")
        write_array(out_dir / "aData.dat", a, args.binary)
        fmt = "binary float64" if args.binary else "text"
        print(f"Готово (Часть 1): вектор a длины {M}, формат: {fmt}, папка: {out_dir}")
        for name in ("in.dat", "aData.dat"):
            size_mb = (out_dir / name).stat().st_size / 1024 / 1024
            print(f"  {name:10s} {size_mb:8.2f} МБ")
        return

    if args.M is None or args.N is None or args.M <= 0 or args.N <= 0:
        parser.error("для Части 2 укажите положительные M и N")

    M, N = args.M, args.N
    out_dir = args.out or Path(__file__).resolve().parent / "data" / f"{M}x{N}"
    out_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(args.seed)
    t0 = time.perf_counter()
    A = rng.uniform(-1.0, 1.0, size=(M, N))
    x = rng.uniform(-1.0, 1.0, size=M)   # длина M, так как b = A.T @ x

    (out_dir / "in.dat").write_text(f"{M} {N}\n", encoding="utf-8")
    write_array(out_dir / "AData.dat", A, args.binary)
    write_array(out_dir / "xData.dat", x, args.binary)
    fmt = "binary float64" if args.binary else "text"

    dt = time.perf_counter() - t0
    print(f"Готово (Часть 2): {M}x{N}, формат: {fmt}, папка: {out_dir}, время: {dt:.1f} с")
    for name in ("in.dat", "AData.dat", "xData.dat"):
        size_mb = (out_dir / name).stat().st_size / 1024 / 1024
        print(f"  {name:10s} {size_mb:8.2f} МБ")


if __name__ == "__main__":
    main()
