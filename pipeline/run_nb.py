import sys, nbformat, os
from nbclient import NotebookClient
f=sys.argv[1]; nb=nbformat.read(f,as_version=4)
NotebookClient(nb,timeout=900,kernel_name='python3',resources={'metadata':{'path':os.getcwd()}}).execute()
nbformat.write(nb,f); errs=[c for c in nb.cells if c.cell_type=='code' and any(o.get('output_type')=='error' for o in c.get('outputs',[]))]; print(f,'errors:',len(errs))
