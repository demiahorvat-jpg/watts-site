# Project Guidelines for Claude

## Content Quality Standards (health content — read before editing any blog, guide or ingredient page)

These pages give health advice about pets. A wrong number can hurt an animal, and a wrong product claim
creates legal risk. In 2026-12 a fact-check found invented studies, fabricated PubMed IDs, unit errors
(per-100 g values reported per ounce), unsafe vitamin D and omega-3 doses, and false product claims across
the site. These rules exist to keep that from happening again.

### The quality bar — a page ships only if all of these are true
1. **Every specific claim has a source you actually read in this session.** Numbers, doses, percentages,
   study results, "X% of dogs", "N times more". Acceptable sources: a PubMed abstract or full text you
   fetched, NIH Office of Dietary Supplements, AAFCO/NRC figures, USDA FoodData Central, the claims register
   (`~/watts-os/context/claims-matrix.md`), or supplier documents. **Never write a number, PMID, study size,
   journal or year from memory.** If you can't source it, leave it out or use general wording.
2. **Studies are cited inline** with a link (`[Author et al., year]` → PubMed/DOI) and described as they
   were done: say "in people", "in a lab test", "in healthy Beagles", "no placebo group", "owner-reported".
   Report null and negative results, not just the positive ones.
3. **Coverage parity — rewrite, don't delete.** Every reader question the original page answered (its H2/H3
   subtopics and FAQ questions) stays answered, accurately and with sources. You may restructure, merge or
   rename subtopics if the new structure serves readers better (Demi, 2026-12-03) — the test is that overall
   quality never decreases. Readers and search both value covering the whole
   topic. Only drop a topic if answering it at all would mislead; even then, replace it with the accurate
   answer (e.g. "no supplement has been shown to treat cancer — work with a veterinary oncologist").
   Check: `git show <old>:<page>` headings vs the new page before shipping.
4. **Net stronger, never just shorter.** A rewrite must leave the page with more verified, useful data
   than before. When you remove an invented figure, look for a real one that answers the same reader
   question (dose, amount in food, how common, how big the effect). Add a "what the research does not show"
   note where it helps.
5. **Safety limits are respected.**
   - Never advise adding vitamin D, vitamin A or zinc to a complete diet without a vet.
   - Omega-3 (EPA+DHA): stay below the NRC safe upper limit, 370 mg/kg^0.75 (≈2,080 mg/day for a 10 kg dog;
     Bauer 2011, PMID 22087720). State doses per **kg**; if you give per-lb figures, check them.
   - Liver: keep to about 5% of the diet; raw beef liver ≈ 4,800 IU vitamin A per **ounce** (USDA FDC 169451).
   - Check every unit: USDA values are per 100 g (× 0.2835 = per ounce). AAFCO values are per kg of food on
     a dry-matter basis, not per kg of body weight.
6. **Product claims come only from the claims register.** Better Dailies = grass-fed beef, beef heart and
   beef liver + EpiCor® Pets, Wellmune® for Pets, Zanthin® astaxanthin, NutriFusion® (doses per **two**
   chews). No kidney, no powder, no joint/mobility claims on Better Dailies. "Human grade" is approved for
   Better Dailies only. No disease or treatment claims. Never call Watts products "treats".
7. **Voice:** complete sentences, no fragments, no "honest"/"the honest answer", no meta-commentary about
   our own research ("we spent a week…"), no "boost", US spelling. **Never name competitor brands.**
8. **Facts outside the register** are fine if they are sourced and cited (Demi, 2026-12-03).

### Process
- Read the **whole** page before editing it, not just the flagged lines.
- Keep a source log for every rewrite (what each claim rests on).
- **Approval (Option A):** factual corrections and safety fixes ship directly. New paragraphs, full
  rewrites, and any product or claims wording go to Demi for approval first.
- After any scripted/regex bulk edit: sample-read the changed text and grep for literal `\1`-style
  artifacts. Validate structure *and* meaning.
- Run `python3 scripts/content-check.py <files>` (it also runs as the pre-commit hook; install it on a new
  clone with `cp scripts/pre-commit-hook.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit`). ERRORs block the
  commit — fix them, never bypass with `--no-verify`. Treat WARNINGs as a to-do list: unsourced study
  paragraphs, pages that shrank, meta descriptions outside 120–155 chars.
- `git status` must be clean after a push (nothing left unstaged by accident).

## Internal Link Validation

**CRITICAL: Always verify internal links exist before creating them.**

When creating links to ingredient pages, blog posts, or guide pages:

1. **Ingredient pages** (`/ingredient-analyzer/ingredients/[name]/`):
   - Use `ls ingredient-analyzer/ingredients/` or `Glob` to verify the page exists
   - Ingredient page names are specific (e.g., `zinc-amino-acid-chelate`, not `zinc`)
   - Common naming patterns:
     - Minerals often have forms: `iron-amino-acid-chelate`, `zinc-oxide`, `copper-proteinate`
     - Vitamins may use specific forms: `folic-acid` (not `folate`), `omega-3-fatty-acids` (not `dha`)
     - Ingredients use kebab-case: `yeast-beta-glucans`, `choline-chloride`

2. **Blog posts** (`/blog/[name].html`):
   - Verify the file exists in the `blog/` directory before linking

3. **Guide pages** (`/guides/[name].html`):
   - Verify the file exists in the `guides/` directory before linking
   - If a guide is planned but doesn't exist yet, use "Guide coming soon" text instead of a broken link

## Link Fix Reference

When fixing broken links, common mappings:
- `folate` → `folic-acid`
- `dha` → `omega-3-fatty-acids`
- `choline` → `choline-chloride`
- `iron` → `iron-amino-acid-chelate` (or `ferrous-sulfate`, `iron-proteinate`)
- `zinc` → `zinc-amino-acid-chelate` (or `zinc-oxide`, `zinc-methionine-complex`)
- `beta-glucan` → `yeast-beta-glucans`

If no equivalent page exists, remove the link but keep the descriptive text.

## Static Header Specification

The clean static header (used in preview pages) lives in the `<style>` block of each preview HTML file. Key values confirmed against live Shopify site computed styles at desktop viewport:

**Outer wrapper** (`.site-header`):
- `position: sticky; top: 0; z-index: 110`
- `padding: 8px min(2.5vw, 16px)` — creates the black gap around the pill

**Orange pill** (`.header-pill`):
- `background: #c03800`
- `padding: 20px 26px`
- `border-radius: 16px` (desktop), `24px` (≤1024px)
- Total height: ~55px; full header: ~71px

**Nav links** (`.site-header nav a`) and actions:
- `font: 600 14px/1 "Degular", sans-serif`
- `text-transform: uppercase; letter-spacing: 0.04em`
- `color: #f1f1f1`
- CART link gets `text-decoration: underline`

**Logo** (`.header-logo-letters`):
- `height: 20px` — static SVG letters W/A/T/T/S with cropped viewBoxes
- `position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%)`

**Mobile** (≤1024px): nav + account link hidden, burger shown, logo swaps to simple W mark (`height: 18px`)

**Font rendering**: `body { -webkit-font-smoothing: antialiased; }`

**Classes used**: `.site-header`, `.header-pill`, `.header-nav`, `.header-logo`, `.header-logo-letters`, `.header-logo-simple`, `.header-actions`, `.header-cart-btn`, `.header-account-link`, `.header-burger`, `.header-mobile-menu`

## Meta Description Best Practices

**Target length: 120-155 characters** (optimal for SEO, avoids truncation in search results)

Guidelines:
- **Minimum:** 120 characters (under 100 is too short, hurts SEO)
- **Maximum:** 155 characters (over 160 gets truncated in Google)
- **Sweet spot:** 130-150 characters
- Include primary keyword naturally
- Write compelling copy that encourages clicks
- Each page needs a unique meta description
- Start with the most important information
- Use active voice when possible
