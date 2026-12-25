// cv-builder CV template: one approved ATS-friendly design with safe, per-person options.
// Content: /cv.yaml. Options: /style.yaml (both staged by `cvb.py build`; defaults in assets/styles.yaml).
// ATS rules kept for every option: single column, real selectable text, no tables, no icons,
// standard headings, embedded fonts. The only image ever allowed is an optional photo.

#let cv = yaml("/cv.yaml")
#let st = yaml("/style.yaml")
#let m = cv.meta

#let accent = rgb(st.accent)        // headings, name, links
#let muted = rgb(if upper(st.accent) == "#1A1A1A" { "#4D4D4D" } else { "#4A5568" })   // company line, dates; plain grey beside black

// Vertical rhythm: line < bullet < job < section, so the eye reads the structure without effort.
#let sp = (
  leading: 0.62em,
  bullet: 0.95em,
  meta: 0.95em,           // same as between bullets; tighter than 0.9em makes pdfminer mix the first bullet with the dates
  job: 1.75em,           // clearly wider than the gap between bullets (0.95em): parsers find a new job by it
  section-above: 1.5em,
  section-below: 0.65em,
)

// Light markup (*bold*) inside YAML text. eval runs in Typst's sandbox (no files, no network).
#let md(s) = eval(str(s), mode: "markup")

#set document(
  title: m.name + " — CV",
  author: m.name,
  keywords: m.at("pdf_keywords", default: m.headline).split(", "),
)
#set page(paper: st.paper, margin: (x: 1.7cm, top: 1.4cm, bottom: 1.4cm))
#set text(font: st.font, size: st.text_size * 1pt, lang: "en", region: st.region,
          ligatures: false, hyphenate: false, fill: rgb("#1A1A1A"))
#set par(justify: false, leading: sp.leading, spacing: 0.75em)
// Never break inside a hyphenated word: extractors glue "Price-\nVolume" into "PriceVolume".
#show regex("\w+(?:-\w+)+"): it => box(it)
#set list(indent: 0.2em, body-indent: 0.6em, spacing: sp.bullet, marker: [•])

#show heading.where(level: 2): it => {
  block(above: sp.section-above, below: sp.section-below, sticky: true)[
    #text(size: 11pt, weight: "bold", fill: accent, tracking: 0.06em, upper(it.body))
    #v(-0.5em)
    #line(length: 100%, stroke: 0.6pt + accent)
  ]
}

#let dates(e) = if e.start == e.end { e.start } else { e.start + " – " + e.end }
#let title(key, default) = st.at("titles", default: (:)).at(key, default: default)

// ── Header ───────────────────────────────────────────────────────────────────
#let name-block = [
  #heading(level: 1, outlined: true, text(size: 21pt, weight: "bold", fill: accent, m.name))
  #v(-0.25em)
  #text(size: 11.5pt, weight: "bold", fill: muted, m.headline)
]
#let contact-line = {
  let contact = (
    m.at("location", default: none),
    m.at("phone", default: none),
    if m.at("email", default: none) != none { link("mailto:" + m.email, m.email) },
    if m.at("linkedin", default: none) != none { link(m.links.linkedin, m.linkedin) },
    if m.at("website", default: none) != none { link(m.links.website, m.website) },
  ).filter(x => x != none)
  // An address stays in one piece: broken over two lines, readers lose half of it.
  text(size: 9.6pt, contact.map(x => box(x)).join(" | "))
}
#if st.at("photo", default: none) != none {
  // Name beside the photo; the contact line keeps the full width so links never wrap.
  grid(columns: (2.4cm, 1fr, 2.4cm), column-gutter: 0.4cm, align: (left, center + horizon, right + top),
    [], name-block,
    image("/photo" + st.photo_ext, width: 2.4cm, alt: "Photo of " + m.name))
  v(-0.2em)
  align(center, contact-line)
} else {
  align(center)[
    #name-block
    #v(-0.05em)
    #contact-line
  ]
}

// ── Sections (order and visibility come from style.yaml) ─────────────────────
#let summary-section() = if cv.at("summary", default: none) != none [
== #title("summary", "Summary")
#md(cv.summary.text)
]

// A date follows its title, and a place follows its employer or school, on the same line. At the right edge some PDF readers move them
// to another job or section. The bar is drawn, not typed: with a typed " | " OpenResume reads title and date, or employer and city, as one name.
// When both don't fit on one line, the second part starts a new line, without a bar.
#let bar = [#h(0.4em)#box(width: 0pt, height: 0pt, place(dy: -0.72em, line(angle: 90deg, length: 0.88em, stroke: 0.6pt + muted)))#h(0.4em)]
#let beside(name, more) = if more == none { name } else {
  let one-line = [#name#bar#box(more)]
  context if measure(one-line).width <= page.width - 3.4cm { one-line } else [#name \ #more]
}
#let at-place(name, place) = text(fill: muted, beside(name, if place != "" { place }))
#let place(e) = (e.at("location", default: none), e.at("mode", default: none)).filter(x => x != none).join(" | ", default: "")

// One entry per job title, each with its own dates, employer and bullets. A promotion is two entries, because parsers
// expect one title, one employer and one date range per job. `cvb.py` splits the titles before the CV gets here (data.entries).
#let job-block(i, e, bullets) = block(breakable: false, above: if i == 0 { 0em } else { sp.job }, below: 0.4em)[
  #block(sticky: true, below: sp.meta)[
    #beside(text(weight: "bold", size: 10.6pt, e.title), text(weight: "bold", fill: muted, dates(e))) \
    #at-place(e.company, place(e))
    #if e.at("note", default: none) != none [ \ #text(style: "italic", fill: muted, e.note)]
  ]
  #for b in bullets [- #md(b.text)
  ]
]

// A job stays on one page, unless the next one would then open a new page: `carry` moves this job's last bullet there (build.py says why).
#let job(i, e) = {
  let bullets = e.at("bullets", default: ())
  let carry = e.at("carry", default: false)
  job-block(i, e, if carry { bullets.slice(0, -1) } else { bullets })
  if carry {
    pagebreak()
    block(above: 0em, below: 0.4em)[- #md(bullets.last().text)]
  }
}

#let experience-section() = if cv.at("experience", default: ()).len() > 0 [
== #title("experience", "Experience")
#for (i, e) in cv.experience.enumerate() { job(i, e) }
#if cv.at("experience_earlier", default: none) != none [
  #block(above: sp.job)[*#title("experience_earlier", "Earlier career"):* #md(cv.experience_earlier.text)]
]
]

#let volunteering-section() = if cv.at("volunteering", default: ()).len() > 0 [
== #title("volunteering", "Volunteering")
#for (i, e) in cv.volunteering.enumerate() { job(i, e) }
]

#let projects-section() = if cv.at("projects", default: ()).len() > 0 [
  == #title("projects", "Projects")
  #for p in cv.projects {
    block(above: 0.8em, below: 0.4em)[
      #beside(text(weight: "bold", p.name), if p.at("date", default: "") != "" { text(fill: muted, p.date) }) \
      #for b in p.at("bullets", default: ()) [- #md(b.text)
      ]
    ]
  }
]

#let skills-section() = if cv.at("skills", default: ()).len() > 0 [
== #title("skills", "Skills")
#for s in cv.skills [
  #block(below: 0.95em, par(hanging-indent: 1em)[*#s.group:* #s.items])
]
]

#let education-section() = if cv.at("education", default: ()).len() > 0 [
== #title("education", "Education")
#for (i, ed) in cv.education.enumerate() {
  block(above: if i == 0 { 0em } else { 1.1em })[
    #set par(leading: 0.7em)
    #let start = ed.at("start", default: none)
    #let end = ed.at("end", default: "")
    #let when = if start == none or start == "" { end } else { start + " – " + end }
    #beside(text(weight: "bold", ed.degree), if when != "" { text(weight: "bold", fill: muted, when) }) \
    #at-place(ed.school, place(ed)) \
    #ed.at("details", default: "")
    #for b in ed.at("bullets", default: ()) [- #md(b.text)
    ]
  ]
}
]

#let certifications-section() = if cv.at("certifications", default: ()).len() > 0 [
== #title("certifications", "Professional Certifications")
#set list(spacing: 0.5em)
#for c in cv.certifications [- #if c.at("url", default: none) != none {
    link(c.url, underline(offset: 1.5pt, stroke: 0.4pt + accent, text(weight: "bold", fill: accent, c.name)))
  } else { text(weight: "bold", c.name) }#for part in (c.at("issuer", default: none), c.at("date", default: none)).filter(x => x != none and str(x) != "") [ | #part]
]
]

#let awards-section() = if cv.at("awards", default: ()).len() > 0 [
== #title("awards", "Awards")
#set list(spacing: 0.5em)
#for a in cv.awards [- #md(a.text)
]
]

#let publications-section() = if cv.at("publications", default: ()).len() > 0 [
== #title("publications", "Publications")
#set list(spacing: 0.5em)
#for a in cv.publications [- #md(a.text)
]
]

#let languages-section() = if cv.at("languages", default: none) != none [
== #title("languages", "Languages")
#cv.languages.text
]

#let additional-section() = if cv.at("additional", default: ()).len() > 0 [
  == #title("additional", "Additional Information")
  #for a in cv.additional [#md(a.text) \ ]
]

#let sections = (
  summary: summary-section,
  experience: experience-section,
  volunteering: volunteering-section,
  projects: projects-section,
  skills: skills-section,
  education: education-section,
  certifications: certifications-section,
  awards: awards-section,
  publications: publications-section,
  languages: languages-section,
  additional: additional-section,
)

#for key in st.section_order {
  if key not in st.at("hidden", default: ()) and key in sections { sections.at(key)() }
}
