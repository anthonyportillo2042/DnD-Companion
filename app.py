import base64
import io
import json
import streamlit as st
from PIL import Image
from streamlit_cropper import st_cropper


from pathlib import Path

SOUNDS_DIR = Path(__file__).parent / "sounds"

SPELL_SOUND_RULES = [
    (["fireball", "firebolt", "fire", "flame", "burn", "inferno", "meteor"], "fireball.mp3"),
    (["zap", "lightning", "shock", "thunder", "volt", "spark", "jolt"], "zap.mp3"),
    (["heal", "cure", "restore", "mending", "revive"], "heal.mp3"),
    (["ice", "frost", "cold", "freeze", "chill", "blizzard"], "ice.mp3"),
    (["necrotic", "shadow", "death", "blight", "curse"], "necrotic.mp3"),
]

MIME_TYPES = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
}


def pick_spell_sound(spell):
    spell_dict = dict(spell)

    # 1. Exact sound saved in database/db.py
    custom_sound = spell_dict.get("sound_file")
    if custom_sound:
        path = SOUNDS_DIR / custom_sound
        if path.exists():
            return path

    # 2. Keyword auto-match
    text = (
        f'{spell_dict.get("name") or ""} '
        f'{spell_dict.get("damage") or ""} '
        f'{spell_dict.get("school") or ""}'
    ).lower()
    for keywords, filename in SPELL_SOUND_RULES:
        if any(word in text for word in keywords):
            path = SOUNDS_DIR / filename
            if path.exists():
                return path

    # 3. Default fallback
    fallback = SOUNDS_DIR / "magic_default.mp3"
    return fallback if fallback.exists() else None


def queue_spell_sound(spell):
    if not st.session_state.get("sfx_enabled", True):
        return
    path = pick_spell_sound(spell)
    if path is not None:
        st.session_state["pending_sound"] = str(path)
        st.session_state["sfx_nonce"] = st.session_state.get("sfx_nonce", 0) + 1


def list_sound_files():
    if not SOUNDS_DIR.exists():
        return []
    return sorted(
        p.name
        for p in SOUNDS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in MIME_TYPES
    )


def save_uploaded_sound(uploaded_file):
    SOUNDS_DIR.mkdir(parents=True, exist_ok=True)
    original = Path(uploaded_file.name)
    ext = original.suffix.lower()
    clean_stem = "".join(
        ch if (ch.isalnum() or ch in "-_") else "_"
        for ch in original.stem.strip()
    ).strip("_")
    filename = f"{clean_stem or 'custom_sound'}{ext}"
    (SOUNDS_DIR / filename).write_bytes(uploaded_file.getvalue())
    return filename

ELEMENT_RULES = [
    ("necrotic", ["necrotic", "shadow", "death", "blight", "curse", "wither", "soul", "chill touch"]),
    ("radiant", ["radiant", "holy", "sacred", "sun", "dawn", "smite", "divine", "starlight"]),
    ("heal", ["heal", "cure", "restore", "mending", "revive", "regenerate"]),
    ("acid", ["acid", "poison", "venom", "toxic", "corrosion"]),
    ("lightning", ["zap", "lightning", "shock", "thunder", "volt", "spark", "jolt", "electric", "storm"]),
    ("ice", ["ice", "frost", "cold", "freeze", "chill", "blizzard", "snow", "glacial", "sleet"]),
    ("fire", ["fireball", "firebolt", "fire", "flame", "burn", "inferno", "meteor", "ember", "lava", "magma"]),
]

ELEMENT_PALETTES = {
    "fire": {
        "border": "#ff5a00",
        "glow1": "#ff6a00",
        "glow2": "#ffd000",
        "glow3": "#b81d00",
        "ring": "rgba(255, 110, 15, 0.95)",
        "sheen": "radial-gradient(circle at 20% 85%, #ffd24d 0 2px, transparent 3px), "
                 "radial-gradient(circle at 50% 90%, #ff7b00 0 2.5px, transparent 3.5px), "
                 "radial-gradient(circle at 80% 82%, #ffdf6e 0 2px, transparent 3px), "
                 "linear-gradient(0deg, rgba(255, 90, 0, 0.38), rgba(255, 208, 0, 0.08) 65%, transparent)",
        "mode": "fire",
        "duration": "1.15s",
    },
    "ice": {
        "border": "#5ce1ff",
        "glow1": "#9ef0ff",
        "glow2": "#38b6ff",
        "glow3": "#1472c4",
        "ring": "rgba(120, 228, 255, 0.95)",
        "sheen": "linear-gradient(115deg, transparent 22%, rgba(220, 250, 255, 0.72) 48%, rgba(56, 182, 255, 0.35) 56%, transparent 78%)",
        "mode": "ice",
        "duration": "1.2s",
    },
    "lightning": {
        "border": "#6ae7ff",
        "glow1": "#ffffff",
        "glow2": "#5de2ff",
        "glow3": "#7b5cff",
        "ring": "rgba(125, 232, 255, 0.98)",
        "sheen": "linear-gradient(125deg, transparent 35%, rgba(255, 255, 255, 0.85) 50%, rgba(123, 92, 255, 0.45) 60%, transparent 75%)",
        "mode": "lightning",
        "duration": "0.95s",
    },
    "heal": {
        "border": "#2ec474",
        "glow1": "#b8ffd4",
        "glow2": "#2ec474",
        "glow3": "#ffe07d",
        "ring": "rgba(70, 215, 130, 0.9)",
        "sheen": "radial-gradient(circle at center, rgba(255, 240, 165, 0.55), rgba(46, 196, 116, 0.22) 60%, transparent 80%)",
        "mode": "pulse",
        "duration": "1.25s",
    },
    "radiant": {
        "border": "#f5b82e",
        "glow1": "#fff6b8",
        "glow2": "#f5b82e",
        "glow3": "#d48900",
        "ring": "rgba(255, 218, 95, 0.95)",
        "sheen": "radial-gradient(circle at center, rgba(255, 250, 200, 0.72), rgba(245, 184, 46, 0.25) 60%, transparent 82%)",
        "mode": "pulse",
        "duration": "1.2s",
    },
    "necrotic": {
        "border": "#7a2cc2",
        "glow1": "#c07eff",
        "glow2": "#5b1f8a",
        "glow3": "#1d0930",
        "ring": "rgba(130, 58, 205, 0.92)",
        "sheen": "radial-gradient(circle at center, rgba(185, 103, 255, 0.45), rgba(35, 12, 56, 0.42) 72%, transparent)",
        "mode": "pulse",
        "duration": "1.25s",
    },
    "acid": {
        "border": "#58c92a",
        "glow1": "#c9ff54",
        "glow2": "#48c72a",
        "glow3": "#1e6b14",
        "ring": "rgba(115, 224, 58, 0.92)",
        "sheen": "radial-gradient(circle at 30% 70%, rgba(201, 255, 84, 0.55) 0 4px, transparent 10px), "
                 "radial-gradient(circle at 70% 35%, rgba(110, 230, 55, 0.5) 0 5px, transparent 12px)",
        "mode": "pulse",
        "duration": "1.15s",
    },
    "arcane": {
        "border": "#b38a3b",
        "glow1": "#fae29f",
        "glow2": "#9d7eff",
        "glow3": "#8c6122",
        "ring": "rgba(218, 178, 92, 0.92)",
        "sheen": "linear-gradient(115deg, transparent 25%, rgba(255, 240, 190, 0.65) 50%, rgba(157, 126, 255, 0.28) 62%, transparent 80%)",
        "mode": "ice",
        "duration": "1.1s",
    },
}


def detect_spell_element(spell):
    spell_dict = dict(spell)
    custom_sound = (spell_dict.get("sound_file") or "").lower()
    damage_text = (spell_dict.get("damage") or "").lower()
    name_school = f'{spell_dict.get("name") or ""} {spell_dict.get("school") or ""}'.lower()

    # Check custom sound filename & damage type first so e.g. Juicer (zap.mp3) -> lightning
    # and Sacred Flame (radiant damage) -> radiant
    for source in (custom_sound, damage_text, name_school):
        if not source:
            continue
        for element, keywords in ELEMENT_RULES:
            if any(word in source for word in keywords):
                return element
    return "arcane"


def queue_spell_fx(spell, btn_key):
    st.session_state["fx_nonce"] = st.session_state.get("fx_nonce", 0) + 1
    st.session_state["pending_fx"] = {
        "btn_key": btn_key,
        "element": detect_spell_element(spell),
        "nonce": st.session_state["fx_nonce"],
    }


def trigger_spell_cast(spell, btn_key):
    queue_spell_sound(spell)
    queue_spell_fx(spell, btn_key)

def handle_cast_spell(char_id, spell_dict, lvl, used_s, max_s, cast_key):
    if lvl > 0:
        rem_s = max_s - used_s
        if rem_s <= 0:
            return
        update_used_spell_slots(char_id, lvl, used_s + 1)
        st.session_state["success_message"] = (
            f'Cast {spell_dict["name"]}! ({rem_s - 1}/{max_s} Lvl {lvl} slots left)'
        )
    else:
        st.session_state["success_message"] = (
            f'Cast {spell_dict["name"]}! (Cantrip — no slot used)'
        )
    trigger_spell_cast(spell_dict, cast_key)


def handle_slot_change(char_id, lvl, new_used):
    update_used_spell_slots(char_id, lvl, new_used)


def render_pending_feedback(key_prefix):
    if "success_message" in st.session_state:
        st.toast(st.session_state.pop("success_message"), icon="✅")

    with st.container(key=f"{key_prefix}_fx_slot"):
        fx_slot = st.empty()
        if "pending_fx" in st.session_state:
            fx = st.session_state.pop("pending_fx")
            fx_slot.markdown(
                build_cast_fx_css(fx["btn_key"], fx["element"], fx["nonce"]),
                unsafe_allow_html=True,
            )

    with st.container(key=f"{key_prefix}_sfx_slot"):
        sfx_slot = st.empty()
        if "pending_sound" in st.session_state:
            sound_path = Path(st.session_state.pop("pending_sound"))
            if sound_path.exists():
                mime = MIME_TYPES.get(sound_path.suffix.lower(), "audio/mpeg")
                b64_audio = base64.b64encode(sound_path.read_bytes()).decode("ascii")
                nonce = st.session_state.get("sfx_nonce", 0)
                sfx_slot.iframe(
                    f"""
                    <!-- sfx_nonce: {nonce} -->
                    <script>
                        (function() {{
                            const audio = new Audio("data:{mime};base64,{b64_audio}");
                            audio.currentTime = 0;
                            audio.play().catch(() => {{}});
                        }})();
                    </script>
                    """,
                    height=1,
                    width=1,
                )

def build_cast_fx_css(btn_key, element, nonce):
    p = ELEMENT_PALETTES.get(element, ELEMENT_PALETTES["arcane"])
    dur = p["duration"]
    mode = p["mode"]

    if mode == "lightning":
        btn_kf = f"""
            @keyframes fx_btn_{nonce} {{
                0%   {{ opacity: 1; border-color: {p['border']}; transform: translateX(0); box-shadow: 0 0 8px {p['glow2']}, 0 0 18px {p['glow3']}; }}
                10%  {{ opacity: 1; border-color: #ffffff; transform: translateX(-2px); box-shadow: 0 0 16px {p['glow1']}, 0 0 28px {p['glow2']}, inset 0 0 12px {p['glow1']}; }}
                20%  {{ opacity: 1; border-color: {p['glow3']}; transform: translateX(2px); box-shadow: 0 0 4px {p['glow2']}; }}
                30%  {{ opacity: 1; border-color: #ffffff; transform: translateX(-1px); box-shadow: 0 0 20px {p['glow1']}, 0 0 32px {p['glow2']}, inset 0 0 14px {p['glow2']}; }}
                44%  {{ opacity: 1; border-color: {p['border']}; transform: translateX(1px); box-shadow: 0 0 10px {p['glow2']}, 0 0 20px {p['glow3']}; }}
                60%  {{ opacity: 1; border-color: #ffffff; transform: translateX(0); box-shadow: 0 0 14px {p['glow1']}, 0 0 24px {p['glow3']}; }}
                100% {{ border-color: inherit; transform: translateX(0); box-shadow: none; }}
            }}
        """
        sheen_kf = f"""
            @keyframes fx_sheen_{nonce} {{
                0%, 22%, 48%, 100% {{ opacity: 0; }}
                10%, 30% {{ opacity: 0.9; background-position: 0% 0%; }}
                60% {{ opacity: 0.45; background-position: 100% 0%; }}
            }}
        """
    elif mode == "fire":
        btn_kf = f"""
            @keyframes fx_btn_{nonce} {{
                0%   {{ opacity: 1; border-color: {p['border']}; transform: translateY(0); box-shadow: 0 0 10px {p['glow1']}, 0 -3px 16px {p['glow2']}, 0 0 22px {p['glow3']}; }}
                18%  {{ opacity: 1; border-color: {p['glow2']}; transform: translateY(-1px); box-shadow: 0 -2px 14px {p['glow2']}, 0 -6px 26px {p['glow1']}, 0 2px 18px {p['glow3']}, inset 0 0 10px rgba(255, 160, 40, 0.55); }}
                36%  {{ opacity: 1; border-color: {p['border']}; transform: translateY(0); box-shadow: 0 -1px 10px {p['glow1']}, 0 -4px 18px {p['glow3']}, inset 0 0 6px rgba(255, 100, 15, 0.4); }}
                55%  {{ opacity: 1; border-color: {p['glow2']}; transform: translateY(-1px); box-shadow: 0 -3px 16px {p['glow2']}, 0 -8px 24px {p['glow1']}, 0 0 18px {p['glow3']}; }}
                80%  {{ opacity: 1; border-color: {p['border']}; transform: translateY(0); box-shadow: 0 0 10px {p['glow1']}, 0 0 14px {p['glow3']}; }}
                100% {{ border-color: inherit; transform: translateY(0); box-shadow: none; }}
            }}
        """
        sheen_kf = f"""
            @keyframes fx_sheen_{nonce} {{
                0%   {{ opacity: 0.95; background-position: 0% 100%; }}
                50%  {{ opacity: 0.85; background-position: 0% 40%; }}
                100% {{ opacity: 0; background-position: 0% -30%; }}
            }}
        """
    elif mode == "ice":
        btn_kf = f"""
            @keyframes fx_btn_{nonce} {{
                0%   {{ opacity: 1; border-color: {p['border']}; box-shadow: 0 0 8px {p['glow2']}, 0 0 16px {p['glow3']}; }}
                30%  {{ opacity: 1; border-color: {p['glow1']}; box-shadow: 0 0 18px {p['glow1']}, 0 0 28px {p['glow2']}, inset 0 0 12px {p['glow1']}; }}
                65%  {{ opacity: 1; border-color: {p['border']}; box-shadow: 0 0 12px {p['glow2']}, 0 0 20px {p['glow3']}; }}
                100% {{ border-color: inherit; box-shadow: none; }}
            }}
        """
        sheen_kf = f"""
            @keyframes fx_sheen_{nonce} {{
                0%   {{ opacity: 0; background-position: 180% 0%; }}
                20%  {{ opacity: 0.9; }}
                80%  {{ opacity: 0.8; }}
                100% {{ opacity: 0; background-position: -180% 0%; }}
            }}
        """
    else:  # pulse (heal, radiant, necrotic, acid)
        btn_kf = f"""
            @keyframes fx_btn_{nonce} {{
                0%   {{ opacity: 1; border-color: {p['border']}; box-shadow: 0 0 6px {p['glow2']}; }}
                35%  {{ opacity: 1; border-color: {p['glow1']}; box-shadow: 0 0 18px {p['glow1']}, 0 0 30px {p['glow2']}, 0 0 38px {p['glow3']}, inset 0 0 12px {p['glow1']}; }}
                70%  {{ opacity: 1; border-color: {p['border']}; box-shadow: 0 0 12px {p['glow2']}, 0 0 22px {p['glow3']}; }}
                100% {{ border-color: inherit; box-shadow: none; }}
            }}
        """
        sheen_kf = f"""
            @keyframes fx_sheen_{nonce} {{
                0%   {{ opacity: 0; }}
                30%  {{ opacity: 0.9; }}
                75%  {{ opacity: 0.45; }}
                100% {{ opacity: 0; }}
            }}
        """

    sheen_size = "250% 100%" if mode == "ice" else ("100% 180%" if mode == "fire" else "100% 100%")

    return (
        "<style>"
        f"{btn_kf}"
        f"{sheen_kf}"
        f"@keyframes fx_ring_{nonce} {{"
        f"  0%   {{ opacity: 0.95; transform: scale(1); box-shadow: 0 0 0 2px {p['ring']}, 0 0 12px {p['glow2']}; }}"
        f"  65%  {{ opacity: 0.45; transform: scale(1.06, 1.24); box-shadow: 0 0 0 3px {p['glow1']}, 0 0 18px {p['glow3']}; }}"
        f"  100% {{ opacity: 0; transform: scale(1.11, 1.38); box-shadow: 0 0 0 1px transparent; }}"
        f"}}"
        f'div[class*="st-key-{btn_key}"] button {{'
        f"  position: relative !important;"
        f"  overflow: visible !important;"
        f"  z-index: 3 !important;"
        f"  animation: fx_btn_{nonce} {dur} ease-out 1 !important;"
        f"}}"
        f'div[class*="st-key-{btn_key}"] button::before {{'
        f'  content: "";'
        f"  position: absolute;"
        f"  inset: 0;"
        f"  border-radius: inherit;"
        f"  clip-path: inset(0 round 6px);"
        f"  pointer-events: none;"
        f"  background-image: {p['sheen']};"
        f"  background-size: {sheen_size};"
        f"  background-repeat: no-repeat;"
        f"  opacity: 0;"
        f"  animation: fx_sheen_{nonce} {dur} ease-out 1;"
        f"}}"
        f'div[class*="st-key-{btn_key}"] button::after {{'
        f'  content: "";'
        f"  position: absolute;"
        f"  inset: -2px;"
        f"  border-radius: 8px;"
        f"  pointer-events: none;"
        f"  opacity: 0;"
        f"  animation: fx_ring_{nonce} {dur} ease-out 1;"
        f"}}"
        "</style>"
    )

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
    update_character_portrait,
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

        /* Clean, fixed-height top bar with no divider line */
        [data-testid="stHeader"],
        [data-testid="stHeader"] > div {
            background: transparent !important;
            border: none !important;
            border-bottom: none !important;
            box-shadow: none !important;
            height: 3rem !important;
            min-height: 3rem !important;
        }
        [data-testid="stToolbar"] {
            height: 3rem !important;
            min-height: 3rem !important;
            top: 0 !important;
        }
        [data-testid="stMain"] {
            padding-top: 0 !important;
            border-top: none !important;
            box-shadow: none !important;
        }

        /* Collapse style-only markdown blocks so they add zero flex gap at the top */
        [data-testid="stElementContainer"]:has([data-testid="stMarkdownContainer"] > style:only-child) {
            position: absolute !important;
            height: 0 !important;
            width: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
            pointer-events: none !important;
        }

        /* Sidebar styled like darker weathered parchment */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #d7bc8c 0%, #c6a26c 100%) !important;
            border-right: 2px solid #3a2314 !important;
        }

        /* Main parchment sheet frame: uniform margins & padding on all 4 sides */
        .block-container {
            width: calc(100% - 2.5rem) !important;
            max-width: 1450px !important;
            margin: 4.25rem auto 1.25rem auto !important;
            padding: 1.5rem !important;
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
            background-size: 46px 46px !important;
        }

        /* Compact buttons without "..." truncation */
        .stButton > button {
            min-height: 2rem !important;
            height: auto !important;
            padding: 0.25rem 0.45rem !important;
            font-size: 0.84rem !important;
            white-space: nowrap !important;
        }
        [class*="st-key-sb_lr_"] button {
            padding: 0.25rem 0.65rem !important;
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

        /* Bordered inner cards with balanced padding */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: rgba(255, 248, 230, 0.45) !important;
            border: 1.5px solid #4a2e1b !important;
            border-radius: 6px !important;
            padding: 0.85rem 0.9rem !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"] > div {
            padding: 0 !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMarkdownContainer"] > p {
            margin-top: 0 !important;
            margin-bottom: 0.15rem !important;
        }

        /* Tighten vertical gaps & expanders */
        [data-testid="stVerticalBlock"] {
            gap: 0.45rem !important;
        }
        [data-testid="stExpander"] summary {
            padding-top: 0.4rem !important;
            padding-bottom: 0.4rem !important;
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

        /* Character & Spellbook header typography */
        .char-title, .sb-title {
            font-family: 'Cinzel', Georgia, serif;
            font-size: 1.55rem;
            font-weight: 700;
            color: #2b180c;
            line-height: 1.15;
            margin: 0;
        }
        .char-subtitle, .sb-subtitle {
            font-size: 0.88rem;
            color: #5c3820;
            margin-top: 2px;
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

        /* Responsive Top Stats Grid (6 across on PC, 3x2 on mobile) */
        .stat-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(95px, 1fr));
            gap: 8px;
        }
        .spell-stat-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 6px;
            margin-top: 6px;
        }
        .stat-box {
            padding: 5px 8px;
            border: 1px solid rgba(74, 46, 27, 0.25);
            background: rgba(255, 250, 236, 0.45);
            border-radius: 6px;
            text-align: center;
        }
        .stat-label {
            font-size: 0.74rem;
            color: #4a2e1b;
            white-space: nowrap;
        }
        .stat-val {
            font-size: 1.25rem;
            font-weight: 700;
            color: #24160c;
            line-height: 1.2;
        }

        /* Spellbook compact slot row text */
        .slot-info {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            column-gap: 6px;
            row-gap: 1px;
            font-size: 0.88rem;
            line-height: 1.25;
            color: #24160c;
        }
        .slot-lbl {
            font-weight: 700;
            white-space: nowrap;
        }
        .slot-cnt {
            font-weight: 400;
            opacity: 0.8;
            font-size: 0.82rem;
        }
        .slot-pips {
            font-size: 0.82rem;
            letter-spacing: 0.02em;
            line-height: 1.2;
        }

        /* Ability Scores Grid (3x2 on PC, 6-across on mobile) */
        .ability-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 6px;
        }

        /* Prevent smushing when desktop window is halved: lock sheet width + horizontal scrollbar */
        @media (min-width: 641px) {
            [data-testid="stMain"] {
                overflow-x: auto !important;
            }
            .block-container {
                min-width: 1100px !important;
            }
        }

        /* Keep ONLY inner Character Sheet & Spellbook action rows side-by-side on mobile */
        [data-testid="stHorizontalBlock"]:has([class*="st-key-btn_dmg_"]):not(:has([data-testid="stHorizontalBlock"])),
        [data-testid="stHorizontalBlock"]:has([class*="st-key-sr_"]):not(:has([data-testid="stHorizontalBlock"])),
        [data-testid="stHorizontalBlock"]:has([class*="st-key-dsp_"]):not(:has([data-testid="stHorizontalBlock"])),
        [data-testid="stHorizontalBlock"]:has([class*="st-key-rm_"]):not(:has([data-testid="stHorizontalBlock"])),
        [data-testid="stHorizontalBlock"]:has([class*="st-key-unp_"]):not(:has([data-testid="stHorizontalBlock"])) {
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            gap: 6px !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-btn_dmg_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"],
        [data-testid="stHorizontalBlock"]:has([class*="st-key-sr_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"],
        [data-testid="stHorizontalBlock"]:has([class*="st-key-dsp_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"],
        [data-testid="stHorizontalBlock"]:has([class*="st-key-rm_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"],
        [data-testid="stHorizontalBlock"]:has([class*="st-key-unp_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"] {
            flex: 1 1 0 !important;
            width: auto !important;
            min-width: 0 !important;
        }

        /* Spellbook top header row: title left, Reset Slots right on both PC and mobile */
        [data-testid="stHorizontalBlock"]:has([class*="st-key-sb_lr_"]):not(:has([data-testid="stHorizontalBlock"])) {
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: center !important;
            justify-content: space-between !important;
            gap: 8px !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-sb_lr_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:first-child {
            flex: 1 1 auto !important;
            width: auto !important;
            min-width: 0 !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-sb_lr_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:last-child {
            flex: 0 0 auto !important;
            width: auto !important;
            min-width: 0 !important;
        }

        /* Spellbook slot row: label/pips | Cast | +1 side-by-side on both PC and mobile */
        [data-testid="stHorizontalBlock"]:has([class*="st-key-cast_"]):not(:has([data-testid="stHorizontalBlock"])) {
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: center !important;
            gap: 6px !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-cast_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:nth-child(1) {
            flex: 1 1 0 !important;
            width: auto !important;
            min-width: 0 !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-cast_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:nth-child(2) {
            flex: 0 0 58px !important;
            width: 58px !important;
            min-width: 58px !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-cast_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:nth-child(3) {
            flex: 0 0 44px !important;
            width: 44px !important;
            min-width: 44px !important;
        }

        /* Spellbook manual slot inputs: wrap neatly instead of 9 tall stacked rows */
        [data-testid="stHorizontalBlock"]:has([class*="st-key-ms_"]):not(:has([data-testid="stHorizontalBlock"])) {
            flex-direction: row !important;
            flex-wrap: wrap !important;
            gap: 6px !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-ms_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"] {
            flex: 1 1 56px !important;
            width: auto !important;
            min-width: 56px !important;
        }

        /* Mobile-only layout tweaks: flush margins on all 4 sides */
        @media (max-width: 640px) {
            .block-container {
                width: calc(100% - 1.5rem) !important;
                margin: 3.75rem auto 0.75rem auto !important;
                padding: 0.95rem !important;
                outline-offset: 3px !important;
                background-size: 28px 28px !important;
            }
            .stat-grid {
                grid-template-columns: repeat(3, 1fr);
                gap: 4px;
                margin-top: 6px;
            }
            .spell-stat-grid {
                gap: 4px;
                margin-top: 4px;
            }
            .stat-box {
                padding: 4px 2px;
            }
            .stat-label {
                font-size: 0.64rem;
            }
            .stat-val {
                font-size: 1rem;
            }
            .ability-grid {
                grid-template-columns: repeat(6, 1fr);
                gap: 4px;
            }
            .ability-card {
                padding: 4px 1px;
                margin-bottom: 0;
            }
            .ability-label {
                font-size: 0.64rem;
            }
            .ability-mod {
                font-size: 1.05rem;
            }
            .ability-score {
                font-size: 0.68rem;
            }
            .char-title, .sb-title {
                font-size: 1.25rem !important;
                line-height: 1.1 !important;
            }
            .char-subtitle, .sb-subtitle {
                font-size: 0.76rem !important;
                margin-top: 1px !important;
            }
        }
        [data-testid="stElementContainer"]:has([data-testid="stAudio"]) {
            position: fixed !important;
            bottom: 0 !important;
            right: 0 !important;
            width: 1px !important;
            height: 1px !important;
            opacity: 0 !important;
            overflow: hidden !important;
            pointer-events: none !important;
        }
        div[class*="st-key-sb_sfx_slot"],
        div[class*="st-key-app_sfx_slot"],
        div[class*="st-key-sb_fx_slot"],
        div[class*="st-key-app_fx_slot"] {
            position: fixed !important;
            bottom: 0 !important;
            right: 0 !important;
            width: 0 !important;
            height: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }
    </style>
""", unsafe_allow_html=True)

initialize_database()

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

st.sidebar.toggle("🔊 Spell SFX", value=True, key="sfx_enabled")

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
                /* Keep portrait and info/stats side-by-side on BOTH PC and mobile */
                [data-testid="stHorizontalBlock"]:has(.st-key-{btn_key}):not(:has([data-testid="stHorizontalBlock"])) {{
                    flex-direction: row !important;
                    flex-wrap: nowrap !important;
                    align-items: center !important;
                    gap: 14px !important;
                }}
                [data-testid="stHorizontalBlock"]:has(.st-key-{btn_key}):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:first-child {{
                    flex: 0 0 auto !important;
                    width: auto !important;
                    min-width: 0 !important;
                }}
                [data-testid="stHorizontalBlock"]:has(.st-key-{btn_key}):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:last-child {{
                    flex: 1 1 0 !important;
                    width: auto !important;
                    min-width: 0 !important;
                }}
                div[class*="st-key-{btn_key}"] button {{
                    width: 132px !important;
                    height: 132px !important;
                    min-height: 132px !important;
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
                div[class*="st-key-{btn_key}"] button p {{
                    font-family: 'Cinzel', Georgia, serif !important;
                    font-size: 3.2rem !important;
                    font-weight: 700 !important;
                    color: rgba(74, 46, 27, 0.65) !important;
                    margin: 0 !important;
                    line-height: 1 !important;
                }}
                div[class*="st-key-{btn_key}"] button::after {{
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
                    font-size: 0.9rem;
                    font-weight: 700;
                    white-space: normal;
                    opacity: 0;
                    transition: opacity 0.16s ease;
                }}
                div[class*="st-key-{btn_key}"] button:hover::after,
                div[class*="st-key-{btn_key}"] button:active::after {{
                    opacity: 1;
                }}
                @media (max-width: 640px) {{
                    [data-testid="stHorizontalBlock"]:has(.st-key-{btn_key}):not(:has([data-testid="stHorizontalBlock"])) {{
                        gap: 10px !important;
                        align-items: flex-start !important;
                    }}
                    div[class*="st-key-{btn_key}"] button {{
                        width: 100px !important;
                        height: 100px !important;
                        min-height: 100px !important;
                    }}
                    div[class*="st-key-{btn_key}"] button p {{
                        font-size: 2.3rem !important;
                    }}
                }}
            </style>
        """, unsafe_allow_html=True)

        with st.container(border=True):
            p_col, right_col = st.columns([0.2, 0.8], vertical_alignment="center")

            with p_col:
                if st.button(btn_label, key=btn_key):
                    open_portrait_dialog(selected_id, portrait_data)

            with right_col:
                top_stats = [
                    ("AC", character["armor_class"]),
                    ("Initiative", signed(character["initiative"])),
                    ("Speed", f'{character["speed"]} ft'),
                    ("Prof. Bonus", f"+{pb}"),
                    ("Pass. Perc.", passive_perc),
                ]
                if spell_ability:
                    sp_mod = calculate_modifier(ability_scores[spell_ability])
                    top_stats.append(("DC / Atk", f"{8 + pb + sp_mod} / {signed(pb + sp_mod)}"))

                stat_cards_html = "".join(
                    f'<div class="stat-box">'
                    f'<div class="stat-label">{lbl}</div>'
                    f'<div class="stat-val">{val}</div>'
                    f'</div>'
                    for lbl, val in top_stats
                )

                st.markdown(
                    f'<div class="char-title" style="font-size: 1.65rem;">{character["name"]}</div>'
                    f'<div class="char-subtitle" style="font-size: 0.9rem; margin-bottom: 8px;">'
                    f'Level {character["level"]} {character["species"]} {character["character_class"]}'
                    f'</div>'
                    f'<div class="stat-grid">{stat_cards_html}</div>',
                    unsafe_allow_html=True,
                )

        # --- MAIN 3-COLUMN SHEET ---
        col_left, col_mid, col_right = st.columns([1.05, 1.4, 1.25])

        # LEFT COLUMN: Ability Scores (2x3 PC / 1x6 Mobile) + Saving Throws
        with col_left:
            with st.container(border=True):
                st.markdown("**Ability Scores**")
                ab_html = ""
                for ab, short_lbl in ABILITIES.items():
                    score = ability_scores[ab]
                    mod = calculate_modifier(score)
                    ab_html += (
                        f'<div class="ability-card">'
                        f'<div class="ability-label">{short_lbl}</div>'
                        f'<div class="ability-mod">{signed(mod)}</div>'
                        f'<div class="ability-score">{score}</div>'
                        f'</div>'
                    )
                st.markdown(f'<div class="ability-grid">{ab_html}</div>', unsafe_allow_html=True)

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
                hp_pct = min(1.0, max(0.0, character["current_hp"] / character["max_hp"]))
                temp_badge = (
                    f' <span style="font-size:0.85rem; color:#2b5c2b; font-weight:600;">(+{temp_hp} Temp)</span>'
                    if temp_hp > 0 else ""
                )
                cond_badge = (
                    f'<span style="font-size:0.78rem; color:#7a1f1f; font-weight:700;">{" · ".join(active_conditions)}</span>'
                    if active_conditions else ""
                )

                st.markdown(
                    f'<div style="display:flex; justify-content:space-between; align-items:baseline; margin-bottom:2px;">'
                    f'<span><strong>Hit Points:</strong> <span style="font-size:1.25rem; font-weight:800;">{character["current_hp"]} / {character["max_hp"]}</span>{temp_badge}</span>'
                    f'{cond_badge}'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                st.progress(hp_pct)

                hp_amt = st.number_input(
                    "HP Amount",
                    min_value=0,
                    max_value=9999,
                    value=1,
                    label_visibility="collapsed",
                    key=f"hp_amt_{selected_id}",
                )

                b_dmg, b_heal, b_tmp = st.columns(3)

                with b_dmg:
                    if st.button("Damage", key=f"btn_dmg_{selected_id}", use_container_width=True):
                        if hp_amt > 0:
                            absorbed = min(temp_hp, hp_amt)
                            new_temp = temp_hp - absorbed
                            new_hp = max(0, character["current_hp"] - (hp_amt - absorbed))
                            update_combat_hp(selected_id, new_hp, new_temp)
                            st.rerun()

                with b_heal:
                    if st.button("Heal", key=f"btn_heal_{selected_id}", use_container_width=True):
                        if hp_amt > 0:
                            new_hp = min(character["max_hp"], character["current_hp"] + hp_amt)
                            update_combat_hp(selected_id, new_hp, temp_hp)
                            st.rerun()

                with b_tmp:
                    if st.button("Set Temp", key=f"btn_tmp_{selected_id}", use_container_width=True):
                        update_combat_hp(selected_id, character["current_hp"], hp_amt)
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

            # Compact Conditions & Rest Card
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
                st.markdown("**Rest** *(Short Rest Hit Dice HP)*")
                sr_heal = st.number_input(
                    "Hit Dice HP",
                    min_value=0,
                    max_value=9999,
                    value=0,
                    label_visibility="collapsed",
                    key=f"srh_{selected_id}",
                )

                r_short, r_long = st.columns(2)
                with r_short:
                    if st.button("⛺ Short Rest", key=f"sr_{selected_id}", use_container_width=True):
                        take_short_rest(selected_id, sr_heal)
                        st.session_state["success_message"] = f'{character["name"]} took a Short Rest.'
                        st.rerun()
                with r_long:
                    if st.button("🌙 Long Rest", key=f"lr_{selected_id}", use_container_width=True):
                        take_long_rest(selected_id)
                        st.session_state["success_message"] = f'{character["name"]} completed a Long Rest!'
                        st.rerun()

# -------------------------
# PAGE 2: SPELLBOOK (COMPACT ACTIVE CASTING)
# -------------------------
elif page == "Spellbook":

    if not character:
        st.info("Create a character in **Manage Characters** first.")
    else:
        @st.fragment
        def render_spellbook(char_id, char_row):
            spell_ability = get_spellcasting_ability(char_row["character_class"])
            pb = calculate_proficiency_bonus(char_row["level"])

            # Top Spellcasting Header
            with st.container(border=True):
                t_left, t_right = st.columns([2.2, 1], vertical_alignment="center")
                with t_left:
                    st.markdown(
                        f'<div class="sb-title">{char_row["name"]}\'s Spellbook</div>'
                        f'<div class="sb-subtitle">Level {char_row["level"]} {char_row["character_class"]}</div>',
                        unsafe_allow_html=True,
                    )
                with t_right:
                    if st.button("🌙 Reset Slots", key=f"sb_lr_{char_id}", use_container_width=False):
                        reset_spell_slots(char_id)
                        st.session_state["success_message"] = "All spell slots restored."
                        st.rerun()

                if spell_ability:
                    sp_mod = calculate_modifier(char_row[spell_ability])
                    spell_stats = [
                        ("Ability", ABILITY_FULL_NAMES[spell_ability]),
                        ("Save DC", 8 + pb + sp_mod),
                        ("Spell Attack", signed(pb + sp_mod)),
                    ]
                    sp_html = "".join(
                        f'<div class="stat-box">'
                        f'<div class="stat-label">{lbl}</div>'
                        f'<div class="stat-val">{val}</div>'
                        f'</div>'
                        for lbl, val in spell_stats
                    )
                    st.markdown(f'<div class="spell-stat-grid">{sp_html}</div>', unsafe_allow_html=True)
                else:
                    st.caption("No base spellcasting ability for this class.")

            # 2-Column Layout on PC / Stacked on Mobile
            slots_col, spells_col = st.columns([1.15, 1.65])

            with slots_col:
                with st.container(border=True):
                    st.markdown("**Spell Slots**")
                    slots = get_character_spell_slots(char_id)
                    active_levels = [lvl for lvl in range(1, 10) if slots[lvl]["max_slots"] > 0]

                    if not active_levels:
                        st.info("No slots set yet. Open **Configure Spell Slots** below.")
                    else:
                        for lvl in active_levels:
                            max_s = slots[lvl]["max_slots"]
                            used_s = slots[lvl]["used_slots"]
                            rem = max_s - used_s

                            s1, s2, s3 = st.columns([1.6, 0.7, 0.5], vertical_alignment="center")
                            with s1:
                                pips = "🔵" * rem + "⚪" * used_s
                                st.markdown(
                                    f'<div class="slot-info">'
                                    f'<span class="slot-lbl">Lvl {lvl} <span class="slot-cnt">({rem}/{max_s})</span></span>'
                                    f'<span class="slot-pips">{pips}</span>'
                                    f'</div>',
                                    unsafe_allow_html=True,
                                )
                            with s2:
                                st.button(
                                    "Cast",
                                    key=f"cast_{char_id}_{lvl}",
                                    disabled=(rem <= 0),
                                    use_container_width=True,
                                    on_click=handle_slot_change,
                                    args=(char_id, lvl, used_s + 1),
                                )
                            with s3:
                                st.button(
                                    "+1",
                                    key=f"rec_{char_id}_{lvl}",
                                    disabled=(used_s <= 0),
                                    use_container_width=True,
                                    on_click=handle_slot_change,
                                    args=(char_id, lvl, used_s - 1),
                                )

                    with st.expander("⚙️ Configure Spell Slots"):
                        if st.button(
                            f'Auto-Fill (Lvl {char_row["level"]} {char_row["character_class"]})',
                            key=f"autofill_{char_id}",
                            use_container_width=True,
                        ):
                            defaults = get_default_spell_slots(char_row["character_class"], char_row["level"])
                            set_character_spell_slots(char_id, defaults)
                            st.session_state["success_message"] = "Spell slots auto-filled."
                            st.rerun()

                        with st.form(f"manual_slots_{char_id}"):
                            new_max = {}
                            r1 = st.columns(5)
                            r2 = st.columns(4)
                            for lvl in range(1, 6):
                                with r1[lvl - 1]:
                                    new_max[lvl] = st.number_input(f"L{lvl}", 0, 20, slots[lvl]["max_slots"], key=f"ms_{char_id}_{lvl}")
                            for lvl in range(6, 10):
                                with r2[lvl - 6]:
                                    new_max[lvl] = st.number_input(f"L{lvl}", 0, 20, slots[lvl]["max_slots"], key=f"ms_{char_id}_{lvl}")
                            if st.form_submit_button("Save Slots", use_container_width=True):
                                set_character_spell_slots(char_id, new_max)
                                st.session_state["success_message"] = "Spell slots saved."
                                st.rerun()

            with spells_col:
                with st.container(border=True):
                    character_spells = get_character_spells(char_id)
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
                                    cast_key = f"spcast_cantrip_prep_{char_id}_{spell['id']}"
                                    with st.expander(f'{spell["name"]} — Cantrip ({spell["casting_time"]})'):
                                        st.caption(f'{spell["school"]} · {spell["spell_range"]} · {spell["components"]} · {spell["duration"]}')
                                        if spell["damage"] or spell["saving_throw"]:
                                            st.write(f'**Damage:** {spell["damage"] or "—"} | **Save:** {spell["saving_throw"] or "—"}')
                                        st.write(spell["description"])

                                        st.button(
                                            "Cast Cantrip",
                                            key=cast_key,
                                            use_container_width=True,
                                            on_click=handle_cast_spell,
                                            args=(char_id, dict(spell), 0, 0, 0, cast_key),
                                        )

                            if prepared_leveled:
                                st.caption("PREPARED SPELLS")
                                for spell in prepared_leveled:
                                    lvl = spell["level"]
                                    slot_info = slots.get(lvl, {"max_slots": 0, "used_slots": 0})
                                    max_s = slot_info["max_slots"]
                                    used_s = slot_info["used_slots"]
                                    rem_s = max_s - used_s
                                    cast_key = f"spcast_prep_{char_id}_{spell['id']}"

                                    with st.expander(f'{spell["name"]} — Lvl {lvl} ({spell["casting_time"]})'):
                                        st.caption(f'{spell["school"]} · {spell["spell_range"]} · {spell["components"]} · {spell["duration"]}')
                                        if spell["damage"] or spell["saving_throw"]:
                                            st.write(f'**Damage:** {spell["damage"] or "—"} | **Save:** {spell["saving_throw"] or "—"}')
                                        st.write(spell["description"])

                                        p_cast, p_unp = st.columns(2)
                                        with p_cast:
                                            cast_lbl = f"Cast ({rem_s}/{max_s})" if max_s > 0 else "Cast (0/0)"
                                            st.button(
                                                cast_lbl,
                                                key=cast_key,
                                                disabled=(rem_s <= 0),
                                                use_container_width=True,
                                                on_click=handle_cast_spell,
                                                args=(char_id, dict(spell), lvl, used_s, max_s, cast_key),
                                            )

                                        with p_unp:
                                            if st.button(
                                                "Unprepare",
                                                key=f"unp_{char_id}_{spell['id']}",
                                                use_container_width=True,
                                            ):
                                                update_spell_prepared(char_id, spell["id"], False)
                                                st.rerun()

                    with tab_known:
                        if not character_spells:
                            st.info("No known spells yet. Head to **Spell Library** to add some.")
                        else:
                            for spell in character_spells:
                                lvl = spell["level"]
                                lvl_lbl = "Cantrip" if lvl == 0 else f"Lvl {lvl}"
                                badge = "Always Ready" if lvl == 0 else ("⭐ Prepared" if spell["prepared"] else "Known")

                                with st.expander(f'{spell["name"]} — {lvl_lbl} · {badge}'):
                                    st.caption(f'{spell["school"]} · {spell["casting_time"]} · {spell["spell_range"]} · {spell["duration"]}')
                                    if spell["damage"] or spell["saving_throw"]:
                                        st.write(f'**Damage:** {spell["damage"] or "—"} | **Save:** {spell["saving_throw"] or "—"}')
                                    st.write(spell["description"])

                                    if lvl > 0:
                                        slot_info = slots.get(lvl, {"max_slots": 0, "used_slots": 0})
                                        max_s = slot_info["max_slots"]
                                        used_s = slot_info["used_slots"]
                                        rem_s = max_s - used_s
                                        cast_key = f"spcast_known_{char_id}_{spell['id']}"

                                        b_cast, b_prep, b_rm = st.columns(3)
                                        with b_cast:
                                            st.button(
                                                "Cast",
                                                key=cast_key,
                                                disabled=(rem_s <= 0),
                                                use_container_width=True,
                                                on_click=handle_cast_spell,
                                                args=(char_id, dict(spell), lvl, used_s, max_s, cast_key),
                                            )
                                        with b_prep:
                                            lbl = "Unprepare" if spell["prepared"] else "Prepare"
                                            if st.button(
                                                lbl,
                                                key=f"tp_{char_id}_{spell['id']}",
                                                use_container_width=True,
                                            ):
                                                update_spell_prepared(char_id, spell["id"], not bool(spell["prepared"]))
                                                st.rerun()
                                        with b_rm:
                                            if st.button(
                                                "Remove",
                                                key=f"rm_{char_id}_{spell['id']}",
                                                use_container_width=True,
                                            ):
                                                remove_spell_from_character(char_id, spell["id"])
                                                st.rerun()
                                    else:
                                        cast_key = f"spcast_cantrip_known_{char_id}_{spell['id']}"
                                        b_cast, b_rm = st.columns(2)
                                        with b_cast:
                                            st.button(
                                                "Cast",
                                                key=cast_key,
                                                use_container_width=True,
                                                on_click=handle_cast_spell,
                                                args=(char_id, dict(spell), 0, 0, 0, cast_key),
                                            )
                                        with b_rm:
                                            if st.button(
                                                "Remove",
                                                key=f"rm_{char_id}_{spell['id']}",
                                                use_container_width=True,
                                            ):
                                                remove_spell_from_character(char_id, spell["id"])
                                                st.rerun()

            # Fixed hidden slots at the bottom of the fragment so nothing above shifts
            render_pending_feedback("sb")

        render_spellbook(selected_id, character)
# -------------------------
# PAGE 3: SPELL LIBRARY (BROWSE, CREATE, EDIT, DELETE)
# -------------------------
elif page == "Spell Library":

    st.markdown("### 📚 Shared Spell Library")
    all_spells = get_spells()
    sound_files = list_sound_files()
    up_nonce = st.session_state.get("sfx_upload_nonce", 0)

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
                custom_sfx = dict(spell).get("sound_file")
                sfx_part = f' · 🔊 {custom_sfx}' if custom_sfx else ""
                with st.expander(f'{spell["name"]} — {lvl_lbl} ({spell["ruleset"]})'):
                    st.caption(
                        f'{spell["school"]} · {spell["casting_time"]} · {spell["spell_range"]} '
                        f'· {spell["components"]} · {spell["duration"]}{sfx_part}'
                    )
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

            s1, s2 = st.columns(2)
            with s1:
                sound_choice = st.selectbox(
                    "Sound Effect",
                    options=[""] + sound_files,
                    format_func=lambda f: "Auto (match by name/damage)" if f == "" else f,
                    key=f"create_sfx_sel_{up_nonce}",
                )
            with s2:
                sound_upload = st.file_uploader(
                    "Or upload new (.mp3, .wav, .ogg)",
                    type=["mp3", "wav", "ogg"],
                    key=f"create_sfx_up_{up_nonce}",
                )
            st.caption("An uploaded clip is saved to `sounds/` and overrides the dropdown above.")

            if st.form_submit_button("Save Spell", type="primary"):
                clean_name = spell_name.strip()
                if not clean_name or not description.strip():
                    st.error("Spell name and description are required.")
                elif spell_exists(clean_name, ruleset):
                    st.error(f'"{clean_name}" ({ruleset}) already exists in the library.')
                else:
                    chosen_sound = (
                        save_uploaded_sound(sound_upload)
                        if sound_upload is not None
                        else (sound_choice or None)
                    )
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
                        "sound_file": chosen_sound,
                    })
                    if selected_id:
                        add_spell_to_character(selected_id, new_id)
                    st.session_state["sfx_upload_nonce"] = up_nonce + 1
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

            current_sound = dict(sel_spell).get("sound_file") or ""
            preview_path = pick_spell_sound(sel_spell)
            if current_sound and (SOUNDS_DIR / current_sound).exists():
                sfx_status = f"Current SFX: **{current_sound}** *(custom)*"
            elif current_sound:
                fallback_note = f", falling back to **{preview_path.name}**" if preview_path else ""
                sfx_status = f"Saved SFX **{current_sound}** is missing from `sounds/`{fallback_note}"
            elif preview_path:
                sfx_status = f"Current SFX: **{preview_path.name}** *(auto-matched)*"
            else:
                sfx_status = "Current SFX: **None** *(pick or upload one below)*"

            # Preview lives outside the form since Streamlit forms only allow submit buttons
            pv1, pv2 = st.columns([2.2, 1], vertical_alignment="center")
            with pv1:
                st.caption(sfx_status)
            with pv2:
                if st.button(
                    "🔊 Test Sound",
                    key=f"test_sfx_{sel_spell_id}",
                    disabled=(preview_path is None),
                    use_container_width=True,
                ):
                    if not st.session_state.get("sfx_enabled", True):
                        st.warning("Turn on **Spell SFX** in the sidebar to hear previews.")
                    else:
                        queue_spell_sound(sel_spell)
                        st.rerun()

            edit_sound_options = [""] + sound_files
            if current_sound and current_sound not in edit_sound_options:
                edit_sound_options.append(current_sound)
            default_sound_idx = (
                edit_sound_options.index(current_sound)
                if current_sound in edit_sound_options
                else 0
            )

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

                s1, s2 = st.columns(2)
                with s1:
                    e_sound_choice = st.selectbox(
                        "Sound Effect",
                        options=edit_sound_options,
                        index=default_sound_idx,
                        format_func=lambda f: (
                            "Auto (match by name/damage)" if f == ""
                            else (f"{f} (file missing)" if f not in sound_files else f)
                        ),
                        key=f"edit_sfx_sel_{sel_spell_id}_{up_nonce}",
                    )
                with s2:
                    e_sound_upload = st.file_uploader(
                        "Or upload new (.mp3, .wav, .ogg)",
                        type=["mp3", "wav", "ogg"],
                        key=f"edit_sfx_up_{sel_spell_id}_{up_nonce}",
                    )
                st.caption("Pick **Auto** to fall back to keyword matching, or upload a new clip to add it to `sounds/` and assign it.")

                if st.form_submit_button("Save Spell Changes", type="primary"):
                    clean_e = e_name.strip()
                    if not clean_e or not e_desc.strip():
                        st.error("Spell name and description are required.")
                    elif spell_exists(clean_e, e_rule, exclude_id=sel_spell_id):
                        st.error(f'Another "{clean_e}" ({e_rule}) already exists.')
                    else:
                        chosen_sound = (
                            save_uploaded_sound(e_sound_upload)
                            if e_sound_upload is not None
                            else (e_sound_choice or None)
                        )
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
                            "sound_file": chosen_sound,
                        })
                        st.session_state["sfx_upload_nonce"] = up_nonce + 1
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
if page != "Spellbook":
    render_pending_feedback("app")