# 13 · Immigrants — finding the place of origin

“He was Italian” is a lead. **What is the earliest document in Portugal we can link to this person?**
If none is known, start with the entry for an identified child. Ask one question at a time.

## From a child to the parents’ home town

1. Transcribe the entire phrase. Keep birthplace, citizenship, residence, port of departure and
   passport issuing office separate. Map the journey by date, leaving gaps visible.
2. Find the marriage. Ask about the supporting file and attachments. A birth certificate may name
   a village where the marriage entry gives only a country. Compare the parents.
3. Try consular registration, foreign resident files, naturalisation, passenger lists, religious
   community records, newspapers, trade directories or burials. Check jurisdiction and coverage.
   Record the years searched and gaps. An empty index search leaves the register unread.
4. Identify the civil and religious jurisdictions at that date. Find the birth or baptism in the
   original locality and trace the link back to Portugal. Preserve both spellings and cite each
   document separately for exactly what it says.

## When names change

In a fictional case João Frederico Müller might appear as Johann Friedrich Müller, Johann Friedrich
Mueller or Jean Frédéric Muller. Try “Miler” as a phonetic lead only. Preserve the original spelling,
language and reason for each query. Try a single surname, reversed order, birth name or initials.
For other scripts retain the image and original reading. Get a second reading when a letter could
decide between families.

Imagine two candidates of the same age. One signs Müller, the other Mueller. Only the second names
the mother recorded at marriage. Look for both births. A different mother needs explaining. An
omitted mother leaves the question open. Record the source for each fact. Two copies of one entry
count as one witness. Follow the [evidence method](05-prova.md) before updating the tree.

## Friends, associates and neighbours

Read a sibling’s marriage and the children’s baptisms. Track recurring godparents and witnesses.
Compare addresses, employers, neighbours, fellow townspeople and travel companions. If a godparent
names a village, search for both people there and check their parents. A frequent witness might
work at the parish. Attendance alone does not establish kinship.

## Routes by territory

Choose by place and date. Verify custody, existence, access and coverage before citing any series.
Search by locality and parent jurisdictions in the
[FamilySearch catalogue](https://articles.familysearch.org/hc/en-us/articles/40890974066971-How-do-I-search-the-FamilySearch-Catalog-for-records).
For Europe also try [Archives Portal Europe](https://www.archivesportaleurope.net/).
A catalogue hit tells you where to look. Read the entry separately.

| Territory | First search | When the locality is missing |
| --- | --- | --- |
| Spain | Municipality, province and parish, both surnames | Filter by archive and dates in [PARES](https://pares.cultura.gob.es/pares/preguntas-frecuentes.html) and look for *naturaleza* at marriage. |
| Brazil | Municipality and state, civil and religious marriages | Compare arrivals with travelling family members. For São Paulo see [module 10](10-emigrantes.md). |
| France | *Commune* and *département*, *acte de mariage* | Request *tables décennales* for the place of residence. Search under the birth name. |
| Angola | Match historical settlement and municipality to mission or registry | Locate employment or relocation papers and identify the issuing body. |
| Mozambique | Check district and locality against boundaries for that year | Follow inventory leads “mozdata” and “ahm-mz” and check custody. |
| Cape Verde | Island, municipality and parish | Compare godparents and departure ports. Seek siblings on another island. |
| Guinea-Bissau | Try “Guiné Portuguesa” with date and settlement | Identify the administrative post or mission serving the settlement. |
| São Tomé and Príncipe | Distinguish island, parish and plantation | Seek contracts and worker lists to distinguish recruitment from birthplace. |
| Goa | Village, municipality and parish if applicable | Compare Portuguese and local spellings and seek the parents’ marriage. |
| Macau | Compare Chinese characters and Portuguese names | Trace the family in bilingual records and verify name order. |
| East Timor | Try “Timor Português” and village name | Identify the post and mission at the time. Request place name variants. |
| United Kingdom | Identify the nation and search district by birth or marriage | Compare place of birth across censuses. |
| Germany | Identify settlement and historical territory, try *Kirchenbuch* or *Standesamt* | Distinguish namesakes by denomination and district. |
| Italy | Search [Antenati](https://icar.cultura.gov.it/sistemi-e-portali/antenati) by *comune*, year and *nati* | Browse unindexed registers and marriage attachments. |
| Belgium | *Commune/gemeente* and province | Compare French and Dutch spellings in marriage and population registers. |
| Eastern Europe | Identify historical jurisdiction and successive town names | Compare patronymics, script and denomination within one community. |
| North Africa | Separate city, community and possible consulate | Compare Arabic and French spellings and the place declared by parents. |
| Middle East | Preserve original script and trace historical jurisdiction | Compare father, grandfather, community and village before assigning a surname. |

### When the archive tells only part of the story

For a Sephardic lead, seek community records and marriage contracts. Separate allegations, testimony
and corroborated facts in Inquisition files. A surname cannot establish religion. Under colonial rule,
slavery or forced migration, contextualise historical terms. Compare baptisms, manumissions, contracts
and embarkation lists. Distinguish relatives, owners and employers. An imposed surname cannot establish
kinship. Record who could assign a name and whose voice is missing. Respect [privacy](08-privacidade.md).

## Resuming a search

Log query, collection, place, years, date and result. Separate blocked searches, pending transcriptions,
conflicts, leads and reasoned exclusions. When writing to an archive give the event in the local language,
date range and place. Ask which register to consult and how.

The local planner and MCP tool `plan_research` share a case format. Include deceased people only
(`deceased` true). In `target` use `name`, `aliases`, `languages`, `year`, `margin`, `birthplace`,
`father`, `mother`, `spouse` and `occupation`. Keep sources with `candidates`. Use `collection`,
`place` and `years` in `searches`, and `name` and `role` in `network`. See the fictional
`exemplos/pesquisa.json` in the repository. Ranking determines reading order. Name similarity
is not an identity probability.

### Local example

Copy [the fictional case](../../exemplos/pesquisa.json) into the ignored private directory.
The journal is plain text. Protect it and its backups. Never put private cases under examples.

```bash
mkdir -p private
cp exemplos/pesquisa.json private/case.json
python tools/research.py private/case.json
```

Copy a pending query into a private observation file, for example `private/note.json`.

```json
{"query":"João Frederico Müller | Casamentos | Lisboa | 1888–1892","status":"blocked","note":"Viewer unavailable"}
```

Run `python tools/research.py private/case.json --record private/note.json` once. The dated
observation stays in `private/case.json.jsonl`. Omit the record option to resume. Use `searched`
or `found` for completed queries, `blocked` for retries, `transcribe`, `conflict` or `lead` for
open work. Use `rejected` with a unique candidate ID in `query` and explain why in `note`.

Name languages are `pt es fr en de it la`. The given-name vocabulary and Cyrillic conversion
are limited. Add phonetic readings, other scripts and married names in `aliases`. Network roles
are `sibling godparent witness neighbour employer companion compatriot`. For a draft supply
`request` with `language`, `event` in the chosen language, `place` and `years`. Portuguese, Spanish,
French, English, Italian and German are supported. Nothing is sent.

## Next step

Choose the disagreement that separates the candidates. For parentage, seek the marriage file and
copy the sentence naming the parents. If unresolved, state exactly what is missing.
