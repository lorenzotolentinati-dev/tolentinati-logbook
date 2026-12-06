"""Legge i dati dal PDF che il cliente manda dal Log Book.

Uso:  python app-clienti/leggi-pdf.py "Log Book <Nome Cognome> #<n> W<w>.pdf" [--json]

Dentro il PDF c'e' il file allegato logbook.json con gli stessi numeri della pagina:
qui si stampa in forma di tabella, pronto per il check settimanale e per il report.
Nessun dato viene scritto da nessuna parte: si legge e basta.
"""
import json, sys
import pymupdf


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        raise SystemExit(__doc__)
    doc = pymupdf.open(args[0])
    if 'logbook.json' not in doc.embfile_names():
        raise SystemExit('Questo PDF non viene dal Log Book: non contiene logbook.json.')
    d = json.loads(doc.embfile_get('logbook.json'))
    if '--json' in sys.argv:
        print(json.dumps(d, ensure_ascii=False, indent=1))
        return
    f = lambda s: '%s×%s%s' % (s['kg'] if s['kg'] is not None else '–', s['rip'] if s['rip'] is not None else '–',
                               ' @' + s['rir'] if s.get('rir') else '')
    print('%s · scheda #%s · W%s (%s)' % (d['cliente'], d['protocollo'], d['settimana'], d['periodo']))
    print('Peso: %s · Nota settimana: %s' % (d['peso'] or '—', d['nota_settimana'] or '—'))
    for g in d['giorni']:
        fatti = [e for e in g['esercizi'] if e['serie']]
        print('\nGIORNO %s — %s · %s' % (g['n'], g['nome'], g['data'] or 'non segnato'))
        for e in fatti:
            print('  %s%s: %s' % (e['nome'], ' [M]' if e['misura'] else '', ' · '.join(map(f, e['serie']))))
            if e['prima']:
                print('      prima (%s): %s' % (e['prima']['quando'], ' · '.join(map(f, e['prima']['serie']))))
            if e['nota']:
                print('      NOTA: ' + e['nota'])
        if g['nota']:
            print('  Com\'e\' andato: ' + g['nota'])


if __name__ == '__main__':
    main()
