> English working edition. The Portuguese original in `metodo/` is the source of truth; this
> page keeps the same rules in a shorter form.

# 09 · Blocked

In real research, most hours are lost here. Not because documents do not exist, but because the digital
road is closed — and one must distinguish **"the document is not digitised"** from **"the site will not let
me in"**.

The second is solvable. So is the first, by post.

## Types of block

These are the ones found while verifying sources for this project, in December 2026. They are not
theoretical.

| Type | How it looks | Observed example |
| --- | --- | --- |
| **Institutional maintenance** | Notice on the home page; missing menus | The Torre do Tombo institutional site showed a notice, while search worked in DigitArq. |
| **JavaScript-only viewer** | "A atualizar dados", or an empty body | The Lisbon 5th Civil Registry death book viewer. See [the case](../../casos/lisboa.md). |
| **Security challenge** | "Just a moment...", 403, "enable JavaScript and cookies" | Ponta Delgada public library and regional archive; Lisbon digital newspaper library. |
| **Old address** | Redirect to a generic home page | A district archive address that started opening the general entry. |
| **Certificate or DNS failure** | SSL error, name that does not resolve | `repositoriohistorico.pt` (certificate), `abm.madeira.gov.pt` (domain). |
| **No images on the record** | The record lists no images, but the volume or bundle may have them | Common in notarial series and part of the local press. |
| **Not consultable** | "Comunicável, salvo os originais em mau estado de conservação" | Several 19th-century volumes. |
| **Authentication** | Institutional account required | Reproduction request services. |

The general lesson: **HTTP 200 does not prove access**. A page can open and not contain the document.
That is why this project records, for every source, the reading level reached and the check date — not
merely whether the address answered.

## Could the images be on the bundle?

In DigitArq, save the item's reference code and follow the hierarchy up to the bundle or volume.
Open its viewer. In a bundle, compare the file cover with the item description and look for
the start of the next file. In a bound register, look up the entry by date and number, if
known, and check the names against the item description. Neither the entry number nor the
file number tells you the image position.

If the volume or bundle also shows no images, log where you looked and contact the archive.
Until you have a clear answer, mark image availability as "unconfirmed". Use "paper only"
when the archive confirms that the document exists solely on paper.

On 30 December 2026, [item PT/ADBJA/DIO/CEBJA/003/0285/00079](https://digitarq.arquivos.pt/documentDetails/b49221a95f0e47b1be7e5ca618e4c69b)
showed no images. [Bundle 0285](https://digitarq.arquivos.pt/documentDetails/402542d8a7694ddbb9229f64cae28918)
had 1,908. So far the level is `catálogo`. On [image m1837](https://digitarq.arquivos.pt/api/rdigital/dissemination?fileId=36564141)
I read the year 1865 and the opening of the proceedings. [Image m1863](https://digitarq.arquivos.pt/api/rdigital/dissemination?fileId=36564178)
starts another file, also dated 1865. Log **m1837–m1862** as the range to check.
Use `imagem` only for what you read. Cite both the item and the specific image in the bundle.

## The seven-rung ladder

Take one rung at a time. Stop when it works.

1. **Alternative route in Portugal.** Tombo.pt links to the current viewer; NOS Portugueses leads through
   the book; GeneaPT may have the entry indexed. Changing doors solves more than expected.
2. **Web archive.** `https://arquivo.pt/textsearch?q="term"&siteSearch=digitarq.arquivos.pt` searches
   preserved pages, and `https://arquivo.pt/noFrame/replay/AAAAMMDDHHMMSS/https://...` opens them as they
   were. Good for descriptions, cotas and old transcripts — not for images.
3. **FamilySearch.** Many books were filmed before any digitisation. Look for the district collection and
   the year.
4. **Ask the archive.** A precise email resolves what no website does. Template below.
5. **Diocesan archive.** For parish registers there is often a copy in the diocese, especially for older
   books.
6. **In person.** If the document is decisive and the branch is large, one morning at the district archive
   equals months of trial and error.
7. **Record and move on.** Write `bloqueado`, the date, the exact error. Then change the question. There is
   always another question.

## The email that works

> **Subject:** Reference request — Parish of Oleiros, baptism register 1900
>
> Dear Sir or Madam,
>
> I am requesting a reference for a baptism entry I believe is held in your Archive.
>
> - **Fond:** Parish of Oleiros, municipality of Oleiros, district of Castelo Branco
> - **Series:** Baptism register, 1900
> - **Reference code:** `PT/ADCTB/PRQ/POLR08/001/00012`
> - **Cota:** `POLR08/1/Liv12B Cx 10`
> - **Entry:** no. 2, fólio 1 verso (to be confirmed)
> - **Content sought:** baptism of João, born 26 November 1899, son of Ana de Jesus, of the hamlet of Vale
>   dos Pinheiros
>
> Specific questions:
>
> 1. Does the entry exist in that book and fólio?
> 2. Does it name the father? If so, in what words?
> 3. Are there later marginal notes (death, marriage, legitimation)?
> 4. Is the volume available for on-site consultation? Opening hours?
> 5. If a digital reproduction exists, what is the procedure and cost?
>
> Thank you for your attention, and for the conservation work that made this book consultable.

Five numbered questions produce five answers. A paragraph about your family produces a polite and useless
reply. For the DGLAB network, reproduction requests go through `https://crav.arquivos.pt/`.

## What to tell the assistant when blocked

> This viewer does not open in automated mode. Do not guess its content. Help me write a request to the
> archive with these data: [cota, series, entry, names, dates]. Ask me for what is missing, one thing at a
> time. At the end, update the log line with `bloqueado`, the date and the reason.

This turns a block into a result — and prevents the worst possible assistant behaviour: filling the gap
with a plausible description.

## When the problem is reading, not access

A volume can be available and illegible: stains, ink bleeding through, a binding that cuts the margin, a
2007 scan at 72 dpi. Before giving up: ask the archive for a higher-resolution reproduction naming the
fólio; look for the same act in another source (marriage qualification, process, transcript); read the next
entry by the same hand; compare with a better-preserved book of the same period in the same parish.

## What not to do

- Do not invent a cota to "fill" the log.
- Do not copy a book description and present it as if you had read the entry.
- Do not circumvent technical protections with automation. If a site asks for verification, the request is
  for a person; write to the archive.
- Do not cite an image you did not open. If you only saw the record, cite the record and say so.

## Method lesson

Three of the four original cases in this project tripped on a real block: a stuck viewer, a date split
across a line break, and two inscriptions contradicting each other. In all three, the honest conclusion was
narrower than the initial question — and in all three the log states **what remains to be done**. That is
what makes the work transmissible.
