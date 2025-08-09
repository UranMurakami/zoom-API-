import base64
import datetime as dt
import json
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
import os


def load_env() -> None:
    """Load environment variables from a .env file if present."""
    # Try loading from .env in the same directory
    env_path = Path(__file__).with_name(".env")
    if env_path.exists():
        load_dotenv(env_path)
    else:
        # Fallback: try repository root .env
        root_env = Path(__file__).resolve().parent.parent / ".env"
        if root_env.exists():
            load_dotenv(root_env)


def assert_required_env() -> dict:
    """Validate required environment variables and return them."""
    account_id = os.getenv("ZOOM_ACCOUNT_ID")
    client_id = os.getenv("ZOOM_CLIENT_ID")
    client_secret = os.getenv("ZOOM_CLIENT_SECRET")

    missing = [
        name for name, val in (
            ("ZOOM_ACCOUNT_ID", account_id),
            ("ZOOM_CLIENT_ID", client_id),
            ("ZOOM_CLIENT_SECRET", client_secret),
        ) if not val
    ]

    if missing:
        msg = (
            "環境変数が未設定です: " + ", ".join(missing) + "\n"
            "同フォルダに .env を作成して、以下の形式で設定してください:\n\n"
            "ZOOM_ACCOUNT_ID=あなたのアカウントID\n"
            "ZOOM_CLIENT_ID=あなたのクライアントID\n"
            "ZOOM_CLIENT_SECRET=あなたのクライアントシークレット\n\n"
            "任意:\n"
            "ZOOM_USER_ID=me\n"
            "DEFAULT_TIMEZONE=Asia/Tokyo\n"
        )
        print(msg)
        sys.exit(1)

    user_id = os.getenv("ZOOM_USER_ID", "me")
    tz = os.getenv("DEFAULT_TIMEZONE", "Asia/Tokyo")
    return {
        "account_id": account_id,
        "client_id": client_id,
        "client_secret": client_secret,
        "user_id": user_id,
        "timezone": tz,
    }


def _mask_middle(value: str, head: int = 4, tail: int = 4) -> str:
    """Mask a sensitive value, keeping only the first/last few characters."""
    if not value:
        return ""
    if len(value) <= head + tail:
        return value[:1] + "*" * (len(value) - 2) + value[-1:]
    return f"{value[:head]}...{value[-tail:]}"


def print_config_summary(cfg: dict) -> None:
    """Print a brief, safe summary of loaded configuration for user confirmation."""
    print("設定読み込み: OK")
    print(f"  Account ID: {_mask_middle(cfg['account_id'])}")
    print(f"  User ID   : {cfg['user_id']}")
    print(f"  Timezone  : {cfg['timezone']}")


def get_access_token(account_id: str, client_id: str, client_secret: str) -> str:
    """Retrieve an OAuth access token using Server-to-Server OAuth."""
    token_url = (
        "https://zoom.us/oauth/token"
        f"?grant_type=account_credentials&account_id={account_id}"
    )
    basic = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    headers = {
        "Authorization": f"Basic {basic}",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    response = requests.post(token_url, headers=headers, timeout=30)
    if response.status_code != 200:
        print("トークン取得に失敗しました。設定値と権限(Scopes)を確認してください。")
        print(f"Status: {response.status_code}")
        try:
            print(response.json())
        except Exception:
            print(response.text)
        sys.exit(1)

    data = response.json()
    return data.get("access_token")


def create_meeting(
    access_token: str,
    user_id: str,
    topic: str,
    start_time_utc_iso: str,
    duration_minutes: int,
    timezone: str,
):
    """Create a Zoom meeting and return the response JSON."""
    url = f"https://api.zoom.us/v2/users/{user_id}/meetings"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "topic": topic,
        "type": 2,  # Scheduled meeting
        "start_time": start_time_utc_iso,  # UTC ISO8601 (e.g., 2024-01-01T09:00:00Z)
        "duration": duration_minutes,  # minutes
        "timezone": timezone,
        "settings": {
            "waiting_room": True,
            "approval_type": 2,  # no registration required
            "join_before_host": False,
            "meeting_authentication": False,
            "mute_upon_entry": True,
            # レコーディング等は必要に応じて
        },
    }

    response = requests.post(url, headers=headers, data=json.dumps(payload), timeout=30)
    if response.status_code not in (200, 201):
        print("会議作成に失敗しました。入力値や権限(Scopes)を確認してください。")
        print(f"Status: {response.status_code}")
        try:
            print(response.json())
        except Exception:
            print(response.text)
        sys.exit(1)

    return response.json()


def to_utc_iso8601(local_dt: dt.datetime) -> str:
    """Convert a timezone-aware datetime to UTC ISO8601 string with 'Z'."""
    if local_dt.tzinfo is None:
        # Treat naive datetime as local time; attach local tz from system
        local_dt = local_dt.astimezone()
    utc_dt = local_dt.astimezone(dt.timezone.utc)
    return utc_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def main():
    load_env()
    cfg = assert_required_env()
    print_config_summary(cfg)

    print("=== Zoom 会議作成ツール ===")
    topic = input("会議タイトル（例: 週次ミーティング）: ").strip() or "テスト会議"

    # 例: 2025-08-01 10:00 のように入力してもらう（Enterでデフォルト: 5分後）
    start_str = input("開始日時 [YYYY-MM-DD HH:MM]（Enterで5分後）: ").strip()
    duration_str = input("所要時間(分)（Enterで60）: ").strip()

    try:
        if start_str:
            # システムのローカルタイムとして解釈
            local_start = dt.datetime.strptime(start_str, "%Y-%m-%d %H:%M")
            # ローカルタイムにタイムゾーンを付与
            local_start = local_start.replace(tzinfo=dt.datetime.now().astimezone().tzinfo)
        else:
            local_start = dt.datetime.now().astimezone() + dt.timedelta(minutes=5)
    except ValueError:
        print("開始日時の形式が正しくありません。例: 2025-08-01 10:00")
        sys.exit(1)

    try:
        duration = int(duration_str) if duration_str else 60
        if duration <= 0:
            raise ValueError
    except ValueError:
        print("所要時間は正の整数で指定してください。")
        sys.exit(1)

    start_time_iso_utc = to_utc_iso8601(local_start)

    print("アクセストークン取得中...")
    token = get_access_token(
        account_id=cfg["account_id"],
        client_id=cfg["client_id"],
        client_secret=cfg["client_secret"],
    )

    print("会議作成中...")
    result = create_meeting(
        access_token=token,
        user_id=cfg["user_id"],
        topic=topic,
        start_time_utc_iso=start_time_iso_utc,
        duration_minutes=duration,
        timezone=cfg["timezone"],
    )

    meeting_id = result.get("id")
    join_url = result.get("join_url")
    passcode = result.get("password")

    print("\n=== 作成結果 ===")
    print(f"会議ID: {meeting_id}")
    print(f"パスコード: {passcode}")
    print(f"参加リンク: {join_url}")


if __name__ == "__main__":
    main()


