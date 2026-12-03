"""Paths. Set the environment variable FVP_DATA to a folder that contains raw/ (downloaded public sources) and
processed/ (written by the pipeline scripts). Without it, a Data/ folder next to this repository is used."""
import os
from pathlib import Path
_cands = [os.environ.get('FVP_DATA'), str(Path(__file__).resolve().parents[1] / 'Data')]
_found = [Path(p) for p in _cands if p and Path(p).exists()]
if not _found:
    raise FileNotFoundError('Set FVP_DATA to the data folder (raw/ and processed/); see README, "How to reproduce".')
DATA = _found[0]
RAW, OUT = DATA / 'raw', DATA / 'processed'
