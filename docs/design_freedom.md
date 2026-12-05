# Design freedom

# Kujundusvabadus

Authors build a lesson from blocks: text, heading, image with alt text, video with a transcript, columns, callout, accordion, button and quiz. Open **Blocks** on the lesson. The preview is the HTML that the SCORM, xAPI and web export ships.

Autor ehitab tunni plokkidest: tekst, pealkiri, pilt koos alternatiivtekstiga, video koos transkriptsiooniga, veerud, esiletõst, akordion, nupp ja test. Ava tunnil **Blocks**. Eelvaade on HTML, mille SCORM-, xAPI- ja veebieksport kaasa paneb.

**Course theme** stores the font, heading font, colours, logo, layout and a custom CSS field on the course. The export appends that CSS to `player.css` and includes the logo. Images and short videos are stored on the application server. In production that server is the EU host, so uploads do not go to a separate region.

**Course theme** salvestab kursusele kirja, pealkirjakirja, värvid, logo, paigutuse ja kohandatud CSS-i. Eksport lisab selle CSS-i faili `player.css` ja võtab logo kaasa. Pildid ja lühivideod salvestatakse rakendusserverisse. Toodangus on see server EL-i host, seega üleslaadimised ei lähe eraldi piirkonda.

An image without alt text is refused. Custom CSS is kept, with script-like tokens removed.
