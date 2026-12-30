import base64
import html
import io
import json
import os
import re
import shutil
from pathlib import Path

import streamlit as st
from PIL import Image
from streamlit_cropper import st_cropper

from database.db import (
    initialize_database,
    create_character,
    get_characters,
    get_character,
    update_character,
    update_character_details,
    update_character_currency,
    update_character_backstory,
    update_character_notes,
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
    get_character_attacks,
    create_character_attack,
    update_character_attack,
    delete_character_attack,
    get_character_equipment,
    create_character_equipment,
    update_character_equipment,
    delete_character_equipment,
    get_character_treasure,
    create_character_treasure,
    update_character_treasure,
    delete_character_treasure,
)

# -------------------------
# CONSTANTS & CONFIG
# -------------------------
REPO_SOUNDS_DIR = Path(__file__).parent / "sounds"
DATA_DIR = Path(os.getenv("DATA_DIR", str(Path(__file__).parent)))
SOUNDS_DIR = DATA_DIR / "sounds"
SOUNDS_DIR.mkdir(parents=True, exist_ok=True)

if SOUNDS_DIR != REPO_SOUNDS_DIR and REPO_SOUNDS_DIR.exists():
    for clip in REPO_SOUNDS_DIR.iterdir():
        dest = SOUNDS_DIR / clip.name
        if clip.is_file() and not dest.exists():
            shutil.copy2(clip, dest)

MIME_TYPES = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
}

ELEMENT_RULES = [
    ("necrotic", ["necrotic", "shadow", "death", "blight", "curse", "wither", "chill touch"]),
    ("radiant", ["radiant", "holy", "sacred", "sun", "dawn", "smite", "divine"]),
    ("psychic", ["psychic", "mind", "mockery", "whisper"]),
    ("force", ["force", "magic missile", "eldritch"]),
    ("thunder", ["thunder", "sonic", "shatter"]),
    ("lightning", ["zap", "lightning", "shock", "volt", "spark", "electric", "storm"]),
    ("poison", ["poison", "venom", "toxic"]),
    ("acid", ["acid", "corros"]),
    ("ice", ["ice", "frost", "cold", "freez", "chill", "blizzard"]),
    ("fire", ["fire", "flame", "burn", "inferno", "meteor", "ember", "lava"]),
    ("heal", ["heal", "cure", "restor", "mending", "revive"]),
    ("slashing", ["slashing", "sword", "axe", "scimitar", "blade"]),
    ("piercing", ["piercing", "bow", "longbow", "shortbow", "crossbow", "dagger", "spear", "rapier", "arrow"]),
    ("blunt", ["bludgeoning", "blunt", "hammer", "warhammer", "mace", "club", "maul", "flail"]),
]

ELEMENT_PALETTES = {
    "fire": {
        "border": "#ff5a00",
        "glow1": "#ff6a00",
        "glow2": "#ffd000",
        "glow3": "#b81d00",
        "ring": "rgba(255, 110, 15, 0.95)",
        "sheen": (
            "radial-gradient(circle at 20% 85%, #ffd24d 0 2px, transparent 3px), "
            "radial-gradient(circle at 50% 90%, #ff7b00 0 2.5px, transparent 3.5px), "
            "radial-gradient(circle at 80% 82%, #ffdf6e 0 2px, transparent 3px), "
            "linear-gradient(0deg, rgba(255, 90, 0, 0.38), rgba(255, 208, 0, 0.08) 65%, transparent)"
        ),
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
        "sheen": (
            "radial-gradient(circle at 30% 70%, rgba(201, 255, 84, 0.55) 0 4px, transparent 10px), "
            "radial-gradient(circle at 70% 35%, rgba(110, 230, 55, 0.5) 0 5px, transparent 12px)"
        ),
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

CONDITIONS_URL = "https://www.dndbeyond.com/sources/dnd/basic-rules-2014/appendix-a-conditions"

CONDITION_INFO = {
    "Blinded": [
        "Can't see; automatically fails any ability check that requires sight.",
        "Attack rolls against the creature have advantage; the creature's attack rolls have disadvantage.",
    ],
    "Charmed": [
        "Can't attack the charmer or target them with harmful abilities or magical effects.",
        "The charmer has advantage on any ability check to interact socially with the creature.",
    ],
    "Concentration": [
        "Spellcasting rule (not in Appendix A): ends if you cast another spell requiring concentration.",
        "Taking damage requires a CON save (DC 10 or half the damage, whichever is higher).",
        "Ends immediately if you are incapacitated or die.",
    ],
    "Deafened": [
        "Can't hear; automatically fails any ability check that requires hearing.",
    ],
    "Exhaustion": [
        "Lv 1: Disadvantage on ability checks.",
        "Lv 2: Speed halved.",
        "Lv 3: Disadvantage on attack rolls and saving throws.",
        "Lv 4: Hit point maximum halved.",
        "Lv 5: Speed reduced to 0.",
        "Lv 6: Death. (Long rest with food & drink reduces by 1 level.)",
    ],
    "Frightened": [
        "Disadvantage on ability checks and attack rolls while the source of fear is in line of sight.",
        "Can't willingly move closer to the source of its fear.",
    ],
    "Grappled": [
        "Speed becomes 0, and can't benefit from any bonus to speed.",
        "Ends if the grappler is incapacitated or an effect pulls the creature out of reach.",
    ],
    "Incapacitated": [
        "Can't take actions or reactions.",
    ],
    "Invisible": [
        "Impossible to see without magic or a special sense; heavily obscured for hiding (still detectable by noise/tracks).",
        "Attack rolls against the creature have disadvantage; the creature's attack rolls have advantage.",
    ],
    "Paralyzed": [
        "Incapacitated (no actions/reactions) and can't move or speak.",
        "Automatically fails STR and DEX saving throws.",
        "Attack rolls against have advantage; hits from within 5 ft are critical hits.",
    ],
    "Petrified": [
        "Turned to solid inanimate substance (10× weight; stops aging); incapacitated, can't move/speak, unaware.",
        "Automatically fails STR and DEX saves; attack rolls against have advantage.",
        "Resistance to all damage; immune to poison and disease (existing ones are suspended).",
    ],
    "Poisoned": [
        "Disadvantage on attack rolls and ability checks.",
    ],
    "Prone": [
        "Can only crawl, or spend half movement speed to stand up.",
        "Disadvantage on attack rolls.",
        "Attacks against have advantage if within 5 ft; otherwise disadvantage.",
    ],
    "Restrained": [
        "Speed becomes 0, and can't benefit from any bonus to speed.",
        "Attack rolls against have advantage; the creature's attack rolls have disadvantage.",
        "Disadvantage on DEX saving throws.",
    ],
    "Stunned": [
        "Incapacitated (no actions/reactions), can't move, and can speak only falteringly.",
        "Automatically fails STR and DEX saving throws.",
        "Attack rolls against the creature have advantage.",
    ],
    "Unconscious": [
        "Incapacitated, can't move/speak, unaware; drops what it's holding and falls prone.",
        "Automatically fails STR and DEX saving throws.",
        "Attack rolls against have advantage; hits from within 5 ft are critical hits.",
    ],
}

SPELL_SCHOOLS = [
    "Abjuration", "Conjuration", "Divination",
    "Enchantment", "Evocation", "Illusion",
    "Necromancy", "Transmutation",
]

SPELL_RULESETS = ["2024", "2014", "Both", "Homebrew"]
SPELL_SOURCES = ["Official", "Homebrew"]

ATTACK_CATEGORIES = ["Weapon", "Wand", "Staff", "Spell Attack", "Other"]

CURRENCIES = [
    ("cp", "CP"),
    ("sp", "SP"),
    ("ep", "EP"),
    ("gp", "GP"),
    ("pp", "PP"),
]

TREASURE_CATEGORIES = [
    "Gem / Jewel",
    "Art Object",
    "Heirloom / Relic",
    "Magic Trinket",
    "Document / Map",
    "Other",
]

AUDIO_UNLOCK_HTML = """
<script>
(function() {
    let win = window;
    try {
        if (window.parent && window.parent.document) {
            win = window.parent;
        }
    } catch (e) {
        win = window;
    }

    if (win.__dndCleanup) { try { win.__dndCleanup(); } catch (e) {} }
    win.__dndAudioCtx = null;
    win.__dndAudioEl = null;
    win.__dndAudioElUnlocked = false;
    win.__dndLastSfxNonce = -1;
    win.__dndAudioCache = win.__dndAudioCache || {};

    function setPlaybackSession() {
        try {
            if (win.navigator && win.navigator.audioSession) {
                win.navigator.audioSession.type = "playback";
            }
        } catch (e) {}
    }

    function getAudioCtx() {
        const AudioCtx = win.AudioContext || win.webkitAudioContext;
        if (!AudioCtx) return null;
        if (!win.__dndAudioCtx || win.__dndAudioCtx.state === "closed") {
            win.__dndAudioCtx = new AudioCtx();
        }
        return win.__dndAudioCtx;
    }

    function getSharedAudioEl() {
        if (!win.__dndAudioEl) {
            const el = win.document.createElement("audio");
            el.preload = "auto";
            el.setAttribute("playsinline", "");
            win.__dndAudioEl = el;
        }
        return win.__dndAudioEl;
    }

    // Valid 10 ms silent 8-bit PCM WAV used to unlock the fallback <audio> element on iOS
    function makeSilentWavUrl() {
        if (win.__dndSilentWav) return win.__dndSilentWav;
        const sampleRate = 8000;
        const numSamples = 80;
        const buf = new ArrayBuffer(44 + numSamples);
        const v = new DataView(buf);
        const writeStr = (off, s) => {
            for (let i = 0; i < s.length; i++) v.setUint8(off + i, s.charCodeAt(i));
        };
        writeStr(0, "RIFF");
        v.setUint32(4, 36 + numSamples, true);
        writeStr(8, "WAVE");
        writeStr(12, "fmt ");
        v.setUint32(16, 16, true);
        v.setUint16(20, 1, true);
        v.setUint16(22, 1, true);
        v.setUint32(24, sampleRate, true);
        v.setUint32(28, sampleRate, true);
        v.setUint16(32, 1, true);
        v.setUint16(34, 8, true);
        writeStr(36, "data");
        v.setUint32(40, numSamples, true);
        for (let i = 0; i < numSamples; i++) v.setUint8(44 + i, 128);
        const bytes = new Uint8Array(buf);
        let bin = "";
        for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
        win.__dndSilentWav = "data:audio/wav;base64," + btoa(bin);
        return win.__dndSilentWav;
    }

    function unlockAudio() {
        setPlaybackSession();

        // 1. Unlock / resume Web Audio API (recovers from iOS "interrupted" too)
        try {
            const ctx = getAudioCtx();
            if (ctx && ctx.state !== "running") {
                ctx.resume().catch(() => {});
                const silentBuf = ctx.createBuffer(1, 1, 22050);
                const src = ctx.createBufferSource();
                src.buffer = silentBuf;
                src.connect(ctx.destination);
                src.start(0);
            }
        } catch (e) {}

        // 2. Unlock the shared fallback <audio> element once on a real gesture
        if (!win.__dndAudioElUnlocked) {
            try {
                const el = getSharedAudioEl();
                const wav = makeSilentWavUrl();
                if (!el.src || el.src === wav) {
                    if (el.src !== wav) el.src = wav;
                    const p = el.play();
                    if (p && typeof p.then === "function") {
                        p.then(() => {
                            win.__dndAudioElUnlocked = true;
                            if (el.src === wav) {
                                el.pause();
                                el.currentTime = 0;
                            }
                        }).catch(() => {});
                    }
                }
            } catch (e) {}
        }
    }

    // Keep listening in capture phase so iOS recovers after calls or backgrounding
    ["touchend", "mouseup", "click"].forEach((evt) => {
        win.document.addEventListener(evt, unlockAudio, { capture: true, passive: true });
    });

    function resetAudio() {
        if (win.document.visibilityState !== "visible") return;
        try { if (win.__dndAudioCtx) win.__dndAudioCtx.close(); } catch (e) {}
        win.__dndAudioCtx = null;
        win.__dndAudioEl = null;
        win.__dndAudioElUnlocked = false;
    }
    win.document.addEventListener("visibilitychange", resetAudio);
    win.addEventListener("pageshow", resetAudio);

    let observer = null;
    if (win.matchMedia && win.matchMedia("(pointer: coarse)").matches) {
        const quiet = () => win.document
            .querySelectorAll('[data-baseweb="select"] input')
            .forEach((el) => el.setAttribute("inputmode", "none"));
        observer = new win.MutationObserver(quiet);
        observer.observe(win.document.body, { childList: true, subtree: true });
        quiet();
    }

    win.__dndCleanup = () => {
        ["touchend", "mouseup", "click"].forEach((evt) =>
            win.document.removeEventListener(evt, unlockAudio, { capture: true }));
        win.document.removeEventListener("visibilitychange", resetAudio);
        win.removeEventListener("pageshow", resetAudio);
        if (observer) observer.disconnect();
    };

    function base64ToArrayBuffer(b64) {
        const bin = atob(b64);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        return bytes.buffer;
    }

    function playFallbackEl(b64, mime) {
        try {
            const el = getSharedAudioEl();
            el.pause();
            el.src = "data:" + mime + ";base64," + b64;
            el.currentTime = 0;
            el.play().catch(() => {});
        } catch (e) {}
    }

    win.__dndPlaySound = function(cacheKey, b64, mime, nonce) {
        if (win.__dndLastSfxNonce === nonce) return;
        win.__dndLastSfxNonce = nonce;
        setPlaybackSession();

        const ctx = getAudioCtx();
        if (!ctx) {
            playFallbackEl(b64, mime);
            return;
        }

        const startBuffer = (buffer) => {
            try {
                const src = ctx.createBufferSource();
                src.buffer = buffer;
                src.connect(ctx.destination);
                src.start(0);
            } catch (e) {
                playFallbackEl(b64, mime);
            }
        };

        const runPlay = () => {
            if (win.__dndAudioCache[cacheKey]) {
                startBuffer(win.__dndAudioCache[cacheKey]);
                return;
            }
            const arrBuf = base64ToArrayBuffer(b64);
            // Callback syntax keeps older iOS WebKit versions working
            ctx.decodeAudioData(
                arrBuf,
                (decoded) => {
                    win.__dndAudioCache[cacheKey] = decoded;
                    startBuffer(decoded);
                },
                () => playFallbackEl(b64, mime)
            );
        };

        if (ctx.state === "running") {
            runPlay();
        } else {
            ctx.resume().then(() => {
                if (ctx.state === "running") {
                    runPlay();
                } else {
                    playFallbackEl(b64, mime);
                }
            }).catch(() => playFallbackEl(b64, mime));
        }
    };
})();
</script>
"""


# -------------------------
# HELPERS
# -------------------------
def signed(val):
    return f"+{val}" if val >= 0 else str(val)

def handle_hp_damage(char_id, current_hp, temp_hp):
    amt = st.session_state.get(f"hp_amt_{char_id}", 0)
    if amt > 0:
        absorbed = min(temp_hp, amt)
        new_temp = temp_hp - absorbed
        new_hp = max(0, current_hp - (amt - absorbed))
        update_combat_hp(char_id, new_hp, new_temp)


def handle_hp_heal(char_id, current_hp, max_hp, temp_hp):
    amt = st.session_state.get(f"hp_amt_{char_id}", 0)
    if amt > 0:
        new_hp = min(max_hp, current_hp + amt)
        update_combat_hp(char_id, new_hp, temp_hp)


def handle_hp_temp(char_id, current_hp):
    amt = st.session_state.get(f"hp_amt_{char_id}", 0)
    update_combat_hp(char_id, current_hp, amt)


def handle_conditions_change(char_id):
    update_conditions(char_id, st.session_state.get(f"conds_{char_id}", []))

def build_condition_badges(active_conditions):
    chips = []
    for cond in active_conditions:
        safe_cond = html.escape(str(cond))
        bullets = CONDITION_INFO.get(cond, ["No description available."])
        items_html = "".join(f"<li>{html.escape(line)}</li>" for line in bullets)
        chips.append(
            f'<span class="cond-chip">{safe_cond}'
            f'<details class="cond-tip">'
            f'<summary class="cond-icon" aria-label="{safe_cond} info">i</summary>'
            f'<div class="cond-popover">'
            f'<div class="cond-popover-inner">'
            f'<div class="cond-popover-title">{safe_cond}</div>'
            f'<ul class="cond-popover-list">{items_html}</ul>'
            f'<a class="cond-src" href="{CONDITIONS_URL}" target="_blank" rel="noopener noreferrer">'
            f'Basic Rules (2014): Appendix A</a>'
            f'</div>'
            f'</div>'
            f'</details>'
            f'</span>'
        )
    return "".join(chips)


def format_languages_html(raw_text):
    items = [
        part.strip()
        for chunk in str(raw_text or "").replace(";", ",").splitlines()
        for part in chunk.split(",")
        if part.strip()
    ]
    if not items:
        return '<span class="ft-empty">None listed yet.</span>'
    return "".join(f'<span class="lang-pill">{html.escape(item)}</span>' for item in items)


def format_multiline_html(raw_text, empty_label="None added yet."):
    cleaned = str(raw_text or "").strip()
    if not cleaned:
        return f'<div class="ft-empty">{html.escape(empty_label)}</div>'
    safe_html = html.escape(cleaned).replace("\r\n", "\n").replace("\n", "<br>")
    return f'<div class="ft-body">{safe_html}</div>'


def calc_textarea_height(text, min_h=68, max_h=460, chars_per_line=58):
    raw = str(text or "")
    if not raw.strip():
        return min_h
    lines = 0
    for line in raw.splitlines() or [""]:
        lines += max(1, (len(line) + chars_per_line - 1) // chars_per_line)
    # Streamlit enforces a minimum height of 68px for st.text_area
    return max(68, min(max_h, 30 + lines * 22))


def encode_item_image(uploaded_file, max_size=500):
    img = Image.open(uploaded_file)
    img.thumbnail((max_size, max_size))
    buf = io.BytesIO()
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")
        img.save(buf, format="PNG", optimize=True)
        mime = "image/png"
    else:
        img = img.convert("RGB")
        img.save(buf, format="JPEG", quality=85, optimize=True)
        mime = "image/jpeg"
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:{mime};base64,{b64}"


def build_item_detail_html(description, image_data=None, alt_text="Item image", empty_label="No extra details added yet."):
    cleaned = str(description or "").strip()
    img_html = (
        f'<img class="item-thumb" src="{image_data}" alt="{html.escape(alt_text)}">'
        if image_data else ""
    )
    if cleaned:
        safe_html = html.escape(cleaned).replace("\r\n", "\n").replace("\n", "<br>")
        desc_html = f'<div class="ft-body">{safe_html}</div>'
    else:
        desc_html = "" if image_data else f'<div class="ft-empty">{html.escape(empty_label)}</div>'
    return f'<div class="item-detail">{img_html}<div class="item-desc">{desc_html}</div></div>'


def find_sound(stem):
    for ext in MIME_TYPES:
        path = SOUNDS_DIR / f"{stem}{ext}"
        if path.exists():
            return path
    return None


def pick_spell_sound(spell):
    custom = dict(spell).get("sound_file")
    if custom and (SOUNDS_DIR / custom).exists():
        return SOUNDS_DIR / custom
    element = detect_spell_element(spell)
    stem = "zap" if element == "lightning" else element
    backup = {"earth": "blunt", "wind": "thunder"}.get(element, "magic_default")
    return find_sound(stem) or find_sound(backup) or find_sound("magic") or find_sound("magic_default")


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


NAME_RULES = [
    ("ice", r"\b(ice|frost|freez|cold|chill(?!\w* touch)|blizzard|sleet|snow)"),
    ("earth", r"\b(earth|stone|rock|quake|mud|sand)"),
    ("wind", r"\b(wind\b|gust|whirlwind|air\b)"),
]


def detect_spell_element(spell):
    d = dict(spell)
    name = (d.get("name") or "").lower()
    sound = (d.get("sound_file") or "").lower().replace("_", " ")

    def keyword(text):
        for element, words in ELEMENT_RULES:
            if any(re.search(rf"\b{re.escape(w)}", text) for w in words):
                return element

    by_name = next((e for e, pattern in NAME_RULES if re.search(pattern, name)), None)
    return (keyword(sound) or by_name or keyword((d.get("damage") or "").lower())
            or keyword(f'{name} {(d.get("school") or "").lower()}') or "arcane")


def use_attack(attack, btn_key):
    st.session_state["success_message"] = f'Used {attack["name"]}!'
    trigger_spell_cast({"name": attack["name"], "damage": attack.get("damage_type")}, btn_key)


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


def make_palette(main, light, dark, mode="pulse", angle=None):
    sheen = (
        f"linear-gradient({angle}deg, transparent 42%, {light} 50%, {main} 54%, transparent 62%)"
        if angle is not None
        else f"radial-gradient(circle at center, {light}, transparent 75%)"
    )
    return {"border": main, "glow1": light, "glow2": main, "glow3": dark,
            "ring": main, "sheen": sheen, "mode": mode, "duration": "0.9s"}


ELEMENT_PALETTES.update({
    "force": make_palette("#c44dff", "#f0c2ff", "#6b1f99"),
    "psychic": make_palette("#ff4fa8", "#ffc4e1", "#8a1858"),
    "poison": make_palette("#7fae1f", "#d8f26a", "#3d5708"),
    "thunder": make_palette("#5b7cff", "#dfe6ff", "#22358f", "strike", 90),
    "slashing": make_palette("#c9d1d9", "#ffffff", "#7a1f1f", "strike", 135),
    "piercing": make_palette("#d9b36c", "#fff3d1", "#6e4a1c", "strike", 90),
    "blunt": make_palette("#a8896a", "#f1dfc8", "#4a2e1b", "strike", 180),
})


ELEMENT_PALETTES["earth"] = make_palette("#8b6b3d", "#d9bd86", "#3f2c14", "strike", 180)
ELEMENT_PALETTES["wind"] = make_palette("#8fd6c4", "#effffb", "#3d7f72", "ice", 115)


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
    elif mode == "strike":
        btn_kf = f"""
            @keyframes fx_btn_{nonce} {{
                0%   {{ transform: translateX(0); }}
                15%  {{ transform: translateX(-5px) rotate(-2deg); box-shadow: 0 0 16px {p['glow1']}; }}
                30%  {{ transform: translateX(5px) rotate(2deg); border-color: {p['glow2']}; }}
                50%  {{ transform: translateX(-2px); box-shadow: 0 0 10px {p['glow3']}; }}
                100% {{ transform: translateX(0); box-shadow: none; }}
            }}
        """
        sheen_kf = f"""
            @keyframes fx_sheen_{nonce} {{
                0%   {{ opacity: 1; background-position: 180% 0%; }}
                70%  {{ opacity: 1; }}
                100% {{ opacity: 0; background-position: -80% 0%; }}
            }}
        """
    else:  # pulse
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

    sheen_size = "250% 100%" if mode in ("ice", "strike") else ("100% 180%" if mode == "fire" else "100% 100%")

    return (
        "<style>"
        f"{btn_kf}"
        f"{sheen_kf}"
        f"@keyframes fx_ring_{nonce} {{"
        f"  0%   {{ opacity: 0.95; transform: scale(1); box-shadow: 0 0 0 2px {p['ring']}, 0 0 12px {p['glow2']}; }}"
        f"  65%  {{ opacity: 0.45; transform: scale(1.06, 1.24); box-shadow: 0 0 0 3px {p['glow1']}, 0 0 18px {p['glow3']}; }}"
        f"  100% {{ opacity: 0; transform: scale(1.11, 1.38); box-shadow: 0 0 0 1px transparent; }}"
        f"}}"
        f".st-key-{btn_key} button {{"
        f"  position: relative !important;"
        f"  overflow: visible !important;"
        f"  z-index: 3 !important;"
        f"  animation: fx_btn_{nonce} {dur} ease-out 1 !important;"
        f"}}"
        f".st-key-{btn_key} button::before {{"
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
        f".st-key-{btn_key} button::after {{"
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


ELEMENT_PALETTES["necrotic"] = make_palette("#6e6e6e", "#c4c4c4", "#000000")
ELEMENT_PALETTES["poison"] = make_palette("#8a2be2", "#d3a6ff", "#3b0a63")

FLOATING_ICONS = {"poison": ("\\2620 \\FE0E", "#b45cff"), "heal": ("\\271A", "#2ec474")}
_base_cast_fx_css = build_cast_fx_css


def build_cast_fx_css(btn_key, element, nonce):
    css = _base_cast_fx_css(btn_key, element, nonce)
    if element not in FLOATING_ICONS:
        return css
    icon, color = FLOATING_ICONS[element]
    return css + (
        f"<style>@keyframes fx_icon_{nonce} {{"
        "0% {opacity:0; transform:translate(-50%, 0) scale(.6);}"
        "25% {opacity:1;}"
        "100% {opacity:0; transform:translate(-50%, -48px) scale(1.5);}}"
        f".st-key-{btn_key} {{position:relative; overflow:visible !important;}}"
        f".st-key-{btn_key}::after {{content:'{icon}'; position:absolute; left:50%; top:0;"
        f"z-index:20; pointer-events:none; font-size:1.7rem; color:{color}; opacity:0;"
        f"text-shadow:0 0 10px {color}; animation:fx_icon_{nonce} 1.3s ease-out 1;}}</style>"
    )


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
@st.cache_data(show_spinner=False)
def get_cached_sound_base64(sound_path, modified_ns, file_size):
    """Read and encode a sound once; reuse it on subsequent Streamlit reruns."""
    path = Path(sound_path)
    return base64.b64encode(path.read_bytes()).decode("ascii")


def render_pending_feedback(key_prefix):
    if "success_message" in st.session_state:
        st.toast(st.session_state.pop("success_message"))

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
                stat = sound_path.stat()
                cache_key = f"{sound_path.name}:{stat.st_size}:{stat.st_mtime_ns}"
                mime = MIME_TYPES.get(sound_path.suffix.lower(), "audio/mpeg")
                b64_audio = get_cached_sound_base64(
                    str(sound_path), stat.st_mtime_ns, stat.st_size
                )
                nonce = st.session_state.get("sfx_nonce", 0)
                sfx_slot.iframe(
                    f"""
                    <!-- sfx_nonce: {nonce} -->
                    <script>
                        (function() {{
                            const key = {json.dumps(cache_key)};
                            const b64 = {json.dumps(b64_audio)};
                            const mime = {json.dumps(mime)};
                            const nonce = {nonce};
                            try {{
                                if (window.parent && typeof window.parent.__dndPlaySound === "function") {{
                                    window.parent.__dndPlaySound(key, b64, mime, nonce);
                                    return;
                                }}
                            }} catch (e) {{}}
                            const audio = new Audio("data:" + mime + ";base64," + b64);
                            audio.currentTime = 0;
                            audio.play().catch(() => {{}});
                        }})();
                    </script>
                    """,
                    height=1,
                    width=1,
                )


# -------------------------
# DIALOGS
# -------------------------
@st.dialog("Coins")
def open_coins_dialog(char_id):
    char = dict(get_character(char_id))
    with st.form(f"coins_dialog_{char_id}", border=False):
        values = [
            st.number_input(label, min_value=0, max_value=9999999, step=1,
                            value=int(char.get(key) or 0), key=f"dlg_coin_{key}_{char_id}")
            for key, label in CURRENCIES
        ]
        if st.form_submit_button("Save coins", type="primary", use_container_width=True):
            update_character_currency(char_id, *values)
            st.session_state["success_message"] = "Coins saved."
            st.rerun()


@st.dialog("Edit spell", width="large")
def open_spell_dialog(spell):
    sp = dict(spell)
    sid = sp["id"]

    def pick(label, options, value):
        return st.selectbox(label, options, index=options.index(value) if value in options else 0)

    with st.form(f"dlg_spell_{sid}", border=False):
        name = st.text_input("Spell name", sp["name"])
        level = pick("Level (0 is a cantrip)", list(range(10)), sp["level"])
        school = pick("School", SPELL_SCHOOLS, sp["school"])
        fields = {key: st.text_input(label, sp.get(key) or "") for key, label in (
            ("casting_time", "Casting time"), ("spell_range", "Range"), ("components", "Components"),
            ("duration", "Duration"), ("damage", "Damage"), ("saving_throw", "Saving throw"))}
        desc = st.text_area("Description", sp["description"], height=200)
        ruleset = pick("Ruleset", SPELL_RULESETS, sp["ruleset"])
        source = pick("Source", SPELL_SOURCES, sp["source_type"])
        sounds = [""] + list_sound_files()
        sound = st.selectbox("Sound (blank is automatic)", sounds,
                             index=sounds.index(sp["sound_file"]) if sp.get("sound_file") in sounds else 0)
        upload = st.file_uploader("Or upload a new sound", type=["mp3", "wav", "ogg"])
        if st.form_submit_button("Save changes", type="primary"):
            clean = name.strip()
            if not clean or not desc.strip():
                st.error("Enter a name and a description.")
            elif spell_exists(clean, ruleset, exclude_id=sid):
                st.error(f"{clean} ({ruleset}) already exists.")
            else:
                update_spell(sid, {**fields, "name": clean, "level": level, "school": school,
                                   "description": desc, "ruleset": ruleset, "source_type": source,
                                   "sound_file": save_uploaded_sound(upload) if upload else (sound or None)})
                st.session_state["success_message"] = f"Saved {clean}."
                st.rerun()

    if st.checkbox("Delete this spell from every spellbook", key=f"dlg_confirm_{sid}"):
        if st.button("Delete spell", key=f"dlg_delete_{sid}"):
            delete_spell(sid)
            st.session_state["success_message"] = f"Deleted {sp['name']}."
            st.rerun()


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


@st.dialog("Weapon / Wand / Attack", width="large")
def open_attack_dialog(char_id, attack=None):
    is_edit = attack is not None
    atk_dict = dict(attack) if is_edit else {}
    atk_id = atk_dict.get("id")
    prefix = f"atk_dlg_{char_id}_{atk_id or 'new'}"
    current_img = atk_dict.get("image_data")
    current_cat = atk_dict.get("category") or "Weapon"

    with st.form(f"{prefix}_form", border=False):
        r1, r2 = st.columns([2, 1])
        with r1:
            a_name = st.text_input(
                "Name",
                value=atk_dict.get("name", ""),
                placeholder="e.g., Longsword, Wand of Magic Missiles",
                key=f"{prefix}_name",
            )
        with r2:
            a_cat = st.selectbox(
                "Type",
                ATTACK_CATEGORIES,
                index=ATTACK_CATEGORIES.index(current_cat) if current_cat in ATTACK_CATEGORIES else 0,
                key=f"{prefix}_cat",
            )

        r3, r4 = st.columns([1, 2])
        with r3:
            a_bonus = st.text_input(
                "ATK Bonus",
                value=atk_dict.get("atk_bonus", ""),
                placeholder="e.g., +5, DC 14 DEX, Auto",
                key=f"{prefix}_bonus",
            )
        old_dice, old_type = re.match(
            r"^\s*((?:\d*d\d+|\d+)(?:\s*[+-]\s*(?:\d*d\d+|\d+))*)?\s*(.*)$",
            atk_dict.get("damage_type") or "",
        ).groups()
        types = ["None", "Slashing", "Piercing", "Bludgeoning", "Acid", "Cold", "Fire", "Force",
                 "Lightning", "Necrotic", "Poison", "Psychic", "Radiant", "Thunder", "Other"]
        match = old_type.strip().title()
        chosen = match if match in types else ("Other" if match else "None")

        with r4:
            dice = st.text_input("Damage", value=old_dice or "", placeholder="e.g., 1d4+3", key=f"{prefix}_dice")

        t1, t2 = st.columns(2)
        with t1:
            d_type = st.selectbox("Damage type", types, index=types.index(chosen), key=f"{prefix}_dtype")
        with t2:
            other = st.text_input("If Other, type it here", value=old_type if chosen == "Other" else "",
                                  key=f"{prefix}_other")

        extra = other.strip() if d_type == "Other" else ("" if d_type == "None" else d_type.lower())
        a_dmg = f"{(dice or '').strip()} {extra}".strip()

        a_desc = st.text_area(
            "Description / Backstory / Charges (optional)",
            value=atk_dict.get("description", ""),
            height=calc_textarea_height(atk_dict.get("description", "")),
            placeholder="Properties, charges, backstory, or special notes...",
            key=f"{prefix}_desc",
        )

        if current_img:
            st.markdown(
                f'<img class="item-thumb" src="{current_img}" alt="Current item image">',
                unsafe_allow_html=True,
            )
            rem_img = st.checkbox("Remove current image", key=f"{prefix}_rem_img")
        else:
            rem_img = False

        a_upload = st.file_uploader(
            "Upload image (optional — PNG, JPG, WEBP)",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"{prefix}_img",
        )

        submit_lbl = "Save Changes" if is_edit else "Add Attack / Wand"
        if st.form_submit_button(submit_lbl, type="primary", use_container_width=True):
            clean_name = a_name.strip()
            if not clean_name:
                st.error("Please enter a name.")
            else:
                payload = {
                    "name": clean_name,
                    "category": a_cat,
                    "atk_bonus": a_bonus,
                    "damage_type": a_dmg,
                    "description": a_desc,
                }
                if a_upload is not None:
                    payload["image_data"] = encode_item_image(a_upload)
                elif rem_img:
                    payload["image_data"] = None
                elif not is_edit:
                    payload["image_data"] = None

                if is_edit:
                    update_character_attack(atk_id, payload)
                    st.session_state["success_message"] = f'Updated "{clean_name}".'
                else:
                    create_character_attack(char_id, payload)
                    st.session_state["success_message"] = f'Added "{clean_name}".'
                st.rerun()

    if is_edit:
        st.divider()
        confirm_del = st.checkbox(
            f'Confirm delete "{atk_dict["name"]}"',
            key=f"{prefix}_cdel",
        )
        if st.button(
            "Delete Entry",
            key=f"{prefix}_del",
            disabled=not confirm_del,
            use_container_width=True,
        ):
            delete_character_attack(atk_id)
            st.session_state["success_message"] = f'Deleted "{atk_dict["name"]}".'
            st.rerun()


@st.dialog("Equipment Item", width="large")
def open_equipment_dialog(char_id, item=None):
    is_edit = item is not None
    item_dict = dict(item) if is_edit else {}
    item_id = item_dict.get("id")
    prefix = f"eq_dlg_{char_id}_{item_id or 'new'}"
    current_img = item_dict.get("image_data")

    with st.form(f"{prefix}_form", border=False):
        r1, r2 = st.columns([3, 1])
        with r1:
            e_name = st.text_input(
                "Item Name",
                value=item_dict.get("name", ""),
                placeholder="e.g., Rope (50 ft), Healing Potion, Silver Locket",
                key=f"{prefix}_name",
            )
        with r2:
            e_qty = st.number_input(
                "Qty",
                min_value=1,
                max_value=9999,
                value=int(item_dict.get("quantity") or 1),
                key=f"{prefix}_qty",
            )

        e_desc = st.text_area(
            "Description / Notes (optional)",
            value=item_dict.get("description", ""),
            height=calc_textarea_height(item_dict.get("description", "")),
            placeholder="Weight, effects, where it was found, or backstory...",
            key=f"{prefix}_desc",
        )

        if current_img:
            st.markdown(
                f'<img class="item-thumb" src="{current_img}" alt="Current item image">',
                unsafe_allow_html=True,
            )
            rem_img = st.checkbox("Remove current image", key=f"{prefix}_rem_img")
        else:
            rem_img = False

        e_upload = st.file_uploader(
            "Upload image (optional — PNG, JPG, WEBP)",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"{prefix}_img",
        )

        submit_lbl = "Save Changes" if is_edit else "Add Item"
        if st.form_submit_button(submit_lbl, type="primary", use_container_width=True):
            clean_name = e_name.strip()
            if not clean_name:
                st.error("Please enter an item name.")
            else:
                payload = {
                    "name": clean_name,
                    "quantity": e_qty,
                    "description": e_desc,
                }
                if e_upload is not None:
                    payload["image_data"] = encode_item_image(e_upload)
                elif rem_img:
                    payload["image_data"] = None
                elif not is_edit:
                    payload["image_data"] = None

                if is_edit:
                    update_character_equipment(item_id, payload)
                    st.session_state["success_message"] = f'Updated "{clean_name}".'
                else:
                    create_character_equipment(char_id, payload)
                    st.session_state["success_message"] = f'Added "{clean_name}".'
                st.rerun()

    if is_edit:
        st.divider()
        confirm_del = st.checkbox(
            f'Confirm delete "{item_dict["name"]}"',
            key=f"{prefix}_cdel",
        )
        if st.button(
            "Delete Item",
            key=f"{prefix}_del",
            disabled=not confirm_del,
            use_container_width=True,
        ):
            delete_character_equipment(item_id)
            st.session_state["success_message"] = f'Deleted "{item_dict["name"]}".'
            st.rerun()


@st.dialog("Treasure Item", width="large")
def open_treasure_dialog(char_id, item=None):
    is_edit = item is not None
    item_dict = dict(item) if is_edit else {}
    tr_id = item_dict.get("id")
    prefix = f"tr_dlg_{char_id}_{tr_id or 'new'}"
    current_img = item_dict.get("image_data")
    current_cat = item_dict.get("category") or "Gem / Jewel"

    with st.form(f"{prefix}_form", border=False):
        r1, r2 = st.columns([2, 1])
        with r1:
            t_title = st.text_input(
                "Title",
                value=item_dict.get("title", ""),
                placeholder="e.g., Ruby Signet Ring, Jade Goblet, Royal Deed",
                key=f"{prefix}_title",
            )
        with r2:
            t_cat = st.selectbox(
                "Category",
                TREASURE_CATEGORIES,
                index=TREASURE_CATEGORIES.index(current_cat) if current_cat in TREASURE_CATEGORIES else 0,
                key=f"{prefix}_cat",
            )

        r3, r4 = st.columns([1, 2])
        with r3:
            t_qty = st.number_input(
                "Qty",
                min_value=1,
                max_value=9999,
                value=int(item_dict.get("quantity") or 1),
                key=f"{prefix}_qty",
            )
        with r4:
            t_val = st.text_input(
                "Est. Value (optional)",
                value=item_dict.get("value_text", ""),
                placeholder="e.g., 250 gp, 50 gp each, Priceless",
                key=f"{prefix}_val",
            )

        t_desc = st.text_area(
            "Description / Origin / Notes (optional)",
            value=item_dict.get("description", ""),
            height=calc_textarea_height(item_dict.get("description", "")),
            placeholder="Where it was found, markings, lore, or potential buyer...",
            key=f"{prefix}_desc",
        )

        if current_img:
            st.markdown(
                f'<img class="item-thumb" src="{current_img}" alt="Current treasure image">',
                unsafe_allow_html=True,
            )
            rem_img = st.checkbox("Remove current image", key=f"{prefix}_rem_img")
        else:
            rem_img = False

        t_upload = st.file_uploader(
            "Upload image (optional — PNG, JPG, WEBP)",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"{prefix}_img",
        )

        submit_lbl = "Save Changes" if is_edit else "Add Treasure"
        if st.form_submit_button(submit_lbl, type="primary", use_container_width=True):
            clean_title = t_title.strip()
            if not clean_title:
                st.error("Please enter a title.")
            else:
                payload = {
                    "title": clean_title,
                    "category": t_cat,
                    "quantity": t_qty,
                    "value_text": t_val,
                    "description": t_desc,
                }
                if t_upload is not None:
                    payload["image_data"] = encode_item_image(t_upload)
                elif rem_img:
                    payload["image_data"] = None
                elif not is_edit:
                    payload["image_data"] = None

                if is_edit:
                    update_character_treasure(tr_id, payload)
                    st.session_state["success_message"] = f'Updated "{clean_title}".'
                else:
                    create_character_treasure(char_id, payload)
                    st.session_state["success_message"] = f'Added "{clean_title}".'
                st.rerun()

    if is_edit:
        st.divider()
        confirm_del = st.checkbox(
            f'Confirm delete "{item_dict["title"]}"',
            key=f"{prefix}_cdel",
        )
        if st.button(
            "Delete Treasure",
            key=f"{prefix}_del",
            disabled=not confirm_del,
            use_container_width=True,
        ):
            delete_character_treasure(tr_id)
            st.session_state["success_message"] = f'Deleted "{item_dict["title"]}".'
            st.rerun()


# -------------------------
# PAGE CONFIG & COMPACT CSS
# -------------------------
st.set_page_config(
    page_title="D&D Companion",
    page_icon=str(Path(__file__).parent / "icon.png"),
    layout="wide",
    initial_sidebar_state="collapsed",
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

        /* Collapse style-only markdown blocks so they add zero flex gap */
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

        /* Outer parchment sheet frame (only main frame keeps a border) */
        .block-container {
            width: calc(100% - 2.5rem) !important;
            max-width: 1450px !important;
            margin: 4.25rem auto 1.25rem auto !important;
            padding: 1.2rem 1.45rem !important;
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

        /* Flat sections: strip nested box borders & fills */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: transparent !important;
            border: none !important;
            border-radius: 0 !important;
            box-shadow: none !important;
            padding: 0.2rem 0 0.45rem 0 !important;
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
            gap: 0.4rem !important;
        }
        [data-testid="stExpander"] summary {
            padding-top: 0.4rem !important;
            padding-bottom: 0.4rem !important;
        }
        [data-testid="stMetric"] {
            padding: 0.2rem 0.35rem !important;
        }
        [data-testid="stMetricLabel"] {
            font-size: 0.78rem !important;
            color: #4a2e1b !important;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.3rem !important;
            color: #24160c !important;
        }
        [data-testid="stMetricDelta"] {
            font-size: 0.75rem !important;
        }
        hr {
            margin: 0.4rem 0 !important;
            border-color: rgba(74, 46, 27, 0.35) !important;
        }

        /* Thin horizontal rules & section headings */
        .section-rule {
            border: none !important;
            border-top: 1px solid rgba(74, 46, 27, 0.32) !important;
            margin: 0.45rem 0 0.35rem 0 !important;
        }
        .section-heading {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            font-family: 'Cinzel', Georgia, serif;
            font-size: 0.88rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            color: #2b180c;
            border-bottom: 1.25px solid rgba(74, 46, 27, 0.42);
            padding-bottom: 2px;
            margin: 0 0 5px 0;
        }
        .section-heading.no-rule {
            border-bottom: none !important;
            padding-bottom: 0 !important;
            margin-bottom: 0 !important;
        }
        .section-hint {
            font-family: Georgia, serif;
            font-size: 0.68rem;
            font-weight: 400;
            font-style: italic;
            letter-spacing: 0;
            text-transform: none;
            color: rgba(74, 46, 27, 0.72);
        }

        /* Column dividers: vertical on wide screens */
        @media (min-width: 641px) {
            .st-key-cs_col_left,
            .st-key-cs_col_mid,
            .st-key-sb_slots_col {
                border-right: 1px solid rgba(74, 46, 27, 0.25) !important;
                padding-right: 0.9rem !important;
            }
        }

        /* Character & Spellbook header typography */
        .char-title, .sb-title {
            font-family: 'Cinzel', Georgia, serif;
            font-size: 1.45rem;
            font-weight: 700;
            color: #2b180c;
            line-height: 1.15;
            margin: 0;
        }
        .char-subtitle, .sb-subtitle {
            font-size: 0.84rem;
            color: #5c3820;
            margin-top: 1px;
        }

        /* Header combat stats: 1 row of 6 (or 5) wide, 2 rows of 3 narrow, unboxed */
        .stat-grid,
        .spell-stat-grid {
            display: grid;
            gap: 0;
            border-top: 1px solid rgba(74, 46, 27, 0.3);
            border-bottom: 1px solid rgba(74, 46, 27, 0.3);
            padding: 3px 0;
        }
        .stat-grid-6 {
            grid-template-columns: repeat(6, minmax(0, 1fr));
        }
        .stat-grid-5 {
            grid-template-columns: repeat(5, minmax(0, 1fr));
        }
        .spell-stat-grid {
            grid-template-columns: repeat(3, minmax(0, 1fr));
            margin-top: 4px;
        }
        .stat-box {
            padding: 2px 4px;
            border: none;
            border-right: 1px solid rgba(74, 46, 27, 0.22);
            background: transparent;
            border-radius: 0;
            text-align: center;
            min-width: 0;
        }
        .stat-box:last-child {
            border-right: none;
        }
        .stat-label {
            font-size: 0.68rem;
            color: #5c3820;
            white-space: nowrap;
        }
        .stat-val {
            font-size: 1.12rem;
            font-weight: 700;
            color: #24160c;
            line-height: 1.15;
        }

        /* Ability scores: unboxed grid separated by thin rules (3x2 wide, 1x6 narrow) */
        .ability-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0;
            border-bottom: 1px solid rgba(74, 46, 27, 0.28);
            padding: 2px 0;
        }
        .ability-card {
            text-align: center;
            background: transparent;
            border: none;
            border-right: 1px solid rgba(74, 46, 27, 0.2);
            border-radius: 0;
            padding: 4px 2px;
            color: #24160c;
        }
        .ability-card:nth-child(3n) {
            border-right: none;
        }
        .ability-card:nth-child(-n+3) {
            border-bottom: 1px solid rgba(74, 46, 27, 0.18);
        }
        .ability-label {
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            color: #5c3820;
        }
        .ability-mod {
            font-size: 1.25rem;
            font-weight: 800;
            line-height: 1.1;
            color: #24160c;
        }
        .ability-score {
            font-size: 0.74rem;
            opacity: 0.72;
        }

        /* Skills 2-column grid (9 rows each on both PC and mobile) */
        .skills-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0;
        }
        .skills-col {
            min-width: 0;
        }
        .skills-col:first-child {
            padding-right: 9px;
            border-right: 1px solid rgba(74, 46, 27, 0.22);
        }
        .skills-col:last-child {
            padding-left: 9px;
        }

        /* Compact skill & saving throw rows (no dots, highlighted proficiencies) */
        .sheet-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 6px;
            padding: 2px 6px 2px 5px;
            border-bottom: 1px solid rgba(74, 46, 27, 0.16);
            border-left: 2.5px solid transparent;
            font-size: 0.85rem;
            line-height: 1.38;
            color: rgba(36, 22, 12, 0.82);
        }
        .sheet-row:last-child {
            border-bottom: none;
        }
        .sheet-row.is-prof {
            font-weight: 700;
            color: #1f1108;
            background: rgba(122, 31, 31, 0.085);
            border-left-color: #7a1f1f;
            border-radius: 0 3px 3px 0;
        }
        .sheet-label {
            min-width: 0;
            flex: 1;
        }
        .prof-star {
            color: #7a1f1f;
            margin-right: 3px;
            font-size: 0.82em;
        }
        .sheet-badge {
            flex-shrink: 0;
            font-weight: 500;
            font-family: monospace;
            font-size: 0.88rem;
            color: rgba(43, 24, 12, 0.82);
        }
        .sheet-row.is-prof .sheet-badge {
            font-weight: 800;
            color: #1f1108;
        }
        .sheet-sub {
            opacity: 0.58;
            font-size: 0.7rem;
            font-weight: 400;
            margin-left: 4px;
        }

        /* Spellbook compact slot row text & non-emoji pips */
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
            font-size: 0.9rem;
            letter-spacing: 0.08em;
            line-height: 1.1;
        }
        .pip-full {
            color: #7a1f1f;
        }
        .pip-empty {
            color: rgba(74, 46, 27, 0.45);
        }
        .pip-pass {
            color: #2b5c2b;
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
        [data-testid="stHorizontalBlock"]:has([class*="st-key-dsp_"]):not(:has([data-testid="stHorizontalBlock"])),
        [data-testid="stHorizontalBlock"]:has([class*="st-key-rm_"]):not(:has([data-testid="stHorizontalBlock"])),
        [data-testid="stHorizontalBlock"]:has([class*="st-key-unp_"]):not(:has([data-testid="stHorizontalBlock"])) {
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            gap: 6px !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-dsp_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"],
        [data-testid="stHorizontalBlock"]:has([class*="st-key-rm_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"],
        [data-testid="stHorizontalBlock"]:has([class*="st-key-unp_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"] {
            flex: 1 1 0 !important;
            width: auto !important;
            min-width: 0 !important;
        }

        /* Compact HP & Rest rows: narrow number input + buttons side-by-side on PC & mobile */
        [data-testid="stHorizontalBlock"]:has([class*="st-key-btn_dmg_"]):not(:has([data-testid="stHorizontalBlock"])),
        [data-testid="stHorizontalBlock"]:has([class*="st-key-sr_"]):not(:has([data-testid="stHorizontalBlock"])) {
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: center !important;
            gap: 5px !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-btn_dmg_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:first-child,
        [data-testid="stHorizontalBlock"]:has([class*="st-key-sr_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:first-child {
            flex: 0 0 56px !important;
            width: 56px !important;
            min-width: 56px !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-btn_dmg_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:not(:first-child),
        [data-testid="stHorizontalBlock"]:has([class*="st-key-sr_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:not(:first-child) {
            flex: 1 1 0 !important;
            width: auto !important;
            min-width: 0 !important;
        }
        [class*="st-key-hp_amt_"] button,
        [class*="st-key-srh_"] button {
            display: none !important;
        }
        [class*="st-key-hp_amt_"] input,
        [class*="st-key-srh_"] input {
            text-align: center !important;
            padding: 0.25rem 0.25rem !important;
        }
        [class*="st-key-btn_dmg_"] button,
        [class*="st-key-btn_heal_"] button,
        [class*="st-key-btn_tmp_"] button {
            padding: 0.25rem 0.3rem !important;
            font-size: 0.8rem !important;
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

        /* Mobile-only layout tweaks: flush margins + horizontal dividers */
        @media (max-width: 640px) {
            .block-container {
                width: calc(100% - 1.5rem) !important;
                margin: 3.75rem auto 0.75rem auto !important;
                padding: 0.85rem !important;
                outline-offset: 3px !important;
                background-size: 28px 28px !important;
            }
            .st-key-cs_col_left,
            .st-key-cs_col_mid,
            .st-key-sb_slots_col {
                border-right: none !important;
                padding-right: 0 !important;
                border-bottom: 1px solid rgba(74, 46, 27, 0.28) !important;
                padding-bottom: 0.6rem !important;
                margin-bottom: 0.2rem !important;
            }
            .stat-grid-6,
            .stat-grid-5 {
                grid-template-columns: repeat(3, minmax(0, 1fr));
                padding: 2px 0;
                margin-top: 4px;
            }
            .stat-grid .stat-box {
                padding: 2px 2px;
                border-right: 1px solid rgba(74, 46, 27, 0.22);
            }
            .stat-grid .stat-box:nth-child(3n),
            .stat-grid .stat-box:last-child {
                border-right: none;
            }
            .stat-grid .stat-box:nth-child(-n+3) {
                border-bottom: 1px solid rgba(74, 46, 27, 0.18);
                padding-bottom: 3px;
            }
            .stat-grid .stat-box:nth-child(n+4) {
                padding-top: 3px;
            }
            .spell-stat-grid {
                margin-top: 4px;
            }
            .stat-label {
                font-size: 0.62rem;
            }
            .stat-val {
                font-size: 0.96rem;
            }
            .ability-grid {
                grid-template-columns: repeat(6, minmax(0, 1fr));
            }
            .ability-card {
                padding: 3px 1px;
                border-bottom: none !important;
                border-right: 1px solid rgba(74, 46, 27, 0.2);
            }
            .ability-card:nth-child(3n) {
                border-right: 1px solid rgba(74, 46, 27, 0.2);
            }
            .ability-card:last-child {
                border-right: none;
            }
            .ability-label {
                font-size: 0.62rem;
            }
            .ability-mod {
                font-size: 1.02rem;
            }
            .ability-score {
                font-size: 0.66rem;
            }
            .skills-col:first-child {
                padding-right: 5px;
            }
            .skills-col:last-child {
                padding-left: 5px;
            }
            .skills-grid .sheet-row {
                font-size: 0.72rem;
                line-height: 1.25;
                padding: 2px 3px 2px 4px;
                gap: 3px;
            }
            .skills-grid .sheet-sub {
                font-size: 0.58rem;
                margin-left: 2px;
            }
            .skills-grid .sheet-badge {
                font-size: 0.76rem;
            }
            .char-title, .sb-title {
                font-size: 1.2rem !important;
                line-height: 1.1 !important;
            }
            .char-subtitle, .sb-subtitle {
                font-size: 0.74rem !important;
                margin-top: 1px !important;
            }
        }

        /* Hidden SFX & FX slot containers (1x1 keeps mobile browsers executing scripts) */
        .st-key-sfx_unlock_slot,
        .st-key-sb_sfx_slot,
        .st-key-app_sfx_slot,
        .st-key-sb_fx_slot,
        .st-key-app_fx_slot {
            position: fixed !important;
            bottom: 0 !important;
            right: 0 !important;
            width: 1px !important;
            height: 1px !important;
            margin: 0 !important;
            padding: 0 !important;
            overflow: hidden !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }

        /* Stop Streamlit's negative margin from overlapping sections */
        [data-testid="stMarkdownContainer"],
        [data-testid="stMarkdownContainer"] p:last-child {
            margin-bottom: 0 !important;
        }
        .section-heading {
            margin-top: 4px !important;
        }
        /* The section rule already draws this line */
        .stat-grid {
            margin-top: 0 !important;
            border-bottom: none !important;
        }
        /* Center the name beside the portrait */
        .stApp [data-testid="stHorizontalBlock"]:has([class*="st-key-portrait_btn_"]):not(:has([data-testid="stHorizontalBlock"])) {
            align-items: center !important;
        }

        /* Hit Points header + inline condition chips with hover/tap info popovers */
        .st-key-cs_col_right [data-testid="stElementContainer"]:has(.hp-heading),
        .st-key-cs_col_right [data-testid="stMarkdownContainer"]:has(.hp-heading) {
            overflow: visible !important;
            position: relative;
            z-index: 30;
        }
        .section-heading.hp-heading {
            position: relative;
            flex-wrap: wrap;
            align-items: center;
            gap: 4px 8px;
            overflow: visible;
        }
        .hp-right {
            display: inline-flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: flex-end;
            gap: 4px 6px;
            margin-left: auto;
            font-family: Georgia, serif;
            letter-spacing: 0;
            text-transform: none;
        }
        .hp-val {
            font-size: 1.05rem;
            font-weight: 800;
            color: #24160c;
            white-space: nowrap;
        }
        .cond-chip {
            display: inline-flex;
            align-items: center;
            gap: 3px;
            padding: 1px 3px 1px 6px;
            border-radius: 999px;
            background: rgba(122, 31, 31, 0.12);
            border: 1px solid rgba(122, 31, 31, 0.38);
            color: #7a1f1f;
            font-size: 0.72rem;
            font-weight: 700;
            line-height: 1.3;
            white-space: nowrap;
        }
        .cond-tip {
            display: inline-block;
            position: static;
            margin: 0;
            line-height: 1;
        }
        .cond-icon {
            list-style: none;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 14px;
            height: 14px;
            border-radius: 50%;
            background: #7a1f1f;
            color: #f6e8c8;
            font-family: Georgia, serif;
            font-size: 0.64rem;
            font-style: italic;
            font-weight: 700;
            line-height: 1;
            cursor: pointer;
            user-select: none;
        }
        .cond-icon::-webkit-details-marker {
            display: none;
        }
        .cond-icon::marker {
            content: "";
        }
        .cond-popover {
            display: none;
            position: absolute;
            top: calc(100% - 2px);
            right: 0;
            width: min(300px, 100%);
            padding-top: 8px;
            z-index: 9999;
            white-space: normal;
            text-align: left;
            font-weight: 400;
        }
        .cond-tip[open] .cond-popover {
            display: block;
        }
        @media (hover: hover) {
            .cond-tip:hover .cond-popover {
                display: block;
            }
        }
        .cond-popover-inner {
            background: #f6e8c8;
            border: 1.5px solid #4a2e1b;
            border-radius: 6px;
            box-shadow: 0 6px 18px rgba(36, 22, 12, 0.28);
            padding: 7px 9px;
            color: #24160c;
            font-size: 0.76rem;
            line-height: 1.35;
        }
        .cond-popover-title {
            font-family: 'Cinzel', Georgia, serif;
            font-size: 0.8rem;
            font-weight: 700;
            color: #7a1f1f;
            border-bottom: 1px solid rgba(74, 46, 27, 0.25);
            padding-bottom: 2px;
            margin-bottom: 4px;
        }
        .cond-popover-list {
            margin: 0;
            padding-left: 14px;
        }
        .cond-popover-list li {
            margin: 2px 0;
        }
        .cond-src {
            display: inline-block;
            margin-top: 5px;
            font-size: 0.68rem;
            color: #7a1f1f;
            text-decoration: underline;
        }
        @media (max-width: 640px) {
            .cond-popover {
                left: 0;
                right: 0;
                width: auto;
            }
        }

        /* Languages, Features & Traits (flat, dynamically sized) */
        .lang-row {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 4px 6px;
            padding: 2px 0 5px 0;
            border-bottom: 1px solid rgba(74, 46, 27, 0.25);
            margin-bottom: 6px;
        }
        .lang-heading {
            font-family: 'Cinzel', Georgia, serif;
            font-size: 0.84rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            color: #2b180c;
            margin-right: 4px;
            white-space: nowrap;
        }
        .lang-pill {
            display: inline-block;
            padding: 1px 7px;
            border-radius: 999px;
            background: rgba(74, 46, 27, 0.1);
            border: 1px solid rgba(74, 46, 27, 0.28);
            color: #24160c;
            font-size: 0.78rem;
            font-weight: 600;
            line-height: 1.35;
        }
        .ft-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0;
            align-items: stretch;
        }
        .ft-col {
            min-width: 0;
        }
        .ft-col:first-child {
            padding-right: 12px;
            border-right: 1px solid rgba(74, 46, 27, 0.25);
        }
        .ft-col:last-child {
            padding-left: 12px;
        }
        .ft-body {
            white-space: pre-wrap;
            overflow-wrap: anywhere;
            font-size: 0.85rem;
            line-height: 1.45;
            color: #24160c;
            padding: 2px 0 4px 0;
        }
        .ft-empty {
            font-size: 0.8rem;
            font-style: italic;
            color: rgba(74, 46, 27, 0.6);
            padding: 2px 0;
        }
        @media (max-width: 640px) {
            .ft-grid {
                grid-template-columns: 1fr;
            }
            .ft-col:first-child {
                padding-right: 0;
                padding-bottom: 8px;
                margin-bottom: 6px;
                border-right: none;
                border-bottom: 1px solid rgba(74, 46, 27, 0.25);
            }
            .ft-col:last-child {
                padding-left: 0;
            }
        }

        /* Attacks, Equipment & Treasure flat parchment layout */
        .st-key-cs_atk_col {
            border-right: 1px solid rgba(74, 46, 27, 0.25) !important;
            padding-right: 0.9rem !important;
        }
        .atk-cols-hint {
            font-size: 0.68rem;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            color: rgba(74, 46, 27, 0.68);
            margin: 0 0 4px 2px;
        }
        .item-stat-line {
            display: flex;
            flex-wrap: wrap;
            gap: 4px 12px;
            font-size: 0.8rem;
            color: #4a2e1b;
            border-bottom: 1px solid rgba(74, 46, 27, 0.2);
            padding-bottom: 4px;
            margin-bottom: 6px;
        }
        .item-detail {
            display: flex;
            flex-wrap: wrap;
            align-items: flex-start;
            gap: 10px;
            margin-bottom: 6px;
        }
        .item-thumb {
            max-width: 140px;
            max-height: 160px;
            width: auto;
            height: auto;
            object-fit: cover;
            border-radius: 4px;
            border: 1.5px solid rgba(74, 46, 27, 0.42);
            background: rgba(255, 248, 230, 0.6);
        }
        .item-desc {
            flex: 1 1 180px;
            min-width: 0;
        }

        /* Keep section heading + small "+ Add" button side-by-side on PC & mobile */
        [data-testid="stHorizontalBlock"]:has([class*="st-key-add_atk_btn_"]):not(:has([data-testid="stHorizontalBlock"])),
        [data-testid="stHorizontalBlock"]:has([class*="st-key-add_eq_btn_"]):not(:has([data-testid="stHorizontalBlock"])),
        [data-testid="stHorizontalBlock"]:has([class*="st-key-add_tr_btn_"]):not(:has([data-testid="stHorizontalBlock"])) {
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: center !important;
            gap: 8px !important;
            border-bottom: 1.25px solid rgba(74, 46, 27, 0.42) !important;
            padding-bottom: 3px !important;
            margin-bottom: 5px !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-add_atk_btn_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:first-child,
        [data-testid="stHorizontalBlock"]:has([class*="st-key-add_eq_btn_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:first-child,
        [data-testid="stHorizontalBlock"]:has([class*="st-key-add_tr_btn_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:first-child {
            flex: 1 1 auto !important;
            width: auto !important;
            min-width: 0 !important;
        }
        [data-testid="stHorizontalBlock"]:has([class*="st-key-add_atk_btn_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:last-child,
        [data-testid="stHorizontalBlock"]:has([class*="st-key-add_eq_btn_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:last-child,
        [data-testid="stHorizontalBlock"]:has([class*="st-key-add_tr_btn_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:last-child {
            flex: 0 0 auto !important;
            width: auto !important;
            min-width: 0 !important;
        }

        /* Currency column (vertical CP/SP/EP/GP/PP on PC, 5-across strip on mobile) */
        [class*="st-key-eq_coins_"] [data-testid="stNumberInput"] {
            display: flex !important;
            flex-direction: row !important;
            align-items: center !important;
            gap: 5px !important;
        }
        [class*="st-key-eq_coins_"] [data-testid="stWidgetLabel"] {
            min-height: 0 !important;
            margin: 0 !important;
            flex: 0 0 26px !important;
            width: 26px !important;
        }
        [class*="st-key-eq_coins_"] [data-testid="stWidgetLabel"] p {
            font-family: 'Cinzel', Georgia, serif !important;
            font-size: 0.72rem !important;
            font-weight: 700 !important;
            color: #2b180c !important;
            margin: 0 !important;
            white-space: nowrap !important;
        }
        [class*="st-key-eq_coins_"] [data-testid="stNumberInputContainer"] {
            flex: 1 1 0 !important;
            min-width: 0 !important;
        }
        [class*="st-key-eq_coins_"] [data-testid="stNumberInput"] button {
            display: none !important;
        }
        [class*="st-key-eq_coins_"] [data-testid="stNumberInput"] input {
            text-align: center !important;
            padding: 0.2rem 0.2rem !important;
            font-size: 0.84rem !important;
        }
        .st-key-cs_eq_cur_col {
            border-right: 1px solid rgba(74, 46, 27, 0.22) !important;
            padding-right: 0.6rem !important;
        }

        @media (max-width: 640px) {
            .st-key-cs_atk_col {
                border-right: none !important;
                padding-right: 0 !important;
                border-bottom: 1px solid rgba(74, 46, 27, 0.28) !important;
                padding-bottom: 0.6rem !important;
                margin-bottom: 0.25rem !important;
            }
            .st-key-cs_eq_cur_col {
                border-right: none !important;
                padding-right: 0 !important;
                border-bottom: 1px solid rgba(74, 46, 27, 0.2) !important;
                padding-bottom: 0.45rem !important;
                margin-bottom: 0.2rem !important;
            }
            [class*="st-key-eq_coins_"][data-testid="stVerticalBlock"],
            [class*="st-key-eq_coins_"] > [data-testid="stVerticalBlock"] {
                display: grid !important;
                grid-template-columns: repeat(5, minmax(0, 1fr)) !important;
                gap: 4px !important;
            }
            [class*="st-key-eq_coins_"] [data-testid="stNumberInput"] {
                flex-direction: column !important;
                align-items: stretch !important;
                gap: 2px !important;
            }
            [class*="st-key-eq_coins_"] [data-testid="stWidgetLabel"] {
                flex: none !important;
                width: 100% !important;
                text-align: center !important;
            }
            .item-thumb {
                max-width: 180px;
                margin: 0 auto;
            }
        }

        /* Backstory & Notes reading layout */
        .bn-read {
            padding: 4px 0 8px 0;
        }
        .bn-read .ft-body {
            font-size: 0.92rem;
            line-height: 1.6;
        }

        /* Progressive enhancement: live auto-grow textareas while typing */
        @supports (field-sizing: content) {
            [class*="st-key-ft_edit_"] textarea {
                field-sizing: content;
                height: auto !important;
                min-height: 68px !important;
                max-height: 460px !important;
            }
            [class*="st-key-bn_edit_"] textarea {
                field-sizing: content;
                height: auto !important;
                min-height: 120px !important;
                max-height: 680px !important;
            }
        }
    </style>
""".replace("%232b180c", "%238c6f45" if st.session_state.get("dark_mode") else "%232b180c"), unsafe_allow_html=True)

@st.cache_resource
def ensure_db_ready():
    initialize_database()
    return True

ensure_db_ready()

with st.container(key="sfx_unlock_slot"):
    st.iframe(AUDIO_UNLOCK_HTML, height=1, width=1)

# -------------------------
# SIDEBAR (BRANDING, CHARACTER PICKER, NAV)
# -------------------------
st.sidebar.markdown("## D&D Companion")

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

def open_subpage(name):
    st.session_state["subpage"] = name


nav = st.sidebar.radio(
    "Pages",
    ["Character Sheet", "Spell Library", "Manage Characters", "Page Settings"],
    key="nav",
    on_change=open_subpage,
    args=(None,),
)
page = st.session_state.get("subpage") or nav

st.session_state.setdefault("sfx_enabled", True)
st.session_state.setdefault("dark_mode", False)

st.markdown("""<style>
[data-testid="stHorizontalBlock"]:has([class*="st-key-add_atk_btn_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:not(:first-child),
[data-testid="stHorizontalBlock"]:has([class*="st-key-add_eq_btn_"]):not(:has([data-testid="stHorizontalBlock"])) > [data-testid="stColumn"]:not(:first-child) {
    flex: 0 0 auto !important; width: auto !important; min-width: 0 !important;
}
[class*="st-key-coinrow_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 4px !important; }
[class*="st-key-coinrow_"] [data-testid="stColumn"] { min-width: 0 !important; }
.stApp button, .stApp summary, .stApp input { touch-action: manipulation; }
@media (pointer: coarse) {
    html body .stApp input, html body .stApp textarea, html body [role="dialog"] input,
    html body [role="dialog"] textarea, html body [data-baseweb="select"] * { font-size: 16px !important; }
}
[class*="st-key-coinrow_"] [data-testid="stNumberInput"] button { display: none !important; }
.stApp [class*="st-key-open_sb_"] button {
    min-height: 3rem !important; background-color: #7a1f1f !important; border: 2px solid #d9b36c !important;
}
.stApp [class*="st-key-open_sb_"] button p { color: #fff3d1 !important; font-size: 1.05rem !important; font-weight: 700 !important; }
</style>""", unsafe_allow_html=True)

if st.session_state["dark_mode"]:
    st.markdown("""<style>
.stApp { background: #17120e !important; }
[data-testid="stSidebar"] { background: #211a14 !important; }
.block-container { background-color: #1f1812 !important; border-color: #8c6f45 !important; outline-color: #8c6f45 !important; }
.stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp summary,
[role="dialog"] p, [role="dialog"] label,
.char-title, .sb-title, .section-heading, .lang-heading, .lang-pill, .hp-val, .stat-val,
.ability-card, .ability-mod, .sheet-row, .sheet-row.is-prof, .sheet-badge,
.sheet-row.is-prof .sheet-badge, .ft-body, .slot-info { color: #ecdcb8 !important; }
.char-subtitle, .sb-subtitle, .stat-label, .ability-label, .section-hint,
.item-stat-line, .atk-cols-hint, .ft-empty { color: #bfa77a !important; }
.sheet-row.is-prof { background: rgba(214,106,90,0.18) !important; border-left-color: #d66a5a !important; }
.prof-star, .pip-full { color: #e07a68 !important; }
.pip-empty { color: #8c7a5c !important; }
.stApp button, [role="dialog"] button, [role="dialog"], [data-testid="stExpander"] summary,
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"],
[data-baseweb="select"] > div, [data-baseweb="popover"] ul, .stApp input, .stApp textarea,
[data-testid="stFileUploaderDropzone"], .cond-popover-inner {
    background-color: #2b2219 !important; color: #ecdcb8 !important;
}
[data-baseweb="popover"] li, .cond-popover-inner, .cond-popover-title { color: #ecdcb8 !important; }
.cond-chip, .cond-src { color: #f0a294 !important; }
[data-testid="stDataFrame"] { filter: invert(0.9) hue-rotate(180deg) sepia(0.25); }
[data-testid="stAlertContainer"], [data-testid="stAlert"] > div {
    background-color: #2b2219 !important; border: 1px solid #8c6f45 !important;
}
[data-testid="stAlert"] p, [data-testid="stAlert"] strong { color: #ecdcb8 !important; }
.section-heading, .sheet-row, .stat-grid, .spell-stat-grid, .stat-box, .ability-grid,
.ability-card, .skills-col, .lang-row, .item-stat-line, .ft-col, hr,
[class*="st-key-cs_"], .st-key-sb_slots_col { border-color: rgba(191,167,122,0.28) !important; }
</style>""", unsafe_allow_html=True)

if st.session_state.get("subpage"):
    st.button("Back to character sheet", key="back_btn", on_click=open_subpage, args=(None,))

# -------------------------
# PAGE 1: CHARACTER SHEET (COMPACT 1-SCREEN LAYOUT)
# -------------------------
if page == "Character Sheet":

    if not character:
        st.info("No characters yet. Open **Manage Characters** in the sidebar to create one.")
    else:
        char_dict = dict(character)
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
                    gap: 12px !important;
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
                .st-key-{btn_key} button {{
                    width: 96px !important;
                    height: 96px !important;
                    min-height: 96px !important;
                    padding: 0 !important;
                    margin: 2px !important;
                    border: 2px solid #2b180c !important;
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
                    font-size: 2.4rem !important;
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
                    font-size: 0.78rem;
                    font-weight: 700;
                    white-space: normal;
                    opacity: 0;
                    transition: opacity 0.16s ease;
                }}
                .st-key-{btn_key} button:hover::after,
                .st-key-{btn_key} button:active::after {{
                    opacity: 1;
                }}
                @media (max-width: 640px) {{
                    [data-testid="stHorizontalBlock"]:has(.st-key-{btn_key}):not(:has([data-testid="stHorizontalBlock"])) {{
                        gap: 8px !important;
                        align-items: flex-start !important;
                    }}
                    .st-key-{btn_key} button {{
                        width: 76px !important;
                        height: 76px !important;
                        min-height: 76px !important;
                    }}
                    .st-key-{btn_key} button p {{
                        font-size: 1.9rem !important;
                    }}
                }}
            </style>
        """, unsafe_allow_html=True)

        st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
        p_col, name_col = st.columns([0.14, 0.86], vertical_alignment="center")

        with p_col:
            if st.button(btn_label, key=btn_key):
                open_portrait_dialog(selected_id, portrait_data)

        with name_col:
            st.markdown(
                f'<div class="char-title">{html.escape(character["name"])}</div>'
                f'<div class="char-subtitle">'
                f'Level {character["level"]} {html.escape(character["species"])} {html.escape(character["character_class"])}'
                f'</div>',
                unsafe_allow_html=True,
            )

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
            f'<div class="stat-grid stat-grid-{len(top_stats)}">{stat_cards_html}</div>',
            unsafe_allow_html=True,
        )

        # --- MAIN 3-COLUMN SHEET ---
        col_left, col_mid, col_right = st.columns([1.0, 1.5, 1.15])

        # LEFT COLUMN: Ability Scores + Saving Throws
        with col_left:
            with st.container(key="cs_col_left"):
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
                st.markdown(
                    '<div class="section-heading"><span>Ability Scores</span></div>'
                    f'<div class="ability-grid">{ab_html}</div>',
                    unsafe_allow_html=True,
                )

                st.markdown('<div style="height: 4px;"></div>', unsafe_allow_html=True)

                save_html = ""
                for ab, full_label in ABILITY_FULL_NAMES.items():
                    mod = calculate_modifier(ability_scores[ab])
                    is_prof = ab in save_profs
                    if is_prof:
                        mod += pb
                    row_cls = "sheet-row is-prof" if is_prof else "sheet-row"
                    star = '<span class="prof-star">★</span>' if is_prof else ""
                    save_html += (
                        f'<div class="{row_cls}">'
                        f'<span class="sheet-label">{star}{full_label}</span>'
                        f'<span class="sheet-badge">{signed(mod)}</span>'
                        f'</div>'
                    )
                st.markdown(
                    '<div class="section-heading">'
                    '<span>Saving Throws</span>'
                    '<span class="section-hint">★ Proficient</span>'
                    '</div>'
                    f'{save_html}',
                    unsafe_allow_html=True,
                )

        # MIDDLE COLUMN: All 18 Skills in 2 CSS columns (9 rows each, PC & mobile)
        with col_mid:
            with st.container(key="cs_col_mid"):
                skill_items = list(SKILLS.items())
                col_htmls = []
                for chunk in (skill_items[:9], skill_items[9:]):
                    rows = ""
                    for skill_name, ab in chunk:
                        mod = calculate_modifier(ability_scores[ab])
                        is_prof = skill_name in skill_profs
                        if is_prof:
                            mod += pb
                        row_cls = "sheet-row is-prof" if is_prof else "sheet-row"
                        star = '<span class="prof-star">★</span>' if is_prof else ""
                        rows += (
                            f'<div class="{row_cls}">'
                            f'<span class="sheet-label">{star}{skill_name}'
                            f'<span class="sheet-sub">{ABILITIES[ab]}</span></span>'
                            f'<span class="sheet-badge">{signed(mod)}</span>'
                            f'</div>'
                        )
                    col_htmls.append(f'<div class="skills-col">{rows}</div>')

                st.markdown(
                    '<div class="section-heading">'
                    '<span>Skills</span>'
                    '<span class="section-hint">★ Proficient</span>'
                    '</div>'
                    f'<div class="skills-grid">{"".join(col_htmls)}</div>',
                    unsafe_allow_html=True,
                )

        # RIGHT COLUMN: HP, Death Saves, Conditions, Rest
        with col_right:
            with st.container(key="cs_col_right"):
                hp_pct = min(1.0, max(0.0, character["current_hp"] / character["max_hp"]))
                temp_badge = (
                    f' <span style="font-size:0.78rem; color:#2b5c2b; font-weight:600;">(+{temp_hp} Temp)</span>'
                    if temp_hp > 0 else ""
                )
                cond_badges_html = build_condition_badges(active_conditions)

                st.markdown(
                    f'<div class="section-heading hp-heading">'
                    f'<span>Hit Points</span>'
                    f'<span class="hp-right">'
                    f'{cond_badges_html}'
                    f'<span class="hp-val">{character["current_hp"]} / {character["max_hp"]}{temp_badge}</span>'
                    f'</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                st.progress(hp_pct)

                c_hp_in, b_dmg, b_heal, b_tmp = st.columns([0.65, 1.0, 0.85, 1.05], vertical_alignment="center")

                with c_hp_in:
                    hp_amt = st.number_input(
                        "HP Amount",
                        min_value=0,
                        max_value=9999,
                        value=1,
                        label_visibility="collapsed",
                        key=f"hp_amt_{selected_id}",
                    )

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
                    st.error("0 HP — Death Saving Throws")
                    succ = character["death_save_successes"]
                    fail = character["death_save_failures"]

                    ds1, ds2, ds3 = st.columns(3)
                    with ds1:
                        st.markdown(
                            f'<div style="font-size:0.8rem; color:#4a2e1b; margin-bottom:2px;">Pass: '
                            f'<span class="pip-pass">{"● " * succ}</span>'
                            f'<span class="pip-empty">{"○ " * (3 - succ)}</span></div>',
                            unsafe_allow_html=True,
                        )
                        if st.button("+Pass", key=f"dsp_{selected_id}", disabled=(succ >= 3 or fail >= 3), use_container_width=True):
                            update_death_saves(selected_id, succ + 1, fail)
                            st.rerun()
                    with ds2:
                        st.markdown(
                            f'<div style="font-size:0.8rem; color:#4a2e1b; margin-bottom:2px;">Fail: '
                            f'<span class="pip-full">{"● " * fail}</span>'
                            f'<span class="pip-empty">{"○ " * (3 - fail)}</span></div>',
                            unsafe_allow_html=True,
                        )
                        if st.button("+Fail", key=f"dsf_{selected_id}", disabled=(succ >= 3 or fail >= 3), use_container_width=True):
                            update_death_saves(selected_id, succ, fail + 1)
                            st.rerun()
                    with ds3:
                        st.caption("Stabilized!" if succ >= 3 else ("Dead" if fail >= 3 else "Reset"))
                        if st.button("Reset", key=f"dsr_{selected_id}", use_container_width=True):
                            update_death_saves(selected_id, 0, 0)
                            st.rerun()

                st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
                with st.expander("Conditions"):
                    st.pills(
                        "Conditions",
                        selection_mode="multi",
                        options=CONDITIONS,
                        default=[c for c in active_conditions if c in CONDITIONS],
                        label_visibility="collapsed",
                        key=f"conds_{selected_id}",
                        on_change=handle_conditions_change,
                        args=(selected_id,),
                    )

                st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
                st.markdown(
                    '<div class="section-heading">'
                    '<span>Rest</span>'
                    '<span class="section-hint">Short Rest Hit Dice HP</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                c_sr_in, r_short, r_long = st.columns([0.65, 1.0, 1.0], vertical_alignment="center")

                with c_sr_in:
                    sr_heal = st.number_input(
                        "Hit Dice HP",
                        min_value=0,
                        max_value=9999,
                        value=0,
                        label_visibility="collapsed",
                        key=f"srh_{selected_id}",
                    )

                with r_short:
                    if st.button("Short Rest", key=f"sr_{selected_id}", use_container_width=True):
                        take_short_rest(selected_id, sr_heal)
                        st.session_state["success_message"] = f'{character["name"]} took a Short Rest.'
                        st.rerun()

                with r_long:
                    if st.button("Long Rest", key=f"lr_{selected_id}", use_container_width=True):
                        take_long_rest(selected_id)
                        st.session_state["success_message"] = f'{character["name"]} completed a Long Rest!'
                        st.rerun()

        st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
        st.button("Open Spellbook", key=f"open_sb_{selected_id}", type="primary",
                  use_container_width=True, on_click=open_subpage, args=("Spellbook",))

        # --- ATTACKS & SPELLCASTING + EQUIPMENT / CURRENCY ---
        st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
        col_atk, col_eq = st.columns([1.05, 1.15])

        with col_atk:
            with st.container(key="cs_atk_col"):
                ah_l, ah_r = st.columns([2.6, 1], vertical_alignment="center")
                with ah_l:
                    st.markdown(
                        '<div class="section-heading no-rule"><span>Attacks & Spellcasting</span></div>',
                        unsafe_allow_html=True,
                    )
                with ah_r:
                    if st.button("+ Add", key=f"add_atk_btn_{selected_id}", use_container_width=False):
                        open_attack_dialog(selected_id)

                attacks = get_character_attacks(selected_id)
                if not attacks:
                    st.markdown(
                        '<div class="ft-empty">No weapons, wands, or attacks added yet.</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        '<div class="atk-cols-hint">Name  —  Atk Bonus  ·  Damage / Type</div>',
                        unsafe_allow_html=True,
                    )
                    for atk in attacks:
                        atk_d = dict(atk)
                        atk_str = atk_d.get("atk_bonus") or "—"
                        dmg_str = atk_d.get("damage_type") or "—"
                        header = f'{atk_d["name"]} — {atk_str} · {dmg_str}'

                        with st.expander(header):
                            st.markdown(
                                f'<div class="item-stat-line">'
                                f'<span><strong>Type:</strong> {html.escape(atk_d.get("category") or "Weapon")}</span>'
                                f'<span><strong>Atk Bonus:</strong> {html.escape(atk_str)}</span>'
                                f'<span><strong>Damage/Type:</strong> {html.escape(dmg_str)}</span>'
                                f'</div>'
                                f'{build_item_detail_html(atk_d.get("description"), atk_d.get("image_data"), atk_d["name"], "No backstory or extra notes yet.")}',
                                unsafe_allow_html=True,
                            )
                            use_col, edit_col = st.columns(2)
                            with use_col:
                                use_key = f"use_atk_{selected_id}_{atk_d['id']}"
                                st.button("Use", key=use_key, type="primary", use_container_width=True,
                                          on_click=use_attack, args=(atk_d, use_key))
                            with edit_col:
                                if st.button("Edit", key=f"edit_atk_{selected_id}_{atk_d['id']}", use_container_width=True):
                                    open_attack_dialog(selected_id, atk_d)

        with col_eq:
            with st.container(key="cs_eq_col"):
                eh_l, eh_coin, eh_tr, eh_r = st.columns([1.8, 0.8, 1, 0.8], vertical_alignment="center")
                with eh_coin:
                    if st.button("Coins", key=f"open_coins_{selected_id}"):
                        open_coins_dialog(selected_id)
                with eh_tr:
                    st.button("Treasure", key=f"open_tr_{selected_id}", on_click=open_subpage, args=("Treasure",))
                with eh_l:
                    st.markdown(
                        '<div class="section-heading no-rule"><span>Equipment</span></div>',
                        unsafe_allow_html=True,
                    )
                with eh_r:
                    if st.button("+ Add", key=f"add_eq_btn_{selected_id}", use_container_width=False):
                        open_equipment_dialog(selected_id)

                item_col = st.container()

                with item_col:
                    equipment = get_character_equipment(selected_id)
                    if not equipment:
                        st.markdown(
                            '<div class="ft-empty">No equipment added yet.</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        for item in equipment:
                            item_d = dict(item)
                            qty = int(item_d.get("quantity") or 1)
                            qty_prefix = f"×{qty} " if qty > 1 else ""
                            with st.expander(f'{qty_prefix}{item_d["name"]}'):
                                st.markdown(
                                    build_item_detail_html(
                                        item_d.get("description"),
                                        item_d.get("image_data"),
                                        item_d["name"],
                                        "No description added yet.",
                                    ),
                                    unsafe_allow_html=True,
                                )
                                if st.button("Edit", key=f"edit_eq_{selected_id}_{item_d['id']}"):
                                    open_equipment_dialog(selected_id, item_d)

        # --- LANGUAGES, FEATURES & TRAITS (DYNAMICALLY SIZED) ---
        raw_languages = char_dict.get("languages") or ""
        raw_features = (char_dict.get("features") or "").strip()
        raw_traits = (char_dict.get("traits") or "").strip()
        raw_ft = "\n\n".join(part for part in (raw_features, raw_traits) if part)

        lang_html = format_languages_html(raw_languages)
        ft_html = format_multiline_html(raw_ft, "No features or traits added yet.")

        st.markdown('<hr class="section-rule">', unsafe_allow_html=True)
        st.markdown(
            f'<div class="lang-row">'
            f'<span class="lang-heading">Languages</span>'
            f'{lang_html}'
            f'</div>'
            f'<div class="section-heading">'
            f'<span>Features & Traits</span>'
            f'<span class="section-hint">Class · Subclass · Species · Background · Feats</span>'
            f'</div>'
            f'{ft_html}',
            unsafe_allow_html=True,
        )

        with st.expander("Edit Languages, Features & Traits"):
            with st.container(key=f"ft_edit_{selected_id}"):
                with st.form(f"edit_ft_form_{selected_id}"):
                    f_lang = st.text_input(
                        "Languages (comma-separated)",
                        value=raw_languages,
                        placeholder="e.g., Common, Elvish, Druidic",
                    )
                    f_ft = st.text_area(
                        "Features & Traits",
                        value=raw_ft,
                        height=calc_textarea_height(raw_ft, min_h=120, max_h=460, chars_per_line=90),
                        placeholder="Class, subclass, species, background, feat abilities, darkvision, senses...",
                    )
                    if st.form_submit_button("Save Languages, Features & Traits", type="primary"):
                        update_character_details(selected_id, f_lang, f_ft, "")
                        st.session_state["success_message"] = "Languages, features & traits saved!"
                        st.rerun()
        st.button("Backstory & Notes", key=f"open_bs_{selected_id}", on_click=open_subpage, args=("Backstory & Notes",))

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
            t_left, t_right = st.columns([2.2, 1], vertical_alignment="center")
            with t_left:
                st.markdown(
                    f'<div class="sb-title">{html.escape(char_row["name"])}\'s Spellbook</div>'
                    f'<div class="sb-subtitle">Level {char_row["level"]} {html.escape(char_row["character_class"])}</div>',
                    unsafe_allow_html=True,
                )
            with t_right:
                if st.button("Reset Slots", key=f"sb_lr_{char_id}", use_container_width=False):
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

            st.markdown('<hr class="section-rule">', unsafe_allow_html=True)

            # 2-Column Layout on PC / Stacked on Mobile
            slots_col, spells_col = st.columns([1.15, 1.65])

            with slots_col:
                with st.container(key="sb_slots_col"):
                    st.markdown('<div class="section-heading"><span>Spell Slots</span></div>', unsafe_allow_html=True)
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
                                pips = (
                                    f'<span class="pip-full">{"●" * rem}</span>'
                                    f'<span class="pip-empty">{"○" * used_s}</span>'
                                )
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

                    with st.expander("Configure Spell Slots"):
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
                            badge = "Always Ready" if lvl == 0 else ("★ Prepared" if spell["prepared"] else "Known")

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
# PAGE 3: TREASURE & VALUABLES
# -------------------------
elif page == "Treasure":

    if not character:
        st.info("Create a character in **Manage Characters** first.")
    else:
        st.markdown(
            f'<div class="sb-title">{html.escape(character["name"])}\'s Treasure</div>'
            f'<div class="sb-subtitle">'
            f'Level {character["level"]} {html.escape(character["species"])} {html.escape(character["character_class"])}'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<hr class="section-rule">', unsafe_allow_html=True)

        th_l, th_r = st.columns([3, 1], vertical_alignment="center")
        with th_l:
            st.markdown(
                '<div class="section-heading no-rule"><span>Treasure & Valuables</span></div>',
                unsafe_allow_html=True,
            )
        with th_r:
            if st.button("+ Add", key=f"add_tr_btn_{selected_id}", use_container_width=False):
                open_treasure_dialog(selected_id)

        treasures = get_character_treasure(selected_id)

        if not treasures:
            st.markdown(
                '<div class="ft-empty">No treasure logged yet. Click <strong>+ Add</strong> to record gems, art objects, relics, or loot.</div>',
                unsafe_allow_html=True,
            )
        else:
            tf1, tf2 = st.columns([2, 1])
            with tf1:
                tr_search = st.text_input(
                    "Search treasure",
                    key=f"tr_search_{selected_id}",
                    placeholder="Filter by title or description...",
                    label_visibility="collapsed",
                )
            with tf2:
                tr_cat_filter = st.selectbox(
                    "Category",
                    ["All Categories"] + TREASURE_CATEGORIES,
                    key=f"tr_cat_filter_{selected_id}",
                    label_visibility="collapsed",
                )

            q = tr_search.strip().lower()
            filtered_treasure = [
                t for t in treasures
                if (
                    not q
                    or q in (dict(t).get("title") or "").lower()
                    or q in (dict(t).get("description") or "").lower()
                )
                and (
                    tr_cat_filter == "All Categories"
                    or (dict(t).get("category") or "Gem / Jewel") == tr_cat_filter
                )
            ]

            if not filtered_treasure:
                st.info("No treasure matches your filter.")
            else:
                for item in filtered_treasure:
                    tr_d = dict(item)
                    cat = tr_d.get("category") or "Gem / Jewel"
                    qty = int(tr_d.get("quantity") or 1)
                    qty_prefix = f"×{qty} " if qty > 1 else ""
                    val_str = (tr_d.get("value_text") or "").strip()
                    val_suffix = f" — {val_str}" if val_str else ""
                    header = f'{qty_prefix}{tr_d["title"]}{val_suffix}'

                    with st.expander(header):
                        val_display = html.escape(val_str) if val_str else "—"
                        st.markdown(
                            f'<div class="item-stat-line">'
                            f'<span><strong>Category:</strong> {html.escape(cat)}</span>'
                            f'<span><strong>Qty:</strong> {qty}</span>'
                            f'<span><strong>Value:</strong> {val_display}</span>'
                            f'</div>'
                            f'{build_item_detail_html(tr_d.get("description"), tr_d.get("image_data"), tr_d["title"], "No description or notes added yet.")}',
                            unsafe_allow_html=True,
                        )
                        if st.button("Edit", key=f"edit_tr_{selected_id}_{tr_d['id']}"):
                            open_treasure_dialog(selected_id, tr_d)

# -------------------------
# PAGE 4: BACKSTORY & NOTES
# -------------------------
elif page == "Backstory & Notes":

    if not character:
        st.info("Create a character in **Manage Characters** first.")
    else:
        char_dict = dict(character)
        raw_backstory = char_dict.get("backstory") or ""
        raw_notes = char_dict.get("notes") or ""

        st.markdown(
            f'<div class="sb-title">{html.escape(character["name"])}\'s Journal</div>'
            f'<div class="sb-subtitle">'
            f'Level {character["level"]} {html.escape(character["species"])} {html.escape(character["character_class"])}'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<hr class="section-rule">', unsafe_allow_html=True)

        tab_backstory, tab_notes = st.tabs(["Backstory", "Notes"])

        with tab_backstory:
            bs_words = len(raw_backstory.split())
            bs_hint = f"{bs_words} word{'s' if bs_words != 1 else ''}" if bs_words else "Empty"
            st.markdown(
                f'<div class="section-heading">'
                f'<span>Character Backstory</span>'
                f'<span class="section-hint">{bs_hint}</span>'
                f'</div>'
                f'<div class="bn-read">'
                f'{format_multiline_html(raw_backstory, "No backstory written yet.")}'
                f'</div>',
                unsafe_allow_html=True,
            )

            with st.expander("Edit Backstory", expanded=not bool(raw_backstory.strip())):
                with st.container(key=f"bn_edit_bs_{selected_id}"):
                    with st.form(f"edit_backstory_form_{selected_id}", border=False):
                        bs_input = st.text_area(
                            "Backstory",
                            value=raw_backstory,
                            height=calc_textarea_height(raw_backstory, min_h=160, max_h=680, chars_per_line=90),
                            label_visibility="collapsed",
                            placeholder="Origin, family, defining moments, goals, secrets, allies, rivals...",
                        )
                        if st.form_submit_button("Save Backstory", type="primary"):
                            update_character_backstory(selected_id, bs_input)
                            st.session_state["success_message"] = "Backstory saved!"
                            st.rerun()

        with tab_notes:
            nt_words = len(raw_notes.split())
            nt_hint = f"{nt_words} word{'s' if nt_words != 1 else ''}" if nt_words else "Empty"
            st.markdown(
                f'<div class="section-heading">'
                f'<span>Notes</span>'
                f'<span class="section-hint">{nt_hint}</span>'
                f'</div>'
                f'<div class="bn-read">'
                f'{format_multiline_html(raw_notes, "No notes yet.")}'
                f'</div>',
                unsafe_allow_html=True,
            )

            with st.expander("Edit Notes", expanded=not bool(raw_notes.strip())):
                with st.container(key=f"bn_edit_nt_{selected_id}"):
                    with st.form(f"edit_notes_form_{selected_id}", border=False):
                        nt_input = st.text_area(
                            "Notes",
                            value=raw_notes,
                            height=calc_textarea_height(raw_notes, min_h=160, max_h=680, chars_per_line=90),
                            label_visibility="collapsed",
                            placeholder="Session recaps, NPCs, quests, clues, loot to split, reminders...",
                        )
                        if st.form_submit_button("Save Notes", type="primary"):
                            update_character_notes(selected_id, nt_input)
                            st.session_state["success_message"] = "Notes saved!"
                            st.rerun()

# -------------------------
# PAGE 5: SPELL LIBRARY (BROWSE, CREATE, EDIT, DELETE)
# -------------------------
elif page == "Spell Library":

    st.markdown("### Shared Spell Library")
    all_spells = get_spells()
    sound_files = list_sound_files()
    up_nonce = st.session_state.get("sfx_upload_nonce", 0)

    tab_browse, tab_create = st.tabs([
        f"Browse Library ({len(all_spells)})",
        "Create Custom Spell",
    ])

    with tab_browse:
        f1, f2 = st.columns([2, 1])
        with f1:
            search = st.text_input("Search by name", key="lib_search", placeholder="Type a spell name...")
        with f2:
            school = st.selectbox("School", ["All schools"] + SPELL_SCHOOLS, key="lib_school")

        level = st.radio(
            "Level", ["All"] + list(range(10)), horizontal=True, key="lib_level",
            format_func=lambda l: l if l == "All" else ("Cantrip" if l == 0 else f"Level {l}"),
        )
        class_file = Path(__file__).parent / "class_spells.json"
        class_lists = json.loads(class_file.read_text(encoding="utf-8")) if class_file.exists() else {}
        cls = st.selectbox("Class", ["All classes"] + list(class_lists), key="lib_class")
        allowed = {n.lower() for n in class_lists.get(cls, [])}

        shown = [
            s for s in all_spells
            if search.strip().lower() in s["name"].lower()
            and (school == "All schools" or s["school"] == school)
            and (level == "All" or s["level"] == level)
            and (cls == "All classes" or s["name"].lower() in allowed)
        ]

        if not shown:
            st.info("No spells match your filters.")
        else:
            st.caption(f"{len(shown)} spells. Tick a row to read it.")
            event = st.dataframe(
                [{"Name": s["name"], "Level": s["level"], "School": s["school"],
                  "Casting time": s["casting_time"], "Range": s["spell_range"],
                  "Duration": s["duration"], "Components": s["components"].split(" (")[0]}
                 for s in shown],
                hide_index=True, on_select="rerun", selection_mode="single-row",
                key=f"lib_table_{level}_{school}_{search}_{cls}",
            )
            rows = event.selection.rows
            if rows and rows[0] < len(shown):
                spell = shown[rows[0]]
                st.markdown(f"#### {spell['name']}")
                st.caption(f"{spell['school']} · {spell['casting_time']} · {spell['spell_range']} · "
                           f"{spell['components']} · {spell['duration']} · {spell['ruleset']}")
                if spell["damage"] or spell["saving_throw"]:
                    st.write(f"**Damage:** {spell['damage'] or '—'} | **Save:** {spell['saving_throw'] or '—'}")
                st.write(spell["description"])
                test_col, edit_col = st.columns(2)
                with test_col:
                    test_key = f"lib_test_{spell['id']}"
                    st.button("Test sound", key=test_key, on_click=trigger_spell_cast, args=(dict(spell), test_key))
                with edit_col:
                    if st.button("Edit or delete", key=f"lib_edit_{spell['id']}"):
                        open_spell_dialog(spell)
                if selected_id:
                    if spell["id"] in {s["id"] for s in get_character_spells(selected_id)}:
                        st.success(f"Already known by {character['name']}.")
                    elif st.button(f"Add to {character['name']}", key=f"lib_add_{selected_id}_{spell['id']}"):
                        add_spell_to_character(selected_id, spell["id"])
                        st.session_state["success_message"] = f"Added {spell['name']} to {character['name']}."
                        st.rerun()

        with st.expander("Sound check"):
            silent = [x["name"] for x in all_spells
                      if (p := pick_spell_sound(x)) is None or p.stem in ("magic", "magic_default")]
            st.write(f"{len(silent)} spells have no specific sound:")
            st.write(", ".join(silent) or "None")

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

# -------------------------
# PAGE 6: MANAGE CHARACTERS (CREATE, EDIT, DELETE)
# -------------------------
elif page == "Manage Characters":

    st.markdown("### Manage Characters")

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

            custom_species = st.text_input(
                "Custom Species (if Species is set to Other)",
                placeholder="e.g., Aasimar, Tabaxi, Warforged, Genasi",
            )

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
                final_species = custom_species.strip() if species == "Other" else species
                if not name.strip():
                    st.error("Please enter a character name.")
                elif species == "Other" and not final_species:
                    st.error("Please enter a custom species name.")
                else:
                    create_character({
                        "name": name.strip(),
                        "character_class": character_class,
                        "species": final_species,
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

            with st.expander(f'Delete {character["name"]}'):
                confirm_c_del = st.checkbox(f'Permanently delete {character["name"]}', key=f"del_c_{selected_id}")
                if st.button("Delete Character", disabled=not confirm_c_del, type="primary"):
                    delete_character(selected_id)
                    st.session_state["success_message"] = f'{character["name"]} was deleted.'
                    st.rerun()

if page == "Page Settings":
    st.markdown("### Page Settings")

    def save_setting(name):
        st.session_state[name] = st.session_state[f"_{name}"]

    for name, label in (("sfx_enabled", "Spell SFX"), ("dark_mode", "Dark mode")):
        st.toggle(label, value=st.session_state[name], key=f"_{name}", on_change=save_setting, args=(name,))

if page != "Spellbook":
    render_pending_feedback("app")