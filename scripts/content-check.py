#!/usr/bin/env python3
"""Content quality gate for learn.wattspet.com pages.

Usage:
  python3 scripts/content-check.py                 # check staged .html files (pre-commit)
  python3 scripts/content-check.py FILE [FILE...]  # check specific files
  python3 scripts/content-check.py --all           # check every page (report only)
  add --online to verify every PubMed link resolves (needs network)
  add --base=REV to compare coverage/length against an older version (default HEAD),
      e.g. --base=de4a9848~1 = the site before the 2026-12 fact-check

Exit code 1 if any ERROR is found. WARNINGs never block.
See CLAUDE.md "Content Quality Standards" for the rules behind each check.
"""
import glob, html, json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

COMPETITORS = ["FortiFlora", "Purina", "Hill's", "Hills Prescription", "Royal Canin", "Eukanuba", "Iams",
               "Visbiome", "Nutramax", "Proviable", "Cosequin", "Dasuquin", "Zesty Paws", "PetLab",
               "Blue Buffalo", "Native Pet", "Pet Honesty", "Bark & Whiskers"]
# Pages allowed to name competitors (citations of a company-run study, or deliberate comparison pages)
COMPETITOR_ALLOW = {"blog/is-petlab-co-good-for-dogs.html"}
FOUNDER_VOICE = {"blog/why-we-built-better-dailies.html"}
COMPETITOR_ALLOWED_PHRASES = ["Nestle Purina", "Purina 14", "Purina lifespan", "Purina Institute"]

BANNED_PHRASES = [  # (regex, message) -> ERROR
    (r"\bwe (spent|dug|reviewed|looked at)\b", "meta-commentary about our own research process"),
    (r"\b(the|an|our) honest (answer|breakdown|guide|summary|verdict|take)\b", 'copy voice: announcing honesty ("the honest answer")'),
]
SOFT_PHRASES = [  # (regex, message) -> warning
    (r"\bhonest(ly)?\b", 'copy voice: "honest/honestly" — make sure it is not announcing honesty'),
    (r"\bboost(s|ing|er|ers)?\b", '"boost" — prohibited in product claims; avoid in health claims'),
]

PRODUCT_RULES = [  # (regex on a sentence mentioning the product, message)
    (r"Better Dailies[^.]{0,200}\b(kidney)\b", "Better Dailies contains no kidney"),
    (r"Better Dailies[^.]{0,200}\b(powder|capsule)\b(?![^.]{0,40}\bnot\b)", "Better Dailies is an air-dried chew"),
    (r"Better Dailies[^.]{0,200}\b(joint|mobility|arthritis|hip)\b", "joint/mobility claims are prohibited for Better Dailies"),
    (r"Better Dailies[^.]{0,200}\bper chew\b", "Better Dailies actives are stated per TWO chews"),
    (r"Better Mobility[^.]{0,200}\bhuman[- ]grade\b", "human-grade is not approved for Better Mobility"),
    (r"Better (Dailies|Mobility)[^.]{0,200}\b(treats?)\b", 'never call Watts products "treats"'),
    (r"\b(cures?|treats?|prevents?|heals?) (arthritis|osteoarthritis|cancer|allerg\w*|disease|infections?|dysplasia|diarrhea)", "disease/treatment claim about a Watts product"),
]

SUL_MG_PER_LB = 64  # NRC EPA+DHA safe upper limit ~370 mg/kg^0.75 = ~64 mg/lb at 100 lb (lowest per-lb value in normal range)

def text_of(s):
    s = re.sub(r"<script[^>]*>.*?</script>|<style[^>]*>.*?</style>", " ", s, flags=re.S)
    # treat block boundaries as sentence ends so boxes, headings and list items don't merge
    s = re.sub(r"</(p|li|h[1-6]|td|th|div|a|span|summary|figcaption)>", r". ", s)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))

def main_of(s):
    a = s.find("<article"); b = s.rfind("</article>")
    if a < 0:
        a = s.find("<main"); b = s.rfind("</main>")
    return s[a:b] if a >= 0 and b > a else s

def balance(s, tag):
    return (s.count("<" + tag + " ") + s.count("<" + tag + ">")) - s.count("</" + tag + ">")

BASE_REV = "HEAD"

def head_version(p):
    r = subprocess.run(["git", "show", BASE_REV + ":" + p], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None

def check(p, online=False):
    errs, warns = [], []
    s = open(p, encoding="utf-8").read()
    old = head_version(p)

    # 1. mechanical artifacts
    for m in re.finditer(r"(?<![\\\w])\\[0-9](?!\d)", re.sub(r"<script[^>]*>.*?</script>", "", s, flags=re.S)):
        errs.append("literal regex backreference %r in page" % m.group(0))
    for m in re.finditer(r"\x00|�", s):
        errs.append("null/replacement character in page"); break

    # 2. structured data
    for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
        try:
            json.loads(blk)
        except Exception as e:
            errs.append("JSON-LD does not parse: %s" % e)

    # 3. tag balance vs HEAD
    if old is not None:
        for t in ("div", "ul", "ol", "li", "p", "table", "tr", "td", "section", "article", "a", "h2", "h3", "strong", "em"):
            if balance(s, t) != balance(old, t) and balance(s, t) != 0:  # repairing a broken tag to 0 is allowed
                errs.append("<%s> open/close balance changed vs HEAD (%+d)" % (t, balance(s, t) - balance(old, t)))

    # 4. internal links and anchors
    ids = set(re.findall(r'id="([^"]+)"', s))
    for a in set(re.findall(r'href="#([^"]+)"', s)):
        if a not in ids:
            errs.append("anchor #%s has no matching id" % a)
    for h in set(re.findall(r'href="(/[^"#?]*)', main_of(s))):
        q = h.lstrip("/")
        if q == "":
            continue
        q = q + "index.html" if q.endswith("/") else q
        if not os.path.exists(q):
            errs.append("internal link target missing: %s" % h)

    body = text_of(main_of(s))
    sentences = re.split(r"(?<=[.!?])\s+", body)

    # 5. competitor names
    if p not in COMPETITOR_ALLOW:
        tmp = body
        for ok in COMPETITOR_ALLOWED_PHRASES:
            tmp = tmp.replace(ok, "")
        for c in COMPETITORS:
            if re.search(r"\b" + re.escape(c) + r"\b", tmp):
                errs.append("competitor brand named: %s" % c)

    # 6. banned phrases (founder-voice pages may narrate "we")
    for rx, msg in BANNED_PHRASES:
        if "meta-commentary" in msg and p in FOUNDER_VOICE:
            continue
        for m in re.finditer(rx, body, re.I):
            errs.append("%s: ...%s..." % (msg, body[max(0, m.start() - 40):m.end() + 30]))

    for rx, msg in SOFT_PHRASES:
        for m in re.finditer(rx, body, re.I):
            warns.append("%s: ...%s..." % (msg, body[max(0, m.start() - 40):m.end() + 30]))

    # 7. product claims (only sentences that mention a Watts product)
    for sent in sentences:
        if not re.search(r"Better Dailies|Better Mobility|\bWatts\b", sent):
            continue
        if re.match(r"\s*(Shop|Watts Better)", sent) and len(sent) < 40:
            continue
        for rx, msg in PRODUCT_RULES:
            if "powder" in rx and re.search(r"not an? (\w+ or )?(capsule|pill|powder)", sent, re.I):
                continue
            if re.search(rx, sent, re.I):
                errs.append("%s: %s" % (msg, sent[:160]))

    # 8. omega-3 dosing per pound above the safe upper limit
    for sent in sentences:
        if re.search(r"EPA|DHA|omega-3|fish oil", sent, re.I) and re.search(r"per (lb|pound)|/lb", sent, re.I):
            for lo, hi in re.findall(r"(\d+)\s*[-–]\s*(\d+)\s*mg(?:\s+(?:of\s+)?(?:combined\s+)?EPA\s*\+\s*DHA)?\s*(?:per|/)\s*(?:lb|pound)", sent):
                if int(hi) > SUL_MG_PER_LB:
                    errs.append("omega-3 dose %s-%s mg per lb exceeds the NRC safe upper limit: %s" % (lo, hi, sent[:140]))

    # 9. units: per-100 g values reported per ounce (liver vitamin A is the known trap)
    for sent in sentences:
        m = re.search(r"liver[^.]{0,80}?([\d,]{5,})\s*IU[^.]{0,20}per (oz|ounce)", sent, re.I)
        if m and int(m.group(1).replace(",", "")) > 12000:
            errs.append("liver vitamin A per ounce looks like a per-100 g figure: %s" % sent[:140])

    # 9b. meta description length (CLAUDE.md: 120-155 chars)
    for md in re.findall(r'<meta name="description" content="([^"]*)"', s):
        if not 120 <= len(html.unescape(md)) <= 155:
            warns.append("meta description is %d chars (target 120-155)" % len(html.unescape(md)))

    # 10. sourcing heuristics (warnings)
    paras = re.findall(r"<(p|li|td)[^>]*>(.*?)</\1>", main_of(s), re.S)
    unsourced = 0
    for _, para in paras:
        t = text_of(para)
        if re.search(r"\b(study|studies|trial|research|found|showed)\b", t, re.I) and re.search(r"\d", t) and "href=\"http" not in para:
            unsourced += 1
    if unsourced:
        warns.append("%d paragraph(s) cite a study/figure without an outbound source link — check each has a source" % unsourced)
    for m in re.finditer(r'pubmed\.ncbi\.nlm\.nih\.gov/(\d+)', s):
        pass
    if online:
        pmids = sorted(set(re.findall(r'pubmed\.ncbi\.nlm\.nih\.gov/(\d+)', s)))
        if pmids:
            url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id=" + ",".join(pmids)
            try:
                got = urllib.request.urlopen(url, timeout=20).read().decode()
                for pm in pmids:
                    if "<Id>%s</Id>" % pm not in got or "<Item Name=\"error\"" in got.split("<Id>%s</Id>" % pm)[-1][:200]:
                        errs.append("PubMed ID %s does not resolve" % pm)
            except Exception as e:
                warns.append("could not verify PubMed links online: %s" % e)

    # 11. net-stronger check vs HEAD (warnings)
    if old is not None:
        ob = text_of(main_of(old)); nb = body
        on = len([x for x in re.split(r"(?<=[.!?])\s+", ob) if re.search(r"\d", x)])
        nn = len([x for x in sentences if re.search(r"\d", x)])
        ow, nw = len(ob.split()), len(nb.split())
        if nw < 0.8 * ow:
            warns.append("page shrank %d -> %d words; rewrites must end net stronger (add sourced content)" % (ow, nw))
        if nn < on:
            warns.append("numeric sentences fell %d -> %d; replace removed figures with sourced ones where possible" % (on, nn))
        def _heads(x):
            m = main_of(x)
            return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", h))).strip().lower()
                    for h in re.findall(r"<h[23][^>]*>(.*?)</h[23]>", m, re.S)]
        stop = {"dogs", "dog's", "your", "what", "with", "from", "that", "does", "best", "most", "important", "about", "for", "the", "and", "cats", "cat's"}
        newtext = " ".join(_heads(s)) + " " + nb.lower()
        dropped = []
        for h in _heads(old):
            keys = [w for w in re.findall(r"[a-z0-9-]+", h) if len(w) > 3 and w not in stop]
            if keys and not any(k in newtext for k in keys):
                dropped.append(h)
        if dropped:
            warns.append("coverage: %d heading/FAQ topic(s) from HEAD no longer covered: %s" % (len(dropped), "; ".join(dropped[:8])))
        if old != s and re.search(r'"dateModified"', s) and re.findall(r'"dateModified": "([^"]+)"', s) == re.findall(r'"dateModified": "([^"]+)"', old):
            warns.append("content changed but dateModified was not updated")
    return errs, warns

def main():
    args = sys.argv[1:]
    online = "--online" in args
    global BASE_REV
    for a in args:
        if a.startswith("--base="):
            BASE_REV = a.split("=", 1)[1]
    args = [a for a in args if a != "--online" and not a.startswith("--base=")]
    if "--all" in args:
        files = sorted(glob.glob("blog/*.html") + glob.glob("guides/*.html") + glob.glob("ingredient-analyzer/ingredients/*/index.html"))
    elif args:
        files = args
    else:
        r = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"], capture_output=True, text=True)
        files = [f for f in r.stdout.split() if f.endswith(".html") and (f.startswith("blog/") or f.startswith("guides/") or f.startswith("ingredient-analyzer/"))]
    total_e = 0
    for p in files:
        if not os.path.exists(p):
            continue
        e, w = check(p, online)
        if e or w:
            print("\n" + p)
            for x in e:
                print("  ERROR   " + x)
            for x in w:
                print("  warning " + x)
        total_e += len(e)
    print("\ncontent-check: %d file(s), %d error(s)" % (len(files), total_e))
    sys.exit(1 if total_e and "--all" not in sys.argv else 0)

if __name__ == "__main__":
    main()
