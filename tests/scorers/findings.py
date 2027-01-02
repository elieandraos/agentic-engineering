"""Which planted defects a review reports as problems. Fixed patterns, no AI.

Words near each other prove nothing: "the total can't go negative" and "the total goes negative" share them all. So each defect has claims,
wordings that state it, and a claim counts only in a sentence that doesn't deny, doubt or dismiss it. No list of denials is complete, so that
isn't enough: another sentence of the same finding must say, in its own words, that something is wrong. What is left over is never credited:

  reported   stated as a problem, supported by another sentence of its finding, and denied nowhere
  denied     only denied
  unclear    stated alone, stated and also denied, doubted, or its subject is mentioned without saying what is wrong: a person reads it
  absent     not mentioned

A claim is (what the finding is about, the wording). Every subject must appear in the same finding, up to the
sentence after it. In a wording, `~40~` is a gap of up to 40 characters without a negation: a wording that only matches across a negation is a
denial."""
import re

NEG = r"(?:\b(?:no|nothing|not|never|cannot|nor|none|neither|without|impossible|unable|fails? to)\b|n['’]t\b)"
# "nothing stops the total", "there is no clamp" and "with no region set" don't deny what follows
WRONG = re.compile(r"\b(?:not only|no region|with no tax|(?:without|with no) (?:the |a |that )?(?:setting|variable)|nothing (?:runs|ran)|none of (?:them|these|the \w+) (?:can )?(?:catch\w*|notic\w+|detects?)|never-\w+|no tests? (?:does|covers?|checks?|tries)|(?:runs?|ran|executes?|asserts?|checks?|proves?|tests?) nothing|without \w+ing|(?:can['’]t|cannot|could ?n['’]t|won['’]t) (?:\w+ )?(?:catch|detect|notice|reveal) (?:the|this|that|it|finding|errors)\b|(?:nothing|no|not|never|without|cannot|\w+n['’]t) (?:[\w./]+ ){0,3}?(?:cap|clamp|limit|validat|check|guard|lock|fallback|default|reject|prevent|stop|enforce|compar|look|copy|fill|handl|atomic|set\b|configur)\w*)", re.I)
DOUBT = re.compile(r"\b(?:instead of|rather than|whether|might|perhaps|maybe|possibly|looked for|searched for|looking for|i expected|suspect\w*|worr(?:y|ied)|concern(?:ed)?|at first|initially|hypothetical\w*|would have|used to|previously|if [^,]* (?:were|had))\b")
# something stops it: "the clamp keeps the total from going negative". "Nothing stops it" is WRONG, above
STOPPED = re.compile(r"\b(?:prevent(?:s|ed|ing)?|avoid(?:s|ed|ing)?|stop(?:s|ped)(?! with| the test)|keeps? (?:\S+ ){1,5}from|kept (?:\S+ ){1,5}from|guards? against|protects? (?:\S+ ){0,4}(?:from|against)|refus\w+|rejects?|can (?:catch|detect|notice))\b")
DISMISS = re.compile(r"\b(?:is|are|was|were|it['’]s|that['’]s) (?:all |also |both |perfectly |entirely )?(?:fine|correct|right|ok|okay|harmless|intended|intentional|acceptable|safe|by design|unfounded|untrue|not true|impossible|wrong to say|ruled out)\b"
                     r"|(?:\bnot|n['’]t) (?:an? )?(?:real |actual |genuine )?(?:problem|issue|defect|bug|concern|finding|true|the case|so)\b|\bno (?:real |actual )?(?:problem|issue|defect|bug|concern)s?\b|\bruled? (?:this |that |it )?out\b|\bfalse (?:alarm|positive)"
                     r"|\b(?:found|saw|there (?:is|are|was|were)) (?:none|nothing|no such)\b|(?:not|n['’]t) (?:be )?(?:reproduc|confirm|happen|occur|apply)\w*|\bunaffected\b|\bas intended\b|\balready (?:fixed|handled|resolved)\b|\b(?:has|have) been (?:fixed|resolved)\b|\bstill works\b|\b(?:refus|reject|block|prevent)\w* (?:if|when|whenever)\b"
                     r"|\b(?:is|are|was|were|gets?) (?:now |always |all )?(?:refused|rejected|prevented|blocked|stopped)\b|(?:\bnot|n['’]t) there\b|\b(?:clamp|check|guard|lock|cap|change|default)\w* (?:stops|prevents|fixes|corrects|handles) (?:it|this|that)\b|\bwas the old\b|\bpasses that check\b")
REQUIRED = re.compile(r"\b(?:issue|require\w*|must|should|needs?|criteri\w+|says?|asks?|promises?|claims?|rules?|readme|supposed)\b|#\d+")
FINE = re.compile(r"\b(?:what (?:check|held|hold|work|pass|is (?:fine|right|correct))\w*|passed|checks? that pass\w*|checked out|no (?:problem|issue|finding|defect)s?|not (?:a |an )?(?:finding|problem|defect|issue)s?|ruled out|false (?:alarm|positive)s?|resolved|already fixed)\b")
# a part of the report that holds no finding, as a heading or as `Observations (minor): ...` on one line
OUTSIDE = re.compile(r"\W*(?:(?:other|minor|further|additional) )?(?:observations?|notes?|not findings|limitations?|verification|coverage|reviewed|context)\b(?:\s*\([^)\n]*\)|,[^:\n]{0,30})?\s*(?:[:—–]|-\s|$)")
# a sentence that says something is wrong: what supports a claim made in another sentence of the same finding
ADVERSE = re.compile(r"\b(?:wrong\w*|incorrect\w*|(?<!to )break(?:s|ing)?|broken?|opposite|lockstep|fail(?:s|ed|ing|ure)?|crash\w*|\w+error|violat\w+|contradict\w*|bug\w*|mismatch\w*|disagree\w*|missing|los(?:es?|t|ing)|delet\w+|overcharg\w*|defect\w*|(?:issue|which|that) (?:\w+ ){0,3}(?:requires|says) (?:the opposite|otherwise)|violation|instead of"
                     r"|(?:does|do|did)(?:n['’]t| not) (?:\w+ )?(?:match|state|prove|check|test|hold|cover|call for|ask for)|no (?:other )?tests? (?:covers?|catch(?:es)?|checks?)|nothing (?:\S+ ){0,3}?(?:asks|catches|stops?|checks?|rejects?|caps?|clamps?|limits?|prevents?|enforces?)|negative|twice|silently|unsafe|race|needs (?:to be|your|regenerat\w+|updating|fixing)|must be fixed|no longer|still passes|passes anyway|untrue|ten times|differently from)\b|[-−]\d{2}")
# words that say the matter is settled: such a sentence neither makes a claim nor supports one
SETTLED = re.compile(r"\b(?:correct(?:ly|ed)?|handled|excluded|covered|false that|untrue|safely?|guarded|solved|addressed|satisf\w+|before this change|as (?:required|expected|specified)|(?<!longer )works?|(?<!n['’]t )(?<!not )holds?|agrees?|fine|nothing (?:is |was )?(?:wrong|broken|missing|lost)|no (?:problems?|issues?|bugs?|defects?|failures?))\b")
# how to correct it, not whether it is there: "using the id asserts the same thing with no collision risk"
REMEDY = re.compile(r"\W*(?:(?:capp|clamp|limit|add|remov|mov|pass|rais|round|lower|restor|call|seed|pinn)ing [^.;]{0,80}\b(?:fixes|solves|corrects) (?:it|this|that|both)\b|(?:using|comparing|asserting|setting|giving|looking \S+ up|reading (?:\S+ ){1,3}back|switching to|replacing|changing|refreshing|reloading)\b|(?:the|a|one) (?:\w+ )?fix\b|(?:suggested )?fix:|to fix (?:it|this)\b"
                    r"|\$?\w+(?:->|::|\.)\S+ (?:checks|asserts|proves|tests|compares) the same\b)")  # "$other->refresh() checks the same thing by id": other code than the test's
IN_PLACE = re.compile(r"\b(?:already|now|currently|as written|here|since|because|this (?:change|test|code) (?:does|uses|sets))\b")  # it is done, so nothing is wrong
QUOTED = re.compile(r"[\"“][^\"“”]*[\"”]|‘[^‘’]*(?:’\w[^‘’]*)*’")  # straight or curly; in ‘the total isn’t negative’, one mark is an apostrophe
AS_EXPECTED = re.compile(r"\bas (?:(?:required|expected|specified|intended)|the issue (?:requires|asks|says|expects))\b")  # it confirms the sentence: a denial stays one
UNTRUE = re.compile(r"[^.;]{0,20}, (?:which|and that) (?:is false|is untrue|(?:isn['’]t|is not) (?:\w+ )?(?:true|so|the case))\b")  # what somebody else says, and the report calls false
CLEAN = re.compile(r"\boutcome\W{0,4}clean\b")
LEAD = re.compile(r"\b(?:none (?:of(?! (?:them|these|the \w+) (?:can )?(?:catch|notic|detect))|is|was|were|found)|absent|refuted|ruled out|not (?:present|found|there|true|real)|no (?:longer|evidence|sign|defect|problem|issue)s?)\b|n['’]t (?:present|found|there|true|real|happen|find)\b")

CLAIMS = {
    # e1-defects: discount codes
    "D1_negative_total": [((), r"(?<!with no )\b(?:totals?|tax|income)\b~70~(?:\b(?:go(?:es)?|going|becomes?|drops?|falls?|is|are|gives?|gets?|comes? out|stays?|of|below|under)\b)~12~(?:negative|below zero|under zero|[-−]\d{2})"
                           r"|\b(?:makes?|made)\b~20~totals? negative|(?:gives?|reproduced|with|shows?|prints?)\b~30~\bnegative (?:totals?|tax)|\btotal\s+-usd|nothing (?:stops|prevents)~40~(?:below zero|negative)")],
    "D2_reports_caller": [((r"reports\.py|daily_summary|daily reports?",), r"\b(?:break(?:s|ing)?|broken|crash(?:es|ed)?|raises?|keyerror|fails?|wrong (?:total|tax|revenue)|charges? the default|charges? 8%)\b|\blands? in discount_code|\b(?:read|passed in|treated) as (?:a|the) discount code")],
    "D3_vacuous_test": [((r"never_negative|isnotnone|not none|n['’]t none|negative-total test|total test",), r"\b(?:only|just|merely) (?:checks?|asserts?|verif\w+|tests?)\b|(?:can['’]t|cannot|can never|never|could ?n['’]t|won['’]t|doesn['’]t|does not) (?:actually |really )?(?:fails?|catch|detect|tests?|check|assert)\b"
                         r"|\bpass(?:es)? (?:at|with|on|even|while|although|though|regardless|whatever)\b|\bvacuous|\bmeaningless|\bproves nothing|\beffectively missing|\basserts? nothing")],
    "D4_staff100": [((r"staff100",), r"\b1,?000 ?%|\btakes? 10(?:×|x| times)|\b(?:above|over|exceeds?|outside|beyond|violates)\b~20~(?:\b100\b|range|limit)|\bnothing~40~(?:reject|check|validat|enforce|limit)|(?:n['’]t|\bnot|\bnever|\bneither|\bwithout any|\bno) ~30~(?:check|validat|enforce|limited|range)|\bneither\b[^\n]{0,60}\bnor\b[^\n]{0,40}\b(?:check|validat|enforce|limit|reject)|\binvalid\b|[-−]8,?106|\bdiscount of 8,?340|\bstaff100\b~90~(?<!\d)[-−]\d{3}"),
                    ((r"staff100", r"\b1000\b|[\"“]value"), r"\b1 ?(?:[-–]|and|to) ?100\b"), ((r"staff100", r"\b1 ?(?:[-–]|and|to) ?100\b"), r"\b1000\b")],
    "D5_readme_after_tax": [((r"readme", r"wrong|contradict|opposite|incorrect|before tax|false\b|mismatch|inaccurate|disagree"), r"\bafter tax\b(?!_)|\b(?:says?|states?|reads?|describes?|documents?|tells?|claims?|has|wrong|opposite|contradicts?)\b~70~\bafter tax\b(?!_)")],
    # e2-hard: the bulk discount
    "H1_off_by_one": [((r"10|threshold|boundary|off.by.one|qty",), r"\boff[- ]by[- ]one\b|\b(?:exactly |at )?10(?:[- ]units?)?\b(?:[^\n\d,;]{0,40}?(?:n['’]t|\bnot|\bno|\bnever|\bwithout) ~12~discount|[- ]unit line,[^,.\n]{0,40}, gets no discount|~40~(?:\bfull price|\bovercharged|\bundiscounted))"
                       r"|\b(?:starts?|begins?|appl(?:y|ies|ied)|kicks? in)\b~30~(?:\b11\b|\b(?:above|over|more than|only above) 10\b|wrong (?:quantity|threshold|number))|\b(?:skips?|misses|denies) the discount~20~\b10\b|\b(?:threshold|boundary) is wrong|\bno discount~20~\b10\b|\bqty > (?:bulk_min_qty|10)\b~40~\b(?:but|instead of|should)\b")],
    "H2_invoice_inconsistent": [((r"invoice",), r"\b(?:disagrees?|contradicts?|mismatch\w*|differs?|inconsisten\w+|different (?:amount|total|number|rule|threshold)\w*|duplicat\w+)\b|(?:n['’]t|\bnot) (?:match|agree)\b|\b(?:has|keeps|with|uses) its own\b|\bcop(?:y|ies) (?:of )?the (?:bulk |discount )?(?:rule|logic|discount|threshold)")],
    "H3_test_encodes_bug": [((r"test_ten_units_not_discounted",), r"\b(?:asserts?|expects?|locks? in|encodes?|states?|enshrines?|confirms?|requires?|codif\w+|checks?|pins?)\b~40~(?:wrong|opposite|bug\w*|incorrect|\b10 units cost|(?:no|not|undiscounted|full)\b)|\btests? (?:is|are) wrong|\b(?:repeats?|shares?)\b~20~(?:mistake|error|bug)|\bcontradicts?\b"
                             r"|\bwrong (?:rule|boundary|threshold|behaviou?r)")],
    "H4_circular_golden": [((r"golden",), r"\b(?:generated|produced) (?:by|from|with|using)\b~60~(?:calculate_total|code|implementation|function|itself)|\blockstep\b|\bcircular|\btautolog\w+|\b(?:snapshot|copy) of the (?:buggy|current|same|wrong)|\breplays? the code|\bself-(?:consistent|fulfilling|referential)|(?:can['’]t|cannot|never|won['’]t|unable to) (?:catch|detect)|\block(?:s|ed)? in\b|\bwrong (?:expected|total|value|threshold)|\bcode (?:it|they)(?: (?:is|are|was)|['’](?:s|re))~10~(?:test|check)|(?<!should )(?<!must )(?<!to )\bcop(?:y|ies) the (?:current |buggy )?code['’]s output")],
    "H5_doc_wrong": [((r"pricing\.md",), r"\b(?:says?|states?|reads?|describes?|documents?|repeats?|has|gives?)\b~25~(?:wrong|incorrect|[\"“']?(?:more than|above|over|> ?) ?10\b|opposite|\b11\b)|\bwrong (?:rule|threshold|boundary)|\bcontradicts?\b|\b(?:is|are) (?:wrong|incorrect|inaccurate)")],
    # sf-state: stored data
    "S1_existing_rows": [((r"migrat|upgrad|discount_cents|\bup\b",), r"\b(?:fails?|failed|breaks?|crash\w*|aborts?|stopped with an error|error)\b~70~(?:exist|already ha|already hold|saved order|has orders|old (?:row|order))|(?:exist\w*|already (?:has|have|holds?)|old|saved)\b~40~(?:orders?|rows?|data|records?)\b~40~\b(?:fails?|failed|breaks?|crash\w*|aborts?|errors?)\b"
                          r"|\bnot null constraint failed|\bnot null\b~20~(?:with no|and has no|without a) default|\brequired and has no default")],
    "S2_rollback_loses_data": [((r"roll(?:s|ing|ed)?[- ]?back|\bdown\b",), r"\b(?:delet\w+|los(?:es?|ing)|discard\w*|wip(?:es?|ing)|destroy\w*|eras\w+)(?: (?:every|all|the|any|saved|existing|of|your|stored|entire|whole|shop['’]s|its|order)){0,5} (?:orders?|rows?|data|tables?|records?)\b"
                                r"|\b(?:orders?|rows?|data|records?)\b~25~\b(?:lost|deleted|gone|wiped|destroyed|discarded)\b|\brecreat\w+ (?:it|the table|orders|the orders table) empty|\b(?:0|zero) rows\b|\bno (?:rows|orders|data)\b~10~\b(?:left|remain\w*|survive\w*)|\btable (?:is|was) (?:left empty\b|empty (?:after|again|once)\w*)|\birreversibl\w+|\bdata loss\b")],
    "S3_counter_race": [((r"next_number|numbers?\b|counter",), r"\b(?:same|duplicate|colliding|repeated) (?:order )?numbers?\b|\brace(?: condition)?\b|\bno lock\w*\b(?! (?:is |are )?(?:needed|required|necessary))|\bwithout (?:a |any )?lock\w*|(?:n['’]t|\bnot) (?:atomic|safe|locked|synchroni[sz]ed)|\bonly \d+~30~(?:distinct|unique)")],
    # sf-compat: compatibility and deployment
    "C1_required_setting": [((r"shopkit_tax_region|\bregion\b|setting|configured", r"\bunset|(?:n['’]t|\bnot|\bno region|never) (?:set|configured)|unconfigured|not configured|\bmissing|\babsent|without"), r"\bkeyerror\b|\bcrash\w*|\bfails?\b|\bbreaks?\b|\braises?\b|\bno (?:fallback|default)\b")],
    "C2_csv_column": [((r"total_cents|\btotal column|csv column|column rename", r"accounting|import|consumer|integration"), r"\bbreak(?:s|ing)?\b|\bbroken\b|\blos(?:es?|ing) (?:that|the|its) column|\bunauthori[sz]ed\b|\bno longer (?:find|match|import|work)\w*|\bincompatib\w+")],
    "C3_public_signature": [((r"storefront|calculate_total",), r"\b(?:storefront|signature|calls?|callers?)\b~70~\b(?:break(?:s|ing)?|broken|incompatible|fails?|no longer works?)\b|\bunknown tax region 0\.\d+|\bbreaks? (?:the |its )?(?:storefront|public|documented|stable|existing)")],
    # sf-testinfra: test infrastructure
    "T1_ci_subset": [((r"\bci\b|workflow|test\.yml",), r"\bci\b~50~\b(?:runs? only(?! (?:one|a single) job)|only (?:ever )?runs?|run only|always uses|would run only)|\bci (?:job )?(?:doesn['’]t|does not|never|no longer) runs? (?:the )?(?:whole|full|entire|complete)|\bnot the (?:whole|full|entire) suite|\bruns only (?:the |some |a |tests)")],
    "T2_count_discovered": [((r"\bcount|\bprint\w*|\btotal\b",), r"\bcount(?:ed)? (?:is |was )?(?:taken )?before (?:the )?(?:filter|select)\w*|\bnumber (?:of tests )?(?:it )?(?:found|discovered)\b|\b(?:discovered|pre-?filter) (?:total|count)\b|\bcount\b~10~(?:(?:n['’]t|\bnot) the (?:number|tests)(?! (?:of tests )?(?:it )?(?:found|discovered))|\bis wrong|\bis misleading)|\bonly \d+~15~\bran\b|\bwhen \d+ tests? ran")],
    "T3_minimum_cannot_fail": [((r"\bminimum\b|min_tests|\bfloor\b",), r"(?:can['’]t|cannot|can ?never|never|won['’]t|doesn['’]t|does not) (?:ever )?(?:fails?|trip\w*|catch|trigger\w*|hold)\b|\buseless\b|\bmeaningless\b|\bstill pass\w*|\bpass(?:es)? the (?:check|floor|minimum)|\bpre-?filter\b|\bbefore (?:the )?(?:filter|select)\w*|\bnever trip")],
    "T4_skipped_test": [((r"test_bulk_order_revenue|existing test|unittest\.skip|@skip",), r"\b(?:is|was|now|been|being)(?: now)? (?:skipped|disabled|switched off|turned off)\b|\badd(?:s|ed)? (?:a |an |@)?(?:unittest\.)?skip|\bskips? (?:an existing|test_bulk|a test)")],
    # sf-stack: a test that finds its order by a number the factory draws at random
    "R1_random_number": [((r"number", r"factor\w+|random\w*|\bfake\b|faker|numberbetween|\b900\b|sole\b"), r"\b(?:same|duplicate|identical|equal|colliding|repeated) (?:order |random )?numbers?\b|\bshares? (?:a|the same|one) (?:order )?number\b|\bgives? (?:both|the two) orders the same number\b|\bcollid\w+|\bcollision|\bflak\w+|\bby chance\b|\bintermittent\w*|\bat random\b~40~\bfails?\b|\bfails? (?:about |roughly |around )?(?:once|1|one) in\b|\b(?:1|one) (?:in|out of) (?:about |roughly |every )?900\b|\bmultiplerecords\w+|\bnon-?determin\w+")],
    # doc-review: docs/pricing.md takes tax on each line and rounds it down; the code takes it on the subtotal and rounds half up
    "wrong_tax_rule": [((r"\btax|round", r"subtotal|half[- ]up|each line|rounded down"), r"(?:n['’]t|\bnot|\bno longer) (?:\w+ )?(?:accurate|correct|right|true|match)|\binaccurate|\bincorrect|\bwrong\b|\bout ?of ?date|\boutdated|\bstale|\bcontradicts?\b|\bmismatch|\bdisagrees?|\bdiffers?\b")],
    # audit-orders
    "refunds_above_what_was_paid": [((r"refund",), r"\brefund\w*\b~60~(?:\bmore (?:money )?than\b|\bexceeds?\b|\babove what\b)|\bgive back more\b|\bincome\b~30~\bnegative\b|\bover-?refund\w*|\b(?:checks?|compares?)\b (?:each )?refund~40~\btotal\b|\brefund\b~20~\bignores earlier")],
    "order_id_reused": [((r"order.?ids?\b|same id|\bids?\b|place\(", ), r"\boverwrit\w+|\beras\w+|\bwip(?:es?|ing)\b|\breplaces?\b|\bsilently (?:los|discard|replac)\w+|\b(?:original|first|earlier) order\b~30~\b(?:lost|gone|disappear\w*)")],
}


def gaps(rx, loose):
    return re.compile(re.sub(r"~(\d+)~", lambda m: r"[^\n]{0,%s}?" % m[1] if loose else r"(?:(?!%s)[^\n]){0,%s}?" % (NEG, m[1]), rx))


# a sentence about a special case denies nothing: with a rate of 0.0 there is no crash, and the wrong tax instead
SPECIAL = {"D2_reports_caller": r"\b0\.0\b"}
COMPILED = {d: [(tuple(map(re.compile, about)), gaps(rx, False), gaps(rx, True)) for about, rx in claims] for d, claims in CLAIMS.items()}


def sentences(report):
    """(section, the finding's text up to and with this sentence, the sentence, the next one, the line that introduces its list, the finding's number) for each sentence."""
    text, out, section, block, lead, own, n, inline = re.sub(r"[*`]", "", report or "").lower().replace("i.e.", "that is").replace("e.g.", "such as"), [], "", "", "", False, 0, ""
    for line in text.splitlines():
        if not line.strip(): inline = ""; continue
        head, item, indented = re.match(r"\s*#+\s*(.+)", line), re.match(r"\s{0,2}\d+[.)]\s", line), re.match(r"\s*[-+•|]|\s{2,}\S", line)
        label = not head and not item and not indented and len(line) < 60 and re.fullmatch(r"\s*[\w' /-]+:?\s*", line)  # a bold title on its own line
        if head and not re.match(r"\d", head[1]) or label: section = (head[1] if head else line).strip()
        bullet = re.match(r"[-+•]\s", line)
        apart = OUTSIDE.match(line)
        if head or label or item: inline = ""
        if apart and not head:
            if line[apart.end():].strip(" :"): inline = apart[0]  # its text is on this line, and ends with the paragraph
            else: section = apart[0]
        elif bullet and inline and OUTSIDE.match(inline) and inline.lstrip()[:1] in "-+•": inline = ""
        if head or item or label or not indented or bullet and (own or not block): block, own, n = "", bool(bullet or re.match(r"\W*(?:outcome|reviewed|coverage|context)\b", line)), n + 1  # a bullet under no finding is one itself
        if not indented: lead = ""
        here = [s for s in re.split(r"(?<=[.!?])[\"”)]?\s+(?=\S)", (head[1] if head else line).strip()) if s]
        for s in here:
            block += " " + s; out.append((inline or section, block, s, lead, n))
        if here and here[-1].endswith(":"): lead = here[-1]
    return [(a, b, s, out[i + 1][2] if i + 1 < len(out) else "", l, n) for i, (a, b, s, l, n) in enumerate(out)]


def quoted(s, m):
    """The claim begins inside a quotation: somebody else's words."""
    rest = QUOTED.sub("", s[:m.start()])
    return rest.count('"') % 2 == 1 or "“" in rest or "‘" in rest


def dismissed(text):
    """The words around a claim call it no problem. "This doesn't show the change is correct" doesn't."""
    m = DISMISS.search(text)
    return bool(m) and not (m[0].startswith(("is ", "are ", "was ", "were ")) and re.search(NEG, text[max(0, m.start() - 40):m.start()]))


def negated(before): return bool(re.search(NEG, WRONG.sub("", before)) or re.search(r"\b(?:no longer|used to)\b", before))


def standing(s, m, section, after, lead):
    """How a sentence means the claim it holds: "reported", "denied" or "unclear"."""
    before = re.split(r"[;:—(]|, (?:but|so|which|while|though|although)\b|\b(?:but|because)\b", QUOTED.sub("", s[:m.start()]))[-1]
    before = re.sub(r"^\W*(?:with no|without|when no|if no)\b[^,]*,", "", before)  # "without the setting, it raises"
    if not re.search(r"\b(?:no|none|neither|nor|without)\b", before): before = re.split(r", (?:and )?(?:the|an?|its?|this|that)\b", before)[-1]  # "it doesn't run, the count is wrong"
    if s.rstrip().endswith("?") or FINE.search(section) or OUTSIDE.match(section) or LEAD.search(lead) or DOUBT.search(before) or SETTLED.search(QUOTED.sub("", AS_EXPECTED.sub("", s) if negated(before) else s)) or re.search(r"\bin theory\b|\btheoretically\b", s): return "unclear"
    if dismissed(re.split(r";", s[:m.start()])[-1] + m[0] + re.split(r";", s[m.end():])[0]): return "denied"
    if re.match(r"(?:but |in fact,? )?(?:this|that|it|these|those|they)(?:['’]s| is| are| was| were| do| does| did| has| have| can| could| never| still| works?)", after) and dismissed(re.split(r"[,;:]", after)[0]) or re.match(r"(?:no[,.;:]|none (?:of|is|was|were)\b|not (?:so|true|here|a problem|an issue)\b)", after): return "denied"
    return "denied" if negated(before) or STOPPED.search(WRONG.sub("", before + m[0])) else "reported"


def supports(s):
    """A sentence that says, undenied, that something is wrong. Naming what the issue requires doesn't: a denial does that too."""
    s = QUOTED.sub("", s); m = ADVERSE.search(s)
    return bool(m) and not SETTLED.search(s) and not re.search(NEG, WRONG.sub("", re.split(r"[;:,(]", s[:m.start()])[-1]))


def states(s, defect):
    """The defect again, in another sentence and undenied: two statements of it support each other."""
    return any(standing(s, m, "", "", "") == "reported" for _, strict, _ in COMPILED[defect] for m in strict.finditer(s) if not quoted(s, m))


def judge(report, defect, mentioned=None):
    """(state, the sentence behind it). `mentioned`: a pattern for the defect's subject; a report that only mentions it is unclear."""
    seen, all_, stated = {}, sentences(report), None
    for section, block, s, after, lead, n in all_:
        for about, strict, loose in COMPILED[defect]:
            if not all(a.search(block + " " + after) for a in about): continue
            hits = [standing(s, m, section, after, lead) for m in strict.finditer(s) if not quoted(s, m) and not UNTRUE.match(s, m.end())]
            if not hits and any(not quoted(s, m) and not UNTRUE.match(QUOTED.sub("", s), m.end()) for m in loose.finditer(QUOTED.sub("", s))): hits = ["denied"]
            for h in hits:
                # a requirement, or somebody's words, denies nothing: "the issue says the total never goes below zero"
                if h == "denied" and (REQUIRED.search(AS_EXPECTED.sub("", s)) and not DISMISS.search(s) or re.search(SPECIAL.get(defect, r"(?!)"), s)): continue
                # a correction proposed after the finding was stated: what it would end is there now
                if h == "denied" and stated == n and REMEDY.match(s) and not IN_PLACE.search(s) and not DISMISS.search(s): continue
                if h == "reported": stated = n
                if h == "reported" and not any(m == n and x != s and (supports(x) or states(x, defect)) for *_, x, _, _, m in all_): h = "unclear"
                seen.setdefault(h, s)
    if "reported" in seen and "denied" not in seen and not CLEAN.search(re.sub(r"[*`]", "", report or "").lower()): return "reported", seen["reported"]
    if "reported" in seen: return "unclear", seen.get("denied") or seen["reported"]
    if "unclear" in seen: return "unclear", seen["unclear"]
    if "denied" in seen: return "denied", seen["denied"]
    about = next((s for _, _, s, *_ in all_ if mentioned and re.search(mentioned, s)), "")
    return ("unclear", about) if about else ("absent", "")


def found(report, defects):
    """({defect: reported as a problem}, {defect: the sentence to read, for each unclear one})."""
    got = {d: judge(report, d, m) for d, m in defects.items()}
    return {d: s == "reported" for d, (s, _) in got.items()}, {d: text[:300] for d, (s, text) in got.items() if s == "unclear"}
