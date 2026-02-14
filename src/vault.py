import json
import time
from pathlib import Path
from sitekick_config import DATA_DIR
import random

VAULT_FILE = DATA_DIR / "pulse_vault.json"

def get_vault_data():
    if not VAULT_FILE.exists():
        return []
    try:
        with open(VAULT_FILE, "r") as f:
            data = json.load(f)
            # Ensure it's a list
            if not isinstance(data, list):
                return []
            return data
    except:
        return []

def get_session(session_id: str):
    vault = get_vault_data()
    for s in vault:
        if s["id"] == session_id:
            return s
    return None

def save_message(session_id: str, identifier: str, question: str, answer: str, score_delta: int):
    vault = get_vault_data()
    
    existing_session = None
    for s in vault:
        if s["id"] == session_id:
            existing_session = s
            break
            
    timestamp_str = time.strftime("%H:%M")
    
    new_messages = [
        {"role": "user", "sender": identifier, "text": question, "timestamp": timestamp_str},
        {"role": "agent", "sender": "Sitekick", "text": answer, "timestamp": timestamp_str}
    ]
    
    if existing_session:
        existing_session["messages"].extend(new_messages)
        existing_session["lastMessage"] = question[:40] + ("..." if len(question) > 40 else "")
        existing_session["time"] = "Just now"
        existing_session["timestamp"] = time.time()
        existing_session["score"] = existing_session.get("score", 0) + score_delta
        # Move to front
        vault.remove(existing_session)
        vault.insert(0, existing_session)
    else:
        if identifier == "Sitekick User":
            identifier = f"Visitor_{random.randint(100, 999)}"
            
        initials = "".join([n[0].upper() for n in identifier.split("_") if n])[:2]
        if not initials:
            initials = "".join([n[0].upper() for n in identifier.split() if n])[:2]
        if not initials:
            initials = "VI"

        new_session = {
            "id": session_id,
            "identifier": identifier,
            "initials": initials,
            "lastMessage": question[:40] + ("..." if len(question) > 40 else ""),
            "time": "Just now",
            "timestamp": time.time(),
            "score": score_delta,
            "messages": new_messages,
            # Mocking some extra fields for ExpandedChatView
            "visitorEmail": identifier if "@" in identifier else f"{identifier.lower()}@visitor.io",
            "status": "ACTIVE",
            "intelligence": {
                "browserOs": "Chrome / macOS",
                "ipAddress": f"192.168.1.{random.randint(1, 254)}",
                "location": "Mumbai, IN",
                "lastActive": "Just now"
            },
            "pageJourney": [
                {"time": "0m", "path": "/", "current": True}
            ]
        }
        vault.insert(0, new_session)
    
    # Keep only last 50
    vault = vault[:50]
    
    with open(VAULT_FILE, "w") as f:
        json.dump(vault, f, indent=2)
    
    return session_id

def calculate_intent_score(text: str) -> int:
    text = text.lower()
    score = 0
    
    signals = {
        "feature": (["feature", "capability", "can it", "how does", "what is"], 10),
        "pricing": (["price", "cost", "plan", "free trial", "subscription", "buy"], 25),
        "competitor": (["vs", "compared to", "better than", "alternative"], 30),
        "signup": (["sign up", "demo", "book a demo", "purchase", "register"], 50)
    }
    
    for category, (keywords, weight) in signals.items():
        for kw in keywords:
            if kw in text:
                score += weight
                break 
    
    return score
