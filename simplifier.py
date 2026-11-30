import json
import re
from collections import Counter

with open("simple_words.json", "r", encoding="utf-8") as f:
    SIMPLE_WORDS = json.load(f)

STOP_WORDS = {
    "the", "and", "is", "in", "to", "of", "a", "for", "on", "with", "as", "by", "at", "an", "be", "this", "that", "are", "from", "or", "it", "was"
}

def replace_hard_words(text):
    def swap(match):
        word = match.group(0)
        lower = word.lower()
        if lower in SIMPLE_WORDS:
            easy = SIMPLE_WORDS[lower]
            return easy.capitalize() if word.isupper() else easy
        return word

    return re.sub(r"\b[A-Za-z]+\b", swap, text)

def split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def simplify_text(text, style="simple"):
    easy_text = replace_hard_words(text)
    sentences = split_sentences(easy_text)

    if style == "simple":
        short_lines = []
        for s in sentences:
            clauses = [c.strip() for c in re.split(r",\s*(?:which|while|whereas|because)\s+|;\s*", s) if c.strip()]
            for c in clauses:
                if not c.endswith((".", "!", "?")):
                    c += "."
                short_lines.append(c[0].upper() + c[1:])
        return "\n".join(short_lines)

    elif style == "casual":
        casual_lines = []
        starters = ["Basically, ", "In plain words, ", "Here's the key idea: ", "Simply put, "]
        for i, s in enumerate(sentences):
            prefix = starters[i % len(starters)]
            lower_start = s[0].lower() + s[1:] if len(s) > 1 else s.lower()
            casual_lines.append(prefix + lower_start)
        return "\n".join(casual_lines)

    else:
        words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", easy_text) if w.lower() not in STOP_WORDS]
        freq = Counter(words)
        scored = []
        for s in sentences:
            s_words = [w.lower() for w in re.findall(r"\b[a-zA-Z]{4,}\b", s)]
            score = sum(freq[w] for w in s_words) / (len(s_words) + 1)
            scored.append((score, s))
        top = [s for _, s in sorted(scored, reverse=True)[:6]]
        return "\n".join(f". {s}" for s in top)

                
def generate_flashcards(text):
    sentences = split_sentences(replace_hard_words(text))
    cards= []
    for s in sentences:
        match = re.match(r"^([A-Za-z0-9\s\-]{2,40}?)\s+(is|are|refers to|means)\s+(.+)$", s, re.IGNORECASE)
        if match:
            term = match.group(1).strip()
            definition = match.group(3).strip()
            cards.append({"front": f"What is {term}?", "back": definition})
        elif len(cards) < 4 and len(s.split()) >= 6:
            words = [w for w in re.findall(r"\b[A-Za-z]{5,}\b", s) if w.lower() not in STOP_WORDS]
            if words:
                key = words[0]
                blanked = re.sub(rf"\b{re.escape(key)}\b", "______", s, count=1)
                cards.append({"front": f"Fill in the blank:\n{blanked}", "back": key})
    return cards[:5]