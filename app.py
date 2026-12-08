import html
import streamlit as st

# 2026年シーズン最終順位基準（更新版）
TEAMS_DATA = {
    "レパーズ": {
        "league": "レッドリーグ",
        "last_rank": "2026年 レッドリーグ 1位（リーグ優勝）",
        "desc": "熱狂的なファンと強力な投手陣・鉄壁の守備を誇る2026年レッドリーグ王者。連覇とさらなる飛躍を求められる環境。",
    },
    "ラビットズ": {
        "league": "レッドリーグ",
        "last_rank": "2026年 レッドリーグ 2位（Aクラス）",
        "desc": "伝統と実績を誇るレッドリーグの強豪。2026年は2位に入り、王座奪還に向けて若手にも高いレベルが求められる球団。",
    },
    "スターズ": {
        "league": "レッドリーグ",
        "last_rank": "2026年 レッドリーグ 3位（Aクラス）",
        "desc": "破壊力抜群の強力打線と華やかな攻撃野球が持ち味。2026年は3位に入り、打撃陣の層が厚くレギュラー争いは熾烈。",
    },
    "フィッシャーズ": {
        "league": "レッドリーグ",
        "last_rank": "2026年 レッドリーグ 4位（Bクラス）",
        "desc": "機動力と粘り強い守備、猛練習で知られる育成力の高い球団。2026年は4位に終わり、若手の抜擢と底上げでAクラス返り咲きを狙う。",
    },
    "ペンギンズ": {
        "league": "レッドリーグ",
        "last_rank": "2026年 レッドリーグ 5位（Bクラス）",
        "desc": "一発長打を秘めた打線が武器の攻撃型チーム。2026年は5位で投手陣の再建が急務となっており、投手・野手ともに新戦力の台頭が期待されている。",
    },
    "スネークス": {
        "league": "レッドリーグ",
        "last_rank": "2026年 レッドリーグ 6位（最下位）",
        "desc": "投手力を軸に守り勝つ野球を掲げる再建期の球団。2026年は最下位に沈み、得点力不足解消と世代交代へルーキーにも開幕一軍の門戸が開かれている。",
    },
    "サンダーバーズ": {
        "league": "ブルーリーグ",
        "last_rank": "2026年 ブルーリーグ 1位（リーグ優勝・日本一）",
        "desc": "圧倒的な戦力と育成の厚みを誇り、2026年はブルーリーグ優勝と日本一を成し遂げた頂点チーム。一軍・二軍ともに選手層が極めて厚い。",
    },
    "チーターズ": {
        "league": "ブルーリーグ",
        "last_rank": "2026年 ブルーリーグ 2位（Aクラス）",
        "desc": "身体能力の高い選手と強力投手陣を擁し、2026年はブルーリーグ2位に躍進した実力派球団。さらなる上位進出へ新人の突き上げも注目される。",
    },
    "フォクシーズ": {
        "league": "ブルーリーグ",
        "last_rank": "2026年 ブルーリーグ 3位（Aクラス）",
        "desc": "若手主体のフレッシュな編成と大胆な采配で2026年3位・Aクラス入りを果たした勢いある球団。実力次第で新人にも積極的にチャンスが与えられる。",
    },
    "バイソンズ": {
        "league": "ブルーリーグ",
        "last_rank": "2026年 ブルーリーグ 4位（Bクラス）",
        "desc": "高いポテンシャルを誇る若手投手陣が魅力の球団。2026年は4位となり、Aクラス復帰へ向け打線の活性化と投打の噛み合わせがカギを握る。",
    },
    "アルバトロス": {
        "league": "ブルーリーグ",
        "last_rank": "2026年 ブルーリーグ 5位（Bクラス）",
        "desc": "熱い応援と勝負強さ、巧みな投手継投が特徴の球団。2026年は5位に終わり、戦力再整備と新戦力の台頭が求められている。",
    },
    "クロウズ": {
        "league": "ブルーリーグ",
        "last_rank": "2026年 ブルーリーグ 6位（最下位）",
        "desc": "ベテランと中堅のバランスが取れた球団。2026年は6位と苦しんだ分、再建と巻き返しに向けて新戦力にもチャンスが広がっている。",
    },
}

TEAM_NAMES = list(TEAMS_DATA.keys())
PITCHER_ROLES = ["先発", "中継ぎ", "抑え"]
FIELDER_POSITIONS = [
    "捕手",
    "一塁手",
    "二塁手",
    "三塁手",
    "遊撃手",
    "左翼手",
    "中堅手",
    "右翼手",
    "ユーティリティ",
]
TRAJECTORY_OPTIONS = ["低弾道", "中弾道", "高弾道", "ホームランバッター"]


def get_rank_label(val: int) -> str:
    if val >= 90:
        return "S"
    if val >= 80:
        return "A"
    if val >= 70:
        return "B"
    if val >= 60:
        return "C"
    if val >= 50:
        return "D"
    if val >= 40:
        return "E"
    if val >= 20:
        return "F"
    return "G"


def get_rank_color(rank: str) -> str:
    colors = {
        "S": "#d946ef",
        "A": "#ef4444",
        "B": "#f97316",
        "C": "#eab308",
        "D": "#22c55e",
        "E": "#3b82f6",
        "F": "#64748b",
        "G": "#94a3b8",
    }
    return colors.get(rank, "#64748b")


def render_ability_badge(label: str, value_text: str, rank: str = "") -> str:
    rank_html = ""
    if rank:
        col = get_rank_color(rank)
        rank_html = (
            f'<span style="display:inline-block; background-color:{col}; color:#ffffff; '
            f'font-weight:900; font-size:13px; padding:1px 8px; border-radius:6px; margin-right:6px;">'
            f'{html.escape(rank)}</span>'
        )
    return (
        f'<div style="background:#ffffff; border:1px solid #cbd5e1; border-radius:12px; '
        f'padding:8px 12px; margin-bottom:6px; display:flex; justify-content:space-between; align-items:center;">'
        f'<span style="font-size:13px; font-weight:700; color:#334155;">{html.escape(label)}</span>'
        f'<span>{rank_html}<strong style="font-size:15px; color:#0f172a;">{html.escape(value_text)}</strong></span>'
        f'</div>'
    )


def init_creator_state():
    if "creator_initialized" in st.session_state:
        return
    st.session_state.creator_initialized = True
    st.session_state.create_step = 1  # 1: 基本情報, 2: 能力設定, 3: 作成完了確認
    st.session_state.player_data = {
        "name": "",
        "num": "",
        "team": TEAM_NAMES[0],
        "bio": "",
        "player_type": "投手",
        # 投手能力
        "pitcher_role": "先発",
        "velocity": 145,
        "control": 50,
        "stamina": 50,
        "breaking_balls": [
            {"name": "スライダー", "movement": 3, "sharpness": 50, "change_of_pace": 50}
        ],
        # 野手能力
        "fielder_pos": "遊撃手",
        "trajectory": "中弾道",
        "meet": 50,
        "power": 50,
        "speed": 50,
        "defense": 50,
    }


st.set_page_config(page_title="選手作成", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
header[data-testid="stHeader"], footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"] {
    display: none !important;
}
.stApp {
    background-color: #eef2f9;
    color: #1e293b;
}
.block-container {
    max-width: 820px !important;
    margin: 0 auto !important;
    padding-top: 1rem !important;
    padding-bottom: 3rem !important;
    padding-left: 0.9rem !important;
    padding-right: 0.9rem !important;
}
label, .stTextInput label, .stSelectbox label, .stTextArea label, .stSlider label, .stRadio label {
    color: #1e293b !important;
    font-weight: 700 !important;
    font-size: 14px !important;
}
input, textarea, [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
    background-color: #ffffff !important;
    color: #1e293b !important;
    border-color: #cbd5e1 !important;
    border-radius: 12px !important;
    font-size: 15px !important;
}
.stButton > button {
    min-height: 44px !important;
    font-size: 14px !important;
    font-weight: 700 !important;
    border-radius: 12px !important;
    background-color: #ffffff !important;
    color: #1e293b !important;
    border: 1px solid #cbd5e1 !important;
}
.stButton > button:hover {
    background-color: #e8efff !important;
    border-color: #6382f5 !important;
    color: #1d4ed8 !important;
}
.stButton > button[kind="primary"] {
    background-color: #2563eb !important;
    color: #ffffff !important;
    border: 1px solid #1d4ed8 !important;
}
.stButton > button[kind="primary"]:hover {
    background-color: #1d4ed8 !important;
    color: #ffffff !important;
}
.header-card {
    background-color: #ffffff;
    border: 1px solid #dce3f0;
    border-radius: 16px;
    padding: 14px 18px;
    margin-bottom: 14px;
    box-shadow: 0 2px 8px rgba(30, 41, 59, 0.05);
}
.header-title {
    font-size: 18px;
    font-weight: 800;
    color: #0f172a;
}
.header-sub {
    font-size: 12.5px;
    color: #64748b;
    margin-top: 3px;
}
.section-card {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 16px;
    padding: 16px 18px;
    margin-bottom: 12px;
    box-shadow: 0 1px 4px rgba(30, 41, 59, 0.04);
}
.rank-info-box {
    background-color: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #2563eb;
    border-radius: 12px;
    padding: 10px 14px;
    margin-top: 8px;
    margin-bottom: 12px;
}
.rank-info-label {
    font-size: 11px;
    font-weight: 700;
    color: #64748b;
}
.rank-info-value {
    font-size: 14.5px;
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
.step-pill {
    display: inline-block;
    background-color: #dbeafe;
    color: #1d4ed8;
    font-size: 12px;
    font-weight: 800;
    padding: 3px 10px;
    border-radius: 999px;
    margin-bottom: 6px;
}
</style>
""", unsafe_allow_html=True)

init_creator_state()
pdata = st.session_state.player_data
step = st.session_state.create_step

st.markdown("""
<div class="header-card">
    <div class="header-title">PRO BASEBALL ROOKIE CREATOR</div>
    <div class="header-sub">2027年シーズン 新規選手作成</div>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# STEP 1: 基本情報入力（名前・背番号・所属球団・詳細な経歴・投手/野手選択）
# ---------------------------------------------------------
if step == 1:
    st.markdown('<span class="step-pill">STEP 1 / 2 基本プロフィール</span>', unsafe_allow_html=True)

    c1, c2 = st.columns([2, 1])
    with c1:
        name_val = st.text_input("名前", value=pdata.get("name", ""), placeholder="例：山田 太郎")
    with c2:
        num_val = st.text_input("背番号", value=pdata.get("num", ""), placeholder="例：18")

    saved_team = pdata.get("team", TEAM_NAMES[0])
    if saved_team == "ラビッツ":
        saved_team = "ラビットズ"
    team_idx = TEAM_NAMES.index(saved_team) if saved_team in TEAM_NAMES else 0
    team_val = st.selectbox(
        "所属球団（12球団から選択）",
        TEAM_NAMES,
        index=team_idx,
        format_func=lambda t: f"{t}（{TEAMS_DATA[t]['league']}）",
    )
    team_info = TEAMS_DATA[team_val]
    st.markdown(f"""
    <div class="rank-info-box">
        <div class="rank-info-label">昨年の順位（2026年シーズン基準）</div>
        <div class="rank-info-value">{html.escape(team_info['last_rank'])}</div>
        <div class="rank-info-desc">{html.escape(team_info['desc'])}</div>
    </div>
    """, unsafe_allow_html=True)

    bio_val = st.text_area(
        "詳細な経歴",
        value=pdata.get("bio", ""),
        placeholder="例：甲子園優勝投手。最速152キロの直球とスライダーを武器にドラフト1位で入団。",
        height=120,
    )

    saved_type = pdata.get("player_type", "投手")
    type_idx = 0 if saved_type == "投手" else 1
    player_type_val = st.radio(
        "選手区分（次のページで専用能力を設定します）",
        ["投手", "野手"],
        index=type_idx,
        horizontal=True,
    )

    if st.button("次へ（能力設定ページへ進む）", type="primary", use_container_width=True):
        pdata["name"] = name_val.strip() or "新人選手"
        pdata["num"] = num_val.strip()
        pdata["team"] = team_val
        pdata["bio"] = bio_val.strip()
        pdata["player_type"] = player_type_val
        st.session_state.create_step = 2
        st.rerun()

# ---------------------------------------------------------
# STEP 2-A: 投手能力設定ページ
# ---------------------------------------------------------
elif step == 2 and pdata["player_type"] == "投手":
    num_disp = f" #{pdata['num']}" if pdata["num"] else ""
    st.markdown(
        f'<span class="step-pill">STEP 2 / 2 投手能力設定（{html.escape(pdata["name"] + num_disp)} ／ {html.escape(pdata["team"])}）</span>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-card"><strong>起用法・役割</strong></div>', unsafe_allow_html=True)
    saved_role = pdata.get("pitcher_role", "先発")
    role_idx = PITCHER_ROLES.index(saved_role) if saved_role in PITCHER_ROLES else 0
    role_val = st.radio("役割", PITCHER_ROLES, index=role_idx, horizontal=True)

    st.markdown('<div class="section-card"><strong>基本投手能力</strong></div>', unsafe_allow_html=True)
    vel_val = st.slider("球速 (km/h)", min_value=50, max_value=170, value=int(pdata.get("velocity", 145)))

    c_p1, c_p2 = st.columns(2)
    with c_p1:
        ctrl_val = st.slider("コントロール", min_value=0, max_value=100, value=int(pdata.get("control", 50)))
        st.markdown(render_ability_badge("コントロール", str(ctrl_val), get_rank_label(ctrl_val)), unsafe_allow_html=True)
    with c_p2:
        stam_val = st.slider("スタミナ", min_value=0, max_value=100, value=int(pdata.get("stamina", 50)))
        st.markdown(render_ability_badge("スタミナ", str(stam_val), get_rank_label(stam_val)), unsafe_allow_html=True)

    st.markdown('<div class="section-card"><strong>変化球（最大10球種まで設定可能）</strong></div>', unsafe_allow_html=True)
    balls = pdata.get("breaking_balls", [])
    updated_balls = []
    delete_idx = None

    for idx, ball in enumerate(balls):
        with st.container():
            st.markdown(f"**変化球 {idx + 1}**")
            c_b1, c_b2 = st.columns([3, 1])
            with c_b1:
                b_name = st.text_input(
                    "球種名",
                    value=ball.get("name", ""),
                    placeholder="例：スライダー、フォーク、チェンジアップ",
                    key=f"bb_name_{idx}",
                )
            with c_b2:
                st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                if st.button("削除", key=f"bb_del_{idx}", use_container_width=True):
                    delete_idx = idx

            b_move = st.slider(
                "変化量",
                min_value=1,
                max_value=7,
                value=int(ball.get("movement", 3)),
                key=f"bb_move_{idx}",
            )

            c_s1, c_s2 = st.columns(2)
            with c_s1:
                b_sharp = st.slider(
                    "キレ",
                    min_value=0,
                    max_value=100,
                    value=int(ball.get("sharpness", 50)),
                    key=f"bb_sharp_{idx}",
                )
            with c_s2:
                b_pace = st.slider(
                    "緩急",
                    min_value=0,
                    max_value=100,
                    value=int(ball.get("change_of_pace", 50)),
                    key=f"bb_pace_{idx}",
                )
            updated_balls.append({
                "name": b_name,
                "movement": b_move,
                "sharpness": b_sharp,
                "change_of_pace": b_pace,
            })
            st.divider()

    if delete_idx is not None:
        updated_balls.pop(delete_idx)
        pdata["pitcher_role"] = role_val
        pdata["velocity"] = vel_val
        pdata["control"] = ctrl_val
        pdata["stamina"] = stam_val
        pdata["breaking_balls"] = updated_balls
        st.rerun()

    if len(updated_balls) < 10:
        if st.button(f"＋ 変化球を追加する（現在 {len(updated_balls)} / 10 球種）", use_container_width=True):
            updated_balls.append({"name": "", "movement": 3, "sharpness": 50, "change_of_pace": 50})
            pdata["pitcher_role"] = role_val
            pdata["velocity"] = vel_val
            pdata["control"] = ctrl_val
            pdata["stamina"] = stam_val
            pdata["breaking_balls"] = updated_balls
            st.rerun()
    else:
        st.caption("変化球は上限の10球種に達しています。")

    c_nav1, c_nav2 = st.columns(2)
    with c_nav1:
        if st.button("◀ 基本情報へ戻る", use_container_width=True):
            pdata["pitcher_role"] = role_val
            pdata["velocity"] = vel_val
            pdata["control"] = ctrl_val
            pdata["stamina"] = stam_val
            pdata["breaking_balls"] = updated_balls
            st.session_state.create_step = 1
            st.rerun()
    with c_nav2:
        if st.button("この能力で選手を作成する", type="primary", use_container_width=True):
            cleaned_balls = [
                {
                    "name": b["name"].strip() or f"変化球{i+1}",
                    "movement": int(b.get("movement", 3)),
                    "sharpness": int(b["sharpness"]),
                    "change_of_pace": int(b["change_of_pace"]),
                }
                for i, b in enumerate(updated_balls)
                if b["name"].strip() or len(updated_balls) == 1
            ]
            pdata["pitcher_role"] = role_val
            pdata["velocity"] = vel_val
            pdata["control"] = ctrl_val
            pdata["stamina"] = stam_val
            pdata["breaking_balls"] = cleaned_balls
            st.session_state.create_step = 3
            st.rerun()

# ---------------------------------------------------------
# STEP 2-B: 野手能力設定ページ
# ---------------------------------------------------------
elif step == 2 and pdata["player_type"] == "野手":
    num_disp = f" #{pdata['num']}" if pdata["num"] else ""
    st.markdown(
        f'<span class="step-pill">STEP 2 / 2 野手能力設定（{html.escape(pdata["name"] + num_disp)} ／ {html.escape(pdata["team"])}）</span>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="section-card"><strong>守備位置・弾道</strong></div>', unsafe_allow_html=True)
    c_f1, c_f2 = st.columns(2)
    with c_f1:
        saved_pos = pdata.get("fielder_pos", "遊撃手")
        pos_idx = FIELDER_POSITIONS.index(saved_pos) if saved_pos in FIELDER_POSITIONS else 0
        fielder_pos_val = st.selectbox("守備位置", FIELDER_POSITIONS, index=pos_idx)
    with c_f2:
        saved_traj = pdata.get("trajectory", "中弾道")
        traj_idx = TRAJECTORY_OPTIONS.index(saved_traj) if saved_traj in TRAJECTORY_OPTIONS else 1
        traj_val = st.selectbox("弾道", TRAJECTORY_OPTIONS, index=traj_idx)

    st.markdown('<div class="section-card"><strong>野手基本能力</strong></div>', unsafe_allow_html=True)
    meet_val = st.slider("ミート", min_value=0, max_value=100, value=int(pdata.get("meet", 50)))
    power_val = st.slider("パワー", min_value=0, max_value=100, value=int(pdata.get("power", 50)))
    speed_val = st.slider("走力", min_value=0, max_value=100, value=int(pdata.get("speed", 50)))
    defense_val = st.slider("守備力", min_value=0, max_value=100, value=int(pdata.get("defense", 50)))

    c_r1, c_r2 = st.columns(2)
    with c_r1:
        st.markdown(render_ability_badge("ミート", str(meet_val), get_rank_label(meet_val)), unsafe_allow_html=True)
        st.markdown(render_ability_badge("走力", str(speed_val), get_rank_label(speed_val)), unsafe_allow_html=True)
    with c_r2:
        st.markdown(render_ability_badge("パワー", str(power_val), get_rank_label(power_val)), unsafe_allow_html=True)
        st.markdown(render_ability_badge("守備力", str(defense_val), get_rank_label(defense_val)), unsafe_allow_html=True)

    c_nav1, c_nav2 = st.columns(2)
    with c_nav1:
        if st.button("◀ 基本情報へ戻る", use_container_width=True):
            pdata["fielder_pos"] = fielder_pos_val
            pdata["trajectory"] = traj_val
            pdata["meet"] = meet_val
            pdata["power"] = power_val
            pdata["speed"] = speed_val
            pdata["defense"] = defense_val
            st.session_state.create_step = 1
            st.rerun()
    with c_nav2:
        if st.button("この能力で選手を作成する", type="primary", use_container_width=True):
            pdata["fielder_pos"] = fielder_pos_val
            pdata["trajectory"] = traj_val
            pdata["meet"] = meet_val
            pdata["power"] = power_val
            pdata["speed"] = speed_val
            pdata["defense"] = defense_val
            st.session_state.create_step = 3
            st.rerun()

# ---------------------------------------------------------
# STEP 3: 作成完了データ確認画面
# ---------------------------------------------------------
elif step == 3:
    num_disp = f" #{pdata['num']}" if pdata["num"] else ""
    st.markdown('<span class="step-pill">選手作成完了</span>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="section-card">
        <div style="font-size:18px; font-weight:800; color:#0f172a;">{html.escape(pdata['name'] + num_disp)}</div>
        <div style="font-size:13px; color:#475569; margin-top:4px;">
            所属：{html.escape(pdata['team'])}（{html.escape(TEAMS_DATA[pdata['team']]['last_rank'])}） ／ 区分：{html.escape(pdata['player_type'])}
        </div>
        <div style="font-size:13px; color:#334155; margin-top:8px; white-space:pre-line;">{html.escape(pdata['bio'] or '経歴未記入')}</div>
    </div>
    """, unsafe_allow_html=True)

    if pdata["player_type"] == "投手":
        st.markdown(render_ability_badge("役割", pdata["pitcher_role"]), unsafe_allow_html=True)
        st.markdown(render_ability_badge("球速", f"{pdata['velocity']} km/h"), unsafe_allow_html=True)
        st.markdown(render_ability_badge("コントロール", str(pdata["control"]), get_rank_label(pdata["control"])), unsafe_allow_html=True)
        st.markdown(render_ability_badge("スタミナ", str(pdata["stamina"]), get_rank_label(pdata["stamina"])), unsafe_allow_html=True)
        if pdata["breaking_balls"]:
            st.markdown('<div class="section-card"><strong>習得変化球</strong></div>', unsafe_allow_html=True)
            for b in pdata["breaking_balls"]:
                st.markdown(
                    render_ability_badge(
                        b["name"],
                        f"変化量 {b.get('movement', 3)} / キレ {b['sharpness']} / 緩急 {b['change_of_pace']}",
                    ),
                    unsafe_allow_html=True,
                )
    else:
        st.markdown(render_ability_badge("守備位置", pdata["fielder_pos"]), unsafe_allow_html=True)
        st.markdown(render_ability_badge("弾道", pdata["trajectory"]), unsafe_allow_html=True)
        st.markdown(render_ability_badge("ミート", str(pdata["meet"]), get_rank_label(pdata["meet"])), unsafe_allow_html=True)
        st.markdown(render_ability_badge("パワー", str(pdata["power"]), get_rank_label(pdata["power"])), unsafe_allow_html=True)
        st.markdown(render_ability_badge("走力", str(pdata["speed"]), get_rank_label(pdata["speed"])), unsafe_allow_html=True)
        st.markdown(render_ability_badge("守備力", str(pdata["defense"]), get_rank_label(pdata["defense"])), unsafe_allow_html=True)

    # 内部ルール保持（画面非表示・AIプロンプト連携用データ構造）
    internal_rules = {
        "pitcher_rules": {
            "velocity": "速いほど奪三振数が増える",
            "control": "高いほど失点が減る",
            "stamina": "高いほど長いイニングを投げられる（ただし役割が中継ぎ・抑えの場合はスタミナが高くても1イニングのみ登板）",
            "movement": "変化量（1〜7）が高いほど奪三振が増える",
            "sharpness": "高いほど奪三振数が増える",
            "change_of_pace": "高いほど失点が減る",
            "max_innings": 1 if pdata["pitcher_role"] in ("中継ぎ", "抑え") else None,
        },
        "fielder_rules": {
            "trajectory": "低弾道＜中弾道＜高弾道＜ホームランバッターの順で本塁打が増える",
            "meet": "高いほど打率が高くなる",
            "power": "高いほど本塁打が増える",
            "speed": "高いほど盗塁が増える",
            "defense": "高いほどタイトルでゴールデングラブ賞を受賞しやすくなる",
            "utility_exemption": pdata["fielder_pos"] == "ユーティリティ",
        },
    }
    st.session_state.player_internal_rules = internal_rules

    if st.button("能力設定を修正する", use_container_width=True):
        st.session_state.create_step = 2
        st.rerun()
