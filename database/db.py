import json
import sqlite3
from pathlib import Path

import os
import shutil

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DB_PATH = BASE_DIR / "dnd_companion.db"
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR)))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_PATH = DATA_DIR / "dnd_companion.db"

if DATA_DIR != BASE_DIR and not DATABASE_PATH.exists() and REPO_DB_PATH.exists():
    shutil.copy2(REPO_DB_PATH, DATABASE_PATH)


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    conn = get_connection()
    conn.execute("PRAGMA journal_mode=WAL;")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS characters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            character_class TEXT NOT NULL,
            species TEXT NOT NULL,
            level INTEGER NOT NULL,
            max_hp INTEGER NOT NULL,
            current_hp INTEGER NOT NULL,
            armor_class INTEGER NOT NULL,
            initiative INTEGER NOT NULL,
            speed INTEGER NOT NULL,
            strength INTEGER NOT NULL,
            dexterity INTEGER NOT NULL,
            constitution INTEGER NOT NULL,
            intelligence INTEGER NOT NULL,
            wisdom INTEGER NOT NULL,
            charisma INTEGER NOT NULL,
            languages TEXT NOT NULL DEFAULT '',
            features TEXT NOT NULL DEFAULT '',
            traits TEXT NOT NULL DEFAULT '',
            cp INTEGER NOT NULL DEFAULT 0,
            sp INTEGER NOT NULL DEFAULT 0,
            ep INTEGER NOT NULL DEFAULT 0,
            gp INTEGER NOT NULL DEFAULT 0,
            pp INTEGER NOT NULL DEFAULT 0,
            backstory TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT ''
        )
    """)

    # Upgrade older character databases
    columns = [
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(characters)"
        ).fetchall()
    ]

    if "skill_proficiencies" not in columns:
        conn.execute("""
            ALTER TABLE characters
            ADD COLUMN skill_proficiencies TEXT NOT NULL DEFAULT '[]'
        """)

    if "saving_throw_proficiencies" not in columns:
        conn.execute("""
            ALTER TABLE characters
            ADD COLUMN saving_throw_proficiencies TEXT NOT NULL DEFAULT '[]'
        """)

    if "temp_hp" not in columns:
        conn.execute("""
            ALTER TABLE characters
            ADD COLUMN temp_hp INTEGER NOT NULL DEFAULT 0
        """)

    if "death_save_successes" not in columns:
        conn.execute("""
            ALTER TABLE characters
            ADD COLUMN death_save_successes INTEGER NOT NULL DEFAULT 0
        """)

    if "death_save_failures" not in columns:
        conn.execute("""
            ALTER TABLE characters
            ADD COLUMN death_save_failures INTEGER NOT NULL DEFAULT 0
        """)

    if "conditions" not in columns:
        conn.execute("""
            ALTER TABLE characters
            ADD COLUMN conditions TEXT NOT NULL DEFAULT '[]'
        """)

    if "portrait" not in columns:
        conn.execute("""
            ALTER TABLE characters
            ADD COLUMN portrait TEXT
        """)

    if "languages" not in columns:
        conn.execute("""
            ALTER TABLE characters
            ADD COLUMN languages TEXT NOT NULL DEFAULT ''
        """)

    if "features" not in columns:
        conn.execute("""
            ALTER TABLE characters
            ADD COLUMN features TEXT NOT NULL DEFAULT ''
        """)

    if "traits" not in columns:
        conn.execute("""
            ALTER TABLE characters
            ADD COLUMN traits TEXT NOT NULL DEFAULT ''
        """)

    for coin in ("cp", "sp", "ep", "gp", "pp"):
        if coin not in columns:
            conn.execute(f"""
                ALTER TABLE characters
                ADD COLUMN {coin} INTEGER NOT NULL DEFAULT 0
            """)

    for field in ("backstory", "notes"):
        if field not in columns:
            conn.execute(f"""
                ALTER TABLE characters
                ADD COLUMN {field} TEXT NOT NULL DEFAULT ''
            """)

    # Shared spell library
    conn.execute("""
        CREATE TABLE IF NOT EXISTS spells (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            level INTEGER NOT NULL,
            school TEXT NOT NULL,
            casting_time TEXT NOT NULL,
            spell_range TEXT NOT NULL,
            components TEXT NOT NULL,
            duration TEXT NOT NULL,
            description TEXT NOT NULL,
            damage TEXT,
            saving_throw TEXT,
            ruleset TEXT NOT NULL,
            source_type TEXT NOT NULL,
            sound_file TEXT
        )
    """)

    # Upgrade older spell databases
    spell_columns = [
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(spells)"
        ).fetchall()
    ]

    if "sound_file" not in spell_columns:
        conn.execute("""
            ALTER TABLE spells
            ADD COLUMN sound_file TEXT
        """)

    # Individual character spellbooks
    conn.execute("""
        CREATE TABLE IF NOT EXISTS character_spells (
            character_id INTEGER NOT NULL,
            spell_id INTEGER NOT NULL,
            prepared INTEGER NOT NULL DEFAULT 0,

            PRIMARY KEY (character_id, spell_id),

            FOREIGN KEY (character_id)
                REFERENCES characters(id)
                ON DELETE CASCADE,

            FOREIGN KEY (spell_id)
                REFERENCES spells(id)
                ON DELETE CASCADE
        )
    """)

    # Character spell slot tracking
    conn.execute("""
        CREATE TABLE IF NOT EXISTS character_spell_slots (
            character_id INTEGER NOT NULL,
            spell_level INTEGER NOT NULL,
            max_slots INTEGER NOT NULL DEFAULT 0,
            used_slots INTEGER NOT NULL DEFAULT 0,

            PRIMARY KEY (character_id, spell_level),

            FOREIGN KEY (character_id)
                REFERENCES characters(id)
                ON DELETE CASCADE
        )
    """)

    # Character weapons, wands, and custom attacks
    conn.execute("""
        CREATE TABLE IF NOT EXISTS character_attacks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            character_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'Weapon',
            atk_bonus TEXT NOT NULL DEFAULT '',
            damage_type TEXT NOT NULL DEFAULT '',
            description TEXT NOT NULL DEFAULT '',
            image_data TEXT,

            FOREIGN KEY (character_id)
                REFERENCES characters(id)
                ON DELETE CASCADE
        )
    """)

    # Character equipment & gear
    conn.execute("""
        CREATE TABLE IF NOT EXISTS character_equipment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            character_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            description TEXT NOT NULL DEFAULT '',
            image_data TEXT,

            FOREIGN KEY (character_id)
                REFERENCES characters(id)
                ON DELETE CASCADE
        )
    """)

    # Character treasure, gems, art objects & relics
    conn.execute("""
        CREATE TABLE IF NOT EXISTS character_treasure (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            character_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'Gem / Jewel',
            quantity INTEGER NOT NULL DEFAULT 1,
            value_text TEXT NOT NULL DEFAULT '',
            description TEXT NOT NULL DEFAULT '',
            image_data TEXT,

            FOREIGN KEY (character_id)
                REFERENCES characters(id)
                ON DELETE CASCADE
        )
    """)

    conn.commit()
    conn.close()


def create_character(character):
    conn = get_connection()
    character_data = {
        **character,
        "languages": character.get("languages") or "",
        "features": character.get("features") or "",
        "traits": character.get("traits") or "",
    }

    conn.execute("""
        INSERT INTO characters (
            name, character_class, species, level,
            max_hp, current_hp, armor_class, initiative, speed,
            strength, dexterity, constitution,
            intelligence, wisdom, charisma,
            skill_proficiencies, saving_throw_proficiencies,
            languages, features, traits
        )
        VALUES (
            :name, :character_class, :species, :level,
            :max_hp, :current_hp, :armor_class, :initiative, :speed,
            :strength, :dexterity, :constitution,
            :intelligence, :wisdom, :charisma,
            :skill_proficiencies, :saving_throw_proficiencies,
            :languages, :features, :traits
        )
    """, character_data)

    conn.commit()
    conn.close()


def get_characters():
    conn = get_connection()
    characters = conn.execute(
        "SELECT id, name, character_class, level FROM characters ORDER BY name"
    ).fetchall()
    conn.close()

    return characters


def get_character(character_id):
    conn = get_connection()
    character = conn.execute(
        "SELECT * FROM characters WHERE id = ?",
        (character_id,)
    ).fetchone()
    conn.close()

    return character


def update_character(character_id, character):
    conn = get_connection()

    # Convert proficiency lists into JSON text for SQLite
    character = character.copy()

    if isinstance(character["skill_proficiencies"], list):
        character["skill_proficiencies"] = json.dumps(
            character["skill_proficiencies"]
        )

    if isinstance(character["saving_throw_proficiencies"], list):
        character["saving_throw_proficiencies"] = json.dumps(
            character["saving_throw_proficiencies"]
        )

    character["languages"] = character.get("languages")
    character["features"] = character.get("features")
    character["traits"] = character.get("traits")

    conn.execute("""
        UPDATE characters
        SET name = :name,
            character_class = :character_class,
            species = :species,
            level = :level,
            max_hp = :max_hp,
            current_hp = :current_hp,
            armor_class = :armor_class,
            initiative = :initiative,
            speed = :speed,
            strength = :strength,
            dexterity = :dexterity,
            constitution = :constitution,
            intelligence = :intelligence,
            wisdom = :wisdom,
            charisma = :charisma,
            skill_proficiencies = :skill_proficiencies,
            saving_throw_proficiencies = :saving_throw_proficiencies,
            languages = COALESCE(:languages, languages),
            features = COALESCE(:features, features),
            traits = COALESCE(:traits, traits)
        WHERE id = :id
    """, {**character, "id": character_id})

    conn.commit()
    conn.close()


def update_character_details(character_id, languages, features, traits):
    conn = get_connection()

    conn.execute("""
        UPDATE characters
        SET languages = ?,
            features = ?,
            traits = ?
        WHERE id = ?
    """, (
        (languages or "").strip(),
        (features or "").strip(),
        (traits or "").strip(),
        character_id,
    ))

    conn.commit()
    conn.close()


def update_character_currency(character_id, cp, sp, ep, gp, pp):
    conn = get_connection()

    conn.execute("""
        UPDATE characters
        SET cp = ?, sp = ?, ep = ?, gp = ?, pp = ?
        WHERE id = ?
    """, (
        max(0, int(cp)),
        max(0, int(sp)),
        max(0, int(ep)),
        max(0, int(gp)),
        max(0, int(pp)),
        character_id,
    ))

    conn.commit()
    conn.close()


def update_character_backstory(character_id, backstory):
    conn = get_connection()

    conn.execute("""
        UPDATE characters
        SET backstory = ?
        WHERE id = ?
    """, ((backstory or "").strip(), character_id))

    conn.commit()
    conn.close()


def update_character_notes(character_id, notes):
    conn = get_connection()

    conn.execute("""
        UPDATE characters
        SET notes = ?
        WHERE id = ?
    """, ((notes or "").strip(), character_id))

    conn.commit()
    conn.close()


def update_hp(character_id, current_hp):
    conn = get_connection()

    conn.execute(
        "UPDATE characters SET current_hp = ? WHERE id = ?",
        (current_hp, character_id)
    )

    conn.commit()
    conn.close()


def delete_character(character_id):
    conn = get_connection()

    conn.execute(
        "DELETE FROM characters WHERE id = ?",
        (character_id,)
    )

    conn.commit()
    conn.close()


def calculate_modifier(score):
    return (score - 10) // 2


def calculate_proficiency_bonus(level):
    return 2 + (level - 1) // 4


def create_spell(spell):
    conn = get_connection()
    spell_data = {**spell, "sound_file": spell.get("sound_file")}

    cursor = conn.execute("""
        INSERT INTO spells (
            name, level, school, casting_time, spell_range,
            components, duration, description, damage,
            saving_throw, ruleset, source_type, sound_file
        )
        VALUES (
            :name, :level, :school, :casting_time, :spell_range,
            :components, :duration, :description, :damage,
            :saving_throw, :ruleset, :source_type, :sound_file
        )
    """, spell_data)

    spell_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return spell_id


def get_spells():
    conn = get_connection()

    spells = conn.execute("""
        SELECT * FROM spells
        ORDER BY level, name
    """).fetchall()

    conn.close()

    return spells


def get_spell(spell_id):
    conn = get_connection()

    spell = conn.execute("""
        SELECT * FROM spells
        WHERE id = ?
    """, (spell_id,)).fetchone()

    conn.close()

    return spell


def add_spell_to_character(character_id, spell_id):
    conn = get_connection()

    conn.execute("""
        INSERT OR IGNORE INTO character_spells (
            character_id, spell_id, prepared
        )
        VALUES (?, ?, 0)
    """, (character_id, spell_id))

    conn.commit()
    conn.close()


def get_character_spells(character_id):
    conn = get_connection()

    spells = conn.execute("""
        SELECT spells.*, character_spells.prepared
        FROM character_spells
        JOIN spells ON spells.id = character_spells.spell_id
        WHERE character_spells.character_id = ?
        ORDER BY spells.level, spells.name
    """, (character_id,)).fetchall()

    conn.close()

    return spells


def update_spell_prepared(character_id, spell_id, prepared):
    conn = get_connection()

    conn.execute("""
        UPDATE character_spells
        SET prepared = ?
        WHERE character_id = ? AND spell_id = ?
    """, (int(prepared), character_id, spell_id))

    conn.commit()
    conn.close()


def remove_spell_from_character(character_id, spell_id):
    conn = get_connection()

    conn.execute("""
        DELETE FROM character_spells
        WHERE character_id = ? AND spell_id = ?
    """, (character_id, spell_id))

    conn.commit()
    conn.close()


def delete_spell(spell_id):
    conn = get_connection()

    # Remove the spell from every character's spellbook
    conn.execute("""
        DELETE FROM character_spells
        WHERE spell_id = ?
    """, (spell_id,))

    # Delete the spell from the shared spell library
    conn.execute("""
        DELETE FROM spells
        WHERE id = ?
    """, (spell_id,))

    conn.commit()
    conn.close()


def spell_exists(name, ruleset, exclude_id=None):
    conn = get_connection()

    if exclude_id is not None:
        existing = conn.execute("""
            SELECT id FROM spells
            WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))
              AND ruleset = ?
              AND id != ?
        """, (name, ruleset, exclude_id)).fetchone()
    else:
        existing = conn.execute("""
            SELECT id FROM spells
            WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))
              AND ruleset = ?
        """, (name, ruleset)).fetchone()

    conn.close()
    return existing is not None


def update_spell(spell_id, spell):
    conn = get_connection()
    spell_data = {**spell, "id": spell_id}

    if "sound_file" in spell_data:
        conn.execute("""
            UPDATE spells
            SET name = :name,
                level = :level,
                school = :school,
                casting_time = :casting_time,
                spell_range = :spell_range,
                components = :components,
                duration = :duration,
                description = :description,
                damage = :damage,
                saving_throw = :saving_throw,
                ruleset = :ruleset,
                source_type = :source_type,
                sound_file = :sound_file
            WHERE id = :id
        """, spell_data)
    else:
        conn.execute("""
            UPDATE spells
            SET name = :name,
                level = :level,
                school = :school,
                casting_time = :casting_time,
                spell_range = :spell_range,
                components = :components,
                duration = :duration,
                description = :description,
                damage = :damage,
                saving_throw = :saving_throw,
                ruleset = :ruleset,
                source_type = :source_type
            WHERE id = :id
        """, spell_data)

    conn.commit()
    conn.close()


def update_spell_sound(spell_id, sound_file):
    conn = get_connection()

    conn.execute("""
        UPDATE spells
        SET sound_file = ?
        WHERE id = ?
    """, (sound_file, spell_id))

    conn.commit()
    conn.close()


# Standard 5e full-caster slot table (index = caster level 1..20)
FULL_CASTER_SLOTS = {
    1:  {1: 2},
    2:  {1: 3},
    3:  {1: 4, 2: 2},
    4:  {1: 4, 2: 3},
    5:  {1: 4, 2: 3, 3: 2},
    6:  {1: 4, 2: 3, 3: 3},
    7:  {1: 4, 2: 3, 3: 3, 4: 1},
    8:  {1: 4, 2: 3, 3: 3, 4: 2},
    9:  {1: 4, 2: 3, 3: 3, 4: 3, 5: 1},
    10: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2},
    11: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1},
    12: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1},
    13: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 1},
    14: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 1},
    15: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 1, 8: 1},
    16: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 1, 8: 1},
    17: {1: 4, 2: 3, 3: 3, 4: 3, 5: 2, 6: 1, 7: 1, 8: 1, 9: 1},
    18: {1: 4, 2: 3, 3: 3, 4: 3, 5: 3, 6: 1, 7: 1, 8: 1, 9: 1},
    19: {1: 4, 2: 3, 3: 3, 4: 3, 5: 3, 6: 2, 7: 1, 8: 1, 9: 1},
    20: {1: 4, 2: 3, 3: 3, 4: 3, 5: 3, 6: 2, 7: 2, 8: 1, 9: 1},
}

WARLOCK_PACT_SLOTS = {
    1:  {1: 1},
    2:  {1: 2},
    3:  {2: 2},
    4:  {2: 2},
    5:  {3: 2},
    6:  {3: 2},
    7:  {4: 2},
    8:  {4: 2},
    9:  {5: 2},
    10: {5: 2},
    11: {5: 3},
    12: {5: 3},
    13: {5: 3},
    14: {5: 3},
    15: {5: 3},
    16: {5: 3},
    17: {5: 4},
    18: {5: 4},
    19: {5: 4},
    20: {5: 4},
}


def get_default_spell_slots(character_class, level):
    level = max(1, min(20, int(level)))
    slots = {spell_lvl: 0 for spell_lvl in range(1, 10)}

    if character_class in ("Bard", "Cleric", "Druid", "Sorcerer", "Wizard"):
        defaults = FULL_CASTER_SLOTS[level]
    elif character_class in ("Paladin", "Ranger"):
        half_level = (level + 1) // 2
        defaults = FULL_CASTER_SLOTS[half_level]
    elif character_class == "Warlock":
        defaults = WARLOCK_PACT_SLOTS[level]
    else:
        defaults = {}

    slots.update(defaults)
    return slots


def get_character_spell_slots(character_id):
    conn = get_connection()

    rows = conn.execute("""
        SELECT spell_level, max_slots, used_slots
        FROM character_spell_slots
        WHERE character_id = ?
        ORDER BY spell_level
    """, (character_id,)).fetchall()

    conn.close()

    slots = {
        lvl: {"max_slots": 0, "used_slots": 0}
        for lvl in range(1, 10)
    }

    for row in rows:
        slots[row["spell_level"]] = {
            "max_slots": row["max_slots"],
            "used_slots": row["used_slots"],
        }

    return slots


def set_character_spell_slots(character_id, max_slots_by_level):
    conn = get_connection()

    for spell_level, max_slots in max_slots_by_level.items():
        existing = conn.execute("""
            SELECT used_slots FROM character_spell_slots
            WHERE character_id = ? AND spell_level = ?
        """, (character_id, spell_level)).fetchone()

        used_slots = min(existing["used_slots"], max_slots) if existing else 0

        conn.execute("""
            INSERT INTO character_spell_slots (
                character_id, spell_level, max_slots, used_slots
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(character_id, spell_level)
            DO UPDATE SET
                max_slots = excluded.max_slots,
                used_slots = excluded.used_slots
        """, (character_id, spell_level, max_slots, used_slots))

    conn.commit()
    conn.close()


def update_used_spell_slots(character_id, spell_level, used_slots):
    conn = get_connection()

    conn.execute("""
        UPDATE character_spell_slots
        SET used_slots = ?
        WHERE character_id = ? AND spell_level = ?
    """, (used_slots, character_id, spell_level))

    conn.commit()
    conn.close()


def reset_spell_slots(character_id):
    conn = get_connection()

    conn.execute("""
        UPDATE character_spell_slots
        SET used_slots = 0
        WHERE character_id = ?
    """, (character_id,))

    conn.commit()
    conn.close()


SPELLCASTING_ABILITIES = {
    "Bard": "charisma",
    "Cleric": "wisdom",
    "Druid": "wisdom",
    "Paladin": "charisma",
    "Ranger": "wisdom",
    "Sorcerer": "charisma",
    "Warlock": "charisma",
    "Wizard": "intelligence",
}


def get_spellcasting_ability(character_class):
    return SPELLCASTING_ABILITIES.get(character_class)


def update_combat_hp(character_id, current_hp, temp_hp):
    conn = get_connection()

    if current_hp > 0:
        conn.execute("""
            UPDATE characters
            SET current_hp = ?,
                temp_hp = ?,
                death_save_successes = 0,
                death_save_failures = 0
            WHERE id = ?
        """, (current_hp, max(0, temp_hp), character_id))
    else:
        conn.execute("""
            UPDATE characters
            SET current_hp = 0,
                temp_hp = ?
            WHERE id = ?
        """, (max(0, temp_hp), character_id))

    conn.commit()
    conn.close()


def update_death_saves(character_id, successes, failures):
    conn = get_connection()

    conn.execute("""
        UPDATE characters
        SET death_save_successes = ?,
            death_save_failures = ?
        WHERE id = ?
    """, (
        max(0, min(3, successes)),
        max(0, min(3, failures)),
        character_id
    ))

    conn.commit()
    conn.close()


def update_conditions(character_id, conditions):
    conn = get_connection()

    conn.execute("""
        UPDATE characters
        SET conditions = ?
        WHERE id = ?
    """, (json.dumps(conditions), character_id))

    conn.commit()
    conn.close()


def take_long_rest(character_id):
    conn = get_connection()

    conn.execute("""
        UPDATE characters
        SET current_hp = max_hp,
            temp_hp = 0,
            death_save_successes = 0,
            death_save_failures = 0
        WHERE id = ?
    """, (character_id,))

    conn.execute("""
        UPDATE character_spell_slots
        SET used_slots = 0
        WHERE character_id = ?
    """, (character_id,))

    conn.commit()
    conn.close()


def take_short_rest(character_id, healing=0):
    conn = get_connection()

    char = conn.execute(
        "SELECT character_class, current_hp, max_hp FROM characters WHERE id = ?",
        (character_id,)
    ).fetchone()

    if char:
        new_hp = min(char["max_hp"], char["current_hp"] + max(0, healing))

        if new_hp > 0:
            conn.execute("""
                UPDATE characters
                SET current_hp = ?,
                    death_save_successes = 0,
                    death_save_failures = 0
                WHERE id = ?
            """, (new_hp, character_id))

        # Warlocks recover Pact Magic slots on a Short Rest
        if char["character_class"] == "Warlock":
            conn.execute("""
                UPDATE character_spell_slots
                SET used_slots = 0
                WHERE character_id = ?
            """, (character_id,))

    conn.commit()
    conn.close()


def update_character_portrait(character_id, portrait_data):
    conn = get_connection()

    conn.execute("""
        UPDATE characters
        SET portrait = ?
        WHERE id = ?
    """, (portrait_data, character_id))

    conn.commit()
    conn.close()


def get_character_attacks(character_id):
    conn = get_connection()

    rows = conn.execute("""
        SELECT * FROM character_attacks
        WHERE character_id = ?
        ORDER BY id
    """, (character_id,)).fetchall()

    conn.close()
    return rows


def create_character_attack(character_id, attack):
    conn = get_connection()

    cursor = conn.execute("""
        INSERT INTO character_attacks (
            character_id, name, category, atk_bonus,
            damage_type, description, image_data
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        character_id,
        attack["name"].strip(),
        attack.get("category") or "Weapon",
        (attack.get("atk_bonus") or "").strip(),
        (attack.get("damage_type") or "").strip(),
        (attack.get("description") or "").strip(),
        attack.get("image_data"),
    ))

    attack_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return attack_id


def update_character_attack(attack_id, attack):
    conn = get_connection()

    if "image_data" in attack:
        conn.execute("""
            UPDATE character_attacks
            SET name = ?,
                category = ?,
                atk_bonus = ?,
                damage_type = ?,
                description = ?,
                image_data = ?
            WHERE id = ?
        """, (
            attack["name"].strip(),
            attack.get("category") or "Weapon",
            (attack.get("atk_bonus") or "").strip(),
            (attack.get("damage_type") or "").strip(),
            (attack.get("description") or "").strip(),
            attack["image_data"],
            attack_id,
        ))
    else:
        conn.execute("""
            UPDATE character_attacks
            SET name = ?,
                category = ?,
                atk_bonus = ?,
                damage_type = ?,
                description = ?
            WHERE id = ?
        """, (
            attack["name"].strip(),
            attack.get("category") or "Weapon",
            (attack.get("atk_bonus") or "").strip(),
            (attack.get("damage_type") or "").strip(),
            (attack.get("description") or "").strip(),
            attack_id,
        ))

    conn.commit()
    conn.close()


def delete_character_attack(attack_id):
    conn = get_connection()
    conn.execute("DELETE FROM character_attacks WHERE id = ?", (attack_id,))
    conn.commit()
    conn.close()


def get_character_equipment(character_id):
    conn = get_connection()

    rows = conn.execute("""
        SELECT * FROM character_equipment
        WHERE character_id = ?
        ORDER BY id
    """, (character_id,)).fetchall()

    conn.close()
    return rows


def create_character_equipment(character_id, item):
    conn = get_connection()

    cursor = conn.execute("""
        INSERT INTO character_equipment (
            character_id, name, quantity, description, image_data
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        character_id,
        item["name"].strip(),
        max(1, int(item.get("quantity") or 1)),
        (item.get("description") or "").strip(),
        item.get("image_data"),
    ))

    item_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return item_id


def update_character_equipment(item_id, item):
    conn = get_connection()

    if "image_data" in item:
        conn.execute("""
            UPDATE character_equipment
            SET name = ?,
                quantity = ?,
                description = ?,
                image_data = ?
            WHERE id = ?
        """, (
            item["name"].strip(),
            max(1, int(item.get("quantity") or 1)),
            (item.get("description") or "").strip(),
            item["image_data"],
            item_id,
        ))
    else:
        conn.execute("""
            UPDATE character_equipment
            SET name = ?,
                quantity = ?,
                description = ?
            WHERE id = ?
        """, (
            item["name"].strip(),
            max(1, int(item.get("quantity") or 1)),
            (item.get("description") or "").strip(),
            item_id,
        ))

    conn.commit()
    conn.close()


def delete_character_equipment(item_id):
    conn = get_connection()
    conn.execute("DELETE FROM character_equipment WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()


def get_character_treasure(character_id):
    conn = get_connection()

    rows = conn.execute("""
        SELECT * FROM character_treasure
        WHERE character_id = ?
        ORDER BY id
    """, (character_id,)).fetchall()

    conn.close()
    return rows


def create_character_treasure(character_id, item):
    conn = get_connection()

    cursor = conn.execute("""
        INSERT INTO character_treasure (
            character_id, title, category, quantity,
            value_text, description, image_data
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        character_id,
        item["title"].strip(),
        item.get("category") or "Gem / Jewel",
        max(1, int(item.get("quantity") or 1)),
        (item.get("value_text") or "").strip(),
        (item.get("description") or "").strip(),
        item.get("image_data"),
    ))

    treasure_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return treasure_id


def update_character_treasure(treasure_id, item):
    conn = get_connection()

    if "image_data" in item:
        conn.execute("""
            UPDATE character_treasure
            SET title = ?,
                category = ?,
                quantity = ?,
                value_text = ?,
                description = ?,
                image_data = ?
            WHERE id = ?
        """, (
            item["title"].strip(),
            item.get("category") or "Gem / Jewel",
            max(1, int(item.get("quantity") or 1)),
            (item.get("value_text") or "").strip(),
            (item.get("description") or "").strip(),
            item["image_data"],
            treasure_id,
        ))
    else:
        conn.execute("""
            UPDATE character_treasure
            SET title = ?,
                category = ?,
                quantity = ?,
                value_text = ?,
                description = ?
            WHERE id = ?
        """, (
            item["title"].strip(),
            item.get("category") or "Gem / Jewel",
            max(1, int(item.get("quantity") or 1)),
            (item.get("value_text") or "").strip(),
            (item.get("description") or "").strip(),
            treasure_id,
        ))

    conn.commit()
    conn.close()


def delete_character_treasure(treasure_id):
    conn = get_connection()
    conn.execute("DELETE FROM character_treasure WHERE id = ?", (treasure_id,))
    conn.commit()
    conn.close()