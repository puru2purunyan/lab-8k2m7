# SNESエミュレータ試作

スマホ（iPhone想定）とPCのブラウザで動く、スーパーファミコン（SNES）エミュレータの試作ページ。

- 心臓部は [EmulatorJS](https://emulatorjs.org/)（GPL-3.0）のSnes9xコアをCDNから読み込む
- ROMファイルはユーザーが端末から選び、ブラウザ内（Blob URL）だけで処理する。アップロードはしない
- ゲームのROMは同梱していない
- 「動作テスト画面」は自作の小さなSNESプログラム（`tools/make_test_rom.py` で生成、index.html内に生成コードを内蔵）。赤い画面が出て、ボタンで背景色が変われば起動と入力が正常

## 使い方

`index.html` をWebサーバー経由で開く（GitHub Pagesなど）。ローカル確認は:

```sh
python3 -m http.server 8000
# http://localhost:8000/ を開く。?test=1 でテスト画面が自動起動する
```

## 動作確認（2026-12-31）

確認用ブラウザ（chrome-headless-shell）＋iPhone相当の画面・UAで確認済み:

- テスト画面が起動して赤い画面が表示される（`test-screenshot.png`）
- ファイル選択から `tools/test.sfc` を読み込んで起動できる
- 画面の十字キー上を押すと緑、Aボタンで白に変わる（タッチ入力が効く）

確認時はCDNのEmulatorJSファイルを手元に置いて検証した（この環境のブラウザからCDNへ直接つながらなかったため）。配布版はCDNから読み込む。iPhone実機と実際のゲームROMでの動作は未確認。

## メモ

- EmulatorJSのメニューに日本語ローカライズは無い（2026-12-31確認、ja-JP.jsonは404）ため、メニューは英語表記。ページ側の説明で補う
- セーブデータはブラウザ内（IndexedDB/localStorage）に保存される
- 別のROMに切り替える場合は、エミュレータの終了ボタン（Exit）でページが再読み込みされる
