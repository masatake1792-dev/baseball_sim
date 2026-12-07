import base64
from datetime import date
import html
import json
import os
import re
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from pydantic import BaseModel


class NewsArticle(BaseModel):
    headline: str = ""
    media: str = ""
    comments: list[str] = []


class TurnResult(BaseModel):
    story: str
    new_character_name: str = ""
    new_character_desc: str = ""
    is_baseball_action: bool = False
    news_article: NewsArticle = NewsArticle()


FIXED_TURNS = {
    1: {
        "date": "2027-01-10",
        "action": "抱負を述べる",
        "placeholder": "例：1年目から開幕一軍を勝ち取り、新人王を狙います！",
        "hint": "1ターン目（固定）：入団会見で報道陣に向けて抱負を述べます。",
    },
    2: {
        "date": "2027-01-18",
        "action": "同期と話す",
        "placeholder": "例：一緒に一軍に上がろうと声をかける、ライバル心を燃やす",
        "hint": "2ターン目（固定）：新人合同自主トレの合間に同期入団の選手と話します。",
    },
    3: {
        "date": "2027-01-28",
        "action": "監督にあいさつに行く",
        "placeholder": "例：キャンプでのアピールを誓う、自分の武器を伝える",
        "hint": "3ターン目（固定）：2月1日の春季キャンプインを前に監督へあいさつに行きます。",
    },
}

NPB_2027_EVENTS = [
    ("2027-01-10", "入団会見・入寮"),
    ("2027-01-18", "新人合同自主トレ"),
    ("2027-01-28", "キャンプ前首脳陣あいさつ"),
    ("2027-02-01", "春季キャンプイン"),
    ("2027-02-20", "オープン戦開始"),
    ("2027-03-26", "2027年公式戦開幕"),
    ("2027-06-01", "セ・パ交流戦開始"),
    ("2027-07-20", "オールスターゲーム"),
    ("2027-10-09", "クライマックスシリーズ開幕"),
    ("2027-10-23", "日本シリーズ開幕"),
    ("2027-11-05", "秋季キャンプ・契約更改"),
]

WEEKDAY_JP = ["月", "火", "水", "木", "金", "土", "日"]


def get_season_phase(d: date) -> tuple[str, str]:
    m, day = d.month, d.day
    if m == 1:
        if day <= 12:
            return "入団会見・入寮", "新入団選手発表と入寮の時期。"
        return "新人合同自主トレ", "2月1日の春季キャンプインに向けた基礎練習期間。"
    if m == 2:
        if day <= 19:
            return "春季キャンプ", "2月1日キャンプイン。紅白戦や練習試合で一軍枠を争う時期。"
        return "春季キャンプ終盤〜オープン戦", "実戦形式の試合が本格化する時期。"
    if m == 3:
        if day <= 25:
            return "オープン戦", "開幕一軍メンバー選考の最終段階。"
        return "公式戦開幕", "2027年ペナントレース開幕。"
    if m in (4, 5):
        return "公式戦（序盤戦）", "ペナントレース序盤。一軍定着や二軍での調整が続く時期。"
    if m == 6:
        if day <= 20:
            return "セ・パ交流戦", "他リーグ球団との交流戦期間。"
        return "公式戦（リーグ戦再開）", "交流戦を終えリーグ戦が再開する時期。"
    if m == 7:
        if 18 <= day <= 24:
            return "オールスターゲーム期間", "前半戦の総括と球宴ブレイク。"
        return "公式戦（夏場）", "真夏の連戦期。"
    if m == 8:
        return "公式戦（夏場の天王山）", "順位争いが激化する勝負の8月。"
    if m == 9:
        return "公式戦（シーズン終盤戦）", "優勝争い・CS争い、一軍昇格ラストチャンスの時期。"
    if m == 10:
        if day <= 8:
            return "公式戦最終盤", "レギュラーシーズン閉幕直前。"
        if day <= 22:
            return "クライマックスシリーズ", "日本シリーズ進出を懸けた短期決戦。"
        return "日本シリーズ", "プロ野球の頂点を決める頂上決戦。"
    if m == 11:
        return "秋季キャンプ・契約更改", "来季に向けた秋季キャンプと1年目の契約更改。"
    return "オフシーズン（自主トレ）", "1年目を終え、来季に向けて体を鍛え直すオフ期間。"


def format_date_jp(date_str: str) -> str:
    d = date.fromisoformat(date_str)
    wd = WEEKDAY_JP[d.weekday()]
    return f"{d.year}年{d.month}月{d.day}日（{wd}）"


def parse_skip_date(action_text: str, current_date_str: str) -> str | None:
    skip_keywords = ("スキップ", "進め", "飛ば", "移動", "ワープ", "まで")
    if not any(k in action_text for k in skip_keywords):
        return None
    m = re.search(r"(?:2027年\s*)?(\d{1,2})\s*月\s*(\d{1,2})\s*日", action_text)
    if not m:
        return None
    month = int(m.group(1))
    day = int(m.group(2))
    try:
        target = date(2027, month, day)
        cur = date.fromisoformat(current_date_str)
        if target > cur:
            return target.isoformat()
    except ValueError:
        return None
    return None


def get_events_between(start_date_str: str, end_date_str: str) -> list[str]:
    s = date.fromisoformat(start_date_str)
    e = date.fromisoformat(end_date_str)
    matched = []
    for ev_date_str, ev_name in NPB_2027_EVENTS:
        ev_d = date.fromisoformat(ev_date_str)
        if s < ev_d <= e:
            matched.append(f"{format_date_jp(ev_date_str)}：{ev_name}")
    return matched


def format_novel_html(text: str) -> str:
    text = text.replace("\r\n", "\n").strip()
    parts = re.split(r"(「[^」]*」)", text)
    html_blocks = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if part.startswith("「") and part.endswith("」"):
            dialogue = re.sub(r"\s*\n\s*", "", part)
            html_blocks.append(f'<div style="margin: 14px 0; color: #ffffff; font-weight: 500;">{html.escape(dialogue)}</div>')
        else:
            narrative = re.sub(r"\s*\n\s*", "", part)
            sentences = re.split(r"(?<=[。！？])", narrative)
            lines = [html.escape(s.strip()) for s in sentences if s.strip()]
            if lines:
                inner = "".join([f'<div style="margin: 2px 0;">{line}</div>' for line in lines])
                html_blocks.append(f'<div style="margin: 4px 0;">{inner}</div>')
    return "".join(html_blocks)


def export_save_json() -> str:
    data = {
        "phase": st.session_state.get("phase", "play"),
        "turn": st.session_state.get("turn", 1),
        "game_date": st.session_state.get("game_date", "2027-01-10"),
        "profile": st.session_state.get("profile", {}),
        "logs": st.session_state.get("logs", []),
        "characters": st.session_state.get("characters", {}),
        "articles": st.session_state.get("articles", []),
    }
    return json.dumps(data, ensure_ascii=False)


def apply_save_data(data: dict) -> bool:
    try:
        if not isinstance(data, dict) or "profile" not in data or "logs" not in data:
            return False
        st.session_state.phase = data.get("phase", "play")
        if st.session_state.phase in ("start", "profile"):
            st.session_state.phase = "play"
        st.session_state.turn = int(data.get("turn", 1))
        st.session_state.game_date = data.get("game_date", "2027-01-10")
        st.session_state.profile = data.get("profile", {})
        st.session_state.logs = [tuple(item) for item in data.get("logs", [])]
        st.session_state.characters = data.get("characters", {})
        st.session_state.articles = data.get("articles", [])
        return True
    except Exception:
        return False


def load_save_json(uploaded_file) -> bool:
    try:
        raw = uploaded_file.getvalue().decode("utf-8")
        return apply_save_data(json.loads(raw))
    except Exception:
        return False


def sync_local_storage(save_json_str: str):
    encoded = json.dumps(save_json_str, ensure_ascii=False)
    components.html(
        f"""
        <script>
        try {{
            window.localStorage.setItem("rookie_sim_autosave_v4", {encoded});
        }} catch (e) {{}}
        </script>
        """,
        height=0,
    )


def clear_local_storage():
    components.html(
        """
        <script>
        try {
            window.localStorage.removeItem("rookie_sim_autosave_v4");
            window.localStorage.removeItem("rookie_sim_autosave_v3");
            window.localStorage.removeItem("rookie_sim_autosave_v2");
        } catch (e) {}
        </script>
        """,
        height=0,
    )


def trigger_local_storage_load():
    components.html(
        """
        <script>
        (function() {
            try {
                const raw = window.localStorage.getItem("rookie_sim_autosave_v4");
                if (!raw) {
                    const url = new URL(window.parent.location.href);
                    url.searchParams.set("ls_missing", "1");
                    window.parent.location.replace(url.toString());
                    return;
                }
                const url = new URL(window.parent.location.href);
                url.searchParams.delete("ls_missing");
                const bytes = new TextEncoder().encode(raw);
                let bin = "";
                for (let i = 0; i < bytes.length; i++) {
                    bin += String.fromCharCode(bytes[i]);
                }
                const b64 = btoa(bin).replace(/\\+/g, "-").replace(/\\//g, "_").replace(/=+$/, "");
                if (b64.length > 180000) {
                    url.searchParams.set("ls_too_large", "1");
                    window.parent.location.replace(url.toString());
                    return;
                }
                url.searchParams.set("ls_data", b64);
                window.parent.location.replace(url.toString());
            } catch (e) {}
        })();
        </script>
        """,
        height=0,
    )


def scroll_log_to_bottom():
    components.html(
        """
        <script>
        (function() {
            function scrollBottom() {
                try {
                    const doc = window.parent.document;
                    const anchor = doc.getElementById("log-bottom-anchor");
                    if (anchor) {
                        anchor.scrollIntoView({ behavior: "auto", block: "end" });
                        let el = anchor.parentElement;
                        while (el) {
                            const style = window.parent.getComputedStyle(el);
                            if ((style.overflowY === "auto" || style.overflowY === "scroll") && el.scrollHeight > el.clientHeight) {
                                el.scrollTop = el.scrollHeight;
                                break;
                            }
                            el = el.parentElement;
                        }
                    }
                } catch (e) {}
            }
            scrollBottom();
            setTimeout(scrollBottom, 120);
            setTimeout(scrollBottom, 350);
        })();
        </script>
        """,
        height=0,
    )


def reset_session_for_new_game(target_phase: str = "profile", clear_storage: bool = True, notice: str = ""):
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.session_state.init = True
    st.session_state.phase = target_phase
    st.session_state.turn = 1
    st.session_state.game_date = "2027-01-10"
    st.session_state.pending_clear_ls = clear_storage
    st.session_state.ls_status_msg = notice
    st.session_state.profile = {
        "name": "",
        "num": "",
        "pos": "投手",
        "team": "",
        "draft": "",
        "bio": "",
    }
    st.session_state.logs = []
    st.session_state.characters = {}
    st.session_state.articles = []


st.set_page_config(page_title="ROOKIE 1ST YEAR SIMULATOR", layout="wide")

st.markdown("""
<style>
.stApp {
    background-color: #0e1117;
    color: #f3f4f6;
}
[data-testid="stSidebar"] {
    background-color: #161b22;
    border-right: 1px solid #30363d;
}
label, .stTextInput label, .stSelectbox label, .stTextArea label, .stChatInput label, .stFileUploader label {
    color: #e5e7eb !important;
    font-weight: 600 !important;
    font-size: 16px !important;
}
input, textarea, [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
    background-color: #1f2937 !important;
    color: #ffffff !important;
    border-color: #4b5563 !important;
    font-size: 16px !important;
    min-height: 44px;
}
textarea, input {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
button[kind="primary"], button[kind="secondary"], .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
    min-height: 46px !important;
    font-size: 15px !important;
    border-radius: 10px !important;
}
[data-baseweb="select"] span, [data-baseweb="select"] div {
    color: #ffffff !important;
}
ul[role="listbox"] {
    background-color: #1f2937 !important;
}
ul[role="listbox"] li {
    color: #ffffff !important;
}
[data-testid="stMetricLabel"] p {
    color: #9ca3af !important;
}
[data-testid="stMetricValue"] div {
    color: #ffffff !important;
    font-size: 20px !important;
}
button[data-baseweb="tab"] p {
    color: #e5e7eb !important;
    font-size: 14px !important;
}
.hero-banner {
    background: linear-gradient(135deg, #0d2b45 0%, #1d4e89 50%, #0a192f 100%);
    padding: 18px 20px;
    border-radius: 14px;
    border-left: 6px solid #f59e0b;
    margin-bottom: 12px;
    box-shadow: 0 4px 15px rgba(0,0,0,0.4);
}
.hero-title {
    font-size: 23px;
    font-weight: 800;
    color: #ffffff;
    margin: 0;
    letter-spacing: 0.5px;
    word-break: break-word;
}
.hero-sub {
    font-size: 13px;
    color: #93c5fd;
    margin-top: 6px;
    line-height: 1.4;
}
.calendar-bar {
    background-color: #161b22;
    border: 1px solid #3b82f6;
    border-left: 6px solid #3b82f6;
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 12px;
    color: #f3f4f6;
}
.cal-date {
    font-size: 16px;
    font-weight: 800;
    color: #93c5fd;
}
.cal-phase {
    display: inline-block;
    background-color: #1d4ed8;
    color: #ffffff;
    font-size: 12px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 6px;
    margin-left: 8px;
}
.news-ticker {
    background-color: #1c2128;
    border: 1px solid #ef4444;
    border-left: 6px solid #ef4444;
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 14px;
    font-size: 14px;
    color: #ffffff;
    line-height: 1.45;
}
.ticker-badge {
    background-color: #ef4444;
    color: #ffffff;
    font-weight: bold;
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 4px;
    margin-right: 8px;
    display: inline-block;
    margin-bottom: 4px;
}
.card-box {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-radius: 10px;
    padding: 14px 16px;
    margin-bottom: 12px;
    color: #e6edf3;
}
.article-card {
    background-color: #161b22;
    border: 1px solid #30363d;
    border-top: 3px solid #ef4444;
    border-radius: 10px;
    padding: 14px 14px;
    margin-bottom: 14px;
}
.article-media {
    font-size: 11px;
    color: #9ca3af;
    margin-bottom: 4px;
}
.article-title {
    font-size: 15px;
    font-weight: 700;
    color: #ffffff;
    margin-bottom: 10px;
    line-height: 1.45;
}
.comment-item {
    background-color: #0d1117;
    border-left: 3px solid #1d9bf0;
    padding: 9px 12px;
    border-radius: 6px;
    margin-top: 6px;
    font-size: 13px;
    color: #e5e7eb;
    line-height: 1.5;
}
.char-badge {
    display: inline-block;
    background-color: #238636;
    color: white;
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: bold;
    margin-right: 6px;
}
.log-user {
    color: #fbbf24;
    font-weight: bold;
    margin-top: 14px;
    margin-bottom: 6px;
}
@media (max-width: 768px) {
    .block-container {
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
        padding-top: 1rem !important;
    }
    .hero-title {
        font-size: 20px;
    }
    [data-testid="column"] {
        width: 100% !important;
        flex: 1 1 100% !important;
        min-width: 100% !important;
    }
}
</style>
""", unsafe_allow_html=True)

if "init" not in st.session_state:
    st.session_state.init = True
    st.session_state.phase = "start"
    st.session_state.turn = 1
    st.session_state.game_date = "2027-01-10"
    st.session_state.pending_clear_ls = False
    st.session_state.profile = {
        "name": "",
        "num": "",
        "pos": "投手",
        "team": "",
        "draft": "",
        "bio": "",
    }
    st.session_state.logs = []
    st.session_state.characters = {}
    st.session_state.articles = []
    st.session_state.requested_ls_load = False

if st.session_state.get("pending_clear_ls"):
    clear_local_storage()
    st.session_state.pending_clear_ls = False

ls_param = st.query_params.get("ls_data")
ls_missing = st.query_params.get("ls_missing")
ls_too_large = st.query_params.get("ls_too_large")

if ls_param and not st.session_state.get("ls_applied"):
    try:
        padded = ls_param + "=" * (-len(ls_param) % 4)
        decoded_str = base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
        if apply_save_data(json.loads(decoded_str)):
            st.session_state.ls_applied = True
            st.session_state.requested_ls_load = False
            st.query_params.clear()
            st.rerun()
    except Exception:
        st.query_params.clear()
elif ls_missing or ls_too_large:
    st.session_state.requested_ls_load = False
    st.session_state.ls_status_msg = (
        "ブラウザに自動保存されたデータが見つかりませんでした。バックアップJSONから読み込むか「はじめから」を選んでください。"
        if ls_missing
        else "進行ログが大きすぎるため自動復元できませんでした。バックアップJSONから読み込んでください。"
    )
    st.query_params.clear()


def generate_turn(
    profile: dict,
    action: str,
    recent_logs: list,
    characters: dict,
    turn_num: int,
    current_date_str: str,
    skip_to_date_str: str | None = None,
) -> TurnResult:
    api_key = os.environ.get("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY が設定されていません。")
    client = genai.Client(api_key=api_key)

    cur_d = date.fromisoformat(current_date_str)
    cur_phase, cur_desc = get_season_phase(cur_d)

    if skip_to_date_str:
        target_d = date.fromisoformat(skip_to_date_str)
        target_phase, target_desc = get_season_phase(target_d)
        passed_events = get_events_between(current_date_str, skip_to_date_str)
        events_note = "、".join(passed_events) if passed_events else "日々の練習・試合"
        turn_guidance = (
            f"【日付スキップ指定】プレイヤーは {format_date_jp(current_date_str)} から {format_date_jp(skip_to_date_str)}（{target_phase}：{target_desc}）まで時間を進めた。"
            f"この期間に通過した主な行事（{events_note}）や練習・試合の経過を、主人公のポジションやこれまでの流れに合わせてダイジェストで補完し、"
            f"{format_date_jp(skip_to_date_str)} を迎えた現在の状況で締めくくること。"
        )
    elif turn_num == 1:
        turn_guidance = (
            "【イベント指定：1ターン目・入団会見】"
            "2027年1月10日の入団会見の場で記者・佐伯の質問に答えて主人公が抱負を述べる場面を描写すること。"
            "最後に、1月18日から新人合同自主トレが始まり同期選手たちと顔を合わせる流れへ自然につなげること。"
        )
    elif turn_num == 2:
        turn_guidance = (
            "【イベント指定：2ターン目・同期との会話】"
            "2027年1月18日、新人合同自主トレの練習合間や寮で、同じ球団に入団した架空の同期ルーキー（1〜2名）と会話する場面を描写すること。"
            "最後に、1月28日にキャンプイン直前の監督あいさつが控えている流れへつなげること。"
        )
    elif turn_num == 3:
        turn_guidance = (
            "【イベント指定：3ターン目・監督へのあいさつ】"
            "2027年1月28日、2月1日の春季キャンプイン直前に一軍監督のもとへあいさつに行き、監督から期待や課題をかけられる場面を描写すること。"
            "最後に『そして2月1日、いよいよ春季キャンプが幕を開ける——』とキャンプ開始への高揚感で締めくくること。"
        )
    else:
        turn_guidance = (
            f"【現在の日付と時期】現在は {format_date_jp(current_date_str)}（{cur_phase}：{cur_desc}）。"
            f"日付は勝手には進まず、その日の出来事として描写すること。"
            f"2027年NPBの年間行事（2月1日春季キャンプ開始、2月20日頃オープン戦、3月26日公式戦開幕、6月交流戦、7月オールスター、10月CS・日本シリーズ、11月秋季キャンプ・契約更改）に沿った季節感・状況を自然に反映すること。"
        )

    history_text = "\n".join([f"{r}: {re.sub(r'<[^>]+>', ' ', t)}" for r, t in recent_logs[-6:]])
    char_text = "\n".join([f"- {k}: {v}" for k, v in characters.items()]) if characters else "なし"
    num_label = f"#{profile['num']}" if profile.get("num") else "未定"
    story_len_rule = "350〜450字程度（経過ダイジェストと到着日の場面）" if skip_to_date_str else "250〜330字程度（300字前後を目安）"

    prompt = f"""
あなたはプロ野球ルーキー1年目（2027年シーズン・ターン無制限）の青春・スポーツ小説およびネットニュース・X（旧Twitter）反応生成エンジンです。

【完全架空化の絶対ルール】
- 登場人物（主人公以外の選手・監督・コーチ・スカウト・記者・ファン・SNS投稿者など）、球団名、リーグ名、球場名、メディア名はすべて100%架空のオリジナル名称にすること。
- 実在のプロ野球選手、実在の監督・コーチ、実在の球団名・球場名・メディア名は一切登場させないこと。

【主人公プロフィール】
名前: {profile['name'] or 'ルーキー'}（背番号: {num_label}）
ポジション: {profile['pos']}
所属球団: {profile['team'] or '未定'}
ドラフト: {profile['draft'] or '未定'}
経歴・特徴: {profile['bio'] or 'なし'}

【現在のカレンダー】
ターン: {turn_num}ターン目
現在日付: {format_date_jp(current_date_str)}
時期: {cur_phase}
{turn_guidance}

【既出の登場人物】
{char_text}

【これまでの流れ】
{history_text}

【今回のプレイヤー行動】
{action}

【厳守ルール】
- story: 必ず{story_len_rule}にまとめる。情景描写と会話を交え、次の展開につながる余韻を残す。会話文は「」で囲み、会話文の途中で改行しない。
- new_character_name / new_character_desc: 新しい架空の人物が出た場合のみ名前と短い設定。不要なら空文字。
- is_baseball_action: 今回の行動が「入団会見での抱負・同期との自主トレ・監督あいさつ・練習・試合・キャンプ・ブルペン・打撃・取材・会見・契約・ファン対応・日付スキップによる経過報告」など野球に少しでも関係する内容であれば true にする。完全なプライベート（一人で寝る・買い物だけ等）なら false。
- news_article: is_baseball_action が true の場合は必ず生成すること！
  - headline: 架空のスポーツニュース風のキャッチーな見出し（架空の球団名・架空の人物名・主人公の名前や背番号を使う）
  - media: 完全に架空のスポーツメディア名（例：東都スポーツWeb、パシフィック野球通信、グラウンド速報など）
  - comments: 実際のX（旧Twitter）の野球タイムラインや引用RPのような生々しい短文ポストを必ず4〜5件生成する。
    - 肯定一辺倒にせず、辛口批判・懐疑派・冷笑・大喜利・他球団ファンの煽り・既存選手とのポジション争いを心配する声・指標やフォームへのマニアックなツッコミを必ず混ぜること。
    - 文体もリアルなXに寄せ、口語・タメ口・ネットスラング（草、w、定期、〜で終わる未来が見える、スペ体質、過大評価、二軍で漬けろ、素材型すぎる等）を自然に使う。ただし差別用語や過度な人格攻撃は避け、野球ファン同士のリアルな議論・野次・掌返し・期待の温度差を再現する。
    - 実在の選手や実在の球団は一切出さないこと。
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=TurnResult,
            temperature=0.9,
            max_output_tokens=1100,
        ),
    )
    result = TurnResult.model_validate(json.loads(response.text))
    result.story = format_novel_html(result.story)
    return result


if st.session_state.phase == "start":
    st.markdown("""
    <div class="hero-banner">
        <div class="hero-title">PRO BASEBALL ROOKIE SIMULATOR</div>
        <div class="hero-sub">2027年ルーキーイヤー1年間を生き抜くプロ野球選手体験シミュレーション</div>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.get("ls_status_msg"):
        st.info(st.session_state.ls_status_msg)
        st.session_state.ls_status_msg = ""

    c_new, c_cont = st.columns(2)
    with c_new:
        if st.button("🆕 はじめから", type="primary", use_container_width=True):
            reset_session_for_new_game(target_phase="profile", clear_storage=True)
            st.rerun()
    with c_cont:
        if st.button("▶️ つづきから（自動保存）", use_container_width=True):
            st.session_state.requested_ls_load = True
            st.rerun()

    if st.session_state.get("requested_ls_load"):
        st.info("ブラウザの自動保存データを確認しています...")
        trigger_local_storage_load()

    with st.expander("📂 セーブデータ（.json）ファイルから続きを再開する"):
        up_init = st.file_uploader("保存したセーブファイルを選択", type=["json"], key="uploader_start")
        if up_init is not None:
            if st.button("このファイルで再開する", type="primary", use_container_width=True):
                if load_save_json(up_init):
                    st.rerun()
                else:
                    st.error("セーブデータの形式が正しくありません。")

    st.divider()
    if st.button("🗑️ 保存されているセーブデータを削除する", use_container_width=True):
        clear_local_storage()
        st.success("ブラウザ内の自動保存データを削除しました。")

    st.stop()


if st.session_state.phase == "profile":
    st.markdown("""
    <div class="hero-banner">
        <div class="hero-title">PRO BASEBALL ROOKIE SIMULATOR</div>
        <div class="hero-sub">2027年シーズン 新規ルーキープロフィール作成</div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("⬅ タイトル（「はじめから / つづきから」）に戻る"):
        st.session_state.phase = "start"
        st.rerun()

    with st.container():
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("選手名", st.session_state.profile.get("name", ""))
            num = st.text_input("背番号", st.session_state.profile.get("num", ""), placeholder="例：18")
            pos = st.selectbox("ポジション", ["投手", "捕手", "一塁手", "二塁手", "三塁手", "遊撃手", "外野手"])
        with c2:
            team = st.text_input("所属球団", st.session_state.profile.get("team", ""))
            draft = st.text_input("ドラフト順位", st.session_state.profile.get("draft", ""))
        bio = st.text_area("経歴・プレースタイル・背景", st.session_state.profile.get("bio", ""))
        if st.button("2027年ルーキーシーズンを開始する", type="primary", use_container_width=True):
            name_val = name.strip() or "ルーキー"
            num_val = num.strip()
            team_val = team.strip() or "架空球団"
            draft_val = draft.strip() or "新人"
            st.session_state.profile.update({
                "name": name_val,
                "num": num_val,
                "pos": pos,
                "team": team_val,
                "draft": draft_val,
                "bio": bio,
            })
            num_text = f"（背番号#{num_val}）" if num_val else ""
            opening_raw = (
                f"【2027年1月10日・入団会見】{team_val}に{draft_val}で入団した{name_val}{num_text}（{pos}）のルーキー1年目が始まった。"
                f"無数のフラッシュが焚かれる会見場で、東都スポーツWebの記者・佐伯がマイクを握り身を乗り出した。"
                f"「{name_val}選手、プロ1年目の目標と、ファンに向けた抱負を聞かせてください！」"
            )
            opening = format_novel_html(opening_raw)
            st.session_state.logs = [("sys", opening)]
            st.session_state.characters = {"佐伯（東都スポーツWeb記者）": "入団会見で最初に質問を投げかけたベテラン番記者。"}
            st.session_state.articles = []
            st.session_state.turn = 1
            st.session_state.game_date = "2027-01-10"
            st.session_state.phase = "play"
            st.rerun()
    st.stop()


p = st.session_state.profile
name_disp = p.get("name") or "ルーキー"
num_disp = p.get("num", "")
team_disp = p.get("team") or "架空球団"
pos_disp = p.get("pos", "投手")
draft_disp = p.get("draft") or "新人"
bio_disp = p.get("bio", "")
num_badge = f'<span style="font-size:17px; color:#fbbf24;">#{html.escape(str(num_disp))}</span>' if num_disp else ""

current_date_str = st.session_state.get("game_date", "2027-01-10")
cur_date_obj = date.fromisoformat(current_date_str)
season_phase_name, season_phase_desc = get_season_phase(cur_date_obj)

sync_local_storage(export_save_json())

with st.sidebar:
    st.subheader("💾 セーブ / ロード / 削除")
    safe_name = re.sub(r'[\\/:*?"<>|]', "_", name_disp)
    st.download_button(
        label="バックアップを保存 (.json)",
        data=export_save_json(),
        file_name=f"rookie_save_{safe_name}_{current_date_str}.json",
        mime="application/json",
        use_container_width=True,
    )
    up_side = st.file_uploader("バックアップから読み込む", type=["json"], key="uploader_sidebar")
    if up_side is not None:
        if st.button("選択したデータをロード", use_container_width=True):
            if load_save_json(up_side):
                st.rerun()
            else:
                st.error("読み込みに失敗しました。")
    st.divider()
    if st.button("🔄 やり直し（最初から）", use_container_width=True):
        reset_session_for_new_game(target_phase="profile", clear_storage=True)
        st.rerun()
    if st.button("🗑️ セーブデータ削除", use_container_width=True):
        reset_session_for_new_game(
            target_phase="start",
            clear_storage=True,
            notice="セーブデータを削除しました。",
        )
        st.rerun()

st.markdown(f"""
<div class="hero-banner">
    <div class="hero-title">{html.escape(name_disp)} {num_badge}</div>
    <div class="hero-sub">{html.escape(team_disp)} ｜ {html.escape(pos_disp)} ｜ {html.escape(draft_disp)} ｜ 2027年ルーキーシーズン</div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="calendar-bar">
    <div>
        <span class="cal-date">📅 {html.escape(format_date_jp(current_date_str))}</span>
        <span class="cal-phase">{html.escape(season_phase_name)}</span>
    </div>
    <div style="font-size:12px; color:#cbd5e1; margin-top:4px;">{html.escape(season_phase_desc)}</div>
</div>
""", unsafe_allow_html=True)

if st.session_state.turn > 1 and st.session_state.articles:
    latest = st.session_state.articles[0]
    st.markdown(f"""
    <div class="news-ticker">
        <span class="ticker-badge">BREAKING NEWS</span>
        <strong>{html.escape(latest['headline'])}</strong>
        <span style="color:#9ca3af; font-size:12px; margin-left:6px;">（𝕏 {len(latest['comments'])}件）</span>
    </div>
    """, unsafe_allow_html=True)

c_m1, c_m2, c_m3 = st.columns([1, 1, 1])
with c_m1:
    st.metric("経過ターン", f"{st.session_state.turn} ターン目")
with c_m2:
    if st.button("🔄 やり直し", use_container_width=True):
        reset_session_for_new_game(target_phase="profile", clear_storage=True)
        st.rerun()
with c_m3:
    if st.button("🗑️ セーブ削除", use_container_width=True):
        reset_session_for_new_game(
            target_phase="start",
            clear_storage=True,
            notice="セーブデータを削除しました。",
        )
        st.rerun()

st.divider()

col_left, col_right = st.columns([1.35, 1.15])

with col_left:
    st.subheader("ストーリー・行動ログ")
    log_box = st.container(height=420)
    with log_box:
        for role, text in st.session_state.logs:
            if role == "user":
                st.markdown(f'<div class="log-user">▶ {html.escape(text)}</div>', unsafe_allow_html=True)
            else:
                st.html(f'<div style="color:#e5e7eb; padding-left:14px; border-left:2px solid #4b5563; line-height:1.75; margin-bottom:14px;">{text}</div>')
        st.markdown('<div id="log-bottom-anchor" style="height: 1px;"></div>', unsafe_allow_html=True)
    scroll_log_to_bottom()

    action = None
    current_turn = st.session_state.turn
    if current_turn in FIXED_TURNS:
        ft = FIXED_TURNS[current_turn]
        st.caption(ft["hint"])
        with st.form(f"fixed_action_form_{current_turn}", clear_on_submit=True):
            fixed_act = st.text_input(f"{current_turn}ターン目の行動（固定）", value=ft["action"], disabled=True)
            detail_input = st.text_input("一言・行動の補足（任意）", placeholder=ft["placeholder"])
            submitted = st.form_submit_button(ft["action"], type="primary", use_container_width=True)
            if submitted:
                detail = f"（内容：「{detail_input.strip()}」）" if detail_input.strip() else ""
                action = f"{fixed_act}{detail}"
    else:
        st.caption("日付は自動では進みません。進みたいときは「3月26日までスキップ」のようにチャットで日付を指定してください。")
        action = st.chat_input("行動を入力（例：ブルペンで投げ込む / 3月26日までスキップ）")

    if action:
        skip_target = None if current_turn in FIXED_TURNS else parse_skip_date(action, current_date_str)
        if current_turn == 1:
            next_date_str = "2027-01-18"
        elif current_turn == 2:
            next_date_str = "2027-01-28"
        elif current_turn == 3:
            next_date_str = "2027-02-01"
        elif skip_target:
            next_date_str = skip_target
        else:
            next_date_str = current_date_str

        if skip_target:
            dated_action = f"【{format_date_jp(current_date_str)} ⏩ {format_date_jp(skip_target)}】{action}"
        else:
            dated_action = f"【{format_date_jp(current_date_str)}】{action}"

        st.session_state.logs.append(("user", dated_action))
        try:
            with st.spinner("物語とXの反応を生成中..."):
                res = generate_turn(
                    p,
                    action,
                    st.session_state.logs,
                    st.session_state.characters,
                    current_turn,
                    current_date_str,
                    skip_to_date_str=skip_target,
                )
            st.session_state.logs.append(("sys", res.story))
            if res.new_character_name and res.new_character_desc:
                st.session_state.characters[res.new_character_name] = res.new_character_desc
            if res.is_baseball_action and res.news_article.headline:
                st.session_state.articles.insert(0, {
                    "date": format_date_jp(next_date_str if skip_target else current_date_str),
                    "headline": res.news_article.headline,
                    "media": res.news_article.media or "グラウンド速報",
                    "comments": res.news_article.comments or ["賛否両論が集まっている。"]
                })
            st.session_state.turn = current_turn + 1
            st.session_state.game_date = next_date_str
        except Exception as e:
            st.session_state.logs.append(("sys", f"生成エラー: {html.escape(str(e))}"))
        st.rerun()

with col_right:
    tab1, tab2, tab3 = st.tabs(["𝕏 ニュース & Xの反応", "📅 2027年行事表", "👥 登場人物 & メモ"])

    with tab1:
        news_box = st.container(height=470)
        with news_box:
            if st.session_state.turn == 1 or not st.session_state.articles:
                st.info("1ターン目（抱負を述べる）を実行すると、ここにニュースとXの反応が表示されます。")
            else:
                for idx, art in enumerate(st.session_state.articles):
                    comments_html = "".join([
                        f'<div class="comment-item">𝕏 {html.escape(c)}</div>'
                        for c in art["comments"]
                    ])
                    new_tag = '<span style="background:#ef4444; color:white; font-size:10px; padding:2px 6px; border-radius:4px; margin-right:6px;">NEW</span>' if idx == 0 else ""
                    art_date = f" ・ {html.escape(art['date'])}" if art.get("date") else ""
                    st.markdown(f"""
                    <div class="article-card">
                        <div class="article-media">{new_tag}{html.escape(art['media'])}{art_date}</div>
                        <div class="article-title">{html.escape(art['headline'])}</div>
                        <div style="font-size:12px; color:#93c5fd; margin-bottom:4px;">Xの反応（{len(art['comments'])}件）</div>
                        {comments_html}
                    </div>
                    """, unsafe_allow_html=True)

    with tab2:
        st.caption("現在の日付と2027年プロ野球の主な年間行事です。チャットで「◯月◯日までスキップ」と入力するとその日まで進めます。")
        for ev_d_str, ev_title in NPB_2027_EVENTS:
            is_current_or_past = ev_d_str <= current_date_str
            badge = "✅ 通過済" if is_current_or_past else "📌 予定"
            border_color = "#238636" if is_current_or_past else "#3b82f6"
            st.markdown(f"""
            <div class="card-box" style="border-left: 4px solid {border_color}; padding: 10px 14px; margin-bottom: 8px;">
                <div style="font-size: 12px; color: #9ca3af;">{badge} ・ {html.escape(format_date_jp(ev_d_str))}</div>
                <div style="font-size: 15px; font-weight: 700; color: #ffffff; margin-top: 2px;">{html.escape(ev_title)}</div>
            </div>
            """, unsafe_allow_html=True)

    with tab3:
        if not st.session_state.characters:
            st.info("会見や自主トレ、キャンプを進めると登場人物が追加されます。")
        else:
            for char_name, desc in st.session_state.characters.items():
                st.markdown(f"""
                <div class="card-box">
                    <span class="char-badge">登場済</span> <strong>{html.escape(char_name)}</strong>
                    <div style="font-size:13px; color:#9ca3af; margin-top:6px;">{html.escape(desc)}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown('<div class="card-box">', unsafe_allow_html=True)
        st.write("**プロフィールメモ**")
        st.caption(bio_disp or "未記入")
        if st.button("1年目を終了して総括を見る", use_container_width=True):
            st.session_state.phase = "end"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

if st.session_state.phase == "end":
    st.balloons()
    st.header(f"{name_disp} 2027年ルーキーシーズン終了")
    st.write(f"最終日付：{format_date_jp(current_date_str)}（経過ターン：{st.session_state.turn} ターン）")
    if st.button("新しい選手で始める", use_container_width=True):
        reset_session_for_new_game(target_phase="profile", clear_storage=True)
        st.rerun()
