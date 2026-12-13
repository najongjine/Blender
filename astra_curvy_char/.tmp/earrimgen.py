import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]))
from cranial import section,BANDS
from cage import perimeter
Path(__file__).with_name('earrim.json').write_text(json.dumps([section(34+i,BANDS[2+j]) for i,j in perimeter(6,10)]))
