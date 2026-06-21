import csv
import collections
import re

import os
DATA_PATH = os.path.join(os.path.dirname(__file__), "../../projects/datasets/banque-mr-reviews.csv")

NORM_MAP = {
    "BMCI": "BMCI", "Agence BMCI": "BMCI", "BMCI - Masrvi": "BMCI",
    "Banque BMCI": "BMCI", "BMCI Nouadhibou": "BMCI", "BMCI agence Teyaret": "BMCI",
    "Distributeur Bmci": "BMCI", "Distributeur BMCI": "BMCI",
    "Bmci Agence Université": "BMCI", "Bmci Agence Entreprise Islamique": "BMCI",
    "Agence BMCI entreprise": "BMCI", "BMCI فرع دار النعيم": "BMCI",
    "BMCI -Agence de Ten Soueilim": "BMCI",
    "BPM": "BPM", "Banque Populaire de Mauritanie": "BPM",
    "BPM - Agence de Carrefour": "BPM", "BPM Agence TEYARET": "BPM",
    "Bpm MARCHE 2": "BPM", "Agence Soukouk Banque Populaire de Mauritanie": "BPM",
    "BPM - Bankily": "Bankily", "Bankily بنكيلي الفرع الرئيس": "Bankily",
    "Bankily": "Bankily", "Bankily Agence بانكيلي تيارت": "Bankily",
    "Bankily,بنكيلي": "Bankily", "بنكيلي - لكصر المدرسة رقم 2": "Bankily",
    "BNM": "BNM", "البنك الوطني لموريتانيا": "BNM", "Banque BNM": "BNM",
    "Ancien BNM": "BNM", "Agence BNM": "BNM", "Banque Nationale de Mauritanie": "BNM",
    "Banque Nationale de Mauritani": "BNM", "Banque Nationale De Mauritanie": "BNM",
    "SGM": "SGM", "Société Générale (Personal Branch)": "SGM",
    "Société générale": "SGM", "Société Générale Mauritanie": "SGM",
    "Société Generale De Mauritanie": "SGM", "Agence marché SGM": "SGM",
    "Attijari": "Attijari", "Attijari Bank": "Attijari",
    "Attijari Bank - Agence Principale": "Attijari",
    "Attijari Bank - Agence Tayaret": "Attijari",
    "Attijari Bank - Agence Shami": "Attijari", "Attijari Bank City Plage": "Attijari",
    "التجاري بنك": "Attijari", "Attijari Wafa Banque": "Attijari",
    "BMS": "BMS", "GAB BMS": "BMS", "BMS GAB Teyaret": "BMS",
    "بنك المعاملات الصحيحة BMS Bank": "BMS", "BMS Agence Médina": "BMS",
    "BCI": "BCI", "BCI Banque Pour Le Commerce Industrie": "BCI",
    "BCI Agence Ksar": "BCI", "BCI Agence Marché": "BCI", "Agence BCi": "BCI",
    "BMI": "BMI", "BMI - Sedad": "BMI", "Sedad Bank": "BMI",
    "BIMBANK": "BMI", "BMI (Agence Big market)": "BMI",
    "BIM": "BIM", "Banque Islamique de Mauritanie": "BIM", "Islamic financing bank": "BIM",
    "BAMIS": "BAMIS", "BAMIS AGENCE TVZ": "BAMIS", "Bamis Banque ( Agence Capital)": "BAMIS",
    "ORABANK": "ORABANK", "ORABANK Mauritanie": "ORABANK", "ORABANk": "ORABANK",
    "GBM": "GBM", "GBM agence Nouadhibou (nouveau siége)": "GBM",
    "Chinguitty Bank": "Chinguitty", "Chinguetti Bank": "Chinguitty",
    "BFI": "BFI", "BFI Bank": "BFI",
    "Alwatania": "Alwatania",
}

CITY_NORM = {
    "نواكشوط،": "Nouakchott", "نواكشوط،،": "Nouakchott", "نواذيبو،": "Nouadhibou",
}

NEED_KEYWORDS = {
    "mobile":   ["mobile", "app", "digital", "online", "bankily", "phone", "transfer", "wallet"],
    "loan":     ["loan", "credit", "financing", "pret", "mortgage", "financement", "borrow"],
    "card":     ["card", "visa", "mastercard", "atm", "withdraw", "carte", "international"],
    "account":  ["account", "open", "service", "welcome", "staff", "accueil", "friendly"],
    "transfer": ["transfer", "western union", "international", "wire", "virement", "send"],
    "islamic":  ["islamic", "halal", "sharia", "islamique", "murabaha", "riba"],
}

BANK_DESCRIPTIONS = {
    "BMCI":       "the most reviewed bank in Mauritania with wide branch coverage",
    "Bankily":    "BPM's digital wallet, best for mobile payments and transfers",
    "BNM":        "the National Bank of Mauritania, trusted for local services",
    "Attijari":   "Attijari Bank, strong for international transactions and cards",
    "BPM":        "Popular Bank of Mauritania with large ATM network",
    "BMS":        "BMS Bank, known for ethical and compliant services",
    "SGM":        "Société Générale, strong for business accounts",
    "BCI":        "BCI, reliable for commerce and industry clients",
    "BMI":        "BMI, focused on investment and savings",
    "BIM":        "Islamic Bank of Mauritania with Sharia-compliant financing",
    "ORABANK":    "ORABANK, pan-African bank with modern digital services",
    "GBM":        "GBM with growing presence in the region",
    "BAMIS":      "BAMIS offering personalized banking service",
    "Chinguitty": "Chinguitty Bank serving historic inland regions",
    "BFI":        "BFI focused on financial intermediation",
    "Alwatania":  "Alwatania, highly rated local institution",
}


def _load_records():
    records = []
    with open(DATA_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            bank = NORM_MAP.get(row["title"].strip())
            if not bank:
                continue
            city = CITY_NORM.get(row["city"].strip(), row["city"].strip())
            text = (row.get("reviewEn") or row.get("review") or "").strip()
            try:
                stars = float(row["Stars"])
                assert 1 <= stars <= 5
            except Exception:
                continue
            records.append({
                "reviewer": row["reviewer"].strip(),
                "bank": bank,
                "city": city,
                "stars": stars,
                "text": text,
            })
    return records


_records = _load_records()
BANKS = sorted({r["bank"] for r in _records})

_bank_corpus: dict[str, str] = {}
_texts_by_bank: dict[str, list[str]] = collections.defaultdict(list)
for r in _records:
    if r["text"]:
        _texts_by_bank[r["bank"]].append(r["text"])
for b in BANKS:
    _bank_corpus[b] = " ".join(_texts_by_bank.get(b, ["no reviews available"]))


def _bayesian_scores(city: str | None = None, m: int = 10) -> dict[str, float]:
    subset = [r for r in _records if city is None or r["city"] == city]
    if not subset:
        subset = _records
    C = sum(r["stars"] for r in subset) / len(subset)
    by_bank: dict[str, list[float]] = collections.defaultdict(list)
    for r in subset:
        by_bank[r["bank"]].append(r["stars"])
    return {
        b: (len(by_bank.get(b, [])) * (sum(by_bank[b]) / len(by_bank[b])) + m * C)
           / (len(by_bank.get(b, [])) + m)
        if by_bank.get(b) else C
        for b in BANKS
    }


def _content_scores(need: str) -> dict[str, float]:
    keywords = NEED_KEYWORDS.get(need.lower(), need.lower().split())
    raw = {}
    for bank, text in _bank_corpus.items():
        tl = text.lower()
        hits = sum(tl.count(kw) for kw in keywords)
        raw[bank] = hits / (len(tl.split()) + 1)
    mx = max(raw.values()) if raw else 1
    return {b: v / mx if mx else 0 for b, v in raw.items()}


def _build_item_sim() -> dict[str, dict[str, float]]:
    named = [r for r in _records if r["reviewer"]]
    user_ratings: dict[str, dict[str, float]] = collections.defaultdict(dict)
    for r in named:
        user_ratings[r["reviewer"]][r["bank"]] = r["stars"]

    bank_vecs: dict[str, dict[str, float]] = {b: {} for b in BANKS}
    for user, ratings in user_ratings.items():
        for b, s in ratings.items():
            bank_vecs[b][user] = s

    def cos(a: dict, b: dict) -> float:
        common = set(a) & set(b)
        if not common:
            return 0.0
        dot = sum(a[u] * b[u] for u in common)
        na = sum(v ** 2 for v in a.values()) ** 0.5
        nb = sum(v ** 2 for v in b.values()) ** 0.5
        return dot / (na * nb + 1e-9)

    return {bi: {bj: cos(bank_vecs[bi], bank_vecs[bj]) for bj in BANKS} for bi in BANKS}


_item_sim = _build_item_sim()


def _cf_scores(history: dict[str, float]) -> dict[str, float]:
    scores = {}
    for target in BANKS:
        if target in history:
            continue
        num = den = 0.0
        for rated, rating in history.items():
            sim = _item_sim.get(target, {}).get(rated, 0.0)
            if sim > 0:
                num += sim * rating
                den += sim
        scores[target] = num / den if den else 0.0
    return scores


def _norm01(d: dict[str, float]) -> dict[str, float]:
    vals = list(d.values())
    mn, mx = min(vals), max(vals)
    rng = mx - mn if mx != mn else 1e-9
    return {k: (v - mn) / rng for k, v in d.items()}


def recommend(city: str, need: str, history: dict[str, float], top_n: int = 5) -> list[dict]:
    n = len(history)
    if n == 0:
        w_cf, w_cb, w_pop = 0.00, 0.00, 1.00
    elif n == 1:
        w_cf, w_cb, w_pop = 0.20, 0.40, 0.40
    elif n <= 2:
        w_cf, w_cb, w_pop = 0.40, 0.30, 0.30
    elif n <= 4:
        w_cf, w_cb, w_pop = 0.60, 0.25, 0.15
    else:
        w_cf, w_cb, w_pop = 0.75, 0.15, 0.10

    pop = _norm01(_bayesian_scores(city))
    cb  = _content_scores(need)
    cf  = _norm01(_cf_scores(history)) if n >= 1 else {b: 0.0 for b in BANKS}

    hybrid = {
        b: w_cf * cf.get(b, 0) + w_cb * cb.get(b, 0) + w_pop * pop.get(b, 0)
        for b in BANKS if b not in history
    }

    top = sorted(hybrid.items(), key=lambda x: -x[1])[:top_n]
    results = []
    for bank, score in top:
        city_vals = [r["stars"] for r in _records if r["bank"] == bank and r["city"] == city]
        all_vals  = [r["stars"] for r in _records if r["bank"] == bank]
        vals = city_vals or all_vals
        results.append({
            "bank":        bank,
            "score":       round(score, 4),
            "avg_rating":  round(sum(vals) / len(vals), 2) if vals else 0,
            "n_reviews":   len(vals),
            "description": BANK_DESCRIPTIONS.get(bank, ""),
            "weights":     {"cf": w_cf, "cb": w_cb, "pop": w_pop},
        })
    return results


def to_spoken(recs: list[dict], city: str, need: str, history: dict) -> str:
    if not recs:
        return f"I could not find a recommendation for {need} in {city}."
    top, second = recs[0], recs[1] if len(recs) > 1 else None
    n = len(history)
    if n == 0:
        intro = f"Based on the best-rated banks in {city} for {need},"
    elif n == 1:
        intro = f"Based on your experience and customer reviews in {city},"
    else:
        intro = f"Based on your banking history and reviews in {city},"

    s1 = (f"{intro} I recommend {top['bank']}. "
          f"It is {top['description']}, rated {top['avg_rating']} stars "
          f"by {top['n_reviews']} customers.")
    s2 = f" A solid alternative is {second['bank']}, rated {second['avg_rating']} stars." if second else ""
    q  = f" Would you like more details or directions to {top['bank']}?"
    return s1 + s2 + q
