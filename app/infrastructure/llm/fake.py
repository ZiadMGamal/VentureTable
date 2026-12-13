"""Deterministic offline LLM client.

Builds text from the FACTS / CONTEXT JSON embedded in the prompt, so the demo
and tests run with no model and no internet. Every number in the output comes
from the supplied facts (the section validator checks this).
"""
import json
import re

ARABIC_RE = re.compile('[؀-ۿ]')


def _extract_json(text: str, marker: str):
    i = text.find(marker)
    if i < 0:
        return None
    start = text.find('{', i + len(marker))
    if start < 0:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(text[start:])
        return obj
    except (ValueError, TypeError):
        return None


def _money(value):
    try:
        return f"${int(value):,}"
    except (TypeError, ValueError):
        return "not available"


def _fmt_int(value):
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return str(value)


class FakeLLMClient:
    """Offline client: deterministic, fact-grounded text. No API key needed."""

    def __init__(self, reply=None):
        self.reply = reply
        self.calls = []

    def complete(self, prompt, **kw):
        self.calls.append(prompt)
        return self._build(prompt)

    def stream(self, prompt, **kw):
        self.calls.append(prompt)
        text = self._build(prompt)
        for word in text.split(' '):
            yield word + ' '

    # ---- dispatch ----
    def _build(self, prompt):
        if self.reply is not None:
            return self.reply
        m = re.search(r'SECTION:\s*(\w+)', prompt)
        if m:
            facts = _extract_json(prompt, 'FACTS (JSON):') or {}
            return self._section(m.group(1), facts)
        ctx = _extract_json(prompt, 'CONTEXT (JSON):') or {}
        qm = re.search(r'QUESTION:\s*(.*)', prompt, re.S)
        question = qm.group(1).strip() if qm else ''
        return self._chat(ctx, question)

    def _section(self, key, facts):
        builders = {
            'concept': self._concept,
            'market': self._market,
            'location': self._location,
            'menu_ideas': self._menu_ideas,
            'startup_cost': self._startup_cost,
            'risks': self._risks,
        }
        return builders.get(key, lambda f: 'Section content is not available in offline mode.')(facts)

    # ---- plan sections ----
    def _concept(self, f):
        v = f.get('venture') or {}
        cuisine = v.get('cuisine') or 'the planned cuisine'
        seats, budget, target = v.get('seats'), v.get('budget'), (v.get('target_customers') or '').strip()
        t1 = f"A {cuisine} restaurant concept."
        if seats:
            t1 += f" The plan is built around a dining room of {seats} seats"
            t1 += f" and a start-up budget of {_money(budget)}." if budget else "."
        else:
            t1 += "."
        t2 = f"Target customers: {target}." if target else "Target customer group: not available."
        return t1 + "\n\n" + t2

    def _market(self, f):
        v = f.get('venture') or {}
        area = f.get('area') or {}
        comps = f.get('competitors') or []
        cuisine = v.get('cuisine') or 'the planned cuisine'
        lines = []
        n = area.get('competitor_count')
        if n is not None:
            lines.append(f"There are {n} {cuisine} competitors on record in the selected area.")
        if comps:
            lines.append("Recorded competitors and their latest inspection grades:")
            lines.append("")
            lines.append("| Name | Grade | Score |")
            lines.append("| --- | --- | --- |")
            for c in comps[:6]:
                grade = c.get('grade') or 'ungraded'
                score = c.get('score') if c.get('score') is not None else 'n/a'
                lines.append(f"| {c.get('dba', '?')} | {grade} | {score} |")
        demo = []
        if area.get('median_income'):
            demo.append(f"median household income of {_money(area['median_income'])}")
        if area.get('population'):
            demo.append(f"population of {_fmt_int(area['population'])}")
        if demo:
            as_of = area.get('as_of')
            lines.append(f"The area shows {' and '.join(demo)}" + (f" (as of {as_of})." if as_of else "."))
        if not lines:
            return "Market data is not available."
        return "\n".join(lines)

    def _location(self, f):
        v = f.get('venture') or {}
        area = f.get('area') or {}
        comps = f.get('competitors') or []
        cuisine = v.get('cuisine') or 'the planned cuisine'
        parts = []
        ft = area.get('foot_traffic_score')
        if ft is not None:
            parts.append(f"The foot traffic score recorded for the selected site is {ft}.")
        bits = []
        if area.get('median_income'):
            bits.append(f"median household income of {_money(area['median_income'])}")
        if area.get('population'):
            bits.append(f"population of {_fmt_int(area['population'])}")
        if bits:
            as_of = area.get('as_of')
            parts.append(f"Local demographics show {' and '.join(bits)}" + (f" (as of {as_of})." if as_of else "."))
        n = area.get('competitor_count')
        if n is not None:
            names = ', '.join(c.get('dba', '?') for c in comps[:3])
            tail = f"; the recorded set includes {names}." if names else "."
            parts.append(f"{n} {cuisine} competitors are on record in the area{tail}")
        if v.get('address'):
            parts.append(f"The planned site is {v['address']}.")
        return '\n'.join(parts) if parts else "Location data is not available."

    def _menu_ideas(self, f):
        v = f.get('venture') or {}
        cuisine = (v.get('cuisine') or 'the planned cuisine').lower()
        return (
            f"Five dishes that fit {cuisine} and the local income level:\n"
            f"- A signature {cuisine} main built around one star ingredient.\n"
            "- A lighter lunch option for weekday office traffic.\n"
            "- A shareable smalls plate to encourage table sharing.\n"
            "- A seasonal special that rotates without new equipment.\n"
            "- A dessert that reuses ingredients already in the kitchen."
        )

    def _startup_cost(self, f):
        cost = f.get('cost_band') or {}
        v = f.get('venture') or {}
        if not cost:
            return "Cost-band data is not available for this borough."
        lines = [f"Cost bands for {cost.get('borough', 'the area')} (assumptions - verify actual costs before making financial decisions):"]
        pairs = [('Rent', 'rent_min', 'rent_max'), ('Equipment', 'equipment_min', 'equipment_max'), ('Staff', 'staff_min', 'staff_max')]
        for name, lo_k, hi_k in pairs:
            lo, hi = cost.get(lo_k), cost.get(hi_k)
            if lo is not None and hi is not None:
                lines.append(f"- {name}: {_money(lo)} to {_money(hi)}")
            elif lo is not None:
                lines.append(f"- {name}: {_money(lo)}")
        if v.get('budget'):
            lines.append(f"Total planned budget: {_money(v['budget'])}.")
        return '\n'.join(lines)

    def _risks(self, f):
        v = f.get('venture') or {}
        area = f.get('area') or {}
        cost = f.get('cost_band') or {}
        cuisine = v.get('cuisine') or 'the planned cuisine'
        risks = []
        n = area.get('competitor_count')
        if n is not None:
            risks.append(
                f"1. Competition - {n} {cuisine} competitors are on record in the area. "
                "Mitigation: define a clear niche and a defensible price-to-quality position before opening."
            )
        if cost:
            top = sorted({name for name, mx in (('rent', cost.get('rent_max')), ('equipment', cost.get('equipment_max')), ('staff', cost.get('staff_max'))) if mx})
            if top:
                risks.append(
                    f"2. Cost - the cost bands for {cost.get('borough', 'the area')} are assumptions covering "
                    f"{' and '.join(top)}. "
                    "Mitigation: confirm actual lease and fit-out pricing with local providers before committing."
                )
        ft = area.get('foot_traffic_score')
        if ft is not None:
            risks.append(
                f"3. Foot traffic - the recorded score is {ft}; treat it as directional, not a guarantee of volume. "
                "Mitigation: test visibility and signage assumptions with a short pre-opening offer."
            )
        as_of = area.get('as_of')
        if as_of:
            risks.append(
                f"4. Data currency - demographics are as of {as_of}. "
                "Mitigation: re-check the source data before finalising the business case."
            )
        if not risks:
            return "The available information is insufficient to identify specific risks."
        return '\n'.join(risks)

    # ---- advisor chat ----
    def _chat(self, ctx, question):
        v = ctx.get('venture') or {}
        cuisine = v.get('cuisine') or 'the planned cuisine'
        n = ctx.get('competitor_count')
        grade_a = (ctx.get('by_grade') or {}).get('A', 0)
        income, pop = ctx.get('median_income'), ctx.get('population')
        ar = bool(ARABIC_RE.search(question or ''))

        if ar:
            parts = []
            if n is not None:
                parts.append(f"عدد مطاعم {cuisine} المسجلين في المنطقة هو {n}، ومنهم {grade_a} درجتهم A.")
            bits = []
            if income:
                bits.append(f"متوسط دخل الأسرة {_money(income)}")
            if pop:
                bits.append(f"عدد السكان {_fmt_int(pop)}")
            if bits:
                parts.append("بيانات المنطقة: " + " و".join(bits) + ".")
            low = (question or '').lower()
            if ARABIC_RE.search(question or ''):
                parts.append(
                    "الإرشاد العام: ابدأ بتحديد الشريحة المستهدفة وموقع الشارع قبل التزامك بالإيجار، "
                    "وأترك هامش أمان في الميزانية. ده توجيه عام مش مدعوم ببيانات محلية. "
                    "المصادر: NYC DOHMH restaurant inspection data; US Census ACS 5-year."
                )
            elif 'risk' in low or 'cost' in low or 'budget' in low:
                parts.append(
                    "Before committing, check the same-cuisine competitor count, your rent assumptions, and budget headroom. "
                    "This is general guidance, not local data."
                )
            else:
                parts.append(
                    "To stand out, compete on a clear niche and a better price-to-quality ratio. "
                    "That is general advice, not backed by local data. "
                    "Sources: NYC DOHMH restaurant inspection data; US Census ACS 5-year."
                )
            return "\n\n".join(parts)

        parts = []
        if n is not None:
            parts.append(
                f"Within your selected area there are {n} {cuisine} restaurants on record, "
                f"and {grade_a} of them hold an A inspection grade."
            )
        bits = []
        if income:
            bits.append(f"the median household income is {_money(income)}")
        if pop:
            bits.append(f"the population is {_fmt_int(pop)}")
        if bits:
            parts.append("Local data shows " + " and ".join(bits) + ".")
        low = (question or '').lower()
        if any(k in low for k in ('risk', 'cost', 'budget', 'money', 'expens')):
            parts.append(
                "Before committing, check the same-cuisine competitor count, your rent assumptions, and budget headroom. "
                "This is general guidance, not local data."
            )
        elif 'compet' in low or 'strong' in low:
            parts.append(
                "To stand out, compete on a clear niche and a better price-to-quality ratio "
                "rather than on a generic menu."
            )
        else:
            parts.append(
                f"{cuisine.title()} can work here: run the location analysis with a smaller radius "
                "to see who is closest. That part is general advice, not backed by local data."
            )
        parts.append("Sources: NYC DOHMH restaurant inspection data; US Census ACS 5-year.")
        return "\n\n".join(parts)
