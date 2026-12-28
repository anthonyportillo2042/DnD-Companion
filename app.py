import base64
import io
import json
import streamlit as st
from PIL import Image
from streamlit_cropper import st_cropper

from database.db import (
    initialize_database,
    create_character,
    get_characters,
    get_character,
    update_character,
    delete_character,
    calculate_modifier,
    calculate_proficiency_bonus,
    create_spell,
    update_spell,
    spell_exists,
    get_spells,
    get_character_spells,
    add_spell_to_character,
    update_spell_prepared,
    remove_spell_from_character,
    delete_spell,
    get_default_spell_slots,
    get_character_spell_slots,
    set_character_spell_slots,
    update_used_spell_slots,
    reset_spell_slots,
    get_spellcasting_ability,
    update_combat_hp,
    update_death_saves,
    update_conditions,
    take_long_rest,
    take_short_rest,
    update_character_portrait
)

SKILLS = {
    "Acrobatics": "dexterity",
    "Animal Handling": "wisdom",
    "Arcana": "intelligence",
    "Athletics": "strength",
    "Deception": "charisma",
    "History": "intelligence",
    "Insight": "wisdom",
    "Intimidation": "charisma",
    "Investigation": "intelligence",
    "Medicine": "wisdom",
    "Nature": "intelligence",
    "Perception": "wisdom",
    "Performance": "charisma",
    "Persuasion": "charisma",
    "Religion": "intelligence",
    "Sleight of Hand": "dexterity",
    "Stealth": "dexterity",
    "Survival": "wisdom",
}

ABILITIES = {
    "strength": "STR",
    "dexterity": "DEX",
    "constitution": "CON",
    "intelligence": "INT",
    "wisdom": "WIS",
    "charisma": "CHA",
}

ABILITY_FULL_NAMES = {
    "strength": "Strength",
    "dexterity": "Dexterity",
    "constitution": "Constitution",
    "intelligence": "Intelligence",
    "wisdom": "Wisdom",
    "charisma": "Charisma",
}

CLASSES = [
    "Barbarian", "Bard", "Cleric", "Druid",
    "Fighter", "Monk", "Paladin", "Ranger",
    "Rogue", "Sorcerer", "Warlock", "Wizard",
]

SPECIES_LIST = [
    "Dragonborn", "Dwarf", "Elf", "Gnome",
    "Goliath", "Halfling", "Human", "Orc",
    "Tiefling", "Other",
]

CONDITIONS = [
    "Blinded", "Charmed", "Concentration", "Deafened",
    "Exhaustion", "Frightened", "Grappled", "Incapacitated",
    "Invisible", "Paralyzed", "Petrified", "Poisoned",
    "Prone", "Restrained", "Stunned", "Unconscious",
]

SPELL_SCHOOLS = [
    "Abjuration", "Conjuration", "Divination",
    "Enchantment", "Evocation", "Illusion",
    "Necromancy", "Transmutation",
]

SPELL_RULESETS = ["2024", "2014", "Both", "Homebrew"]
SPELL_SOURCES = ["Official", "Homebrew"]


def signed(val):
    return f"+{val}" if val >= 0 else str(val)
@st.dialog("Update Character Portrait", width="large")
def open_portrait_dialog(char_id, current_portrait):
    uploaded = st.file_uploader(
        "Upload JPEG, PNG, or WEBP",
        type=["png", "jpg", "jpeg", "webp"],
        key=f"portrait_up_{char_id}",
    )

    if uploaded is not None:
        img = Image.open(uploaded)

        st.caption("Drag the box or corners to crop your portrait into a square:")
        crop_col, prev_col = st.columns([2, 1], vertical_alignment="center")

        with crop_col:
            cropped_img = st_cropper(
                img,
                realtime_update=True,
                box_color="#7a1f1f",
                aspect_ratio=(1, 1),
                key=f"cropper_{char_id}",
            )

        with prev_col:
            st.caption("Square Preview")
            st.image(cropped_img, width=160)

            if st.button(
                "Save Cropped Portrait",
                key=f"save_port_{char_id}",
                type="primary",
                use_container_width=True,
            ):
                final_img = cropped_img.copy()
                final_img.thumbnail((400, 400))
                buf = io.BytesIO()
                final_img.save(buf, format="PNG")
                b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
                update_character_portrait(char_id, f"data:image/png;base64,{b64}")
                st.session_state["success_message"] = "Character portrait updated!"
                st.rerun()

    if current_portrait:
        st.divider()
        if st.button(
            "Remove Current Portrait",
            key=f"rem_port_{char_id}",
            use_container_width=True,
        ):
            update_character_portrait(char_id, None)
            st.session_state["success_message"] = "Portrait removed."
            st.rerun()

# -------------------------
# PAGE CONFIG & COMPACT CSS
# -------------------------
st.set_page_config(
    page_title="D&D Companion",
    page_icon="🐉",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&display=swap');

        /* Aged parchment page background with dark vignette */
        .stApp {
            background:
                radial-gradient(ellipse at center, #f0dfb9 0%, #e1c693 62%, #b68c56 100%) !important;
            background-attachment: fixed !important;
        }

        /* Make Streamlit's top bar blend into the parchment */
        [data-testid="stHeader"] {
            background: transparent !important;
        }

        /* Sidebar styled like darker weathered parchment */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #d7bc8c 0%, #c6a26c 100%) !important;
            border-right: 2px solid #3a2314 !important;
        }

        /* Main parchment sheet frame: double-line border + 4 ornate SVG corners */
        .block-container {
            width: calc(100% - 2.5rem) !important;
            max-width: 1450px !important;
            margin: 3.4rem auto 1.25rem auto !important;
            padding: 1.6rem 1.8rem 1.5rem 1.8rem !important;
            border: 2px solid #2b180c !important;
            outline: 2px solid #2b180c !important;
            outline-offset: 5px !important;
            background-color: rgba(246, 232, 200, 0.42) !important;
            background-image:
                url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 60'%3E%3Cg fill='none' stroke='%232b180c' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M6,6 L52,6 M6,6 L6,52 M10,10 C24,10 30,16 28,24 C26,29 20,28 21,23 C22,19 28,20 30,14 M10,10 C10,24 16,30 24,28 C29,26 28,20 23,21'/%3E%3Ccircle cx='14' cy='14' r='2' fill='%232b180c'/%3E%3C/g%3E%3C/svg%3E"),
                url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 60'%3E%3Cg transform='translate(60,0) scale(-1,1)' fill='none' stroke='%232b180c' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M6,6 L52,6 M6,6 L6,52 M10,10 C24,10 30,16 28,24 C26,29 20,28 21,23 C22,19 28,20 30,14 M10,10 C10,24 16,30 24,28 C29,26 28,20 23,21'/%3E%3Ccircle cx='14' cy='14' r='2' fill='%232b180c'/%3E%3C/g%3E%3C/svg%3E"),
                url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 60'%3E%3Cg transform='translate(0,60) scale(1,-1)' fill='none' stroke='%232b180c' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M6,6 L52,6 M6,6 L6,52 M10,10 C24,10 30,16 28,24 C26,29 20,28 21,23 C22,19 28,20 30,14 M10,10 C10,24 16,30 24,28 C29,26 28,20 23,21'/%3E%3Ccircle cx='14' cy='14' r='2' fill='%232b180c'/%3E%3C/g%3E%3C/svg%3E"),
                url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 60 60'%3E%3Cg transform='translate(60,60) scale(-1,-1)' fill='none' stroke='%232b180c' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M6,6 L52,6 M6,6 L6,52 M10,10 C24,10 30,16 28,24 C26,29 20,28 21,23 C22,19 28,20 30,14 M10,10 C10,24 16,30 24,28 C29,26 28,20 23,21'/%3E%3Ccircle cx='14' cy='14' r='2' fill='%232b180c'/%3E%3C/g%3E%3C/svg%3E") !important;
            background-position: top left, top right, bottom left, bottom right !important;
            background-repeat: no-repeat !important;
            background-size: 52px 52px !important;
        }
        /* Prevent button text from cutting off with "..." */
        .stButton > button {
            padding: 0.25rem 0.45rem !important;
            font-size: 0.85rem !important;
            white-space: nowrap !important;
        }
        [data-testid="stMetricLabel"] p {
            white-space: nowrap !important;
            overflow: visible !important;
        }

        /* Fantasy serif headings */
        h1, h2, h3 {
            font-family: 'Cinzel', Georgia, serif !important;
            color: #2b180c !important;
            margin-top: 0 !important;
            margin-bottom: 0.25rem !important;
            padding-top: 0 !important;
        }

        /* Bordered inner cards styled as translucent ink-outlined boxes */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: rgba(255, 248, 230, 0.45) !important;
            border: 1.5px solid #4a2e1b !important;
            border-radius: 6px !important;
        }

        /* Tighten vertical gaps */
        [data-testid="stVerticalBlock"] {
            gap: 0.45rem !important;
        }

        /* Compact metrics */
        [data-testid="stMetric"] {
            padding: 0.25rem 0.4rem !important;
        }
        [data-testid="stMetricLabel"] {
            font-size: 0.78rem !important;
            color: #4a2e1b !important;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.35rem !important;
            color: #24160c !important;
        }
        [data-testid="stMetricDelta"] {
            font-size: 0.75rem !important;
        }

        hr {
            margin: 0.4rem 0 !important;
            border-color: rgba(74, 46, 27, 0.35) !important;
        }

        /* Compact skill/save rows */
        .sheet-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 2px 6px;
            border-bottom: 1px solid rgba(74, 46, 27, 0.22);
            font-size: 0.88rem;
            line-height: 1.45;
            color: #24160c;
        }
        .sheet-row:last-child {
            border-bottom: none;
        }
        .sheet-badge {
            font-weight: 700;
            font-family: monospace;
            font-size: 0.92rem;
            color: #2b180c;
        }
        .sheet-sub {
            opacity: 0.65;
            font-size: 0.74rem;
            margin-left: 4px;
        }

        /* Ability score boxes */
        .ability-card {
            text-align: center;
            border: 1.5px solid #4a2e1b;
            background: rgba(255, 250, 236, 0.55);
            border-radius: 6px;
            padding: 6px 4px;
            margin-bottom: 4px;
            color: #24160c;
        }
        .ability-label {
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            color: #5c3820;
        }
        .ability-mod {
            font-size: 1.35rem;
            font-weight: 800;
            line-height: 1.15;
            color: #24160c;
        }
        .ability-score {
            font-size: 0.78rem;
            opacity: 0.75;
        }
    /* Square parchment-outlined character portrait */
        .portrait-wrap {
            display: flex;
            align-items: center;
            gap: 14px;
        }
        .portrait-frame {
            width: 82px;
            height: 82px;
            min-width: 82px;
            border: 2px solid #2b180c;
            outline: 1.5px solid #2b180c;
            outline-offset: 3px;
            border-radius: 4px;
            overflow: hidden;
            background: rgba(255, 248, 230, 0.55);
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 3px;
        }
        .portrait-frame img {
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: block;
        }
        .portrait-placeholder {
            font-family: 'Cinzel', Georgia, serif;
            font-size: 1.75rem;
            font-weight: 700;
            color: rgba(74, 46, 27, 0.5);
        }
        .char-title {
            font-family: 'Cinzel', Georgia, serif;
            font-size: 1.45rem;
            font-weight: 700;
            color: #2b180c;
            line-height: 1.15;
            margin: 0;
        }
        .char-subtitle {
            font-size: 0.85rem;
            color: #5c3820;
            margin-top: 3px;
        }
    </style>
""", unsafe_allow_html=True)

initialize_database()

if "success_message" in st.session_state:
    st.toast(st.session_state["success_message"], icon="✅")
    del st.session_state["success_message"]

# -------------------------
# SIDEBAR (BRANDING, CHARACTER PICKER, NAV)
# -------------------------
st.sidebar.markdown("## 🐉 D&D Companion")

characters = get_characters()

selected_id = None
character = None

if characters:
    character_options = {
        c["id"]: f'{c["name"]} (Lvl {c["level"]} {c["character_class"]})'
        for c in characters
    }
    selected_id = st.sidebar.selectbox(
        "Active Character",
        options=list(character_options.keys()),
        format_func=lambda cid: character_options[cid],
        key="active_character_id",
    )
    character = get_character(selected_id)

page = st.sidebar.radio(
    "Pages",
    ["Character Sheet", "Spellbook", "Spell Library", "Manage Characters"],
)

# -------------------------
# PAGE 1: CHARACTER SHEET (COMPACT 1-SCREEN LAYOUT)
# -------------------------
if page == "Character Sheet":

    if not character:
        st.info("No characters yet. Open **Manage Characters** in the sidebar to create one.")
    else:
        ability_scores = {ab: character[ab] for ab in ABILITIES}
        pb = calculate_proficiency_bonus(character["level"])
        save_profs = json.loads(character["saving_throw_proficiencies"])
        skill_profs = json.loads(character["skill_proficiencies"])
        active_conditions = json.loads(character["conditions"])
        temp_hp = character["temp_hp"]

        wis_mod = calculate_modifier(ability_scores["wisdom"])
        passive_perc = 10 + wis_mod + (pb if "Perception" in skill_profs else 0)
        spell_ability = get_spellcasting_ability(character["character_class"])

        # --- TOP HEADER STRIP ---
        with st.container(border=True):
            portrait_data = character["portrait"]
            initial = character["name"][0].upper() if character["name"] else "?"
            btn_key = f"portrait_btn_{selected_id}"

            if portrait_data:
                bg_css = (
                    f'background-image: url("{portrait_data}") !important; '
                    'background-size: cover !important; '
                    'background-position: center !important;'
                )
                btn_label = "\u200b"
            else:
                bg_css = "background: rgba(255, 248, 230, 0.55) !important;"
                btn_label = initial

            st.markdown(f"""
                <style>
                    .st-key-{btn_key} button {{
                        width: 144px !important;
                        height: 144px !important;
                        min-height: 144px !important;
                        padding: 0 !important;
                        margin: 4px !important;
                        border: 2px solid #2b180c !important;
                        outline: 1.5px solid #2b180c !important;
                        outline-offset: 3px !important;
                        border-radius: 4px !important;
                        position: relative !important;
                        overflow: hidden !important;
                        display: flex !important;
                        align-items: center !important;
                        justify-content: center !important;
                        {bg_css}
                    }}
                    .st-key-{btn_key} button p {{
                        font-family: 'Cinzel', Georgia, serif !important;
                        font-size: 3.5rem !important;
                        font-weight: 700 !important;
                        color: rgba(74, 46, 27, 0.65) !important;
                        margin: 0 !important;
                        line-height: 1 !important;
                    }}
                    .st-key-{btn_key} button::after {{
                        content: "Change Image";
                        position: absolute;
                        inset: 0;
                        background: rgba(43, 24, 12, 0.78);
                        color: #f6e8c8;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        text-align: center;
                        font-family: Georgia, serif;
                        font-size: 0.95rem;
                        font-weight: 700;
                        white-space: normal;
                        opacity: 0;
                        transition: opacity 0.16s ease;
                    }}
                    .st-key-{btn_key} button:hover::after,
                    .st-key-{btn_key} button:active::after {{
                        opacity: 1;
                    }}
                </style>
            """, unsafe_allow_html=True)

            h_left, h_right = st.columns([1.65, 2.35], vertical_alignment="center")

            with h_left:
                p_col, info_col = st.columns([0.58, 1], vertical_alignment="center")

                with p_col:
                    if st.button(btn_label, key=btn_key):
                        open_portrait_dialog(selected_id, portrait_data)

                with info_col:
                    st.markdown(
                        f'<div class="char-title" style="font-size: 1.8rem;">{character["name"]}</div>'
                        f'<div class="char-subtitle" style="font-size: 0.95rem;">'
                        f'Level {character["level"]} {character["species"]} {character["character_class"]}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

            with h_right:
                m_cols = st.columns(6 if spell_ability else 5)
                m_cols[0].metric("AC", character["armor_class"])
                m_cols[1].metric("Initiative", signed(character["initiative"]))
                m_cols[2].metric("Speed", f'{character["speed"]} ft')
                m_cols[3].metric("Prof. Bonus", f"+{pb}")
                m_cols[4].metric("Pass. Perc.", passive_perc)

                if spell_ability:
                    sp_mod = calculate_modifier(ability_scores[spell_ability])
                    m_cols[5].metric(
                        "DC / Atk",
                        f"{8 + pb + sp_mod} / {signed(pb + sp_mod)}",
                    )
        # --- MAIN 3-COLUMN SHEET ---
        col_left, col_mid, col_right = st.columns([1.05, 1.4, 1.25])

        # LEFT COLUMN: Ability Scores (2x3) + Saving Throws
        with col_left:
            with st.container(border=True):
                st.markdown("**Ability Scores**")
                ab_keys = list(ABILITIES.keys())
                for row_start in (0, 3):
                    row_cols = st.columns(3)
                    for i in range(3):
                        ab = ab_keys[row_start + i]
                        score = ability_scores[ab]
                        mod = calculate_modifier(score)
                        with row_cols[i]:
                            st.markdown(
                                f"""
                                <div class="ability-card">
                                    <div class="ability-label">{ABILITIES[ab]}</div>
                                    <div class="ability-mod">{signed(mod)}</div>
                                    <div class="ability-score">{score}</div>
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

            with st.container(border=True):
                st.markdown("**Saving Throws** *(★ = Proficient)*")
                save_html = ""
                for ab, full_label in ABILITY_FULL_NAMES.items():
                    mod = calculate_modifier(ability_scores[ab])
                    is_prof = ab in save_profs
                    if is_prof:
                        mod += pb
                    star = "★ " if is_prof else "· "
                    save_html += (
                        f'<div class="sheet-row">'
                        f'<span>{star}{full_label}</span>'
                        f'<span class="sheet-badge">{signed(mod)}</span>'
                        f'</div>'
                    )
                st.markdown(save_html, unsafe_allow_html=True)

        # MIDDLE COLUMN: All 18 Skills in 2 compact sub-columns (9 per side)
        with col_mid:
            with st.container(border=True):
                st.markdown("**Skills** *(★ = Proficient)*")
                skill_items = list(SKILLS.items())
                sk_col1, sk_col2 = st.columns(2)

                for col_idx, chunk in enumerate((skill_items[:9], skill_items[9:])):
                    html = ""
                    for skill_name, ab in chunk:
                        mod = calculate_modifier(ability_scores[ab])
                        is_prof = skill_name in skill_profs
                        if is_prof:
                            mod += pb
                        star = "★ " if is_prof else "· "
                        html += (
                            f'<div class="sheet-row">'
                            f'<span>{star}{skill_name}'
                            f'<span class="sheet-sub">{ABILITIES[ab]}</span></span>'
                            f'<span class="sheet-badge">{signed(mod)}</span>'
                            f'</div>'
                        )
                    with (sk_col1 if col_idx == 0 else sk_col2):
                        st.markdown(html, unsafe_allow_html=True)

        # RIGHT COLUMN: HP, Combat Controls, Death Saves, Conditions, Rest
        with col_right:
            with st.container(border=True):
                hp_top1, hp_top2 = st.columns([1.4, 1])
                with hp_top1:
                    hp_text = f'{character["current_hp"]} / {character["max_hp"]}'
                    if temp_hp > 0:
                        st.metric("Hit Points", hp_text, delta=f"+{temp_hp} Temp HP")
                    else:
                        st.metric("Hit Points", hp_text)
                with hp_top2:
                    if active_conditions:
                        st.warning(" · ".join(active_conditions))

                hp_pct = min(1.0, max(0.0, character["current_hp"] / character["max_hp"]))
                st.progress(hp_pct)

                # Compact Damage / Heal / Temp HP row
                c_dmg, c_heal, c_tmp = st.columns(3)

                with c_dmg:
                    dmg = st.number_input("Dmg", 1, 9999, 1, key=f"dmg_{selected_id}")
                    if st.button("Damage", key=f"btn_dmg_{selected_id}", use_container_width=True):
                        absorbed = min(temp_hp, dmg)
                        new_temp = temp_hp - absorbed
                        new_hp = max(0, character["current_hp"] - (dmg - absorbed))
                        update_combat_hp(selected_id, new_hp, new_temp)
                        st.rerun()

                with c_heal:
                    heal = st.number_input("Heal", 1, 9999, 1, key=f"heal_{selected_id}")
                    if st.button("Heal", key=f"btn_heal_{selected_id}", use_container_width=True):
                        new_hp = min(character["max_hp"], character["current_hp"] + heal)
                        update_combat_hp(selected_id, new_hp, temp_hp)
                        st.rerun()

                with c_tmp:
                    tmp_in = st.number_input("Temp", 0, 9999, temp_hp, key=f"tmp_{selected_id}")
                    if st.button("Set Temp", key=f"btn_tmp_{selected_id}", use_container_width=True):
                        update_combat_hp(selected_id, character["current_hp"], tmp_in)
                        st.rerun()

                # Death Saves (only when at 0 HP)
                if character["current_hp"] == 0:
                    st.error("💀 0 HP — Death Saving Throws")
                    succ = character["death_save_successes"]
                    fail = character["death_save_failures"]

                    ds1, ds2, ds3 = st.columns(3)
                    with ds1:
                        st.caption(f"Pass: {'🟢' * succ}{'⚪' * (3 - succ)}")
                        if st.button("+Pass", key=f"dsp_{selected_id}", disabled=(succ >= 3 or fail >= 3), use_container_width=True):
                            update_death_saves(selected_id, succ + 1, fail)
                            st.rerun()
                    with ds2:
                        st.caption(f"Fail: {'🔴' * fail}{'⚪' * (3 - fail)}")
                        if st.button("+Fail", key=f"dsf_{selected_id}", disabled=(succ >= 3 or fail >= 3), use_container_width=True):
                            update_death_saves(selected_id, succ, fail + 1)
                            st.rerun()
                    with ds3:
                        st.caption("Stabilized!" if succ >= 3 else ("Dead" if fail >= 3 else "Reset"))
                        if st.button("Reset", key=f"dsr_{selected_id}", use_container_width=True):
                            update_death_saves(selected_id, 0, 0)
                            st.rerun()

            # Conditions & Rest Card
            with st.container(border=True):
                st.markdown("**Conditions**")
                sel_conds = st.multiselect(
                    "Conditions",
                    options=CONDITIONS,
                    default=[c for c in active_conditions if c in CONDITIONS],
                    label_visibility="collapsed",
                    key=f"conds_{selected_id}",
                )
                if set(sel_conds) != set(active_conditions):
                    update_conditions(selected_id, sel_conds)
                    st.rerun()

                st.divider()
                r_col1, r_col2, r_col3 = st.columns([0.75, 1.12, 1.13])
                with r_col1:
                    sr_heal = st.number_input("Hit Dice HP", 0, 9999, 0, key=f"srh_{selected_id}")
                with r_col2:
                    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                    if st.button("⛺ Short Rest", key=f"sr_{selected_id}", use_container_width=True):
                        take_short_rest(selected_id, sr_heal)
                        st.session_state["success_message"] = f'{character["name"]} took a Short Rest.'
                        st.rerun()
                with r_col3:
                    st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                    if st.button("🌙 Long Rest", key=f"lr_{selected_id}", use_container_width=True):
                        take_long_rest(selected_id)
                        st.session_state["success_message"] = f'{character["name"]} completed a Long Rest!'
                        st.rerun()

# -------------------------
# PAGE 2: SPELLBOOK (ACTIVE CASTING ONLY)
# -------------------------
elif page == "Spellbook":

    if not character:
        st.info("Create a character in **Manage Characters** first.")
    else:
        spell_ability = get_spellcasting_ability(character["character_class"])
        pb = calculate_proficiency_bonus(character["level"])

        # Top Spellcasting Header
        with st.container(border=True):
            t1, t2, t3, t4, t5 = st.columns([1.6, 0.9, 0.8, 0.9, 1.3])
            with t1:
                st.markdown(f'### {character["name"]}\'s Spellbook')
                st.caption(f'Level {character["level"]} {character["character_class"]}')

            if spell_ability:
                sp_mod = calculate_modifier(character[spell_ability])
                t2.metric("Ability", ABILITY_FULL_NAMES[spell_ability])
                t3.metric("Save DC", 8 + pb + sp_mod)
                t4.metric("Spell Attack", signed(pb + sp_mod))
            else:
                t2.caption("No base spellcasting ability")

            with t5:
                if st.button("🌙 Reset Slots", key=f"sb_lr_{selected_id}", use_container_width=True):
                    reset_spell_slots(selected_id)
                    st.session_state["success_message"] = "All spell slots restored."
                    st.rerun()

        # 2-Column Layout: Left = Slots, Right = Prepared & Known Spells
        slots_col, spells_col = st.columns([1.15, 1.65])

        with slots_col:
            with st.container(border=True):
                st.markdown("**Spell Slots**")
                slots = get_character_spell_slots(selected_id)
                active_levels = [lvl for lvl in range(1, 10) if slots[lvl]["max_slots"] > 0]

                if not active_levels:
                    st.info("No slots set yet. Open **Configure Slots** below.")
                else:
                    for lvl in active_levels:
                        max_s = slots[lvl]["max_slots"]
                        used_s = slots[lvl]["used_slots"]
                        rem = max_s - used_s

                        s1, s2, s3 = st.columns([1.5, 0.95, 0.75])
                        with s1:
                            pips = "🔵" * rem + "⚪" * used_s
                            st.markdown(f"**Lvl {lvl}** ({rem}/{max_s}) {pips}")
                        with s2:
                            if st.button("Cast", key=f"cast_{selected_id}_{lvl}", disabled=(rem <= 0), use_container_width=True):
                                update_used_spell_slots(selected_id, lvl, used_s + 1)
                                st.rerun()
                        with s3:
                            if st.button("+1", key=f"rec_{selected_id}_{lvl}", disabled=(used_s <= 0), use_container_width=True):
                                update_used_spell_slots(selected_id, lvl, used_s - 1)
                                st.rerun()

                with st.expander("⚙️ Configure Spell Slots"):
                    if st.button(
                        f'Auto-Fill (Lvl {character["level"]} {character["character_class"]})',
                        key=f"autofill_{selected_id}",
                        use_container_width=True,
                    ):
                        defaults = get_default_spell_slots(character["character_class"], character["level"])
                        set_character_spell_slots(selected_id, defaults)
                        st.session_state["success_message"] = "Spell slots auto-filled."
                        st.rerun()

                    with st.form(f"manual_slots_{selected_id}"):
                        new_max = {}
                        r1 = st.columns(5)
                        r2 = st.columns(4)
                        for lvl in range(1, 6):
                            with r1[lvl - 1]:
                                new_max[lvl] = st.number_input(f"L{lvl}", 0, 20, slots[lvl]["max_slots"], key=f"ms_{selected_id}_{lvl}")
                        for lvl in range(6, 10):
                            with r2[lvl - 6]:
                                new_max[lvl] = st.number_input(f"L{lvl}", 0, 20, slots[lvl]["max_slots"], key=f"ms_{selected_id}_{lvl}")
                        if st.form_submit_button("Save Slots", use_container_width=True):
                            set_character_spell_slots(selected_id, new_max)
                            st.session_state["success_message"] = "Spell slots saved."
                            st.rerun()

        with spells_col:
            with st.container(border=True):
                character_spells = get_character_spells(selected_id)
                cantrips = [s for s in character_spells if s["level"] == 0]
                prepared_leveled = [s for s in character_spells if s["level"] > 0 and s["prepared"]]

                tab_prep, tab_known = st.tabs([
                    f"Prepared ({len(prepared_leveled)} + {len(cantrips)} Cantrips)",
                    f"All Known ({len(character_spells)})",
                ])

                with tab_prep:
                    if not cantrips and not prepared_leveled:
                        st.info("No prepared spells yet. Prepare them in **All Known** or add spells from **Spell Library**.")
                    else:
                        if cantrips:
                            st.caption("CANTRIPS (ALWAYS READY)")
                            for spell in cantrips:
                                with st.expander(f'{spell["name"]} — Cantrip ({spell["casting_time"]})'):
                                    st.caption(f'{spell["school"]} · {spell["spell_range"]} · {spell["components"]} · {spell["duration"]}')
                                    if spell["damage"] or spell["saving_throw"]:
                                        st.write(f'**Damage:** {spell["damage"] or "—"} | **Save:** {spell["saving_throw"] or "—"}')
                                    st.write(spell["description"])

                        if prepared_leveled:
                            st.caption("PREPARED SPELLS")
                            for spell in prepared_leveled:
                                with st.expander(f'{spell["name"]} — Lvl {spell["level"]} ({spell["casting_time"]})'):
                                    st.caption(f'{spell["school"]} · {spell["spell_range"]} · {spell["components"]} · {spell["duration"]}')
                                    if spell["damage"] or spell["saving_throw"]:
                                        st.write(f'**Damage:** {spell["damage"] or "—"} | **Save:** {spell["saving_throw"] or "—"}')
                                    st.write(spell["description"])
                                    if st.button("Unprepare", key=f"unp_{selected_id}_{spell['id']}"):
                                        update_spell_prepared(selected_id, spell["id"], False)
                                        st.rerun()

                with tab_known:
                    if not character_spells:
                        st.info("No known spells yet. Head to **Spell Library** to add some.")
                    else:
                        for spell in character_spells:
                            lvl_lbl = "Cantrip" if spell["level"] == 0 else f'Lvl {spell["level"]}'
                            badge = "Always Ready" if spell["level"] == 0 else ("⭐ Prepared" if spell["prepared"] else "Known")

                            with st.expander(f'{spell["name"]} — {lvl_lbl} · {badge}'):
                                st.caption(f'{spell["school"]} · {spell["casting_time"]} · {spell["spell_range"]} · {spell["duration"]}')
                                if spell["damage"] or spell["saving_throw"]:
                                    st.write(f'**Damage:** {spell["damage"] or "—"} | **Save:** {spell["saving_throw"] or "—"}')
                                st.write(spell["description"])

                                b1, b2 = st.columns(2)
                                with b1:
                                    if spell["level"] > 0:
                                        lbl = "Unprepare" if spell["prepared"] else "Prepare"
                                        if st.button(lbl, key=f"tp_{selected_id}_{spell['id']}", use_container_width=True):
                                            update_spell_prepared(selected_id, spell["id"], not bool(spell["prepared"]))
                                            st.rerun()
                                with b2:
                                    if st.button("Remove", key=f"rm_{selected_id}_{spell['id']}", use_container_width=True):
                                        remove_spell_from_character(selected_id, spell["id"])
                                        st.rerun()

# -------------------------
# PAGE 3: SPELL LIBRARY (BROWSE, CREATE, EDIT, DELETE)
# -------------------------
elif page == "Spell Library":

    st.markdown("### 📚 Shared Spell Library")
    all_spells = get_spells()

    tab_browse, tab_create, tab_manage = st.tabs([
        f"Browse Library ({len(all_spells)})",
        "Create Custom Spell",
        "Edit / Delete Spells",
    ])

    with tab_browse:
        f1, f2 = st.columns([2, 1])
        with f1:
            search = st.text_input("Search by name", key="lib_search", placeholder="Type a spell name...")
        with f2:
            level_filter = st.selectbox(
                "Level",
                ["All Levels", "Cantrip"] + [f"Level {l}" for l in range(1, 10)],
                key="lib_lvl_filter",
            )

        filtered_spells = [
            s for s in all_spells
            if search.lower() in s["name"].lower()
            and (
                level_filter == "All Levels"
                or (level_filter == "Cantrip" and s["level"] == 0)
                or (level_filter.startswith("Level") and s["level"] == int(level_filter.split()[1]))
            )
        ]

        char_spell_ids = {s["id"] for s in get_character_spells(selected_id)} if selected_id else set()

        if not filtered_spells:
            st.info("No spells match your filter.")
        else:
            for spell in filtered_spells:
                lvl_lbl = "Cantrip" if spell["level"] == 0 else f'Level {spell["level"]}'
                with st.expander(f'{spell["name"]} — {lvl_lbl} ({spell["ruleset"]})'):
                    st.caption(f'{spell["school"]} · {spell["casting_time"]} · {spell["spell_range"]} · {spell["components"]} · {spell["duration"]}')
                    if spell["damage"] or spell["saving_throw"]:
                        st.write(f'**Damage:** {spell["damage"] or "—"} | **Save:** {spell["saving_throw"] or "—"}')
                    st.write(spell["description"])

                    if selected_id:
                        if spell["id"] in char_spell_ids:
                            st.success(f'Already known by {character["name"]}.')
                        else:
                            if st.button(f'Add to {character["name"]}', key=f"lib_add_{selected_id}_{spell['id']}"):
                                add_spell_to_character(selected_id, spell["id"])
                                st.session_state["success_message"] = f'Added {spell["name"]} to {character["name"]}.'
                                st.rerun()

    with tab_create:
        with st.form("create_spell_form"):
            c1, c2, c3 = st.columns(3)
            with c1:
                spell_name = st.text_input("Spell Name")
                spell_level = st.selectbox("Level", list(range(10)), format_func=lambda l: "Cantrip" if l == 0 else f"Level {l}")
                spell_school = st.selectbox("School", SPELL_SCHOOLS)
            with c2:
                casting_time = st.text_input("Casting Time", value="1 Action")
                spell_range = st.text_input("Range", value="Self")
                components = st.text_input("Components", value="V, S")
            with c3:
                duration = st.text_input("Duration", value="Instantaneous")
                damage = st.text_input("Damage", placeholder="e.g., 2d6 fire")
                saving_throw = st.text_input("Saving Throw", placeholder="e.g., Dexterity")

            description = st.text_area("Description", height=100)
            r1, r2 = st.columns(2)
            with r1:
                ruleset = st.selectbox("Ruleset", SPELL_RULESETS)
            with r2:
                source_type = st.selectbox("Source", SPELL_SOURCES)

            if st.form_submit_button("Save Spell", type="primary"):
                clean_name = spell_name.strip()
                if not clean_name or not description.strip():
                    st.error("Spell name and description are required.")
                elif spell_exists(clean_name, ruleset):
                    st.error(f'"{clean_name}" ({ruleset}) already exists in the library.')
                else:
                    new_id = create_spell({
                        "name": clean_name,
                        "level": spell_level,
                        "school": spell_school,
                        "casting_time": casting_time,
                        "spell_range": spell_range,
                        "components": components,
                        "duration": duration,
                        "description": description,
                        "damage": damage,
                        "saving_throw": saving_throw,
                        "ruleset": ruleset,
                        "source_type": source_type,
                    })
                    if selected_id:
                        add_spell_to_character(selected_id, new_id)
                    st.session_state["success_message"] = f'"{clean_name}" saved to library.'
                    st.rerun()

    with tab_manage:
        if not all_spells:
            st.info("No spells in the database yet.")
        else:
            spell_options = {
                f'{s["name"]} ({s["ruleset"]}) — '
                + ("Cantrip" if s["level"] == 0 else f'Level {s["level"]}'): s["id"]
                for s in all_spells
            }
            sel_label = st.selectbox("Select a spell", list(spell_options.keys()), key="mgmt_spell_sel")
            sel_spell_id = spell_options[sel_label]
            sel_spell = next(s for s in all_spells if s["id"] == sel_spell_id)

            with st.form(f"edit_spell_{sel_spell_id}"):
                c1, c2, c3 = st.columns(3)
                with c1:
                    e_name = st.text_input("Spell Name", value=sel_spell["name"])
                    e_lvl = st.selectbox("Level", list(range(10)), index=sel_spell["level"], format_func=lambda l: "Cantrip" if l == 0 else f"Level {l}")
                    e_school = st.selectbox("School", SPELL_SCHOOLS, index=SPELL_SCHOOLS.index(sel_spell["school"]) if sel_spell["school"] in SPELL_SCHOOLS else 0)
                with c2:
                    e_time = st.text_input("Casting Time", value=sel_spell["casting_time"])
                    e_range = st.text_input("Range", value=sel_spell["spell_range"])
                    e_comp = st.text_input("Components", value=sel_spell["components"])
                with c3:
                    e_dur = st.text_input("Duration", value=sel_spell["duration"])
                    e_dmg = st.text_input("Damage", value=sel_spell["damage"] or "")
                    e_save = st.text_input("Saving Throw", value=sel_spell["saving_throw"] or "")

                e_desc = st.text_area("Description", value=sel_spell["description"], height=100)
                r1, r2 = st.columns(2)
                with r1:
                    e_rule = st.selectbox("Ruleset", SPELL_RULESETS, index=SPELL_RULESETS.index(sel_spell["ruleset"]) if sel_spell["ruleset"] in SPELL_RULESETS else 0)
                with r2:
                    e_src = st.selectbox("Source", SPELL_SOURCES, index=SPELL_SOURCES.index(sel_spell["source_type"]) if sel_spell["source_type"] in SPELL_SOURCES else 0)

                if st.form_submit_button("Save Spell Changes", type="primary"):
                    clean_e = e_name.strip()
                    if not clean_e or not e_desc.strip():
                        st.error("Spell name and description are required.")
                    elif spell_exists(clean_e, e_rule, exclude_id=sel_spell_id):
                        st.error(f'Another "{clean_e}" ({e_rule}) already exists.')
                    else:
                        update_spell(sel_spell_id, {
                            "name": clean_e,
                            "level": e_lvl,
                            "school": e_school,
                            "casting_time": e_time,
                            "spell_range": e_range,
                            "components": e_comp,
                            "duration": e_dur,
                            "description": e_desc,
                            "damage": e_dmg,
                            "saving_throw": e_save,
                            "ruleset": e_rule,
                            "source_type": e_src,
                        })
                        st.session_state["success_message"] = f'"{clean_e}" updated.'
                        st.rerun()

            with st.expander(f'🗑️ Permanently Delete "{sel_spell["name"]}"'):
                confirm_del = st.checkbox("Confirm permanent deletion from all spellbooks", key=f"del_sp_{sel_spell_id}")
                if st.button("Delete Spell", disabled=not confirm_del, type="primary"):
                    delete_spell(sel_spell_id)
                    st.session_state["success_message"] = f'"{sel_spell["name"]}" deleted.'
                    st.rerun()

# -------------------------
# PAGE 4: MANAGE CHARACTERS (CREATE, EDIT, DELETE)
# -------------------------
elif page == "Manage Characters":

    st.markdown("### ⚙️ Manage Characters")

    tab_create, tab_edit = st.tabs(["Create New Character", "Edit / Delete Active Character"])

    with tab_create:
        with st.form("create_char_form"):
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                name = st.text_input("Character Name")
                character_class = st.selectbox("Class", CLASSES)
            with c2:
                species = st.selectbox("Species", SPECIES_LIST)
                level = st.number_input("Level", 1, 20, 1)
            with c3:
                max_hp = st.number_input("Max HP", 1, 9999, 10)
                armor_class = st.number_input("Armor Class", 0, 99, 10)
            with c4:
                initiative = st.number_input("Initiative Bonus", -20, 20, 0)
                speed = st.number_input("Speed (ft)", 0, 999, 30)

            st.caption("ABILITY SCORES")
            a_cols = st.columns(6)
            strength = a_cols[0].number_input("STR", 1, 30, 10)
            dexterity = a_cols[1].number_input("DEX", 1, 30, 10)
            constitution = a_cols[2].number_input("CON", 1, 30, 10)
            intelligence = a_cols[3].number_input("INT", 1, 30, 10)
            wisdom = a_cols[4].number_input("WIS", 1, 30, 10)
            charisma = a_cols[5].number_input("CHA", 1, 30, 10)

            p1, p2 = st.columns(2)
            with p1:
                skill_profs_in = st.multiselect("Skill Proficiencies", list(SKILLS.keys()))
            with p2:
                save_profs_in = st.multiselect(
                    "Saving Throw Proficiencies",
                    list(ABILITY_FULL_NAMES.keys()),
                    format_func=lambda ab: ABILITY_FULL_NAMES[ab],
                )

            if st.form_submit_button("Create Character", type="primary"):
                if not name.strip():
                    st.error("Please enter a character name.")
                else:
                    create_character({
                        "name": name.strip(),
                        "character_class": character_class,
                        "species": species,
                        "level": level,
                        "max_hp": max_hp,
                        "current_hp": max_hp,
                        "armor_class": armor_class,
                        "initiative": initiative,
                        "speed": speed,
                        "strength": strength,
                        "dexterity": dexterity,
                        "constitution": constitution,
                        "intelligence": intelligence,
                        "wisdom": wisdom,
                        "charisma": charisma,
                        "skill_proficiencies": json.dumps(skill_profs_in),
                        "saving_throw_proficiencies": json.dumps(save_profs_in),
                    })
                    st.session_state["success_message"] = f"{name.strip()} created!"
                    st.rerun()

    with tab_edit:
        if not character:
            st.info("Create a character first.")
        else:
            with st.form(f"edit_char_{selected_id}"):
                c1, c2, c3, c4 = st.columns(4)
                with c1:
                    e_name = st.text_input("Name", value=character["name"])
                    e_class = st.selectbox("Class", CLASSES, index=CLASSES.index(character["character_class"]) if character["character_class"] in CLASSES else 0)
                with c2:
                    e_species = st.text_input("Species", value=character["species"])
                    e_level = st.number_input("Level", 1, 20, character["level"])
                with c3:
                    e_max_hp = st.number_input("Max HP", 1, 9999, character["max_hp"])
                    e_cur_hp = st.number_input("Current HP", 0, 9999, character["current_hp"])
                with c4:
                    e_ac = st.number_input("Armor Class", 0, 99, character["armor_class"])
                    e_init = st.number_input("Initiative", -20, 20, character["initiative"])
                    e_spd = st.number_input("Speed", 0, 999, character["speed"])

                st.caption("ABILITY SCORES")
                a_cols = st.columns(6)
                e_str = a_cols[0].number_input("STR", 1, 30, character["strength"])
                e_dex = a_cols[1].number_input("DEX", 1, 30, character["dexterity"])
                e_con = a_cols[2].number_input("CON", 1, 30, character["constitution"])
                e_int = a_cols[3].number_input("INT", 1, 30, character["intelligence"])
                e_wis = a_cols[4].number_input("WIS", 1, 30, character["wisdom"])
                e_cha = a_cols[5].number_input("CHA", 1, 30, character["charisma"])

                p1, p2 = st.columns(2)
                with p1:
                    e_skills = st.multiselect("Skill Proficiencies", list(SKILLS.keys()), default=json.loads(character["skill_proficiencies"]))
                with p2:
                    e_saves = st.multiselect(
                        "Saving Throw Proficiencies",
                        list(ABILITY_FULL_NAMES.keys()),
                        default=json.loads(character["saving_throw_proficiencies"]),
                        format_func=lambda ab: ABILITY_FULL_NAMES[ab],
                    )

                if st.form_submit_button("Save Changes", type="primary"):
                    if not e_name.strip():
                        st.error("Character name cannot be empty.")
                    else:
                        update_character(selected_id, {
                            "name": e_name.strip(),
                            "character_class": e_class,
                            "species": e_species,
                            "level": e_level,
                            "current_hp": min(e_cur_hp, e_max_hp),
                            "max_hp": e_max_hp,
                            "armor_class": e_ac,
                            "initiative": e_init,
                            "speed": e_spd,
                            "strength": e_str,
                            "dexterity": e_dex,
                            "constitution": e_con,
                            "intelligence": e_int,
                            "wisdom": e_wis,
                            "charisma": e_cha,
                            "skill_proficiencies": e_skills,
                            "saving_throw_proficiencies": e_saves,
                        })
                        st.session_state["success_message"] = f"{e_name.strip()} updated!"
                        st.rerun()

            with st.expander(f'🗑️ Delete {character["name"]}'):
                confirm_c_del = st.checkbox(f'Permanently delete {character["name"]}', key=f"del_c_{selected_id}")
                if st.button("Delete Character", disabled=not confirm_c_del, type="primary"):
                    delete_character(selected_id)
                    st.session_state["success_message"] = f'{character["name"]} was deleted.'
                    st.rerun()