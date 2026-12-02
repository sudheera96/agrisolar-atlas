"""Data lives OUTSIDE OneDrive (moved Nov 23, 2026): C:\\Research_Data\\FoodVsPower\\Data"""
import os
from pathlib import Path
_cands = [os.environ.get('FVP_DATA'), r'C:\Research_Data\FoodVsPower\Data',
          os.path.expanduser('~/mnt/Research_Data/FoodVsPower/Data')]
DATA = next(Path(p) for p in _cands if p and Path(p).exists())
RAW, OUT = DATA / 'raw', DATA / 'processed'
