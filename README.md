# Log Book · Tolentinati Coaching

Web app per i clienti: la scheda del protocollo, carichi / reps / RIR / note per ogni serie,
timer di recupero e il bottone «Scarica i dati» che genera il PDF della settimana da mandare
a Lorenzo.

- `www/` è tutto quello che va online (Netlify pubblica questa cartella a ogni push su `main`).
- **Nessun dato dei clienti sta qui.** La scheda arriva nel link dopo il `#`, che non viene mai
  inviato al server; carichi e note restano nel telefono del cliente e escono solo nel PDF.
- `genera-link.py` crea il link di un cliente dalla scheda nel vault:
  `python genera-link.py "<vault>/sources/<Nome Cognome>/scheda/protocollo_<n>.json"`
- `leggi-pdf.py` rilegge i dati allegati (`logbook.json`) dal PDF che il cliente manda.

Quando cambia l'app, alza il numero di versione in `www/sw.js` (`logbook-vN`) così i telefoni
prendono la versione nuova.

## Pubblicazione (GitHub Pages)

Online su https://lorenzotolentinati-dev.github.io/tolentinati-logbook/ dal ramo `gh-pages`,
che contiene solo il contenuto di `www/`. Dopo ogni modifica, alzare `logbook-vN` in `www/sw.js`, poi:

    git push origin main
    git subtree split --prefix www -b gh-pages && git push -f origin gh-pages

Su GitHub Pages `_headers` non vale: la protezione di rete sta nel `<meta>` CSP di `index.html`.
