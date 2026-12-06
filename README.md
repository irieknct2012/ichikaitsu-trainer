# 欧文通話 練習卓（ichikaitsu-trainer）

第一級海上無線通信士（1海通）国家試験の **電気通信術（欧文通話）** を練習するためのツールです。
欧文 5文字×20組（計100文字）を 2分間で送話・受話する練習ができます。
電話の試験と同じく、出題は本文の英字のみです。

Web版はこちらを参照：https://irieknct2012.github.io/ichikaitsu-trainer/

## 出題の作り方

既定では「試験に近い出題」にしています。無線従事者国家試験実施基準の
「試験問題は、できる限り多くの異なる文字…を含むものとする」に合わせて、

- 26文字を1問の中で均等に使う（各3〜4回）
- 1つの組の中で同じ文字を重ねず、隣り合う同じ文字も避ける
- ただし本番でもまれに連続があるので、約15%の問題で1か所だけ同じ文字の連続を作る

完全ランダムにしたいときは、Web 版ではチェックを外し、Python 版では `--random` を付けます。

> **非公式の練習用ツールです。** 国家試験の形式や音声とは異なる点があるのでご理解ご了承の上ご利用ください。
> 本番の出題形式・読み上げ方・採点基準とは異なる場合があります。

## 構成

| ファイル | 内容 |
|---|---|
| `docs/index.html` | Web 版（受話・送話・発音設定）。ブラウザで開くだけで使えます |
| `juwa_practice.py` | 受話（聞き取り）練習。100字を2分で読み上げ、書き取りを採点 |
| `tsushinjutsu_timer.py` | 送話（読み上げ）練習。問題を表示し、2分タイマーとペースの目安を表示 |

## Web 版

`docs/index.html` をブラウザで開くだけで使えます。インストールは不要です。

- 受話では、解答の入力（紙に書き取って後で入力／聞きながらタイプ）と、
  正解の表示（最後に表示／5文字ごとに表示／最初から表示）を選べます。
- 「組と組の間」を秒で指定できます（既定 1.2 秒）。2分に収まらないときは声の速さを自動で上げます。
- 声はブラウザ内蔵の音声を使います。**Microsoft Edge** で開くと、名前に「Natural」が付く自然な声を選べます。
- 「発音・音声」タブで、文字ごとの読ませる綴りを変更できます（ブラウザに保存）。
- Python 版で作った音声や、自分で録音した `A.mp3`, `B.wav` … `Z.mp3` のファイルを読み込んで出題することもできます。

### 各自のGitHub Pages で公開する

リポジトリの **Settings → Pages** で、Source を「Deploy from a branch」、Branch を `main` / `/docs` にすると、
`https://<ユーザー名>.github.io/<リポジトリ名>/` で公開されます。

Web版はこちらを参照：https://irieknct2012.github.io/ichikaitsu-trainer/

## Python 版

### 必要なもの

- Python 3.8 以上
- 受話（`juwa_practice.py`）のみ：`edge-tts`, `pygame`, `numpy`

```bash
python -m pip install -r requirements.txt
```

> `pip install` ではなく **`python -m pip install`** を使ってください。
> `pip` と `python` が別の環境（例：Anaconda とシステムの Python）を指していると、
> インストールしたのに「edge-tts が見つからない」と表示されます。

### 送話練習：`tsushinjutsu_timer.py`

```bash
python tsushinjutsu_timer.py              # 英字のみ
python tsushinjutsu_timer.py --phonetic   # 通話表の語を併記
python tsushinjutsu_timer.py --random     # 完全ランダムで出題
python tsushinjutsu_timer.py --time 150   # 制限時間を変更（秒）
```

Enter で 2分のタイマーが始まり、いま読んでいるべき組の目安を表示します。読み終えたら Ctrl+C で経過時間を表示します。

### 受話練習：`juwa_practice.py`

```bash
python juwa_practice.py --preview          # まず全文字を試聴
python juwa_practice.py                    # 100字・2分の練習
```

初回は各文字の音声を生成します（インターネット接続が必要）。音声は `phonetic_voice/` に保存され、2回目以降はオフラインで動きます。

| オプション | 内容 |
|---|---|
| `--time 100` | 100字を読み終える時間（秒）。小さくすると間が詰まって速くなる |
| `--speed 15` | 声そのものの速さ（%）。既定 -5 |
| `--group-gap 1.5` | 組と組の間（秒）。既定 1.2。先にこの間を確保し、残りを文字間に配る |
| `--letter-gap 0.5` | 文字間を固定（秒）。全体の時間は変わる |
| `--random` | 完全ランダムで出題（既定は試験に近い出題） |
| `--voice en-GB-RyanNeural` | 声を変更（一覧は `--list-voices`） |
| `--style plain` | 普通の英単語の綴りで読ませる |
| `--preview JNOQ` | 指定した文字だけ試聴 |
| `--voice-dir my_voice` | 自分で録音した音声フォルダを使う |
| `--seed 5` | 同じ問題を再現 |

#### 発音の調整

初回実行時に `phonetic_override.txt` ができます。発音が気になる文字を `Q=Kebeck.` のように書き換えると、次回その文字の音声だけ作り直します。

## 注意

- `juwa_practice.py` の音声生成に使う `edge-tts` は、Microsoft Edge の読み上げ機能を非公式に利用するライブラリです。
  Microsoft 側の変更で使えなくなる可能性があります。その場合は Web 版か、`--voice-dir` で自分の録音を使ってください。
- 生成した音声（`phonetic_voice/`）は再配布しないでください（`.gitignore` で除外しています）。

## ライセンス

[MIT License](LICENSE) © 2026 Hiroki Irie

Web 版のフォント：IBM Plex Sans JP / IBM Plex Mono（SIL Open Font License 1.1、Google Fonts 経由）
