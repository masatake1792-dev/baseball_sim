import base64
from datetime import date, timedelta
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


class IncomingMail(BaseModel):
    sender: str = ""
    role: str = ""
    subject: str = ""
    body: str = ""


class TurnResult(BaseModel):
    story: str
    new_character_name: str = ""
    new_character_desc: str = ""
    is_baseball_action: bool = False
    news_article: NewsArticle = NewsArticle()
    incoming_mail: IncomingMail = IncomingMail()


PREFECTURES = [
    "北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県",
    "茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県",
    "新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県",
    "静岡県", "愛知県", "三重県", "滋賀県", "京都府", "大阪府", "兵庫県",
    "奈良県", "和歌山県", "鳥取県", "島根県", "岡山県", "広島県", "山口県",
    "徳島県", "香川県", "愛媛県", "高知県", "福岡県", "佐賀県", "長崎県",
    "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県",
]

ORIGIN_CATEGORIES = ["高卒", "大卒", "独立リーグ", "社会人"]

BEST_RECORDS_BY_ORIGIN = {
    "高卒": [
        "県大会敗退",
        "甲子園出場",
        "甲子園ベスト4",
        "甲子園準優勝",
        "甲子園優勝",
    ],
    "大卒": [
        "予選敗退",
        "全国大会出場",
        "全国大会ベスト4",
        "全国大会準優勝",
        "全国大会優勝",
    ],
    "社会人": [
        "予選敗退",
        "全国大会出場",
        "全国大会ベスト4",
        "全国大会準優勝",
        "全国大会優勝",
    ],
    "独立リーグ": [
        "リーグ戦敗退",
        "地区優勝",
        "独立リーグ日本一",
    ],
}

DAYS_IN_MONTH_2027 = {
    1: 31,
    2: 28,
    3: 31,
    4: 30,
    5: 31,
    6: 30,
    7: 31,
    8: 31,
    9: 30,
    10: 31,
    11: 30,
    12: 31,
}

TEAMS_DATA = {
    "レパーズ": {
        "league": "レッドリーグ",
        "last_rank": "レッドリーグ 2位（Aクラス）",
        "desc": "熱狂的なファンと強力な投手陣・鉄壁の守備を誇る人気球団。常に優勝争いを求められるプレッシャーの大きい環境。",
    },
    "ラビットズ": {
        "league": "レッドリーグ",
        "last_rank": "レッドリーグ 1位（リーグ優勝）",
        "desc": "伝統と実績を誇るレッドリーグの盟主。連覇が至上命題であり、若手にも即戦力の結果が強く求められる常勝軍団。",
    },
    "スターズ": {
        "league": "レッドリーグ",
        "last_rank": "レッドリーグ 3位（Aクラス・日本一）",
        "desc": "破壊力抜群の強力打線と華やかな攻撃野球が持ち味。打撃陣の層が厚く、レギュラー争いは熾烈。",
    },
    "フィッシャーズ": {
        "league": "レッドリーグ",
        "last_rank": "レッドリーグ 4位（Bクラス）",
        "desc": "機動力と粘り強い守備、猛練習で知られる育成力の高い球団。若手の抜擢が多く、アピール次第で一軍のチャンスが広がる。",
    },
    "ペンギンズ": {
        "league": "レッドリーグ",
        "last_rank": "レッドリーグ 5位（Bクラス）",
        "desc": "一発長打を秘めた打線が武器の攻撃型チーム。投手陣の再建が急務となっており、投手・野手ともに新戦力の台頭が期待されている。",
    },
    "スネークス": {
        "league": "レッドリーグ",
        "last_rank": "レッドリーグ 6位（最下位）",
        "desc": "投手力を軸に守り勝つ野球を掲げる再建期の球団。得点力不足解消と世代交代がテーマで、ルーキーにも開幕一軍の門戸が開かれている。",
    },
    "サンダーバーズ": {
        "league": "ブルーリーグ",
        "last_rank": "ブルーリーグ 1位（リーグ優勝）",
        "desc": "圧倒的な戦力と育成の厚みを誇るブルーリーグの常勝軍団。一軍・二軍ともに選手層が極めて厚く、一軍定着の壁は非常に高い。",
    },
    "フォクシーズ": {
        "league": "ブルーリーグ",
        "last_rank": "ブルーリーグ 2位（Aクラス）",
        "desc": "若手主体のフレッシュな編成と大胆な采配で躍進中の勢いある球団。実力次第で新人にも積極的にチャンスが与えられる。",
    },
    "アルバトロス": {
        "league": "ブルーリーグ",
        "last_rank": "ブルーリーグ 3位（Aクラス）",
        "desc": "熱い応援と勝負強さ、巧みな投手継投で上位に食い込む曲者揃いの球団。シーズンを通した総力戦が特徴。",
    },
    "クロウズ": {
        "league": "ブルーリーグ",
        "last_rank": "ブルーリーグ 4位（Bクラス）",
        "desc": "ベテランと中堅のバランスが取れた実力派球団。Aクラス返り咲きに向け、投打の底上げを担う新戦力が求められている。",
    },
    "バイソンズ": {
        "league": "ブルーリーグ",
        "last_rank": "ブルーリーグ 5位（Bクラス）",
        "desc": "高いポテンシャルを誇る若手投手陣が魅力の球団。王座奪還へ向け、打線の活性化と投打の噛み合わせがカギを握る。",
    },
    "チーターズ": {
        "league": "ブルーリーグ",
        "last_rank": "ブルーリーグ 6位（最下位）",
        "desc": "身体能力の高い選手と強力投手陣の芽を擁する再建期の球団。悔しい最下位からの巻き返しへ、新人の突き上げが強く期待されている。",
    },
}

TEAM_NAMES = list(TEAMS_DATA.keys())

FIXED_TURNS = {
    1: {
        "date": "2027-01-10",
        "action": "抱負を述べる",
        "placeholder": "例：1年目から開幕一軍を勝ち取り、\n新人王を狙います！",
        "hint": "1ターン目（固定）：入団会見で報道陣に向けて抱負を述べます。",
    },
    2: {
        "date": "2027-01-18",
        "action": "同期と話す",
        "placeholder": "例：一緒に一軍に上がろうと声をかける、\nライバル心を燃やす",
        "hint": "2ターン目（固定）：新人合同自主トレの合間に同期入団の選手と話します。",
    },
    3: {
        "date": "2027-01-28",
        "action": "監督にあいさつに行く",
        "placeholder": "例：キャンプでのアピールを誓う、\n自分の武器を伝える",
        "hint": "3ターン目（固定）：2月1日の春季キャンプインを前に監督へあいさつに行きます。",
    },
}

NPB_2027_EVENTS = [
    ("2027-01-10", "入団会見・入寮"),
    ("2027-01-18", "新人合同自主トレ"),
    ("2027-01-28", "首脳陣あいさつ"),
    ("2027-02-01", "キャンプイン"),
    ("2027-02-20", "オープン戦開始"),
    ("2027-03-26", "公式戦開幕"),
    ("2027-06-01", "交流戦開始"),
    ("2027-07-20", "オールスター"),
    ("2027-10-09", "CS開幕"),
    ("2027-10-23", "日本シリーズ"),
    ("2027-11-05", "秋季キャンプ"),
]

NPB_2027_EVENT_MAP = dict(NPB_2027_EVENTS)

WEEKDAY_JP = ["月", "火", "水", "木", "金", "土", "日"]

CIRCLED_DIGITS = {
    1: "①",
    2: "②",
    3: "③",
    4: "④",
    5: "⑤",
    6: "⑥",
    7: "⑦",
    8: "⑧",
    9: "⑨",
    10: "⑩",
}


def to_circled_badge(n: int) -> str:
    if n <= 0:
        return ""
    return CIRCLED_DIGITS.get(n, f"({n})")


def get_birthday_date_2027(profile: dict) -> date:
    b_month = int(profile.get("birth_month", 4))
    max_d = DAYS_IN_MONTH_2027.get(b_month, 30)
    b_day = min(int(profile.get("birth_day", 1)), max_d)
    return date(2027, b_month, b_day)


def get_birthday_label(profile: dict) -> str:
    b_month = int(profile.get("birth_month", 4))
    b_day = int(profile.get("birth_day", 1))
    return f"{b_month}月{b_day}日"


def get_entry_age_2027(origin: str) -> int:
    if origin == "高卒":
        return 18
    if origin == "大卒":
        return 22
    if origin == "社会人":
        return 24
    return 21


def extract_log_plain_text(payload) -> str:
    if isinstance(payload, tuple):
        if len(payload) == 2 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(payload[0])):
            inner = payload[1]
        else:
            inner = " ".join(str(x) for x in payload)
        return re.sub(r"<[^>]+>", " ", str(inner)).strip()
    return re.sub(r"<[^>]+>", " ", str(payload)).strip()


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
            return "レッド・ブルー交流戦", "他リーグ球団との交流戦期間。"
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
    skip_keywords = ("スキップ", "進め", "飛ば", "移動", "ワープ", "まで", "迎える", "翌日", "翌朝")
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


def get_events_between(start_date_str: str, end_date_str: str, bday_str: str = "") -> list[str]:
    s = date.fromisoformat(start_date_str)
    e = date.fromisoformat(end_date_str)
    matched = []
    for ev_date_str, ev_name in NPB_2027_EVENTS:
        ev_d = date.fromisoformat(ev_date_str)
        if s < ev_d <= e:
            matched.append(f"{format_date_jp(ev_date_str)}：{ev_name}")
    if bday_str:
        b_d = date.fromisoformat(bday_str)
        if s < b_d <= e:
            matched.append(f"{format_date_jp(bday_str)}：主人公の誕生日")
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
            html_blocks.append(f'<div class="story-dialogue">{html.escape(dialogue)}</div>')
        else:
            narrative = re.sub(r"\s*\n\s*", "", part)
            sentences = re.split(r"(?<=[。！？])", narrative)
            lines = [html.escape(s.strip()) for s in sentences if s.strip()]
            if lines:
                inner = "".join([f'<p class="story-line">{line}</p>' for line in lines])
                html_blocks.append(f'<div class="story-para">{inner}</div>')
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
        "mails": st.session_state.get("mails", []),
        "unread_sns": st.session_state.get("unread_sns", 0),
        "celebrated_bday_2027": st.session_state.get("celebrated_bday_2027", False),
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
        st.session_state.cal_month = date.fromisoformat(st.session_state.game_date).month
        prof = data.get("profile", {})
        prof.setdefault("birthplace", PREFECTURES[12])
        prof.setdefault("origin", "高卒")
        prof.setdefault("best_record", "甲子園出場")
        prof.setdefault("birth_month", 4)
        prof.setdefault("birth_day", 1)
        st.session_state.profile = prof
        loaded_logs = []
        for item in data.get("logs", []):
            if isinstance(item, (list, tuple)) and len(item) == 2:
                role, payload = item[0], item[1]
                if isinstance(payload, list):
                    payload = tuple(payload)
                loaded_logs.append((role, payload))
        st.session_state.logs = loaded_logs
        st.session_state.characters = data.get("characters", {})
        st.session_state.articles = data.get("articles", [])
        loaded_mails = []
        for m in data.get("mails", []):
            if isinstance(m, dict):
                m.setdefault("unread", False)
                loaded_mails.append(m)
        st.session_state.mails = loaded_mails
        st.session_state.unread_sns = int(data.get("unread_sns", 0))
        st.session_state.celebrated_bday_2027 = bool(data.get("celebrated_bday_2027", False))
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
            window.localStorage.setItem("rookie_sim_autosave_v11", {encoded});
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
            for (let i = 2; i <= 11; i++) {
                window.localStorage.removeItem("rookie_sim_autosave_v" + i);
            }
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
                const raw = window.localStorage.getItem("rookie_sim_autosave_v11");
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


def request_fullscreen_js():
    components.html(
        """
        <script>
        (function() {
            try {
                const doc = window.parent.document;
                const target = doc.documentElement;
                if (!doc.fullscreenElement && target.requestFullscreen) {
                    target.requestFullscreen().catch(() => {});
                }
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
    st.session_state.cal_month = 1
    st.session_state.active_tab = "story"
    st.session_state.pending_clear_ls = clear_storage
    st.session_state.ls_status_msg = notice
    st.session_state.celebrated_bday_2027 = False
    st.session_state.profile = {
        "name": "",
        "num": "",
        "pos": "投手",
        "team": TEAM_NAMES[0],
        "draft": "",
        "birthplace": PREFECTURES[12],
        "origin": "高卒",
        "best_record": "甲子園出場",
        "birth_month": 4,
        "birth_day": 1,
        "bio": "",
    }
    st.session_state.logs = []
    st.session_state.characters = {}
    st.session_state.articles = []
    st.session_state.mails = []
    st.session_state.unread_sns = 0


def render_month_calendar_html(year: int, month: int, current_date_str: str, bday_str: str = "") -> str:
    first_day = date(year, month, 1)
    start_offset = (first_day.weekday() + 1) % 7
    grid_start = first_day - timedelta(days=start_offset)
    cur_date = date.fromisoformat(current_date_str)

    weeks = []
    for w in range(5):
        cells = []
        for d_idx in range(7):
            cell_d = grid_start + timedelta(days=w * 7 + d_idx)
            cell_str = cell_d.isoformat()
            in_month = cell_d.month == month
            is_today = cell_d == cur_date
            is_bday = bool(bday_str) and cell_str == bday_str
            ev_label = NPB_2027_EVENT_MAP.get(cell_str, "")

            cell_cls = ["cal-cell"]
            if not in_month:
                cell_cls.append("cal-other-month")
            elif d_idx == 0:
                cell_cls.append("cal-sun")
            elif d_idx == 6:
                cell_cls.append("cal-sat")
            if is_today:
                cell_cls.append("cal-today")
            elif is_bday and in_month:
                cell_cls.append("cal-bday-day")
            elif ev_label and in_month:
                cell_cls.append("cal-event-day")

            tags = []
            if is_today:
                tags.append('<div class="cal-tag cal-tag-today">現在日</div>')
            if is_bday and in_month:
                tags.append('<div class="cal-tag cal-tag-bday">🎂 誕生日</div>')
            if ev_label and in_month:
                tags.append(f'<div class="cal-tag">{html.escape(ev_label)}</div>')

            cells.append(
                f'<td class="{" ".join(cell_cls)}">'
                f'<div class="cal-num">{cell_d.day}</div>'
                f'{"".join(tags)}'
                f'</td>'
            )
        weeks.append(f"<tr>{''.join(cells)}</tr>")

    return f"""
    <table class="cal-grid">
        <thead>
            <tr>
                <th class="cal-th-sun">日</th>
                <th>月</th>
                <th>火</th>
                <th>水</th>
                <th>木</th>
                <th>金</th>
                <th class="cal-th-sat">土</th>
            </tr>
        </thead>
        <tbody>
            {''.join(weeks)}
        </tbody>
    </table>
    """


st.set_page_config(page_title="ROOKIE 1ST YEAR SIMULATOR", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
header[data-testid="stHeader"], footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"] {
    display: none !important;
}
.stApp {
    background-color: #eef2f9;
    color: #1e293b;
    padding-top: 0 !important;
}
.block-container {
    max-width: 820px !important;
    margin: 0 auto !important;
    padding-top: 0.75rem !important;
    padding-bottom: 5.5rem !important;
    padding-left: 0.9rem !important;
    padding-right: 0.9rem !important;
}
[data-testid="stSidebar"] {
    background-color: #f8fafc;
    border-right: 1px solid #cbd5e1;
}
label, .stTextInput label, .stSelectbox label, .stTextArea label, .stChatInput label, .stFileUploader label {
    color: #1e293b !important;
    font-weight: 600 !important;
    font-size: 14px !important;
}
input, textarea, [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
    background-color: #ffffff !important;
    color: #1e293b !important;
    border-color: #cbd5e1 !important;
    border-radius: 14px !important;
    font-size: 15px !important;
    min-height: 44px;
}
input:disabled, textarea:disabled {
    background-color: #e2e8f0 !important;
    color: #475569 !important;
    -webkit-text-fill-color: #475569 !important;
    opacity: 1 !important;
}
textarea, input {
    color: #1e293b !important;
    -webkit-text-fill-color: #1e293b !important;
}
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
    min-height: 44px !important;
    font-size: 13px !important;
    font-weight: 700 !important;
    border-radius: 14px !important;
    background-color: #ffffff !important;
    color: #1e293b !important;
    border: 1px solid #cbd5e1 !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
}
.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {
    background-color: #e8efff !important;
    border-color: #6382f5 !important;
    color: #1d4ed8 !important;
}
.stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
    background-color: #dce5ff !important;
    color: #1d4ed8 !important;
    border: 1px solid #93b0ff !important;
}
[data-baseweb="select"] span, [data-baseweb="select"] div {
    color: #1e293b !important;
}
ul[role="listbox"] {
    background-color: #ffffff !important;
}
ul[role="listbox"] li {
    color: #1e293b !important;
}
.top-header-card {
    background-color: #ffffff;
    border: 1px solid #dce3f0;
    border-radius: 18px;
    padding: 14px 16px;
    margin-bottom: 10px;
    box-shadow: 0 2px 8px rgba(30, 41, 59, 0.05);
}
.top-player-title {
    font-size: 18px;
    font-weight: 800;
    color: #0f172a;
    margin: 0;
}
.top-player-sub {
    font-size: 12px;
    color: #64748b;
    margin-top: 3px;
}
.rank-info-box {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #2563eb;
    border-radius: 14px;
    padding: 10px 14px;
    margin-top: 26px;
    margin-bottom: 8px;
}
.rank-info-label {
    font-size: 11px;
    font-weight: 700;
    color: #64748b;
}
.rank-info-value {
    font-size: 15px;
    font-weight: 800;
    color: #1d4ed8;
    margin-top: 2px;
}
.rank-info-desc {
    font-size: 12px;
    color: #475569;
    margin-top: 4px;
    line-height: 1.5;
}
.date-pill-row {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 10px;
}
.date-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background-color: #e6e9fc;
    color: #3730a3;
    font-size: 13px;
    font-weight: 700;
    padding: 5px 12px;
    border-radius: 999px;
}
.phase-pill {
    display: inline-flex;
    align-items: center;
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    color: #334155;
    font-size: 12px;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 999px;
}
.bday-banner {
    background: linear-gradient(90deg, #fff1f2 0%, #fef9c3 100%);
    border: 1px solid #fda4af;
    border-left: 4px solid #e11d48;
    border-radius: 14px;
    padding: 9px 13px;
    margin-bottom: 10px;
    font-size: 13px;
    font-weight: 700;
    color: #9f1239;
}
.news-banner {
    background-color: #ffffff;
    border: 1px solid #dce3f0;
    border-left: 4px solid #3b6cf5;
    border-radius: 14px;
    padding: 9px 13px;
    margin-bottom: 10px;
    font-size: 13px;
    color: #1e293b;
}
.story-card {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 20px;
    padding: 16px 18px;
    margin-bottom: 12px;
    box-shadow: 0 2px 8px rgba(30, 41, 59, 0.04);
}
.story-date-badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    background-color: #e6e8fc;
    color: #312e81;
    font-size: 12px;
    font-weight: 700;
    padding: 4px 11px;
    border-radius: 999px;
    margin-bottom: 12px;
}
.story-para {
    margin-bottom: 12px;
}
.story-line {
    margin: 0 0 2px 0;
    font-size: 14.5px;
    line-height: 1.75;
    color: #1e293b;
}
.story-dialogue {
    margin: 12px 0;
    font-size: 14.5px;
    line-height: 1.7;
    color: #2563eb;
    font-weight: 600;
}
.user-bubble-wrap {
    display: flex;
    justify-content: flex-end;
    margin: 10px 0 12px 0;
}
.user-bubble {
    max-width: 86%;
    background-color: #dde3f8;
    color: #1e293b;
    border-radius: 18px 18px 4px 18px;
    padding: 11px 15px;
    font-size: 14px;
    line-height: 1.6;
    font-weight: 500;
    white-space: pre-line;
    box-shadow: 0 1px 4px rgba(30, 41, 59, 0.06);
}
.light-card {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 18px;
    padding: 14px 16px;
    margin-bottom: 12px;
    color: #1e293b;
    box-shadow: 0 2px 6px rgba(30, 41, 59, 0.04);
}
.mail-from {
    font-size: 12.5px;
    font-weight: 700;
    color: #2563eb;
}
.mail-subject {
    font-size: 15px;
    font-weight: 800;
    color: #0f172a;
    margin: 4px 0 8px 0;
}
.mail-body {
    font-size: 14px;
    color: #334155;
    line-height: 1.65;
    white-space: pre-line;
}
.mail-meta {
    font-size: 11px;
    color: #64748b;
    margin-top: 8px;
}
.article-media {
    font-size: 11px;
    color: #64748b;
    margin-bottom: 4px;
}
.article-title {
    font-size: 15px;
    font-weight: 800;
    color: #0f172a;
    margin-bottom: 10px;
    line-height: 1.45;
}
.comment-item {
    background-color: #f4f7fc;
    border-left: 3px solid #3b82f6;
    padding: 8px 12px;
    border-radius: 10px;
    margin-top: 6px;
    font-size: 13px;
    color: #1e293b;
    line-height: 1.5;
}
.cal-header-box {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background-color: #ffffff;
    border: 1px solid #dce3f0;
    border-radius: 14px;
    padding: 10px 14px;
    margin-bottom: 8px;
}
.cal-month-title {
    font-size: 17px;
    font-weight: 800;
    color: #0f172a;
}
.cal-grid {
    width: 100%;
    border-collapse: collapse;
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    table-layout: fixed;
    margin-bottom: 10px;
}
.cal-grid th {
    background-color: #f8fafc;
    color: #334155;
    font-size: 12px;
    font-weight: 700;
    padding: 6px 2px;
    border: 1px solid #cbd5e1;
    text-align: center;
}
.cal-grid th.cal-th-sun {
    background-color: #ffe4e6;
    color: #be123c;
}
.cal-grid th.cal-th-sat {
    background-color: #e0f2fe;
    color: #0369a1;
}
.cal-cell {
    height: 58px;
    vertical-align: top;
    padding: 3px 4px;
    border: 1px solid #cbd5e1;
    background-color: #ffffff;
}
.cal-cell.cal-sun {
    background-color: #fff5f6;
}
.cal-cell.cal-sat {
    background-color: #f0f9ff;
}
.cal-cell.cal-other-month {
    background-color: #f1f5f9;
}
.cal-cell.cal-other-month .cal-num {
    color: #94a3b8;
    font-weight: 400;
}
.cal-cell.cal-event-day {
    background-color: #eff6ff;
}
.cal-cell.cal-bday-day {
    background-color: #fff1f2;
}
.cal-cell.cal-today {
    background-color: #fde68a !important;
    outline: 2px solid #d97706;
    outline-offset: -2px;
}
.cal-num {
    font-size: 13px;
    font-weight: 700;
    color: #1e293b;
    line-height: 1.2;
}
.cal-cell.cal-sun .cal-num {
    color: #dc2626;
}
.cal-cell.cal-sat .cal-num {
    color: #0284c7;
}
.cal-tag {
    margin-top: 2px;
    font-size: 9.5px;
    line-height: 1.15;
    font-weight: 700;
    color: #1d4ed8;
    background-color: #dbeafe;
    border-radius: 4px;
    padding: 1px 3px;
    word-break: break-all;
}
.cal-tag-today {
    color: #92400e;
    background-color: #fef3c7;
}
.cal-tag-bday {
    color: #be123c;
    background-color: #ffe4e6;
}
.bottom-nav-wrap {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    background-color: #f8faff;
    border-top: 1px solid #e2e8f0;
    padding: 8px 6px 6px 6px;
    margin-top: 10px;
}
.nav-item-btn > button {
    min-height: 40px !important;
    height: 40px !important;
    padding: 0 8px !important;
    border-radius: 999px !important;
    font-size: 12px !important;
    font-weight: 700 !important;
    background-color: transparent !important;
    border: 1.5px solid transparent !important;
    color: #334155 !important;
    box-shadow: none !important;
    white-space: nowrap !important;
}
.nav-item-btn > button:hover {
    background-color: #e8eefc !important;
    color: #1d4ed8 !important;
    border-color: transparent !important;
}
.nav-item-btn-active > button,
.nav-item-btn-active > button:hover {
    background-color: #dce6ff !important;
    color: #2563eb !important;
    border: 1.5px solid #93b4ff !important;
    box-shadow: none !important;
}
@media (max-width: 768px) {
    .cal-cell {
        height: 52px;
        padding: 2px 3px;
    }
    .cal-tag {
        font-size: 8.5px;
    }
    .nav-item-btn > button {
        font-size: 11px !important;
        padding: 0 5px !important;
    }
    .rank-info-box {
        margin-top: 6px;
    }
}
</style>
""", unsafe_allow_html=True)

if "init" not in st.session_state:
    st.session_state.init = True
    st.session_state.phase = "start"
    st.session_state.turn = 1
    st.session_state.game_date = "2027-01-10"
    st.session_state.cal_month = 1
    st.session_state.active_tab = "story"
    st.session_state.pending_clear_ls = False
    st.session_state.celebrated_bday_2027 = False
    st.session_state.profile = {
        "name": "",
        "num": "",
        "pos": "投手",
        "team": TEAM_NAMES[0],
        "draft": "",
        "birthplace": PREFECTURES[12],
        "origin": "高卒",
        "best_record": "甲子園出場",
        "birth_month": 4,
        "birth_day": 1,
        "bio": "",
    }
    st.session_state.logs = []
    st.session_state.characters = {}
    st.session_state.articles = []
    st.session_state.mails = []
    st.session_state.unread_sns = 0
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
    birthday_event_mode: str = "",
) -> TurnResult:
    api_key = os.environ.get("GEMINI_API_KEY") or st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY が設定されていません。")
    client = genai.Client(api_key=api_key)

    cur_d = date.fromisoformat(current_date_str)
    cur_phase, cur_desc = get_season_phase(cur_d)

    team_name = profile.get("team") or "レパーズ"
    team_meta = TEAMS_DATA.get(team_name, {
        "league": "レッドリーグ",
        "last_rank": "不明",
        "desc": "",
    })
    red_teams = "・".join([k for k, v in TEAMS_DATA.items() if v["league"] == "レッドリーグ"])
    blue_teams = "・".join([k for k, v in TEAMS_DATA.items() if v["league"] == "ブルーリーグ"])

    bday_label = get_birthday_label(profile)
    bday_2027_str = get_birthday_date_2027(profile).isoformat()
    origin_val = profile.get("origin", "高卒")
    best_record_val = profile.get("best_record", "甲子園出場")
    birthplace_val = profile.get("birthplace", "東京都")

    birthday_instruction = ""
    if birthday_event_mode == "exact":
        birthday_instruction = (
            f"\n【🎂 誕生日イベント発生（必須）】本日は主人公の誕生日（{bday_label}）である！"
            f"練習の合間やロッカールーム・寮・ベンチ裏などで、同期ルーキーや先輩・チームメイトたちが主人公の誕生日をサプライズや温かい言葉でお祝いしてくれる場面を必ず物語に盛り込むこと！"
            f"また、incoming_mail もチームメイト（同期や先輩）からのお祝いメッセージにすること。"
        )
    elif birthday_event_mode == "passed":
        birthday_instruction = (
            f"\n【🎂 誕生日イベント通過（必須）】この期間中の {format_date_jp(bday_2027_str)} に主人公は誕生日（{bday_label}）を迎えた！"
            f"経過の中で、チームメイト（同期や先輩）たちがロッカーや寮・遠征先で主人公の誕生日をお祝いしてくれた温かいエピソードを必ず描写に入れること！"
            f"また、incoming_mail もチームメイトからのお祝いメッセージにすること。"
        )

    if skip_to_date_str:
        target_d = date.fromisoformat(skip_to_date_str)
        target_phase, target_desc = get_season_phase(target_d)
        passed_events = get_events_between(current_date_str, skip_to_date_str, bday_2027_str)
        events_note = "、".join(passed_events) if passed_events else "日々の練習・試合"
        turn_guidance = (
            f"【日付スキップ指定】プレイヤーは {format_date_jp(current_date_str)} から {format_date_jp(skip_to_date_str)}（{target_phase}：{target_desc}）まで時間を進めた。"
            f"この期間に通過した主な行事（{events_note}）や練習・試合の経過を、主人公のポジションやこれまでの流れに合わせてダイジェストで補完し、"
            f"{format_date_jp(skip_to_date_str)} を迎えた現在の状況で締めくくること。"
            f"{birthday_instruction}"
        )
    elif turn_num == 1:
        turn_guidance = (
            "【イベント指定：1ターン目・入団会見】"
            "2027年1月10日の入団会見の場で記者・佐伯の質問に答えて主人公が抱負を述べる場面を描写すること。"
            "最後に、1月18日から新人合同自主トレが始まり同期選手たちと顔を合わせる流れへ自然につなげること。"
            f"{birthday_instruction}"
        )
    elif turn_num == 2:
        turn_guidance = (
            "【イベント指定：2ターン目・同期との会話】"
            "2027年1月18日、新人合同自主トレの練習合間や寮で、同じ球団に入団した架空の同期ルーキー（1〜2名）と会話する場面を描写すること。"
            "最後に、1月28日にキャンプイン直前の監督あいさつが控えている流れへつなげること。"
            f"{birthday_instruction}"
        )
    elif turn_num == 3:
        turn_guidance = (
            "【イベント指定：3ターン目・監督へのあいさつ】"
            "2027年1月28日、2月1日の春季キャンプイン直前に一軍監督のもとへあいさつに行き、監督から期待や課題をかけられる場面を描写すること。"
            "最後に『そして2月1日、いよいよ春季キャンプが幕を開ける——』とキャンプ開始への高揚感で締めくくること。"
            f"{birthday_instruction}"
        )
    else:
        turn_guidance = (
            f"【現在の日付と時期】現在は {format_date_jp(current_date_str)}（{cur_phase}：{cur_desc}）。"
            f"日付は勝手には進まず、その日の出来事として描写すること。"
            f"2027年シーズンの年間行事（2月1日春季キャンプ開始、2月20日頃オープン戦、3月26日公式戦開幕、6月レッド・ブルー交流戦、7月オールスター、10月CS・日本シリーズ、11月秋季キャンプ・契約更改）に沿った季節感・状況を自然に反映すること。"
            f"{birthday_instruction}"
        )

    history_lines = []
    for r, payload in recent_logs[-6:]:
        plain = extract_log_plain_text(payload)
        if plain:
            history_lines.append(f"{r}: {plain}")
    history_text = "\n".join(history_lines)

    char_text = "\n".join([f"- {k}: {v}" for k, v in characters.items()]) if characters else "なし"
    num_label = f"#{profile['num']}" if profile.get("num") else "未定"
    story_len_rule = "350〜450字程度（経過ダイジェストと到着日の場面）" if skip_to_date_str else "250〜330字程度（300字前後を目安）"

    prompt = f"""
あなたはプロ野球ルーキー1年目（2027年シーズン・ターン無制限）の青春・スポーツ小説およびネットニュース・X（旧Twitter）反応・登場人物メール生成エンジンです。

【完全架空化・12球団設定の絶対ルール】
- プロ野球は「レッドリーグ」と「ブルーリーグ」の2リーグ制（各6球団・計12球団）で構成される。
  - レッドリーグ（6球団）：{red_teams}
  - ブルーリーグ（6球団）：{blue_teams}
- 対戦相手や他球団を出す場合は必ず上記12球団の名称のみを使うこと。
- 登場人物（主人公以外の選手・監督・コーチ・スカウト・記者・ファン・SNS投稿者など）、球場名、メディア名はすべて100%架空のオリジナル名称にすること。
- 実在のプロ野球選手、実在の監督・コーチ、実在の球団名（阪神・巨人・ソフトバンク等）・セ/パ表記・実在球場名・実在メディア名は一切登場させないこと。

【ポジション・野球用語の厳格な整合性ルール】
- 主人公のポジションは「{profile['pos']}」である。主人公を別の守備位置として扱わないこと。
- 登場人物のポジション・役割・守備用語を絶対に混同しないこと：
  - 「右腕」「左腕」「先発」「中継ぎ」「抑え」「マウンド」「ブルペンで投げる」は「投手」専用。捕手や野手に「右腕」「左腕」と付けないこと。
  - 「スタメンマスク」「リード」「盗塁阻止」「ブロッキング」「捕球して二塁へ送球」は「捕手」専用。投手に「スタメンマスク」と言わせないこと。
  - 「二遊間」「ショート」「セカンド」「サード」「ファースト」「外野守備」「フライを処理」などは該当する野手ポジションと一致させること。
- 新しい選手を出す場合、new_character_desc には必ず「投手（右投げ/左投げ）」「捕手」「内野手（遊撃手など）」「外野手」のようにポジションを明記し、以降もそのポジションと矛盾しない描写にすること。
- 物語中の日付表現は必ず現在の日付（{format_date_jp(skip_to_date_str or current_date_str)}）と一致させ、勝手に別の日付へ飛ばないこと。

【主人公プロフィール】
名前: {profile['name'] or 'ルーキー'}（背番号: {num_label}）
出身地: {birthplace_val}
経歴区分・最高戦績: {origin_val}（最高戦績：{best_record_val}）
誕生日: {bday_label}
ポジション: {profile['pos']}
所属球団: {team_name}（{team_meta['league']} ／ 昨年順位：{team_meta['last_rank']}）
球団カラー・背景: {team_meta['desc']}
ドラフト: {profile['draft'] or '未定'}
その他特徴・メモ: {profile['bio'] or 'なし'}

【現在のカレンダー】
ターン: {turn_num}ターン目
現在日付: {format_date_jp(skip_to_date_str or current_date_str)}
時期: {cur_phase}
{turn_guidance}

【既出の登場人物】
{char_text}

【これまでの流れ】
{history_text}

【今回のプレイヤー行動】
{action}

【厳守ルール】
- story: 必ず{story_len_rule}にまとめる。所属球団の昨年順位や、主人公の出身地・経歴（{origin_val}・{best_record_val}）も自然に活かしつつ、情景描写と会話を交えて次の展開につながる余韻を残す。会話文は「」で囲み、会話文の途中で改行しない。
- new_character_name / new_character_desc: 新しい架空の人物が出た場合のみ名前と短い設定（選手なら必ずポジション込み）。不要なら空文字。
- incoming_mail: ストーリーや行動に応じて、登場人物（同期・コーチ・スカウト・番記者・家族や旧友など）から主人公宛てに届くメールを1通生成すること。
  - sender: 差出人の架空の名前（既出人物がいればその名前や新しい架空人物名）
  - role: 差出人の立場・関係（例：同期ルーキー、担当スカウト、打撃コーチ、番記者、地元の友人など）
  - subject: 短いメール件名
  - body: 今回の出来事や時期を踏まえた自然なメール本文（80〜150字程度、改行可）
- is_baseball_action: 今回の行動が野球に少しでも関係する内容、または誕生日のお祝いイベントであれば true にする。完全なプライベート（一人で寝る・買い物だけ等）なら false。
- news_article: is_baseball_action が true の場合は必ず生成すること！
  - headline: 架空のスポーツニュース風のキャッチーな見出し
  - media: 完全に架空のスポーツメディア名
  - comments: 実際のXの野球タイムラインや引用RPのような短文ポストを4〜5件生成する。肯定一辺倒にせず、辛口批判・懐疑派・冷笑・大喜利・他球団ファンの煽り・ポジション争いの懸念・指標やフォームへのマニアックなツッコミを混ぜ、口語やネットスラング（草、w、定期、素材型すぎる、二軍で漬けろ等）を自然に使うこと。
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=TurnResult,
            temperature=0.85,
            max_output_tokens=1300,
        ),
    )
    result = TurnResult.model_validate(json.loads(response.text))
    result.story = format_novel_html(result.story)
    return result


def render_bottom_tabs(current_tab: str, unread_mail: int, unread_sns: int):
    st.markdown('<div class="bottom-nav-wrap">', unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns([1.25, 1.05, 0.95, 1.2, 0.95])
    tabs = [
        (c1, "story", "📖 ストーリー"),
        (c2, "mail", f"✉️ メール {to_circled_badge(unread_mail)}" if unread_mail > 0 else "✉️ メール"),
        (c3, "sns", f"𝕏 SNS {to_circled_badge(unread_sns)}" if unread_sns > 0 else "𝕏 SNS"),
        (c4, "cal", "📅 カレンダー"),
        (c5, "info", "⚙️ 設定"),
    ]
    for col, key, label in tabs:
        is_act = current_tab == key
        with col:
            wrap_cls = "nav-item-btn nav-item-btn-active" if is_act else "nav-item-btn"
            st.markdown(f'<div class="{wrap_cls}">', unsafe_allow_html=True)
            if st.button(label, key=f"nav_{key}", use_container_width=True):
                st.session_state.active_tab = key
                if key == "mail":
                    for m in st.session_state.mails:
                        m["unread"] = False
                elif key == "sns":
                    st.session_state.unread_sns = 0
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)


if st.session_state.phase == "start":
    st.markdown("""
    <div class="top-header-card">
        <div class="top-player-title">PRO BASEBALL ROOKIE SIMULATOR</div>
        <div class="top-player-sub">2027年ルーキーイヤー1年間を生き抜くプロ野球選手体験シミュレーション</div>
    </div>
    """, unsafe_allow_html=True)

    if st.session_state.get("ls_status_msg"):
        st.info(st.session_state.ls_status_msg)
        st.session_state.ls_status_msg = ""

    if st.button("⛶ 全画面表示を試す", use_container_width=True):
        request_fullscreen_js()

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
    <div class="top-header-card">
        <div class="top-player-title">PRO BASEBALL ROOKIE SIMULATOR</div>
        <div class="top-player-sub">2027年シーズン 新規ルーキープロフィール作成</div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("⬅ タイトル（「はじめから / つづきから」）に戻る"):
        st.session_state.phase = "start"
        st.rerun()

    with st.container():
        c_t1, c_t2 = st.columns([1.15, 1.35])
        saved_team = st.session_state.profile.get("team", TEAM_NAMES[0])
        default_team_idx = TEAM_NAMES.index(saved_team) if saved_team in TEAM_NAMES else 0
        with c_t1:
            team = st.selectbox(
                "所属球団（12球団から選択）",
                TEAM_NAMES,
                index=default_team_idx,
                format_func=lambda t: f"{t}（{TEAMS_DATA[t]['league']}）",
            )
        team_info = TEAMS_DATA[team]
        with c_t2:
            st.markdown(f"""
            <div class="rank-info-box">
                <div class="rank-info-label">昨年の順位（2026年シーズン）</div>
                <div class="rank-info-value">{html.escape(team_info['last_rank'])}</div>
                <div class="rank-info-desc">{html.escape(team_info['desc'])}</div>
            </div>
            """, unsafe_allow_html=True)

        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("選手名", st.session_state.profile.get("name", ""))
            num = st.text_input("背番号", st.session_state.profile.get("num", ""), placeholder="例：18")
        with c2:
            pos = st.selectbox("ポジション", ["投手", "捕手", "一塁手", "二塁手", "三塁手", "遊撃手", "外野手"])
            draft = st.text_input("ドラフト順位", st.session_state.profile.get("draft", ""), placeholder="例：ドラフト1位")

        c_bg1, c_bg2, c_bg3 = st.columns([1.0, 0.95, 1.25])
        saved_bp = st.session_state.profile.get("birthplace", PREFECTURES[12])
        bp_idx = PREFECTURES.index(saved_bp) if saved_bp in PREFECTURES else 12
        with c_bg1:
            birthplace = st.selectbox("出身地（都道府県）", PREFECTURES, index=bp_idx)

        saved_origin = st.session_state.profile.get("origin", "高卒")
        origin_idx = ORIGIN_CATEGORIES.index(saved_origin) if saved_origin in ORIGIN_CATEGORIES else 0
        with c_bg2:
            origin = st.selectbox("出身", ORIGIN_CATEGORIES, index=origin_idx)

        record_options = BEST_RECORDS_BY_ORIGIN[origin]
        saved_rec = st.session_state.profile.get("best_record", record_options[0])
        rec_idx = record_options.index(saved_rec) if saved_rec in record_options else 0
        with c_bg3:
            best_record = st.selectbox("最高戦績", record_options, index=rec_idx)

        c_bd1, c_bd2 = st.columns(2)
        saved_bm = int(st.session_state.profile.get("birth_month", 4))
        with c_bd1:
            birth_month = st.selectbox(
                "誕生月",
                list(range(1, 13)),
                index=saved_bm - 1,
                format_func=lambda m: f"{m}月",
            )
        max_days = DAYS_IN_MONTH_2027[birth_month]
        saved_bd = min(int(st.session_state.profile.get("birth_day", 1)), max_days)
        with c_bd2:
            birth_day = st.selectbox(
                "誕生日",
                list(range(1, max_days + 1)),
                index=saved_bd - 1,
                format_func=lambda d: f"{d}日",
            )

        bio = st.text_area("経歴・プレースタイル・背景（自由記述）", st.session_state.profile.get("bio", ""))

        if st.button("2027年ルーキーシーズンを開始する", type="primary", use_container_width=True):
            name_val = name.strip() or "ルーキー"
            num_val = num.strip()
            draft_val = draft.strip() or "新人"
            st.session_state.profile.update({
                "name": name_val,
                "num": num_val,
                "pos": pos,
                "team": team,
                "draft": draft_val,
                "birthplace": birthplace,
                "origin": origin,
                "best_record": best_record,
                "birth_month": birth_month,
                "birth_day": birth_day,
                "bio": bio,
            })
            num_text = f"（背番号#{num_val}）" if num_val else ""
            opening_raw = (
                f"【2027年1月10日・入団会見】{birthplace}出身・{origin}（{best_record}）の経歴を引っ提げ、"
                f"昨年{team_info['last_rank']}の{team}に{draft_val}で入団した{name_val}{num_text}（{pos}）のルーキー1年目が始まった。"
                f"無数のフラッシュが焚かれる会見場で、東都スポーツWebの記者・佐伯がマイクを握り身を乗り出した。"
                f"「{name_val}選手、プロ1年目の目標と、ファンに向けた抱負を聞かせてください！」"
            )
            opening = format_novel_html(opening_raw)
            st.session_state.logs = [("sys", ("2027-01-10", opening))]
            st.session_state.characters = {"佐伯（東都スポーツWeb記者）": "入団会見で最初に質問を投げかけたベテラン番記者。"}
            st.session_state.articles = []
            st.session_state.mails = [{
                "date": "2027年1月10日（日）",
                "sender": "佐伯（東都スポーツWeb）",
                "role": "担当番記者",
                "subject": "入団会見おつかれさまです！",
                "body": f"{name_val}選手、{team}への入団会見おつかれさまでした。{birthplace}から出てきた期待のルーキーとして注目しています。また連絡させてもらいます！",
                "direction": "in",
                "unread": True,
            }]
            st.session_state.unread_sns = 0
            st.session_state.celebrated_bday_2027 = (birth_month == 1 and birth_day <= 10)
            st.session_state.turn = 1
            st.session_state.game_date = "2027-01-10"
            st.session_state.cal_month = 1
            st.session_state.active_tab = "story"
            st.session_state.phase = "play"
            st.rerun()
    st.stop()


p = st.session_state.profile
name_disp = p.get("name") or "ルーキー"
num_disp = p.get("num", "")
team_disp = p.get("team") or TEAM_NAMES[0]
team_meta_disp = TEAMS_DATA.get(team_disp)
team_sub_disp = f"{team_disp}（{team_meta_disp['league']}／昨年{team_meta_disp['last_rank'].split(' ')[-1]}）" if team_meta_disp else team_disp
pos_disp = p.get("pos", "投手")
draft_disp = p.get("draft") or "新人"
birthplace_disp = p.get("birthplace", "東京都")
origin_disp = p.get("origin", "高卒")
best_record_disp = p.get("best_record", "甲子園出場")
bday_label_disp = get_birthday_label(p)
bday_2027_obj = get_birthday_date_2027(p)
bday_2027_str = bday_2027_obj.isoformat()
bio_disp = p.get("bio", "")
num_badge = f" #{num_disp}" if num_disp else ""

current_date_str = st.session_state.get("game_date", "2027-01-10")
cur_date_obj = date.fromisoformat(current_date_str)
season_phase_name, season_phase_desc = get_season_phase(cur_date_obj)
active_tab = st.session_state.get("active_tab", "story")
if "cal_month" not in st.session_state:
    st.session_state.cal_month = cur_date_obj.month

unread_mail_count = sum(1 for m in st.session_state.mails if m.get("direction") != "out" and m.get("unread"))
unread_sns_count = int(st.session_state.get("unread_sns", 0))

if active_tab == "mail" and unread_mail_count > 0:
    for m in st.session_state.mails:
        m["unread"] = False
    unread_mail_count = 0
if active_tab == "sns" and unread_sns_count > 0:
    st.session_state.unread_sns = 0
    unread_sns_count = 0

sync_local_storage(export_save_json())

st.markdown(f"""
<div class="top-header-card">
    <div class="top-player-title">{html.escape(name_disp + num_badge)}</div>
    <div class="top-player-sub">{html.escape(team_sub_disp)} ｜ {html.escape(pos_disp)} ｜ {html.escape(draft_disp)} ｜ {st.session_state.turn}ターン目</div>
    <div class="top-player-sub">{html.escape(birthplace_disp)}出身 ｜ {html.escape(origin_disp)}（{html.escape(best_record_disp)}）｜ 🎂 {html.escape(bday_label_disp)}</div>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="date-pill-row">
    <span class="date-pill">🕒 {html.escape(format_date_jp(current_date_str))}</span>
    <span class="phase-pill">{html.escape(season_phase_name)}</span>
</div>
""", unsafe_allow_html=True)

if current_date_str == bday_2027_str:
    st.markdown(f"""
    <div class="bday-banner">
        🎂 HAPPY BIRTHDAY! 本日（{html.escape(bday_label_disp)}）は {html.escape(name_disp)} の誕生日です！
    </div>
    """, unsafe_allow_html=True)

if st.session_state.turn > 1 and st.session_state.articles:
    latest = st.session_state.articles[0]
    st.markdown(f"""
    <div class="news-banner">
        <strong style="color:#2563eb;">NEWS</strong> {html.escape(latest['headline'])}
    </div>
    """, unsafe_allow_html=True)


if active_tab == "story":
    log_box = st.container(height=420)
    with log_box:
        for role, payload in st.session_state.logs:
            if role == "user":
                msg_text = payload[1] if isinstance(payload, tuple) else payload
                st.markdown(
                    f'<div class="user-bubble-wrap"><div class="user-bubble">{html.escape(str(msg_text))}</div></div>',
                    unsafe_allow_html=True,
                )
            else:
                if isinstance(payload, tuple) and len(payload) == 2:
                    ev_d_str, body_html = payload
                    d_obj = date.fromisoformat(str(ev_d_str))
                    _, p_name = get_season_phase(d_obj)
                    badge_label = f"🕒 {format_date_jp(str(ev_d_str))}（{p_name}）"
                else:
                    badge_label = f"🕒 {format_date_jp(current_date_str)}"
                    body_html = str(payload)
                st.html(
                    f'<div class="story-card">'
                    f'<div class="story-date-badge">{html.escape(badge_label)}</div>'
                    f'{body_html}'
                    f'</div>'
                )
        st.markdown('<div id="log-bottom-anchor" style="height: 1px;"></div>', unsafe_allow_html=True)
    scroll_log_to_bottom()

    action = None
    current_turn = st.session_state.turn
    if current_turn in FIXED_TURNS:
        ft = FIXED_TURNS[current_turn]
        st.caption(ft["hint"])
        with st.form(f"fixed_action_form_{current_turn}", clear_on_submit=True):
            fixed_act = st.text_input(f"{current_turn}ターン目の行動（固定）", value=ft["action"], disabled=True)
            detail_input = st.text_area(
                "一言・行動の補足（任意・改行可）",
                placeholder=ft["placeholder"],
                height=80,
            )
            submitted = st.form_submit_button(ft["action"], type="primary", use_container_width=True)
            if submitted:
                detail = f"\n（内容：「{detail_input.strip()}」）" if detail_input.strip() else ""
                action = f"{fixed_act}{detail}"
    else:
        st.caption(f"日付は自動では進みません。誕生日は {bday_label_disp} です。「{bday_label_disp}までスキップ」で当日へ進められます。")
        with st.form(f"free_action_form_{current_turn}", clear_on_submit=True):
            free_input = st.text_area(
                "このターンの行動を追加",
                placeholder=f"行動やセリフを入力（改行OK）\n例：ブルペンで投げ込む\n例：{bday_label_disp}までスキップ",
                height=86,
                label_visibility="collapsed",
            )
            submitted_free = st.form_submit_button("送信する", type="primary", use_container_width=True)
            if submitted_free and free_input.strip():
                action = free_input.strip()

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

        story_date_str = next_date_str if skip_target or current_turn in FIXED_TURNS else current_date_str

        bday_mode = ""
        if not st.session_state.get("celebrated_bday_2027", False):
            cur_d_cmp = date.fromisoformat(current_date_str)
            story_d_cmp = date.fromisoformat(story_date_str)
            if story_d_cmp == bday_2027_obj:
                bday_mode = "exact"
                st.session_state.celebrated_bday_2027 = True
            elif cur_d_cmp < bday_2027_obj < story_d_cmp:
                bday_mode = "passed"
                st.session_state.celebrated_bday_2027 = True

        if skip_target:
            dated_action = f"【{format_date_jp(current_date_str)} → {format_date_jp(skip_target)}】\n{action}"
        else:
            dated_action = action

        st.session_state.logs.append(("user", dated_action))
        try:
            with st.spinner("物語・メール・SNS反応を生成中..."):
                res = generate_turn(
                    p,
                    action,
                    st.session_state.logs,
                    st.session_state.characters,
                    current_turn,
                    current_date_str,
                    skip_to_date_str=skip_target,
                    birthday_event_mode=bday_mode,
                )
            st.session_state.logs.append(("sys", (story_date_str, res.story)))
            if res.new_character_name and res.new_character_desc:
                st.session_state.characters[res.new_character_name] = res.new_character_desc
            if res.incoming_mail.sender and res.incoming_mail.body:
                mail_date_label = format_date_jp(bday_2027_str) if bday_mode == "passed" else format_date_jp(story_date_str)
                st.session_state.mails.insert(0, {
                    "date": mail_date_label,
                    "sender": res.incoming_mail.sender,
                    "role": res.incoming_mail.role or "関係者",
                    "subject": res.incoming_mail.subject or "連絡",
                    "body": res.incoming_mail.body,
                    "direction": "in",
                    "unread": True,
                })
            if (res.is_baseball_action or bool(bday_mode)) and res.news_article.headline:
                st.session_state.articles.insert(0, {
                    "date": format_date_jp(story_date_str),
                    "headline": res.news_article.headline,
                    "media": res.news_article.media or "グラウンド速報",
                    "comments": res.news_article.comments or ["賛否両論が集まっている。"]
                })
                st.session_state.unread_sns = int(st.session_state.get("unread_sns", 0)) + 1
            st.session_state.turn = current_turn + 1
            st.session_state.game_date = next_date_str
            st.session_state.cal_month = date.fromisoformat(next_date_str).month
        except Exception as e:
            st.session_state.logs.append(("sys", (story_date_str, f"生成エラー: {html.escape(str(e))}")))
        st.rerun()


elif active_tab == "mail":
    st.markdown('<div class="light-card"><strong style="font-size:16px;">✉️ メールボックス</strong><div style="font-size:12px; color:#64748b; margin-top:2px;">ストーリーに応じて登場人物からメールが届きます。返信もできます。</div></div>', unsafe_allow_html=True)

    with st.expander("✍️ メールを送る"):
        recipients = list(st.session_state.characters.keys()) or ["同期ルーキー", "担当コーチ", "スカウト"]
        with st.form("send_mail_form", clear_on_submit=True):
            to_person = st.selectbox("宛先", recipients)
            mail_text = st.text_area("本文", placeholder="例：今日の練習、アドバイスありがとう！明日も頑張る。")
            sent = st.form_submit_button("送信する", type="primary", use_container_width=True)
            if sent and mail_text.strip():
                st.session_state.mails.insert(0, {
                    "date": format_date_jp(current_date_str),
                    "sender": f"{name_disp} → {to_person}",
                    "role": "送信済み",
                    "subject": f"{to_person}へのメッセージ",
                    "body": mail_text.strip(),
                    "direction": "out",
                    "unread": False,
                })
                st.rerun()

    if not st.session_state.mails:
        st.info("まだメールはありません。ストーリーを進めると登場人物からメールが届きます。")
    else:
        for m in st.session_state.mails:
            is_out = m.get("direction") == "out"
            border_col = "#8b5cf6" if is_out else "#2563eb"
            tag = html.escape(m["sender"]) if is_out else f"{html.escape(m['sender'])}（{html.escape(m['role'])}）"
            st.markdown(f"""
            <div class="light-card" style="border-left: 4px solid {border_col};">
                <div class="mail-from">{tag}</div>
                <div class="mail-subject">{html.escape(m['subject'])}</div>
                <div class="mail-body">{html.escape(m['body'])}</div>
                <div class="mail-meta">{html.escape(m['date'])}</div>
            </div>
            """, unsafe_allow_html=True)


elif active_tab == "sns":
    st.markdown('<div class="light-card"><strong style="font-size:16px;">𝕏 ニュース & SNSの反応</strong><div style="font-size:12px; color:#64748b; margin-top:2px;">行動や試合のニュースとタイムラインの反応</div></div>', unsafe_allow_html=True)
    if st.session_state.turn == 1 or not st.session_state.articles:
        st.info("1ターン目（抱負を述べる）を実行すると、ここにニュースとSNSの反応が表示されます。")
    else:
        for idx, art in enumerate(st.session_state.articles):
            comments_html = "".join([
                f'<div class="comment-item">𝕏 {html.escape(c)}</div>'
                for c in art["comments"]
            ])
            new_tag = '<span style="background:#ef4444; color:white; font-size:10px; padding:2px 6px; border-radius:999px; margin-right:6px;">NEW</span>' if idx == 0 else ""
            art_date = f" ・ {html.escape(art['date'])}" if art.get("date") else ""
            st.markdown(f"""
            <div class="light-card">
                <div class="article-media">{new_tag}{html.escape(art['media'])}{art_date}</div>
                <div class="article-title">{html.escape(art['headline'])}</div>
                <div style="font-size:12px; color:#2563eb; font-weight:700; margin-bottom:4px;">Xの反応（{len(art['comments'])}件）</div>
                {comments_html}
            </div>
            """, unsafe_allow_html=True)


elif active_tab == "cal":
    view_m = int(st.session_state.get("cal_month", cur_date_obj.month))
    c_prev, c_cur, c_next = st.columns([1, 2, 1])
    with c_prev:
        if st.button("◀ 前月", key="cal_prev_m", use_container_width=True):
            st.session_state.cal_month = 12 if view_m == 1 else view_m - 1
            st.rerun()
    with c_cur:
        st.markdown(
            f'<div class="cal-header-box" style="justify-content:center; margin-bottom:0;">'
            f'<span class="cal-month-title">2027年 {view_m}月</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with c_next:
        if st.button("翌月 ▶", key="cal_next_m", use_container_width=True):
            st.session_state.cal_month = 1 if view_m == 12 else view_m + 1
            st.rerun()

    st.markdown(render_month_calendar_html(2027, view_m, current_date_str, bday_2027_str), unsafe_allow_html=True)

    st.caption(f"現在日：{format_date_jp(current_date_str)}（黄色枠） ／ 🎂 誕生日：{bday_label_disp}")

    st.markdown('<div class="light-card"><strong>2027年 主な行事・記念日一覧</strong></div>', unsafe_allow_html=True)
    all_events = sorted(NPB_2027_EVENTS + [(bday_2027_str, f"🎂 {name_disp}の誕生日")], key=lambda x: x[0])
    for ev_d_str, ev_title in all_events:
        is_past = ev_d_str <= current_date_str
        status_txt = "✅ 通過済" if is_past else "📌 予定"
        st.markdown(f"""
        <div class="light-card" style="padding: 9px 14px; margin-bottom: 7px;">
            <div style="font-size: 11px; color: #64748b;">{status_txt} ・ {html.escape(format_date_jp(ev_d_str))}</div>
            <div style="font-size: 14px; font-weight: 700; color: #0f172a; margin-top: 2px;">{html.escape(ev_title)}</div>
        </div>
        """, unsafe_allow_html=True)


elif active_tab == "info":
    st.markdown('<div class="light-card"><strong style="font-size:16px;">⚙️ 設定・セーブ・登場人物</strong></div>', unsafe_allow_html=True)

    if st.button("⛶ 全画面表示を試す", use_container_width=True):
        request_fullscreen_js()

    st.markdown('<div class="light-card"><strong>💾 セーブ / ロード</strong></div>', unsafe_allow_html=True)
    safe_name = re.sub(r'[\\/:*?"<>|]', "_", name_disp)
    st.download_button(
        label="バックアップを保存 (.json)",
        data=export_save_json(),
        file_name=f"rookie_save_{safe_name}_{current_date_str}.json",
        mime="application/json",
        use_container_width=True,
    )
    up_info = st.file_uploader("バックアップ (.json) を読み込む", type=["json"], key="uploader_info_tab")
    if up_info is not None:
        if st.button("選択したデータをロード", use_container_width=True):
            if load_save_json(up_info):
                st.session_state.active_tab = "story"
                st.rerun()
            else:
                st.error("読み込みに失敗しました。")

    c_r1, c_r2 = st.columns(2)
    with c_r1:
        if st.button("🔄 やり直し", use_container_width=True):
            reset_session_for_new_game(target_phase="profile", clear_storage=True)
            st.rerun()
    with c_r2:
        if st.button("🗑️ セーブ削除", use_container_width=True):
            reset_session_for_new_game(
                target_phase="start",
                clear_storage=True,
                notice="セーブデータを削除しました。",
            )
            st.rerun()

    st.markdown('<div class="light-card"><strong>👥 登場人物</strong></div>', unsafe_allow_html=True)
    if not st.session_state.characters:
        st.info("会見や自主トレ、キャンプを進めると登場人物が追加されます。")
    else:
        for char_name, desc in st.session_state.characters.items():
            st.markdown(f"""
            <div class="light-card">
                <strong>{html.escape(char_name)}</strong>
                <div style="font-size:13px; color:#475569; margin-top:4px;">{html.escape(desc)}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="light-card">
        <strong>プロフィール詳細</strong>
        <div style="font-size:13px; color:#334155; margin-top:6px; line-height:1.7;">
            出身地：{html.escape(birthplace_disp)}<br>
            出身・最高戦績：{html.escape(origin_disp)}（{html.escape(best_record_disp)}）<br>
            誕生日：{html.escape(bday_label_disp)}<br>
            メモ：{html.escape(bio_disp or "未記入")}
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("🏁 1年目を終了して総括を見る", use_container_width=True):
        st.session_state.phase = "end"
        st.rerun()


render_bottom_tabs(active_tab, unread_mail_count, unread_sns_count)


if st.session_state.phase == "end":
    st.balloons()
    st.header(f"{name_disp} 2027年ルーキーシーズン終了")
    st.write(f"最終日付：{format_date_jp(current_date_str)}（経過ターン：{st.session_state.turn} ターン）")
    if st.button("新しい選手で始める", use_container_width=True):
        reset_session_for_new_game(target_phase="profile", clear_storage=True)
        st.rerun()
