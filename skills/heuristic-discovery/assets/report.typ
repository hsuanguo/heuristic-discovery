// Local print defaults for the Pandoc Typst writer.
#set document(date: none)
#let ink = rgb("#162f40")
#let teal = rgb("#006f65")
#let quiet = rgb("#536c7a")
#set page(
  paper: "a4",
  margin: (x: 20mm, top: 21mm, bottom: 20mm),
  header: block(width: 100%, stroke: (bottom: 0.5pt + rgb("#c7d7de")), inset: (bottom: 6pt))[
    #text(size: 8.5pt, fill: teal, weight: "bold")[HEURISTIC DISCOVERY]
  ],
  footer: context align(right, text(size: 9pt, fill: quiet, counter(page).display("1 / 1", both: true))),
)
#set text(size: 10.8pt, fill: ink)
#set par(leading: 0.62em, spacing: 0.8em)
#show heading: set text(fill: ink, weight: "bold")
#show heading.where(level: 1): set text(size: 20pt)
#show heading.where(level: 2): set text(size: 14pt, fill: teal)
#show heading.where(level: 3): set text(size: 11.5pt)
#show link: set text(fill: teal)
#show figure.where(kind: table): set block(breakable: true)
#show table: set text(size: 9.4pt)
#set table(
  stroke: none,
  inset: (x: 5pt, y: 4pt),
  fill: (_, y) => if y == 0 { ink } else if calc.odd(y) { rgb("#eff5f6") },
)
#show table.cell.where(y: 0): set text(fill: white, weight: "bold")
#show raw.where(block: true): set text(size: 8.4pt)
#show raw.where(block: true): set block(fill: rgb("#eff5f6"), inset: 8pt, width: 100%)
