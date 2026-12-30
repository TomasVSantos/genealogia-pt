# English announcement

For r/Genealogy, r/portugal, genealogy forums, and mailing lists. Plain, specific, no hype.

---

## Finding Portuguese ancestors with the AI you already have

Most Portuguese genealogy advice assumes you know what an archival *fundo* is, that you hold a
reader's card, and that you enjoy viewers built in 2007. Most AI genealogy advice assumes the model
knows where the documents are. It does not. When it doesn't, it invents a reference code with
enormous confidence.

I built **Raízes** to fix that: a research method for Portuguese
ancestry, designed to run inside an ordinary chat with ChatGPT or Claude — free accounts, phones,
nothing installed.

**The rule: no name enters the tree without a trail.**

What is in it:

- **Thirteen method modules** — interview, territory (hamlet → parish → municipality → district and
  diocese), Portuguese naming conventions, palaeography, evidence and conflicting records, research
  log, tree and GEDCOM 5.5.1, privacy, blocked archives, emigrants, Madeira and the Azores.
- **49 verified Portuguese sources.** Not a link list: each entry states coverage, how to search,
  what blocks access, what to do instead, and **what was actually reached** — `imagem` (read the
  scan), `registo` (read an index), `catálogo` (read the description), `informação` (institutional
  pages), `bloqueado` (tried, failed, recorded with a date).
- **Six real case studies**, failures included: three boys named João baptised in Oleiros in 1900; two
  compatible Manuels in the same Monção book and year; two inscriptions contradicting each other on
  one 1790 foundling note; a newspaper that dates Fernando Pessoa's death by an adverb split across a
  line break; a Madeiran marriage index that warns you where it is unreliable; and a passport entry
  that names a destination and nothing else.
- **One link to send.** The assistant opens the repository and picks the module it needs.
- **A single-file Markdown guide** you can read offline or paste into a chat in parts.
- **An optional agent skill and a read-only MCP server**, with no dependencies.

Two things worth knowing if you are starting:

1. **The same parish often has two fonds** — one at the Torre do Tombo, one at the district archive,
   split by year. "Which year" must come before "which archive".
2. **Passport registers are indexed item by item** in the DigitArq catalogue, with applicant,
   destination and passport number — unlike parish books, a surname search can find a person there.

What this project will not do: promise that a record exists, merge two people on a matching name, or
redistribute archive images. Much paper was lost — the 1755 earthquake, the 1911 move to civil
registration, and volumes now "not consultable" because of condition.

MIT licensed. Inspired by and crediting [Genealogia Brasil](https://github.com/jotage0410/genealogia-brasil)
by jotage0410, which supplied the working structure: one question at a time, evidence separated from
hypothesis, failures recorded.

github.com/TomasVSantos/genealogia-pt

Happy to answer questions about specific archives, and especially interested in corrections from
anyone who knows a diocesan archive better than this document does.

---

## Posting notes

- Do not claim coverage that is not there: diocesan archives, most emigration destinations, notarial
  fonds and local press are explicitly listed as unverified.
- If someone asks about Brazil, the honest answer is that the structure travels but the sources do
  not — the project deals with Portuguese archives.
