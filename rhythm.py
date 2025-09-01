import sqlite3
import json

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

def compare_rhythms(user_sequence, rhythms_db, threshold=0.7):
    """
    Összehasonlítja a felhasználó által játszott hangokat az adatbázis ritmusaival.
    
    user_sequence: list[str] - felismert hangok
    rhythms_db: dict[str, list[str]] - ritmus adatbázis
    threshold: float - minimum egyezési arány
    """
    best_match = None
    best_score = 0.0

    for rhythm_name, rhythm_sequence in rhythms_db.items():
        # Rövidítjük a hosszabbat a rövidebbhez, hogy összehasonlítható legyen
        length = min(len(user_sequence), len(rhythm_sequence))
        if length == 0:
            continue
        
        matches = sum(1 for i in range(length) if user_sequence[i] == rhythm_sequence[i])
        score = matches / length  # egyezési arány

        if score > best_score:
            best_score = score
            best_match = rhythm_name

    if best_score >= threshold:
        return f"Legjobban egyező ritmus: {best_match} ({best_score*100:.1f}%)"
    else:
        return f"Nincs elég egyezés a ritmusok között. ({best_score*100:.1f}%)"

    # Példa használat:
    # user_sequence = ["kick", "hihat", "snare", "hihat", "kick", "hihat", "snare", "hihat"]
    # result = compare_rhythms(user_sequence, default_rhythms)
    # print(result)