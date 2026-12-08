"""The pada pāṭha of the Saṃhitā, from vedamantra-book's pada TSV (kandas-pada/), for the
pada view of the reading pages: per pañcāśat, its vākyas, each a list of pada tokens."""
import os, re, sys


def load(src):
    """{'1.1.1.1': [[token, ...], ...]} or {} when the pada data is not in the checkout."""
    d = os.path.join(src, 'pada')
    if not os.path.isdir(d):
        return {}
    if d not in sys.path:
        sys.path.insert(0, d)
    import tsdata
    recs, _, _ = tsdata.load_pada()
    return {k: [v for v in r['vakyas'] if v] for k, r in recs.items()}

