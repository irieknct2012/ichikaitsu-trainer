#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Hiroki Irie
# 非公式の練習用ツールです。国家試験の形式や音声とは異なる点があるのでご理解ご了承の上ご利用ください。
# 本番の出題形式・読み上げ方・採点基準とは異なる場合があります。
"""
第一級海上無線通信士 電気通信術（受話）練習用  ver.3
欧文 5文字×20グループ = 100文字 をフォネティックコードで読み上げ、2分間で出題 → 採点。

ver.2 の変更点
  * Microsoft Edge のニューラル音声（edge-tts）で各文字の音声を一度だけ生成・保存し、
    以後はその音声を再生（2回目以降はオフラインで動作）
  * ITU（国際電気通信規則）の強勢に合わせた綴りで発音させる（AL-fah, KEH-beck, OSS-cah…）
  * 組と組の間（--group-gap、既定 1.2 秒）を先に確保し、残りを文字間に配るので
    5文字の区切りが耳で分かる（文字間は --letter-gap で固定も可）
  * 試験に近い出題：26文字を均等に使い、組の中の重複と同じ文字の連続を避ける
    （完全ランダムにするときは --random）
  * 自分で録音した音声や入手した音源（A.wav, B.mp3 …）を --voice-dir で使用可能

準備（初回のみ）:
    python -m pip install -r requirements.txt

使い方:
    python juwa_practice.py --preview                 # 全文字を試聴（音声選び用）
    python juwa_practice.py --list-voices             # 使える英語音声の一覧
    python juwa_practice.py                           # 練習（既定の音声）
    python juwa_practice.py --voice en-GB-RyanNeural  # 音声を変更
    python juwa_practice.py --style plain             # 普通の綴りで読ませる
    python juwa_practice.py --group-gap 1.5           # 組の間を長く（区切りをはっきり）
    python juwa_practice.py --time 100                # 100秒で読む（間が詰まる）
    python juwa_practice.py --speed 15                # 声そのものを15%速く
    python juwa_practice.py --letter-gap 0.7          # 文字間を固定（総時間は変動）
    python juwa_practice.py --voice-dir my_voice      # 自前の音源フォルダを使う
    python juwa_practice.py --random --seed 5 --time 150
"""
import argparse
import asyncio
import os
import random
import string
import sys
import time
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

# 標準の綴り（画面表示用）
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

# ITU の発音表記（大文字=強勢）を、英語TTSがその通り読むように書き換えたもの
ITU_SPEAK = {
    "A": "AL fah", "B": "BRAH voh", "C": "CHAR lee", "D": "DELL tah",
    "E": "ECK oh", "F": "FOKS trot", "G": "Golf", "H": "hoh TELL",
    "I": "IN dee ah", "J": "=Juliet.", "K": "KEY loh", "L": "LEE mah",
    "M": "Mike", "N": "=November.", "O": "=Oscar.", "P": "pah PAH",
    "Q": "=Kebeck.", "R": "ROW me oh", "S": "see AIR rah", "T": "TANG go",
    "U": "YOU nee form", "V": "VIK tah", "W": "WISS key", "X": "ECKS ray",
    "Y": "YANG key", "Z": "ZOO loo",
    "0": "nah dah zay roh", "1": "oo nah wun", "2": "bees soh too",
    "3": "tay rah tree", "4": "kar tay fower", "5": "pan tah five",
    "6": "sok see six", "7": "say tay seven", "8": "ok toh ait",
    "9": "no vay niner",
}

# 数字: NATO 方式（既定） / ITU 海上方式（無線通信規則 付録14）
DIGITS_NATO_NAME = {
    "0": "ZERO", "1": "ONE", "2": "TWO", "3": "THREE", "4": "FOUR",
    "5": "FIVE", "6": "SIX", "7": "SEVEN", "8": "EIGHT", "9": "NINE",
}
DIGITS_NATO_SPEAK = {
    "0": "=Zee-ro.", "1": "=Wun.", "2": "=Too.", "3": "=Tree.", "4": "=Fow-er.",
    "5": "=Fife.", "6": "=Six.", "7": "=Seven.", "8": "=Eight.", "9": "=Niner.",
}


def set_number_style(style):
    if style == "nato":
        PHONETIC.update(DIGITS_NATO_NAME)
        ITU_SPEAK.update(DIGITS_NATO_SPEAK)


DEFAULT_VOICE ="en-US-ChristopherNeural"
GROUP_LEN = 5
TOTAL_CHARS = 100
BASE_DIR = Path(__file__).resolve().parent / "phonetic_voice"
AUDIO_EXT = (".wav", ".ogg", ".mp3")


# ---------------- 音声の生成・読み込み ----------------
def tts_text(ch: str, style: str) -> str:
    if style == "itu":
        return _itu_phrase(ch)
    return PHONETIC[ch].capitalize().replace("-", " ")


def _itu_phrase(ch: str) -> str:
    # "=" で始まる場合はその文字列をそのまま読ませる
    if ITU_SPEAK[ch].startswith("="):
        return ITU_SPEAK[ch][1:]
    # 音節をハイフンで繋ぎ、強勢音節は先頭大文字にする（例: "Al-fah", "hoh-Tell"）
    parts = ITU_SPEAK[ch].split()
    out = [p.capitalize() if p.isupper() else p.lower() for p in parts]
    return "-".join(out) + "."


OVERRIDE_FILE = Path(__file__).resolve().parent / "phonetic_override.txt"
OVERRIDE_TEMPLATE = """\
# 読ませ方の調整ファイル（juwa_practice.py が読み込みます）
# 書式:  文字=読ませる文字列     例)  Q=Kebeck.
# 行頭 # はコメント。書き換えて保存すると、次回その文字の音声だけ作り直します。
# 合わない場合は、普通の綴り・カタカナ風の綴り・ハイフン区切りなどを試してください。
#   例)  Q=Keh-beck.   Q=Kay beck.   O=Oss car.   J=Jule yet.
J=Juliet.
N=November.
O=Oscar.
Q=Kebeck.
"""


def load_overrides():
    if not OVERRIDE_FILE.exists():
        OVERRIDE_FILE.write_text(OVERRIDE_TEMPLATE, encoding="utf-8")
    ov = {}
    for line in OVERRIDE_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip().upper()
        if k in PHONETIC and v.strip():
            ov[k] = v.strip()
    return ov


OVERRIDES = {}


def wanted_text(ch, style):
    return OVERRIDES.get(ch) or tts_text(ch, style)


def needs_regen(out_dir: Path, ch, style):
    mp3, txt = out_dir / f"{ch}.mp3", out_dir / f"{ch}.txt"
    if not mp3.exists() or mp3.stat().st_size == 0 or not txt.exists():
        return True
    return txt.read_text(encoding="utf-8") != wanted_text(ch, style)


async def _generate(chars, voice, style, out_dir: Path, speed=-5):
    import edge_tts
    out_dir.mkdir(parents=True, exist_ok=True)
    rate = f"{speed:+d}%"
    for ch in chars:
        text = wanted_text(ch, style)
        print(f"  生成中: {ch} ({text})")
        await edge_tts.Communicate(text, voice, rate=rate).save(str(out_dir / f"{ch}.mp3"))
        (out_dir / f"{ch}.txt").write_text(text, encoding="utf-8")


def ensure_voice(voice, style, chars, numbers="nato", speed=-5) -> Path:
    # 既定速度(-5%)は従来のフォルダ名のまま（作り直し不要）。速度を変えると別フォルダに保存
    suffix = "" if speed == -5 else f"_speed{speed:+d}"
    out_dir = BASE_DIR / f"{voice}_{style}_{numbers}{suffix}"
    missing = [c for c in chars if needs_regen(out_dir, c, style)]
    if missing:
        try:
            import edge_tts  # noqa
        except Exception as e:
            sys.exit(f"edge-tts を読み込めません（{type(e).__name__}: {e}）\n"
                     f"実行中の Python: {sys.executable}\n"
                     f"次のコマンドでこの Python に入れてください:\n"
                     f"  {sys.executable} -m pip install edge-tts pygame numpy")
        print(f"音声 {voice}（{style}）を生成します（初回のみ・要インターネット）")
        try:
            asyncio.run(_generate(missing, voice, style, out_dir, speed))
        except Exception as e:
            sys.exit(f"音声生成に失敗しました: {e}")
    return out_dir


def find_clip(folder: Path, ch: str):
    for ext in AUDIO_EXT:
        p = folder / f"{ch}{ext}"
        if p.exists():
            return p
    return None


class Player:
    def __init__(self, folder: Path, chars, trim: bool):
        try:
            import pygame
        except Exception as e:
            sys.exit(f"pygame を読み込めません（{type(e).__name__}: {e}）\n"
                     f"  {sys.executable} -m pip install pygame numpy")
        self.pg = pygame
        pygame.mixer.pre_init(24000, -16, 1, 512)
        pygame.mixer.init()
        self.clips = {}
        for ch in chars:
            p = find_clip(folder, ch)
            if p is None:
                sys.exit(f"{folder} に {ch} の音声ファイルがありません")
            snd = pygame.mixer.Sound(str(p))
            self.clips[ch] = self._trim(snd) if trim else snd

    def _trim(self, snd, thresh=0.02):
        """前後の無音を除去（間隔を正確に制御するため）"""
        try:
            import numpy as np
            arr = self.pg.sndarray.array(snd)
            mono = np.abs(arr if arr.ndim == 1 else arr.mean(axis=1)).astype(float)
            peak = mono.max() or 1
            idx = np.where(mono > peak * thresh)[0]
            if len(idx) == 0:
                return snd
            pad = int(self.pg.mixer.get_init()[0] * 0.02)
            a, b = max(idx[0] - pad, 0), min(idx[-1] + pad, len(arr))
            return self.pg.sndarray.make_sound(np.ascontiguousarray(arr[a:b]))
        except Exception:
            return snd

    def length(self, ch):
        return self.clips[ch].get_length()

    def play(self, ch):
        """再生して、音声の長さだけ待つ"""
        self.clips[ch].play()
        t_end = time.monotonic() + self.clips[ch].get_length()
        while time.monotonic() < t_end:
            time.sleep(0.005)


def sleep_until(t):
    while True:
        d = t - time.monotonic()
        if d <= 0:
            return
        time.sleep(min(d, 0.01))


# ---------------- 出題・採点 ----------------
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


def read_out(groups, player: Player, limit, group_gap, letter_gap_fixed):
    """
    組と組の間 G（--group-gap）を先に確保し、1組の持ち時間（既定 6 秒）の残りを
    文字間 L に配る（最短 0.15 秒）。--letter-gap を指定すると L を固定する。
    """
    slot = limit / len(groups)
    G = group_gap
    gaps = []
    need = 0.0
    for g in groups:
        speech = sum(player.length(c) for c in g)
        need += speech + G + 0.15 * (GROUP_LEN - 1)
        if letter_gap_fixed is not None:
            gaps.append(letter_gap_fixed)
        else:
            gaps.append(max((slot - speech - G) / (GROUP_LEN - 1), 0.15))
    avg = sum(gaps) / len(gaps)
    print(f"\n制限時間 {limit:.0f} 秒 / 文字間 平均 {avg:.2f} 秒 / 組の間 {G:.2f} 秒")
    if letter_gap_fixed is None and need > limit * 1.03:
        print(f"  ※この声の速さでは約 {need:.0f} 秒かかります。"
              f"--speed 15 などで声を速くするか、--group-gap を短くしてください。")
    print("紙と鉛筆を用意してください。")
    input("Enter キーで読み上げ開始 ▶ ")
    for c in (3, 2, 1):
        print(f"  {c}...")
        time.sleep(1)

    start = time.monotonic()
    t = start
    for i, g in enumerate(groups):
        sys.stdout.write(f"\r  第{i + 1:>2}/{len(groups)} グループ読み上げ中…   ")
        sys.stdout.flush()
        for j, ch in enumerate(g):
            sleep_until(t)
            player.play(ch)
            t = time.monotonic() + (gaps[i] if j < GROUP_LEN - 1 else G)
        if letter_gap_fixed is None:
            # 2分ペースを維持（早ければ待つ。遅れていても組の間は必ず確保）
            t = max(start + slot * (i + 1), time.monotonic() + G)
    elapsed = time.monotonic() - start
    print(f"\r  読み上げ終了（{elapsed:.1f} 秒）" + " " * 20)


def normalize(s):
    return "".join(ch for ch in s.upper() if ch.isalnum())


def grade(groups):
    print("\n書き取った100文字を入力してください（空白・改行は無視。空行2回で確定）")
    lines, blank = [], 0
    while blank < 2:
        try:
            line = input()
        except EOFError:
            break
        if line.strip() == "":
            blank += 1
        else:
            blank = 0
            lines.append(line)
    ans = normalize("".join(lines))
    key = "".join(groups)
    errors = 0
    print("\n=== 採点結果 ===")
    print(" No  正解    解答    判定")
    for i, g in enumerate(groups):
        a = ans[i * GROUP_LEN:(i + 1) * GROUP_LEN].ljust(GROUP_LEN, "_")
        mark = "".join(" " if x == y else "^" for x, y in zip(g, a))
        e = mark.count("^")
        errors += e
        print(f" {i + 1:>2}  {g}  {a}  {'○' if e == 0 else f'×{e}'}")
        if e:
            print(f"           {mark}")
    if len(ans) > len(key):
        print(f"  ※解答が {len(ans) - len(key)} 文字多いです")
    print(f"\n誤字数: {errors} / {len(key)}  正答率 {100 * (len(key) - errors) / len(key):.0f}%")


def preview(player: Player, chars):
    print("試聴（Ctrl+C で中止）")
    for ch in chars:
        print(f"  {ch}: {PHONETIC[ch]}")
        player.play(ch)
        time.sleep(0.5)


async def _list_voices():
    import edge_tts
    vs = await edge_tts.list_voices()
    for v in vs:
        if v["Locale"].startswith("en-"):
            print(f"  {v['ShortName']:<32} {v['Gender']:<7} {v['Locale']}")


def main():
    p = argparse.ArgumentParser(description="1海通 電気通信術 受話練習 ver.3")
    p.add_argument("--voice", default=DEFAULT_VOICE, help="edge-tts の音声名")
    p.add_argument("--style", choices=["itu", "plain"], default="itu",
                   help="itu=ITU式の強勢で読む（既定） / plain=普通の綴り")
    p.add_argument("--voice-dir", help="自前の音源フォルダ（A.wav, B.mp3 … Z.wav）")
    p.add_argument("--group-gap", type=float, default=1.2, help="組と組の間の無音（秒）。既定 1.2")
    p.add_argument("--letter-gap", type=float, help="文字間の無音を固定（秒）。省略時は自動")
    p.add_argument("--no-trim", action="store_true", help="音声前後の無音除去をしない")
    p.add_argument("--random", action="store_true",
                   help="完全ランダムで出題（既定は試験に近い出題）")
    p.add_argument("--time", type=float, default=120,
                   help="100文字を読み終える時間（秒）。小さくすると間が詰まって速くなる")
    p.add_argument("--speed", type=int, default=-5,
                   help="声の速さ（%%）。例: 10 で1割速く、-15 でゆっくり（既定 -5）")
    p.add_argument("--seed", type=int, help="乱数シード")
    p.add_argument("--preview", nargs="?", const="ALL", metavar="文字",
                   help="試聴（例: --preview JNOQ で指定文字だけ）")
    p.add_argument("--list-voices", action="store_true", help="英語音声の一覧")
    args = p.parse_args()

    if args.list_voices:
        asyncio.run(_list_voices())
        return

    global OVERRIDES
    OVERRIDES = load_overrides()

    if args.preview and args.preview != "ALL":
        chars = [c for c in args.preview.upper() if c in PHONETIC]
    else:
        chars = list(string.ascii_uppercase)  # 電話の試験は本文の英字のみ
    folder = Path(args.voice_dir) if args.voice_dir else ensure_voice(
        args.voice, args.style, chars, "nato", args.speed)
    player = Player(folder, chars, trim=not args.no_trim)

    if args.preview:
        preview(player, chars)
        return

    rng = random.Random(args.seed)
    while True:
        groups = make_groups(rng, exam=not args.random)
        read_out(groups, player, args.time, args.group_gap, args.letter_gap)
        grade(groups)
        if input("\nもう一問? [Y/n] ").strip().lower() == "n":
            break


if __name__ == "__main__":
    main()
