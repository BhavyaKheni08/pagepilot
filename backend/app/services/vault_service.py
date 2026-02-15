import json
import time
import os
import random
from pathlib import Path
from typing import Any, Dict, List, Optional

# Constants
BASE_DIR = Path(__file__).resolve().parent.parent.parent
VAULT_FILE = BASE_DIR / "data" / "pulse_vault.json"

class VaultService:
    def __init__(self):
        # Ensure data directory exists
        VAULT_FILE.parent.mkdir(exist_ok=True)

    def get_vault_data(self) -> List[Dict[str, Any]]:
        if not VAULT_FILE.exists():
            return []
        try:
            with open(VAULT_FILE, "r") as f:
                data = json.load(f)
                if not isinstance(data, list):
                    return []
                return data
        except Exception:
            return []

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        vault = self.get_vault_data()
        for s in vault:
            if s.get("id") == session_id:
                return s
        return None

    def save_message(self, session_id: str, user_message: str, assistant_message: str, metrics: Dict[str, Any]):
        vault = self.get_vault_data()
        
        existing_session = None
        for s in vault:
            if s.get("id") == session_id:
                existing_session = s
                break
                
        timestamp_str = time.strftime("%H:%M")
        
        new_messages = [
            {"role": "user", "sender": "Visitor", "text": user_message, "timestamp": timestamp_str},
            {"role": "agent", "sender": "Sitekick", "text": assistant_message, "timestamp": timestamp_str}
        ]
        
        score_delta = metrics.get("user_intent_score", 0)
        
        if existing_session:
            if "messages" not in existing_session:
                existing_session["messages"] = []
            existing_session["messages"].extend(new_messages)
            existing_session["lastMessage"] = user_message[:40] + ("..." if len(user_message) > 40 else "")
            existing_session["time"] = "Just now"
            existing_session["timestamp"] = time.time()
            existing_session["score"] = max(existing_session.get("score", 0), score_delta)
            # Move to front
            vault.remove(existing_session)
            vault.insert(0, existing_session)
        else:
            identifier = f"Visitor_{random.randint(100, 999)}"
            initials = "VI"

            new_session = {
                "id": session_id,
                "identifier": identifier,
                "initials": initials,
                "lastMessage": user_message[:40] + ("..." if len(user_message) > 40 else ""),
                "time": "Just now",
                "timestamp": time.time(),
                "score": score_delta,
                "messages": new_messages,
                "visitorEmail": f"{identifier.lower()}@visitor.io",
                "status": "ACTIVE",
                "intelligence": {
                    "browserOs": "Chrome / macOS",
                    "ipAddress": "127.0.0.1",
                    "location": "Local",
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

vault_service = VaultService()
