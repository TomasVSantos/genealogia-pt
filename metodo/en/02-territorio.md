> English working edition. The Portuguese original in `metodo/` is the source of truth; this
> page keeps the same rules in a shorter form.

# 02 · Territory

A place name is not an address. "Vale dos Pinheiros" may be a hamlet of a parish, that parish may now
belong to another municipality, and the book may sit in an archive that is not today's district.

## Four layers to keep apart

| Layer | Example | Where to look today |
| --- | --- | --- |
| Hamlet | Vale dos Pinheiros | Entry header and margin; 1758 parish memoirs |
| Parish (freguesia) | Oleiros, patron Our Lady of the Conception | Tombo.pt, DigitArq, GeneaPT |
| Municipality (concelho) | Oleiros | Official administrative map; lists of extinct municipalities |
| District / diocese | Castelo Branco / Portalegre | District archive; diocesan archive |

Two traps that cost afternoons:

- **Civil district and diocese do not coincide.** Oleiros is in the district of Castelo Branco and the
  diocese of Portalegre.
- **The old municipality disappeared.** Many were abolished in 1836, 1855 and 1895. A register from the
  1870s may say "municipality of Pedrógão" for a place now in Oleiros.

## The four routes

### 1. Tombo.pt — the map of the books

`https://tombo.pt` is the fastest way to learn **which books exist and where**. Pages follow a
predictable pattern: `/d/` district, `/m/` municipality, `/f/` parish. For Oleiros: `/d/castelo-branco`,
`/m/olr`, `/f/olr08`.

Each parish page lists baptism, marriage and death ranges with links to the archive viewer. Searching by
place name returns homonyms in other districts: Oleiros also exists in Vila Verde, Guimarães and Ponte
da Barca. **Choose by district, not by name.**

Limit: Tombo.pt tells you where the book is, not what it says. It is not a name index.

### 2. DigitArq — the DGLAB catalogue

`https://digitarq.arquivos.pt` describes fonds, series, books and documents across dozens of archives.
Use **Advanced search → Documents**, combining the series title with the archive, or paste the reference
code.

- **Do not search personal names in the general field.** The catalogue describes volumes. A hit for
  "Maria Fernandes" is almost always a volume she produced or an institutional subject.
- **Check the hierarchy.** If the series is 1852–1904 and your year is 1850, you are in the wrong fond.
- **Check for a digital representation.** If the record lists no images, check the volume
  or bundle too, as described in [module 09](09-bloqueios.md).

Two field observations: the **viewer** needs JavaScript and sometimes sits at "A atualizar dados"
(updating data); and **reproduction requests** moved to `https://crav.arquivos.pt/`.

### 3. GeneaPT — the entry index

`https://paroquiais.genea.pt` describes individual entries: type, date, parish, book, entry number,
archive, people and parentage. It is the only one of these that answers "who was called Manuel and was
baptised in Monção in 1875". Its "confidence" field tells you where the information came from, not
whether the reading is right. Many entries say "image not linked at the archive": the card is a lead,
the register is something else.

### 4. FamilySearch — the filmed collection

Large parts of the Portuguese parish registers were microfilmed, with collections by district (for
example Braga parish registers 1530–1911, and priestly qualification processes 1596–1911). Free account.
Some images only open in a family history centre. Use it for years missing from Portuguese archives, but
always cite the Portuguese archive holding the original.

## Recipe: from a place to a book

1. Write the place as the family says it.
2. Look it up on Tombo.pt by district, then municipality, then parish.
3. Note the ranges and the archive.
4. Confirm cota, reference code and image count in DigitArq.
5. Check GeneaPT for a name index.
6. Only then open the image and read it.

If step 2 returns several parishes with the same name, use the patron saint and the diocese. Entry
headers usually say "Parish of X, municipality of Y, diocese of Z" — the most reliable identification
there is, because it was written by someone who was there.

## Worked example: Oleiros

| Step | What was seen |
| --- | --- |
| Parish | Oleiros, patron Our Lady of the Conception, diocese of Portalegre |
| Old fond | Torre do Tombo, `PT/TT/PRQ/POLR08`, 1581–1856 |
| Modern fond | Castelo Branco District Archive, `PT/ADCTB/PRQ/POLR08`, 1842–1904 |
| Series | Baptisms, 1852–1904 |
| 1900 book | `PT/ADCTB/PRQ/POLR08/001/00012`, cota `POLR08/1/Liv12B Cx 10` |
| Images | 35; opening term on image 2; entries on images 3 and 4 |

The same parish has **two fonds**, one national and one district, split by year. That is why "in which
year" must come before "in which archive".

## When the parish no longer exists

After 2013 many parishes were merged into *uniões das freguesias*. The old name is still what appears in
registers and certificates, and it is what you search. If you cannot find it, look in Tombo.pt (which
keeps historical names), in the 1758 parish memoirs (which describe each parish's term, patron and
annexes), and in the official administrative map for the current correspondence.

## Common errors

- Searching the archive catalogue by hamlet name. Catalogues describe volumes, not places.
- Assuming today's district is the district in the register.
- Giving up because the viewer will not open. The cota is already a result; see
  [09 · Blocked](09-bloqueios.md).
