"""Genera il link del Log Book per un cliente, a partire dalla scheda gia' scritta.

Uso:
    python app-clienti/genera-link.py "sources/<Nome Cognome>/scheda/protocollo_<n>.json"
    python app-clienti/genera-link.py <spec.json> --json      # stampa il protocollo e basta

Legge la specifica JSON della scheda (la stessa di code/genera-scheda.py) e la bozza che
quella specifica nomina, sezioni "## GIORNO n — NOME (serie)" con la tabella
| # | Esercizio | Serie | Reps | Rest | Note |. Da li' costruisce il protocollo che vede
il cliente e lo mette DENTRO il link, dopo il #: la parte dopo il # non arriva mai al
server, quindi sul sito non resta niente del cliente.

Nel link c'e' tutta la scheda del PDF tranne spiegazioni e tecniche, che sono uguali
per tutti e stanno nel codice dell'app: il cliente riceve solo il link.

Il cliente apre il link sul telefono, lo aggiunge alla schermata Home e da li' in poi
segna i carichi. A protocollo nuovo si genera un link nuovo: lo storico resta nel telefono.

Un esercizio e' MISURA se sta nella lista "log_book" della specifica o se la sua nota
comincia con MISURA. Il nome del file e il cognome restano sul telefono del cliente.
"""
import base64, json, os, re, sys, zlib

# Indirizzo dell'app pubblicata. Si cambia una volta sola, quando e' online.
APP_URL = os.environ.get('LOGBOOK_URL', 'https://lorenzotolentinati-dev.github.io/tolentinati-logbook/')


def pulisci(t):
    return re.sub(r'\*\*(.+?)\*\*', r'\1', t).replace('`', '').strip()


def base_nome(t):
    return re.sub(r'\s*\(.*?\)\s*$', '', t).strip().lower()


def leggi_bozza(md, misura_nomi):
    giorni = []
    for m in re.finditer(r'^## GIORNO (\d+) — (.+?) \((\d+)\)\s*$(.*?)(?=^## |\Z)', md, re.M | re.S):
        n, nome, _tot, corpo = m.groups()
        es = []
        for r in re.finditer(r'^\| \d+ \| (.+?) \| (\d+) \| (.+?) \| (.+?) \| (.+) \|\s*$', corpo, re.M):
            nm, serie, reps, rest, note = (pulisci(x) for x in r.groups())
            e = {'nm': nm, 's': int(serie), 'r': reps, 'rest': '' if rest in ('-', '—') else rest, 'nt': note}
            if base_nome(nm) in misura_nomi or note.upper().startswith('MISURA'):
                e['m'] = 1
            if 'manubri' in nm.lower():
                e['k'] = 1
            es.append(e)
        g = {'n': int(n), 'nome': pulisci(nome), 'es': es}
        c = re.search(r'\*\*Cardio:\*\*\s*(.+)', corpo)
        if c:
            g['cardio'] = pulisci(c.group(1))
        giorni.append(g)
    if not giorni:
        raise SystemExit('ERRORE: nella bozza non trovo sezioni "## GIORNO n — NOME (serie)".')
    return giorni


def mobilita_di_serie():
    """La mobilita' di serie di code/genera-scheda.py, per le specifiche che non la scrivono."""
    import importlib.util
    f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'code', 'genera-scheda.py')
    if not os.path.exists(f):
        return None
    m = importlib.util.spec_from_file_location('genera_scheda', f)
    mod = importlib.util.module_from_spec(m)
    try:
        m.loader.exec_module(mod)
    except Exception:
        return None
    return getattr(mod, 'MOBILITA', None)


def data_iso(testo, chiave):
    m = re.search(chiave + r'[^0-9\n]{0,30}(\d{2})/(\d{2})/(\d{4})', testo, re.I)
    return '%s-%s-%s' % (m.group(3), m.group(2), m.group(1)) if m else ''


def protocollo(spec_path):
    spec = json.load(open(spec_path, encoding='utf-8'))
    cartella = os.path.dirname(os.path.dirname(os.path.abspath(spec_path)))
    bozza = os.path.join(cartella, spec['bozza'])
    if not os.path.exists(bozza):
        bozza = os.path.join(os.path.dirname(os.path.abspath(spec_path)), spec['bozza'])
    md = open(bozza, encoding='utf-8').read()
    misura = {base_nome(x) for x in spec.get('log_book', [])}
    giorni = leggi_bozza(md, misura)
    nomi_spec = spec.get('giorni') or []
    for g, nome in zip(giorni, nomi_spec):
        g['nome'] = nome
    inizio = data_iso(md, 'inizio')
    if not inizio:
        print('ATTENZIONE: nella bozza non trovo la data di inizio: la settimana in corso'
              ' il cliente la sceglie a mano.', file=sys.stderr)
    rampa = {base_nome(x) for x in spec.get('rampa', [])}
    for g in giorni:
        for e in g['es']:
            if base_nome(e['nm']) in rampa:
                e['ra'] = 1
    log = spec.get('log_book', [])
    n_log = sum(len(x['esercizi']) for x in log) if log and isinstance(log[0], dict) else len(log)
    p = {
        'v': 1,
        'id': '%s-%s' % (re.sub(r'[^a-z]', '', spec['cliente'].lower()), spec['protocollo']),
        'cliente': spec['cliente'],
        'n': spec['protocollo'],
        'inizio': inizio,
        'check': data_iso(md, 'check') or spec.get('check', ''),
        'sett': int(spec.get('settimane', 6)),
        'schema': spec.get('schema', ''),
        'giorni': giorni,
        'lb': n_log,
    }
    # Il resto della copertina del PDF: mobilita', addominali, passi. Spiegazioni e tecniche
    # sono uguali per tutti e stanno gia' nell'app, cosi' il link resta corto.
    mob = spec.get('mobilita') or mobilita_di_serie()
    if mob:
        p['mob'] = mob
    if spec.get('addominali'):
        ab = spec['addominali']
        p['abs'] = {k: ab[k] for k in ('frequenza', 'serie', 'rest', 'esercizi') if k in ab}
    if spec.get('passi'):
        p['passi'] = spec['passi']
    return p


def link(p):
    raw = json.dumps(p, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    z = c.compress(raw) + c.flush()
    return APP_URL + '#p=' + base64.urlsafe_b64encode(z).decode().rstrip('=')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        raise SystemExit(__doc__)
    p = protocollo(args[0])
    if '--json' in sys.argv:
        print(json.dumps(p, ensure_ascii=False, indent=1))
        return
    esercizi = sum(len(g['es']) for g in p['giorni'])
    misura = sum(1 for g in p['giorni'] for e in g['es'] if e.get('m'))
    print('%s #%s: %d giorni, %d esercizi (%d misura), %d settimane dal %s'
          % (p['cliente'], p['n'], len(p['giorni']), esercizi, misura, p['sett'], p['inizio'] or '?'),
          file=sys.stderr)
    print(link(p))


if __name__ == '__main__':
    main()
