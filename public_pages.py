"""Public pages. No login.

Estonian and English guides, the SCORM/xAPI protocol, the AI note,
the accessibility statement, privacy, a DPA template, and the price
list. Prices and hosting facts that are still unknown are marked.
"""

from __future__ import annotations

import markdown as markdown_lib

PAGES = ("user-guide", "admin-guide", "scorm-xapi", "ai-assistant", "accessibility", "privacy", "dpa", "pricing")

TITLES = {
    "user-guide": {"en": "User guide", "et": "Kasutusjuhend"},
    "admin-guide": {"en": "Admin guide", "et": "Halduri juhend"},
    "scorm-xapi": {"en": "SCORM and xAPI test protocol", "et": "SCORMi ja xAPI katseprotokoll"},
    "ai-assistant": {"en": "AI assistant", "et": "Tehisintellekti abiline"},
    "accessibility": {"en": "Accessibility statement", "et": "Juurdepääsetavuse teatis"},
    "privacy": {"en": "Privacy notice", "et": "Privaatsusteade"},
    "dpa": {"en": "Data processing agreement template", "et": "Andmetöötluslepingu mall"},
    "pricing": {"en": "Price list and licence terms", "et": "Hinnakiri ja litsentsitingimused"},
}

_EN = {
    "user-guide": """
## Authoring

Sign in as a teacher. Open **Manage courses**, create a course, then open **Blocks** on a lesson. Add text, a heading, an image with alt text, a video with a transcript, columns, a callout, an accordion, a button and a quiz. **Course theme** sets the font, colours, logo, layout and custom CSS. The same design is inside the downloaded package.

## Moodle export

Open the course and choose **Export SCORM 1.2** or **Export xAPI**. In Moodle 4.x add a SCORM activity and upload the ZIP. The learner finishes the course in the player. Moodle records the status and the score. A plain **Download course (ZIP)** opens from `index.html` with no learning-management system.

## Roles and co-editing

The course owner shares it with authors in the same organisation as editor or reviewer. An editor locks one lesson for 30 minutes; the lock shows who holds it. A reviewer can comment on a block and cannot save. **Version history** restores an earlier save.

## AI usage note

The AI is an assistant only. A human author reviews and approves all content before publication. Drafts are labelled **AI-ga loodud**.

## HTTPS

Use the site only over HTTPS. The production host is `https://fastlearn.school`. Do not send passwords or course packages over plain HTTP.
""",
    "admin-guide": """
## Accounts and roles

An administrator invites people and sets the account role: student, teacher or administrator. On a course, the owner adds an editor or a reviewer from the same organisation. Authors from another organisation cannot open the course.

Seat reassignment is an administrator action: remove the course role from one person and grant it to another in the same organisation. Courses are not limited by a package count.

## Moodle and the package

Keep the export ZIP. Import it as a SCORM activity. Confirm the gradebook shows the status and the score after the learner finishes. The protocol page records the Moodle 4.5 check.

## Co-editing

Tell authors to edit one lesson at a time. If the lock is held, the page names the holder. The lock expires after 30 minutes. Restore a version from the history list if a save should be undone.

## AI and HTTPS

Turn the EU Mistral assistant off from the administrator profile, or set `AI_ASSISTANT_ENABLED=false` on the host. The AI usage note still applies when it is on: a human approves every draft before publication.

Serve the site with TLS 1.2 or TLS 1.3 only. HSTS belongs on the public host. This page does not replace an SSL Labs report.
""",
    "scorm-xapi": """
## Package

One ZIP contains the lesson text, media, navigation and tests. SCORM 1.2 uses `imsmanifest.xml` and the ADL SCORM 1.2 schema. The player calls `LMSInitialize`, `LMSSetValue` for `cmi.core.lesson_status` and `cmi.core.score.raw`, `LMSCommit` and `LMSFinish`. It does not call back to fastlearn.school.

The xAPI ZIP contains the same player plus `tincan.xml` and `cmi5.xml`, and also `imsmanifest.xml` so Moodle can grade it. Statements use the actor, the verb and the activity id.

## Moodle 4.5 check (5 December 2026)

This check used a local Moodle 4.5.4 (Build 20250414), not the production site. Both ZIPs imported as SCORM activities. The learner answered, moved to the next lesson, left, and resumed on that lesson. Finish stored `passed` and score `100`. The gradebook showed `100.00` for both activities. The xAPI `passed` statement recorded the actor, the verb `http://adlnet.gov/expapi/verbs/passed`, the object and score 100. The local statement store is not Learning Locker or SCORM Cloud. The ADL SCORM Cloud suite was not run. Do not treat the tender row as met until this is live and this page is public on the production host.
""",
    "ai-assistant": """
## What it does

The tutor and the authoring assistant call Mistral on La Plateforme. The default endpoint is `https://api.mistral.ai/v1`, hosted in the European Union. Known US language-model hosts are refused before a request is sent.

The tutor answers in the lesson chat. The authoring assistant drafts questions. A draft stays pending until a person approves it.

## AI usage note

The AI is an assistant only. A human author reviews and approves all content before publication. The label on a draft is **AI-ga loodud**. Intellectual property in the approved course stays with the customer.

## Data and training

Prompts are stripped of email addresses and of the signed-in person's display name. Do not paste personal data into the tutor.

**No-training basis:** Mistral's La Plateforme API terms state that customer prompts and outputs submitted through the API are not used to train Mistral's generative models. Confirm the current terms at [Mistral legal](https://legal.mistral.ai/) before relying on them. An organisation can turn the assistant off.
""",
    "accessibility": """
## Statement

FastLearn aims to conform to **WCAG 2.2 level AA**. This statement is **self-assessed**. An external audit has not been commissioned. The product should let an author build a course that can meet AA: alt text is required on images, video has a transcript field, the player has a visible focus style, and the scenario controls are buttons.

## Axe check

On 5 December 2026 axe-core reported no remaining serious or critical issues on the application shell, the block-authoring form, and an exported course player. The earlier shell failures were contrast on the section labels, the sign-in link and the version line; those now use the darker muted ink. The report is `docs/accessibility_axe.md`. A manual screen-reader pass with NVDA and VoiceOver has not been recorded.
""",
    "privacy": """
## Who is responsible

**TODO:** the controller's legal name, registry code and address will be completed by the operator before publication. Until then this notice is a draft.

FastLearn stores the account, course content, enrolment and learning progress that the customer enters.

## Sub-processors

| Sub-processor | Role | Region | Status |
| --- | --- | --- | --- |
| TODO: hosting provider legal name | Application and database hosting | TODO: EU region and country | Placeholder for the operator |
| Mistral | AI assistant, only when the organisation leaves it on | European Union (La Plateforme) | Named |
| TODO: email or error-log provider, if any | Transactional mail or logs | TODO | Placeholder |

No other sub-processor is authorised by this draft. The operator will replace every TODO before the notice is relied on.
""",
    "dpa": """
## Template, not a signed agreement

This page is a template for a data processing agreement. It is not signed. The parties, the date and the annexes are blank on purpose.

**Customer (controller):** TODO name, registry code, address.

**Processor:** TODO Predictive Labs legal name, registry code, address.

The processor hosts the service, stores the account and learning data the customer submits, and uses the sub-processors named in the privacy notice. The processor does not sell personal data. People who no longer need access are removed. The customer may ask for export or deletion of a person's data. The tender or the signed contract prevails if it conflicts with this template. A breach that affects personal data is reported to the customer without undue delay. This template is governed by the law named in the contract, or by Estonian law if the contract is silent.
""",
    "pricing": """
## Licence

The customer may create **unlimited courses**. Seats can be **reassigned**: an administrator removes one person's course role and grants it to another person in the same organisation. **Collaboration stays inside the customer organisation.** Authors from another organisation cannot open the course.

If the tender or the signed contract conflicts with these terms, **the tender or the contract prevails**.

## Prices

These figures are placeholders. **Julian sets the prices.** Do not treat them as an offer.

| Item | Placeholder |
| --- | --- |
| Seat, per year | JULIAN: set the price |
| Extra organisation | JULIAN: set the price |
| Support | JULIAN: set the price |

Currency, VAT and the billing period are also for Julian to set.
""",
}

_ET = {
    "user-guide": """
## Autorlus

Logi sisse õpetajana. Ava **Kursuste haldus**, loo kursus ja ava tunnil **Blocks**. Lisa tekst, pealkiri, pilt koos alternatiivtekstiga, video koos transkriptsiooniga, veerud, esiletõst, akordion, nupp ja test. **Course theme** määrab kirja, värvid, logo, paigutuse ja kohandatud CSS-i. Sama kujundus on allalaaditud pakis.

## Moodle eksport

Ava kursus ja vali **Export SCORM 1.2** või **Export xAPI**. Moodle 4.x-is lisa SCORMi tegevus ja laadi ZIP üles. Õppija lõpetab kursuse mängijas. Moodle salvestab oleku ja skoori. Tavaline **Download course (ZIP)** avaneb failist `index.html` ilma õpihaldussüsteemita.

## Rollid ja kaasautorlus

Kursuse omanik jagab seda sama organisatsiooni autoritega toimetaja või retsensendina. Toimetaja lukustab ühe tunni 30 minutiks; lukk näitab, kes seda hoiab. Retsensent saab plokki kommenteerida ega saa salvestada. **Versiooniajalugu** taastab varasema salvestuse.

## Tehisintellekti märkus

Tehisintellekt on ainult abiline. Inimautor vaatab kogu sisu üle ja kinnitab selle enne avaldamist. Mustandid on märgistatud **AI-ga loodud**.

## HTTPS

Kasuta saiti ainult HTTPS-i kaudu. Tootmise aadress on `https://fastlearn.school`. Ära saada paroole ega kursusepakke tavalise HTTP kaudu.
""",
    "admin-guide": """
## Kontod ja rollid

Haldur kutsub inimesi ja määrab konto rolli: õppija, õpetaja või haldur. Kursusel lisab omanik toimetaja või retsensendi samast organisatsioonist. Teise organisatsiooni autorid ei saa kursust avada.

Koha ümbermääramine on halduri toiming: eemalda kursuse roll ühelt inimeselt ja anna see teisele sama organisatsiooni inimesele. Kursuste arv ei ole paketiga piiratud.

## Moodle ja pakk

Hoia ekspordi ZIP alles. Impordi see SCORMi tegevusena. Kontrolli, et pärast lõpetamist näitab hinneteleht olekut ja skoori. Protokollilehel on Moodle 4.5 kontroll.

## Kaasautorlus

Palu autoritel muuta ühte tundi korraga. Kui lukk on kellegi käes, näitab leht hoidjat. Lukk aegub 30 minuti pärast. Taasta versioon ajaloost, kui salvestus tuleb tagasi võtta.

## Tehisintellekt ja HTTPS

Lülita EL-i Mistrali abiline halduri profiilil välja või sea hostis `AI_ASSISTANT_ENABLED=false`. Kui abiline on sees, kehtib endiselt märkus: inimene kinnitab iga mustandi enne avaldamist.

Paku saiti ainult TLS 1.2 või TLS 1.3 kaudu. HSTS kuulub avalikule hostile. See leht ei asenda SSL Labsi aruannet.
""",
    "scorm-xapi": """
## Pakk

Üks ZIP sisaldab tunni teksti, meediat, navigeerimist ja teste. SCORM 1.2 kasutab faili `imsmanifest.xml` ja ADL SCORM 1.2 skeemi. Mängija kutsub `LMSInitialize`, `LMSSetValue` väljadele `cmi.core.lesson_status` ja `cmi.core.score.raw`, `LMSCommit` ja `LMSFinish`. See ei helista tagasi aadressile fastlearn.school.

xAPI ZIP sisaldab sama mängijat ning faile `tincan.xml` ja `cmi5.xml`, samuti `imsmanifest.xml`, et Moodle saaks hinnet panna. Avaldused sisaldavad tegijat, verbi ja tegevuse identifikaatorit.

## Moodle 4.5 kontroll (5. detsember 2026)

Kontroll kasutas kohalikku Moodle 4.5.4 (Build 20250414), mitte tootmiskeskkonda. Mõlemad ZIP-id imporditi SCORMi tegevustena. Õppija vastas, liikus järgmise tunnini, lahkus ja jätkas samalt tunnilt. Lõpetamine salvestas oleku `passed` ja skoori `100`. Hinneteleht näitas mõlema tegevuse puhul `100.00`. xAPI avaldus `passed` sisaldas tegijat, verbi `http://adlnet.gov/expapi/verbs/passed`, objekti ja skoori 100. Kohalik avalduste hoidla ei ole Learning Locker ega SCORM Cloud. ADL SCORM Cloudi komplekti ei käivitatud. Ära loe hankerea täidetuks, enne kui see on tootmises avalik.
""",
    "ai-assistant": """
## Mida see teeb

Juhendaja ja autorluse abiline kutsuvad Mistrali La Plateforme'il. Vaikeaadress on `https://api.mistral.ai/v1` Euroopa Liidus. Tuntud USA keelemudelite hostid lükatakse enne päringut tagasi.

Juhendaja vastab tunni vestluses. Autorluse abiline koostab küsimuste mustandi. Mustand jääb ootele, kuni inimene selle kinnitab.

## Tehisintellekti märkus

Tehisintellekt on ainult abiline. Inimautor vaatab kogu sisu üle ja kinnitab selle enne avaldamist. Mustandi silt on **AI-ga loodud**. Kinnitatud kursuse intellektuaalomand jääb kliendile.

## Andmed ja treenimine

Päringutest eemaldatakse e-posti aadressid ja sisse loginud inimese kuvanimi. Ära kleebi juhendajasse isikuandmeid.

**Treenimiskeeld:** Mistrali La Plateforme'i API tingimused ütlevad, et API kaudu saadetud kliendi päringuid ja vastuseid ei kasutata Mistrali generatiivsete mudelite treenimiseks. Kinnita kehtivad tingimused lehel [Mistral legal](https://legal.mistral.ai/), enne kui neile tuginetakse. Organisatsioon saab abilise välja lülitada.
""",
    "accessibility": """
## Teatis

FastLearn püüdleb vastavusele **WCAG 2.2 tasemele AA**. See teatis on **enesehinnang**. Välist auditit ei ole tellitud. Autor peaks saama ehitada kursuse, mis võib AA-le vastata: pildil on kohustuslik alternatiivtekst, videol on transkriptsiooni väli, mängijal on nähtav fookus ja stsenaariumi juhtelemendid on nupud.

## Axe kontroll

5. detsembril 2026 ei leidnud axe-core enam tõsiseid ega kriitilisi probleeme rakenduse kestal, plokiautorluse vormil ega eksporditud kursuse mängijal. Varasemad kesta vead olid kontrasti puudujäägid jaotiste siltidel, sisselogimislingil ja versioonireal; need kasutavad nüüd tumedamat tooni. Aruanne on `docs/accessibility_axe.md`. Käsitsi ekraanilugeja kontrolli NVDA ja VoiceOveriga ei ole salvestatud.
""",
    "privacy": """
## Kes vastutab

**TODO:** vastutava töötleja juriidiline nimi, registrikood ja aadress lisab käitaja enne avaldamist. Seni on see teade mustand.

FastLearn säilitab konto, kursuse sisu, registreerumise ja õppeedenemise, mille klient sisestab.

## Volitatud töötlejad

| Volitatud töötleja | Roll | Piirkond | Olek |
| --- | --- | --- | --- |
| TODO: majutaja juriidiline nimi | Rakenduse ja andmebaasi majutus | TODO: EL-i piirkond ja riik | Käitaja kohatäide |
| Mistral | Tehisintellekti abiline, kui organisatsioon selle sisse jätab | Euroopa Liit (La Plateforme) | Nimetatud |
| TODO: e-posti või logi teenus, kui see on olemas | Teavitused või logid | TODO | Kohatäide |

Ühtegi teist volitatud töötlejat see mustand ei luba. Käitaja asendab iga TODO enne, kui teatele tuginetakse.
""",
    "dpa": """
## Mall, mitte allkirjastatud leping

See leht on andmetöötluslepingu mall. See ei ole allkirjastatud. Pooled, kuupäev ja lisad on taotluslikult tühjad.

**Klient (vastutav töötleja):** TODO nimi, registrikood, aadress.

**Töötleja:** TODO Predictive Labs juriidiline nimi, registrikood, aadress.

Töötleja majutab teenust, säilitab kliendi esitatud konto- ja õppeandmed ning kasutab privaatsusteatises nimetatud volitatud töötlejaid. Töötleja ei müü isikuandmeid. Inimestelt, kellel ligipääsu enam vaja ei ole, võetakse ligipääs ära. Klient võib küsida inimese andmete eksporti või kustutamist. Hange või allkirjastatud leping on ülimuslik, kui see on selle malliga vastuolus. Isikuandmeid puudutavast rikkumisest teavitatakse klienti põhjendamatu viivituseta. Malli suhtes kohaldatakse lepingus nimetatud õigust või lepingu vaikimisel Eesti õigust.
""",
    "pricing": """
## Litsents

Klient võib luua **piiramatu arvu kursusi**. Kohti saab **ümber määrata**: haldur eemaldab ühe inimese kursuse rolli ja annab selle teisele inimesele samas organisatsioonis. **Koostöö jääb kliendi organisatsiooni sisse.** Teise organisatsiooni autorid ei saa kursust avada.

Kui hange või allkirjastatud leping on nende tingimustega vastuolus, **on hange või leping ülimuslik**.

## Hinnad

Need arvud on kohatäited. **Hinnad määrab Julian.** Ära käsitle neid pakkumisena.

| Rida | Kohatäide |
| --- | --- |
| Koht aastas | JULIAN: määra hind |
| Lisakorraldus | JULIAN: määra hind |
| Tugi | JULIAN: määra hind |

Valuuta, käibemaks ja arveldusperiood jäävad samuti Juliani määrata.
""",
}

COPY = {"en": _EN, "et": _ET}


def _body(lang: str, slug: str) -> str:
    rendered = markdown_lib.markdown(COPY[lang][slug], extensions=["extra", "sane_lists"])
    return rendered


def register(app):
    from fasthtml.common import A, Div, H1, Li, NotStr, P, Ul
    from starlette.responses import RedirectResponse
    from components.layout import app_shell

    def _nav(lang: str, slug: str):
        other = "et" if lang == "en" else "en"
        return Div(
            P(
                A("ET", href=f"/p/et/{slug}"),
                " · ",
                A("EN", href=f"/p/en/{slug}"),
                " · ",
                A("Index", href="/p"),
            ),
            Ul(*[Li(A(TITLES[name][lang], href=f"/p/{lang}/{name}")) for name in PAGES]),
        )

    @app.get("/p")
    def public_index(req):
        lang = "et"
        content = Div(
            H1("FastLearn"),
            P(A("Eesti", href="/p/et/user-guide"), " · ", A("English", href="/p/en/user-guide")),
            Ul(*[Li(A(TITLES[name][lang], href=f"/p/{lang}/{name}"), " · ", A("EN", href=f"/p/en/{name}")) for name in PAGES]),
            cls="page-content",
        )
        return app_shell(content, user=None, lang=lang, title="FastLearn", current_path="/p")

    @app.get("/p/en/authoring-sample")
    def authoring_sample(req):
        from starlette.responses import HTMLResponse
        return HTMLResponse(authoring_form_html())

    @app.get("/p/{lang}/{slug}")
    def public_page(req, lang: str, slug: str):
        if lang not in COPY or slug not in PAGES:
            return RedirectResponse("/p", status_code=303)
        content = Div(
            H1(TITLES[slug][lang]),
            _nav(lang, slug),
            NotStr(_body(lang, slug)),
            cls="page-content",
        )
        return app_shell(content, user=None, lang=lang, title=TITLES[slug][lang], current_path=f"/p/{lang}/{slug}")


def authoring_form_html() -> str:
    """The same fields as the lesson block editor, as a full document for checks."""
    fields = """
    <form action="/app/author/blocks/1" method="post" enctype="multipart/form-data">
      <label for="block_type">Type</label>
      <select id="block_type" name="block_type">
        <option>text</option><option>heading</option><option>image</option>
        <option>video</option><option>columns</option><option>callout</option>
        <option>accordion</option><option>button</option><option>quiz</option>
      </select>
      <label for="body">Text</label>
      <textarea id="body" name="body"></textarea>
      <label for="extra">Alt text</label>
      <input id="extra" name="extra">
      <label for="src">Image, video or link</label>
      <input id="src" name="src">
      <label for="file">Upload</label>
      <input id="file" name="file" type="file">
      <label for="spacing">Spacing</label>
      <select id="spacing" name="spacing"><option>regular</option><option>compact</option><option>roomy</option></select>
      <button type="submit">Add block</button>
    </form>
    """
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Blocks</title>
  <style>
    body {{ font-family: "Source Sans 3", sans-serif; color: #1b1a17; background: #fffdf8; margin: 24px; }}
    label, button, select, input, textarea {{ display: block; margin: 8px 0; font: inherit; }}
    button {{ background: #0f3d32; color: #fff; min-height: 44px; padding: 8px 16px; }}
    :focus-visible {{ outline: 3px solid #0b3a82; outline-offset: 2px; }}
  </style>
</head>
<body>
  <main>
    <h1>Blocks</h1>
    <p>Add a block. An image needs alt text.</p>
    {fields}
  </main>
</body>
</html>
"""
