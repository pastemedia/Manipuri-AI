"""Conservative filtering for a local, page-referenced dictionary supplement."""
from collections import Counter, defaultdict
import hashlib
import json
import re

from corpus import key
from grammar_replay import BPCC_HUMAN


def supporting_rows(rows, terms):
    """Retain the exact Mayek spelling in an independent human training pair."""
    words = defaultdict(set)
    for page, en, target in terms:
        words[target].add(en)
    evidence = defaultdict(list)
    for i, row in enumerate(rows):
        if (row.get("source") not in BPCC_HUMAN or row.get("review") != "human"
                or row.get("license") != "CC-BY-4.0" or not row.get("review_evidence")
                or row.get("reuse_allowed") is not True or row.get("feedback_id")):
            continue
        tokens = set(re.findall(r"[ꯀ-ꯪ꯭]+", row["mni"]))
        # English can strand "from" and the Mayek interrogative can end in -no.
        if ("from where" in words.get("ꯀꯗꯥꯏꯗꯒꯤ", ())
                and "ꯀꯗꯥꯏꯗꯒꯤꯅꯣ" in tokens
                and re.fullmatch(r"where (is|are|am) .+ from", key(row["en"]))):
            evidence["from where", "ꯀꯗꯥꯏꯗꯒꯤ"].append(i)
        for target in tokens.intersection(words):
            source = " " + key(row["en"]) + " "
            for en in words[target]:
                if " " + en + " " in source:
                    evidence[en, target].append(i)
    return evidence


def parse_terms(raw):
    result = []
    for line in raw.decode("utf-8-sig").splitlines():
        fields = line.split("\t")
        if len(fields) != 3:
            raise ValueError("Expected three tab-separated columns per dictionary pair")
        page, source, target = fields
        if (not page.isdecimal() or not 14 <= int(page) <= 1152
                or not re.fullmatch(r"[a-z]+(?: [a-z]+)?", source)
                or not re.fullmatch(r"[ꯀ-ꯢ][ꯀ-ꯪ꯭]*", target)):
            raise ValueError("Check source page, English term and Mayek spelling")
        result.append((int(page), source, target))
    return result


def select_terms(terms, rows, protected):
    by_source = defaultdict(set)
    for _, en, target in terms:
        by_source[en].add(target)
    existing = {key(row["en"]) for row in rows}
    counts = Counter()
    evidence = supporting_rows(rows, terms)
    chosen, seen = [], set()
    for page, en, target in terms:
        if en in protected:
            counts["held_out"] += 1
        elif en in existing:
            counts["existing_prompt"] += 1
        elif len(by_source[en]) != 1:
            counts["ambiguous"] += 1
        elif en in seen:
            counts["duplicate"] += 1
        elif not evidence[en, target]:
            counts["no_exact_support"] += 1
        else:
            seen.add(en)
            ids = evidence[en, target]
            chosen.append(dict(page=page, en=en, mni=target, train_index=ids[0],
                               support_count=len(ids)))
    return chosen, dict(counts)


def load_terms(data, rows, path, pdf):
    with pdf.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != "57d670ebb8fc1c8dd95adbfa2e6c75a3f70c6a5455e95fbdd33389f564cedcbd":
        raise ValueError("Source PDF does not match the indexed edition of Manipuri Longei")
    audit = json.loads((data/"audit.json").read_bytes())["splits"]
    blocked = set()
    for part in ("dev", "test"):
        split = (data/(part + ".jsonl")).read_bytes()
        if hashlib.sha256(split).hexdigest() != audit[part]["sha256"]:
            raise ValueError("Evaluation split changed after audit")
        blocked.update(key(json.loads(s)["en"]) for s in split.splitlines())
    reserved = data/"reserved.txt"
    if reserved.is_file():
        blocked.update(key(s) for s in reserved.read_text(encoding="utf8").splitlines())
    raw = path.read_bytes()
    chosen, skipped = select_terms(parse_terms(raw), rows, blocked)
    if not chosen:
        raise ValueError("No supported terms available")
    return chosen, dict(pdf_sha256=digest, terms_sha256=hashlib.sha256(raw).hexdigest(),
                        terms=len(chosen), excluded=skipped, local_only=True)


def desk_terms(folder, header, version):
    """Read only the page references selected with this exact local checkpoint."""
    if not header.get("local_only") or not header.get("lexicon"):
        return {}
    try:
        selected = json.loads((folder/"use-in-desk.json").read_bytes())
        evidence = (folder/"term-evidence.jsonl").read_bytes()
        if (not isinstance(selected, dict) or selected.get("model") != version
                or selected.get("term_evidence") != hashlib.sha256(evidence).hexdigest()):
            return {}
        rows = [json.loads(line) for line in evidence.splitlines()]
        index = {row["en"]: (row["mni"], row["page"]) for row in rows}
        if len(rows) == len(index) == header["lexicon"]["terms"]:
            return index
    except (OSError, KeyError, TypeError, ValueError):
        pass
    return {}
