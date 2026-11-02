"""Shared I/O for the adversary's residue checks (reads the team's committed files read-only)."""
import os
import numpy as np
import pandas as pd

PR7 = os.environ.get('PR7', '/tmp/gp-scratch/asteroids/adv-recovery/pr7')
DATA = '~/dev/projects/asteroids/data/m1'
HERE = os.path.dirname(os.path.abspath(__file__))


def read_psv(path=None):
    path = path or f'{PR7}/results/pipeline/linkages/observations.psv'
    rows = [l.rstrip('\n') for l in open(path) if not l.startswith(('#', '!'))]
    hdr = rows[0].split('|')
    df = pd.DataFrame([r.split('|') for r in rows[1:]], columns=hdr)
    for c in ['ra', 'dec', 'rmsRA', 'rmsDec', 'mag']:
        df[c] = df[c].astype(float)
    t = pd.to_datetime(df.obsTime.str.rstrip('Z'))
    df['mjd_mid'] = (t - pd.Timestamp('1858-11-17')).dt.total_seconds() / 86400.0
    df['expnum'] = df.remarks.str.split('.').str[1].astype(int)
    df['night'] = np.floor(df.mjd_mid - 0.5).astype(int)
    return df


def classes():
    c = pd.read_csv(f'{PR7}/results/truth/F1/linkage_classification.csv')
    return c.set_index('linkage_id')
