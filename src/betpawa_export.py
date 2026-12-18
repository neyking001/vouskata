import difflib
import json
import ssl
import urllib.request
import pandas as pd

def _normalize(name: str) -> str:
    for word in ["fc", "cf", "sc", "ac", "as", "afc", "united", "city"]:
        name = name.lower().replace(word, "")
    return " ".join(name.split()).strip()

def create_betpawa_booking_code(coupon_df: pd.DataFrame) -> tuple[bool, str, str]:
    """
    Tente de faire correspondre les matchs du coupon avec le catalogue betPawa Bénin
    et de générer un code de réservation (booking code).
    Retourne (succes, code_ou_message, texte_resume).
    """
    lines = ["=== COUPON VOUSKATA ==="]
    for _, r in coupon_df.iterrows():
        lines.append(f"• {r['Match']} -> {r['Pari']} (Cote {r['Cote']})")
    summary_text = "\n".join(lines)

    ctx = ssl._create_unverified_context()
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "x-pawa-brand": "betpawa-benin",
    }

    try:
        # 1. Récupération des événements à venir sur betPawa Bénin
        list_url = "https://betpawa.bj"
        payload = json.dumps({
            "queries": [{
                "query": {"eventType": "UPCOMING", "categories": ["2"], "zones": {}},
                "view": {"marketTypes": ["3743", "5000", "3802", "3805"]},
                "skip": 0, "take": 250, "sort": {"startTime": "ASC"}
            }]
        }).encode("utf-8")

        req = urllib.request.Request(list_url, data=payload, headers=headers, method="POST")
        with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        responses = data.get("responses", [])
        events = responses[0].get("responses", []) if responses else []
        if not events:
            return False, "Catalogue betPawa inaccessible (vérifie si un VPN est actif).", summary_text

        # Indexation des matchs betPawa
        bp_events = {}
        for ev in events:
            name = ev.get("name", "")
            if " - " in name:
                bp_events[_normalize(name)] = ev

        price_ids = []
        matched_count = 0

        for _, row in coupon_df.iterrows():
            target_name = _normalize(row["Match"].replace(" vs ", " - "))
            matches = difflib.get_close_matches(target_name, bp_events.keys(), n=1, cutoff=0.62)
            if not matches:
                continue

            ev = bp_events[matches[0]]
            pari = row["Pari"]
            wanted_tokens = []
            if "Victoire Domicile" in pari: wanted_tokens = ["1", "home"]
            elif "Victoire Extérieur" in pari: wanted_tokens = ["2", "away"]
            elif "1X" in pari: wanted_tokens = ["1x"]
            elif "X2" in pari: wanted_tokens = ["x2"]
            elif "Plus de 1.5" in pari: wanted_tokens = ["over 1.5", "+1.5"]
            elif "Plus de 2.5" in pari: wanted_tokens = ["over 2.5", "+2.5"]
            elif "Moins de 2.5" in pari: wanted_tokens = ["under 2.5", "-2.5"]
            elif "Moins de 3.5" in pari: wanted_tokens = ["under 3.5", "-3.5"]
            elif "marquent : Oui" in pari: wanted_tokens = ["yes", "oui"]
            elif "marquent : Non" in pari: wanted_tokens = ["no", "non"]

            found_pid = None
            for m in ev.get("markets", []):
                for p in m.get("prices", []):
                    pname = str(p.get("name", "")).lower().strip()
                    if pname in wanted_tokens and p.get("id"):
                        found_pid = p["id"]
                        break
                if found_pid:
                    break

            if found_pid:
                price_ids.append(found_pid)
                matched_count += 1

        if not price_ids:
            return False, "Aucun match du ticket n'a pu être associé automatiquement sur betPawa.", summary_text

        # 2. Création du booking code sur betPawa Bénin
        book_url = "https://betpawa.bj"
        book_payload = json.dumps({"priceIds": price_ids}).encode("utf-8")
        req_book = urllib.request.Request(book_url, data=book_payload, headers=headers, method="POST")
        with urllib.request.urlopen(req_book, context=ctx, timeout=10) as resp:
            book_data = json.loads(resp.read().decode("utf-8"))

        code = book_data.get("bookingCode") or book_data.get("code")
        if code:
            return True, f"{code} ({matched_count}/{len(coupon_df)} matchs liés)", summary_text

        return False, "Réponse inattendue de betPawa lors de la génération du code.", summary_text

    except Exception as e:
        return False, f"Connexion directe betPawa impossible ({e}).", summary_text
