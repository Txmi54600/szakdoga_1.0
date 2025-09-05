import sqlite3
import json

from rapidfuzz import fuzz

DB_PATH = "rhythms.db"


def add_rhythm(name, pattern):
    """Új ritmust ad az adatbázishoz."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO rhythms (name, pattern) VALUES (?, ?)", 
                   (name, json.dumps(pattern)))
    conn.commit()
    conn.close()
    print(f"✅ '{name}' hozzáadva az adatbázishoz.")

def load_rhythms():
    """Betölti az összes ritmust az adatbázisból."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name, pattern FROM rhythms")
    rhythms = {name: json.loads(pattern) for name, pattern in cursor.fetchall()}
    conn.close()
    return rhythms

def delete_rhythm_by_id(rhythm_id, db_path="rhythms.db"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM rhythms WHERE id = ?", (rhythm_id,))
    
    conn.commit()
    conn.close()
    print(f"✅ Ritmus (id={rhythm_id}) törölve.")

def find_rhythm_in_sequence(user_sequence, rhythm_sequence, threshold=70):
    """
    Megkeresi, hogy a rhythm_sequence mennyire illeszkedik a user_sequence valamely részére.
    Visszaadja a legjobb egyezés pozícióját és pontszámát.
    """
    best_score = 0
    best_index = -1
    window_size = len(rhythm_sequence)

    for i in range(len(user_sequence) - window_size + 1):
        window = user_sequence[i:i+window_size]
        # listát stringgé fűzzük, hogy fuzzy tudja hasonlítani
        score = fuzz.ratio(" ".join(window), " ".join(rhythm_sequence))
        
        if score > best_score:
            best_score = score
            best_index = i

    if best_score >= threshold:
        return best_index, best_score
    else:
        return None, best_score

def compare_rhythms(user_sequence, rhythms_db, threshold=0.7):
    """
    Összehasonlítja a felhasználó által játszott hangokat az adatbázis ritmusaival.
    
    user_sequence: list[str] - felismert hangok
    rhythms_db: dict[str, list[str]] - ritmus adatbázis
    threshold: float - minimum egyezési arány
    """
    best_match = None
    best_score = 0
    best_pos = None

    for rhythm_name, rhythm_sequence in rhythms_db.items():
        pos, score = find_rhythm_in_sequence(user_sequence, rhythm_sequence, threshold)
        if score > best_score:
            best_match = rhythm_name
            best_score = score
            best_pos = pos

    if best_match:
        return f"Felismert ritmus: {best_match} ({best_score:.1f}%), kezdődik a {best_pos}. indexnél"
    else:
        return f"Nincs megfelelő ritmus. (Legjobb találat: {best_score:.1f}%)"
    

    # Példa használat:
    # user_sequence = ["kick", "hihat", "snare", "hihat", "kick", "hihat", "snare", "hihat"]
    # result = compare_rhythms(user_sequence, default_rhythms)
    # print(result)