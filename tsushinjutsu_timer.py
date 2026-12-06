#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroki Irie
# 非公式の練習用ツールです。国家試験の形式や音声とは異なる点があるのでご理解ご了承の上ご利用ください。
# 本番の出題形式・読み上げ方・採点基準とは異なる場合があります。
"""
第一級海上無線通信士 電気通信術（送話）練習用
欧文 5文字区切り × 20グループ = 100文字 を生成し、2分間タイマーで読み上げ練習する。

使い方:
    python tsushinjutsu_timer.py              # 英字のみ
    python tsushinjutsu_timer.py --random     # 完全ランダム（既定は試験に近い出題）
    python tsushinjutsu_timer.py --phonetic   # フォネティックコード併記
    python tsushinjutsu_timer.py --seed 123   # 同じ問題を再現
    python tsushinjutsu_timer.py --time 150   # 制限時間を変更（秒）
"""
import argparse
import random
import string
import sys
import time

PHONETIC = {
    "A": "ALFA", "B": "BRAVO", "C": "CHARLIE", "D": "DELTA", "E": "ECHO",
    "F": "FOXTROT", "G": "GOLF", "H": "HOTEL", "I": "INDIA", "J": "JULIETT",
    "K": "KILO", "L": "LIMA", "M": "MIKE", "N": "NOVEMBER", "O": "OSCAR",
    "P": "PAPA", "Q": "QUEBEC", "R": "ROMEO", "S": "SIERRA", "T": "TANGO",
    "U": "UNIFORM", "V": "VICTOR", "W": "WHISKEY", "X": "X-RAY",
    "Y": "YANKEE", "Z": "ZULU",
    "0": "NADAZERO", "1": "UNAONE", "2": "BISSOTWO", "3": "TERRATHREE",
    "4": "KARTEFOUR", "5": "PANTAFIVE", "6": "SOXISIX", "7": "SETTESEVEN",
    "8": "OKTOEIGHT", "9": "NOVENINE",
}

GROUP_LEN = 5
TOTAL_CHARS = 100
GROUPS_PER_LINE = 5


def make_groups(rng, exam=True):
    """100字（5字×20組）の問題を作る。電話の試験は本文の英字のみ。
    exam=True（既定）: 試験に近い出題。実施基準の「できる限り多くの異なる文字を含む」に合わせ、
      26文字を均等に使い（各3〜4回）、組の中の重複と隣り合う同じ文字を避ける。
      本番でもまれに同じ文字の連続があるので、15%の問題で1か所だけ作る。
    exam=False: 完全ランダム（--random）。"""
    pool = list(string.ascii_uppercase)
    n_groups = TOTAL_CHARS // GROUP_LEN
    if not exam:
        return ["".join(rng.choice(pool) for _ in range(GROUP_LEN)) for _ in range(n_groups)]
    for _ in range(500):
        cnt = {c: TOTAL_CHARS // len(pool) for c in pool}
        for c in rng.sample(pool, TOTAL_CHARS % len(pool)):
            cnt[c] += 1
        groups, prev, ok = [], "", True
        for _g in range(n_groups):
            s = ""
            for _k in range(GROUP_LEN):
                cand = [c for c in pool if cnt[c] > 0 and c not in s and c != prev]
                if not cand:
                    ok = False
                    break
                pick = rng.choices(cand, weights=[cnt[c] ** 2 for c in cand])[0]
                s += pick
                cnt[pick] -= 1
                prev = pick
            if not ok:
                break
            groups.append(s)
        if not ok:
            continue
        if rng.random() < 0.15:
            g, k = rng.randrange(n_groups), rng.randrange(1, GROUP_LEN)
            s = groups[g]
            if "".join(groups).count(s[k]) >= 2:
                groups[g] = s[:k] + s[k - 1] + s[k + 1:]
        return groups
    return make_groups(rng, exam=False)


def show_text(groups, phonetic: bool):
    print("=" * 60)
    print(f" 送話練習文（{len(groups)}グループ / {len(groups) * GROUP_LEN}文字）")
    print("=" * 60)
    for i in range(0, len(groups), GROUPS_PER_LINE):
        row = groups[i:i + GROUPS_PER_LINE]
        nums = "  ".join(f"{i + j + 1:>5}" for j in range(len(row)))
        print("  " + nums)
        print("  " + "  ".join(row))
        print()
    if phonetic:
        print("-" * 60)
        print(" フォネティックコード")
        print("-" * 60)
        for n, g in enumerate(groups, 1):
            print(f" {n:>2}: {g}  " + " ".join(PHONETIC[c] for c in g))
        print()


def fmt(sec: float) -> str:
    sec = max(0, int(sec + 0.999))
    return f"{sec // 60}:{sec % 60:02d}"


def run_timer(groups, limit: float):
    n = len(groups)
    per_group = limit / n
    print(f"制限時間 {fmt(limit)}（1グループあたり約 {per_group:.1f} 秒）")
    input("Enter キーで開始 ▶ ")
    print("\a", end="")
    start = time.monotonic()
    try:
        while True:
            elapsed = time.monotonic() - start
            remain = limit - elapsed
            if remain <= 0:
                break
            idx = min(int(elapsed / per_group), n - 1)
            bar_len = 30
            filled = int(bar_len * elapsed / limit)
            bar = "#" * filled + "-" * (bar_len - filled)
            line = (f"\r残り {fmt(remain)} [{bar}]  "
                    f"目安: 第{idx + 1:>2}グループ {groups[idx]}  ")
            sys.stdout.write(line)
            sys.stdout.flush()
            time.sleep(0.1)
        sys.stdout.write("\r" + " " * 70 + "\r")
        print(f"\a⏰ 時間終了！（{fmt(limit)} 経過）")
    except KeyboardInterrupt:
        elapsed = time.monotonic() - start
        sys.stdout.write("\r" + " " * 70 + "\r")
        print(f"■ 停止しました。経過時間 {elapsed:.1f} 秒"
              f"（{'時間内' if elapsed <= limit else '時間超過'}）")


def main():
    p = argparse.ArgumentParser(description="1海通 電気通信術 送話練習タイマー")
    p.add_argument("--random", action="store_true", help="完全ランダムで出題（既定は試験に近い出題）")
    p.add_argument("--phonetic", action="store_true", help="フォネティックコードを併記")
    p.add_argument("--seed", type=int, help="乱数シード（同じ問題を再現）")
    p.add_argument("--time", type=float, default=120, help="制限時間（秒）既定120")
    args = p.parse_args()

    rng = random.Random(args.seed)
    while True:
        groups = make_groups(rng, exam=not args.random)
        show_text(groups, args.phonetic)
        run_timer(groups, args.time)
        ans = input("\nもう一度（新しい問題）? [Y/n] ").strip().lower()
        if ans == "n":
            break
        print()


if __name__ == "__main__":
    main()
