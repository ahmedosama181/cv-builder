"""UK and US spelling, from real word pairs. Guessing by word endings refuses good words (supervise, enterprise) and misses bad ones (behaviour)."""
from __future__ import annotations

import re

_IZE = """organ real recogn util minim maxim optim standard priorit summar special central categor author final custom modern digit autom computer local global
normal rational commercial monet capital economy equal general general harmon hospital ideal immun industrial initial institutional legal liberal
mechan mobil motor national neutral penal personal popular privat public revital sensit social stabil steril symbol synchron synthes synerg system
visual character critic emphas energ famil formal fertil hypothes italic item material memor moral natural random regular scrutin subsid tokenis token
anonym pseudonym containeris container contextual conceptual operational professional prior verbal western victim vandal agon apolog bapt colon decentral
demoral destabil reorgan reutil depersonal incentiv internal external marginal patron pressur serial strateg theor tantal terror tyrann urban vapor weapon crystal
crystall deputor cannibal dramat finaliz fraternal galvan jeopard lion mesmer ostrac philosoph plagiar polar proselyt pulver reorganiz sermon solemn trivial tranquil""".split()
_OUR = "behavi col fav flav harb hon hum lab neighb rum sav vap endeav od rig vig arm cand clam ferv parl splend tum val".split()
_RE = "cent theat lit fib calib lust meag somb spect".split()
_METRES = "kilomet centimet millimet".split()
_LL = """model travel label cancel level signal channel fuel total counsel dial equal marshal jewel shovel tunnel initial panel rival spiral unravel pedal quarrel
revel stencil swivel towel trial tinsel bevel funnel gravel libel medal""".split()
_WORDS = """defence:defense offence:offense pretence:pretense licence:license programme:program programmes:programs paediatric:pediatric paediatrics:pediatrics
paediatrician:pediatrician orthopaedic:orthopedic orthopaedics:orthopedics anaesthetic:anesthetic anaesthetics:anesthetics anaesthetist:anesthetist
anaesthesia:anesthesia gynaecology:gynecology gynaecological:gynecological haematology:hematology haemoglobin:hemoglobin haemorrhage:hemorrhage oesophagus:esophagus
oestrogen:estrogen foetal:fetal leukaemia:leukemia diarrhoea:diarrhea caesarean:cesarean aetiology:etiology ageing:aging aluminium:aluminum manoeuvre:maneuver
manoeuvres:maneuvers cheque:check cheques:checks tyre:tire tyres:tires kerb:curb plough:plow storeys:stories sceptical:skeptical grey:gray jewellery:jewelry
enrolment:enrollment enrolments:enrollments fulfilment:fulfillment fulfil:fulfill fulfils:fulfills instalment:installment instalments:installments skilful:skillful
skilfully:skillfully wilful:willful marvellous:marvelous woollen:woolen pyjamas:pajamas moustache:mustache mould:mold moulding:molding smoulder:smolder acknowledgement:acknowledgment
judgement:judgment catalogue:catalog catalogues:catalogs catalogued:cataloged cataloguing:cataloging analyse:analyze analysed:analyzed analysing:analyzing analyser:analyzer
catalyse:catalyze catalysed:catalyzed paralyse:paralyze paralysed:paralyzed dialyse:dialyze hydrolyse:hydrolyze breathalyse:breathalyze
practised:practiced practising:practicing artefact:artifact artefacts:artifacts cosy:cozy draughty:drafty draughtsman:draftsman whilst:while amongst:among
modeller:modeler travellers:travelers traveller:traveler counsellor:counselor counsellors:counselors jeweller:jeweler labour:labor mum:mom
kilometre:kilometer metres:meters metre:meter organisational:organizational""".split()
# The US form is also a British word with another meaning (a computer program, a gas meter, to check), so it is never wrong in a UK CV.
_FINE_IN_UK = {"program", "programs", "license", "meter", "meters", "check", "checks", "tire", "tires", "curb", "stories", "catalog", "acknowledgment", "judgment", "while", "among", "practicing",
               "practiced", "mold", "mom", "aging", "liter", "vapor", "artifact", "artifacts", "initialing", "fulfill", "drafty", "draftsman", "fetal"}
# The British form is also a US word.
_FINE_IN_US = {"whilst", "amongst", "mould", "grey", "acknowledgement", "judgement", "catalogue", "catalogues", "mum", "ageing"}


def _pairs() -> dict[str, str]:
    p: dict[str, str] = {}
    for s in _IZE:
        for a, b in (("ise", "ize"), ("ises", "izes"), ("ised", "ized"), ("ising", "izing"), ("iser", "izer"), ("isers", "izers"), ("isation", "ization"), ("isations", "izations")):
            p[s + a] = s + b
    for s in _OUR:
        for e in ("", "s", "ed", "ing", "able", "ably", "al", "ally", "ful", "less", "ite", "ites", "hood", "hoods", "er", "ers", "ist"):
            p[s + "our" + e] = s + "or" + e
    for s in _RE + _METRES:
        for a, b in (("re", "er"), ("res", "ers"), ("red", "ered")):
            p[s + a] = s + b
    for s in _LL:
        for e in ("ed", "ing", "er", "ers"):
            p[s + s[-1] + e] = s + e
    p.update(w.split(":") for w in _WORDS)
    return p


UK_US = _pairs()
US_UK = {us: uk for uk, us in UK_US.items()}


def wrong(word: str, variant: str) -> str | None:
    """The spelling this CV should use instead, or None when the word is fine."""
    w = word.casefold()
    if variant == "en-GB":
        return None if w in _FINE_IN_UK else US_UK.get(w)
    return None if w in _FINE_IN_US else UK_US.get(w)


def lower_words(texts: list[str]) -> set[str]:
    """Words written small, plus the first word of each sentence. A capital elsewhere marks a name (World Health Organization), and names keep their spelling."""
    out: set[str] = set()
    for t in texts:
        for s in re.split(r"(?<=[.!?:;])\s+", t):
            ws = re.findall(r"[^\W\d_]+", s)
            out |= {w for w in ws if w.islower()} | ({ws[0].casefold()} if ws and ws[0][1:].islower() else set())
    return out
