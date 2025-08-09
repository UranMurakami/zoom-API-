### これは何？
Zoom API（Server-to-Server OAuth）を使って、会議（ID、パスコード、参加リンク）を作成するシンプルな Python スクリプトです。

### 事前準備（Zoom 側）
- **Zoom App Marketplace** で「Server-to-Server OAuth」アプリを作成
  - 必要スコープの例: **meeting:write:admin**（アカウント内ユーザーの会議作成）
  - 発行される値を控える: `Account ID`, `Client ID`, `Client Secret`

### インストール手順（Windows PowerShell）
1) PowerShell でこのフォルダへ移動
```
cd "C:\\Users\\urnmr\\OneDrive\\Desktop\\テスト\\API\\zoom"
```

2) 仮想環境の作成と有効化（どちらかの方法）
```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# もし実行ポリシーで止まる場合は次を実行（自己環境のみ反映）
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
```

3) 依存パッケージのインストール
```
pip install -r requirements.txt
```

4) `.env` を作成（このフォルダ直下）
以下を参考に、中身を自分の値で置き換えて保存してください。
```
ZOOM_ACCOUNT_ID=あなたのAccountID
ZOOM_CLIENT_ID=あなたのClientID
ZOOM_CLIENT_SECRET=あなたのClientSecret

# 会議を作成するユーザー（基本は me でOK。特定ユーザーのメールでも可）
ZOOM_USER_ID=me

# 画面案内やデフォルトのタイムゾーン
DEFAULT_TIMEZONE=Asia/Tokyo
```

### 実行方法
```
python create_zoom_meeting.py
```
実行すると、以下を順に聞かれます。
- 会議タイトル（未入力なら「テスト会議」）
- 開始日時（未入力なら現在時刻から5分後）
- 所要時間（分。未入力なら60）

作成に成功すると、次の情報が表示されます。
- 会議ID
- パスコード
- 参加リンク（join_url）

### よくあるエラーと対処
- トークン取得に失敗する
  - `Account ID / Client ID / Client Secret` が正しいか再確認
  - アプリのスコープに **meeting:write:admin** が付与されているか
  - アプリが「有効化（Activated）」されているか

- 会議作成に失敗する
  - 入力した開始日時の形式が正しいか（例: `2025-08-01 10:00`）
  - システム時刻、タイムゾーンが想定とずれていないか
  - 対象ユーザーに会議作成の権限があるか

### 補足
- 本サンプルは開始時刻をUTCでZoomに渡します（`Z` 付き ISO8601）。ローカル時刻で入力→UTCに変換して送信しています。
- 待機室やミュート等の会議設定は `create_zoom_meeting.py` の `settings` で調整できます。


