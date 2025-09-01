import sqlite3
from rhythm import load_rhythms, add_rhythm

DB_PATH = "rhythms.db"

def init_db():
    """Létrehozza az adatbázist, ha nem létezik."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rhythms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            pattern TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    # Adatbázis inicializálása
    init_db()

    # Példaritmusok
    default_rhythms = {
    # ROCK
    "rock_basic_1": ["kick", "hihat", "snare", "hihat", "kick", "hihat", "snare", "hihat"],
    "rock_basic_2": ["kick", "hihat", "kick", "snare", "hihat", "kick", "hihat", "snare"],
    "rock_basic_3": ["kick", "hihat", "snare", "hihat", "kick", "kick", "snare", "hihat"],

    # FUNKY
    "funky_1": ["kick", "hihat", "snare", "hihat", "kick", "hihat", "snare", "hihat", "kick"],
    "funky_2": ["kick", "hihat", "snare", "kick", "hihat", "snare", "kick", "hihat"],

    # DISCO
    "disco": ["kick", "hihat", "kick", "snare", "kick", "hihat", "kick", "snare"],

    # SHUFFLE
    "shuffle": ["kick", "hihat", "snare", "hihat", "kick", "hihat", "snare", "hihat"],

    # REGGAE
    "reggae": ["hihat", "snare", "hihat", "kick", "hihat", "snare", "hihat", "kick"],

    # HALF-TIME ROCK
    "halftime_rock": ["kick", "hihat", "hihat", "snare", "hihat", "kick", "hihat", "snare"],

    # BLUES
    "blues": ["kick", "hihat", "snare", "hihat", "kick", "hihat", "snare", "kick", "hihat"],
}


    # Feltöltés
    for name, pattern in default_rhythms.items():
        add_rhythm(name, pattern)

    print("\n📀 Adatbázis feltöltve alap ritmusokkal!\n")

    # Teszt: betöltés
    rhythms = load_rhythms()
    for name, pat in rhythms.items():
        print(f"{name}: {pat}")
