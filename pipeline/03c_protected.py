import sys, geopandas as gpd
from config import RAW
from fvp_util import grid, write, frac_raster
P = RAW / 'protected_areas'
for st in sys.argv[1:]:
    g, mask = grid(st)
    fee = gpd.read_parquet(P / 'fee.parquet', columns=['State_Nm', 'GAP_Sts', 'Des_Tp', 'SHAPE'], filters=[('State_Nm', '=', st)]).to_crs(5070)
    es = gpd.read_parquet(P / 'easement.parquet', columns=['State_Nm', 'GAP_Sts', 'Des_Tp', 'SHAPE'], filters=[('State_Nm', '=', st)]).to_crs(5070)
    print(st, 'fee', len(fee), 'easements', len(es), 'easement types', es.Des_Tp.value_counts().head(6).to_dict())
    gap12 = frac_raster(fee[fee.GAP_Sts.astype(str).isin(['1', '2'])].geometry, g, sub=4)
    anyfee = frac_raster(fee.geometry, g, sub=4)
    agre = frac_raster(es[es.Des_Tp == 'AGRE'].geometry, g, sub=4)
    anyes = frac_raster(es.geometry, g, sub=4)
    write(st, 'protected', [gap12, anyfee, agre, anyes], ['gap12_frac', 'publicfee_frac', 'ag_easement_frac', 'any_easement_frac'], mask)
