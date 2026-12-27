"""Real names of the paints that fit the MP5: python -I tools/name_paints.py build"""
import re,sys,glob,collections
from pathlib import Path
d=Path(sys.argv[1]); N={}
for f in glob.glob(str(d/'names'/'*.tsv')):
    for l in open(f,encoding='utf8',errors='replace'):
        p=l.split('\t')
        if len(p)>1: N.setdefault(p[0].upper(),p[1].strip().lower())
G=collections.defaultdict(dict)
for s,h,n in re.findall(r'([0-9A-F]{8}) ([0-9A-F]{8}) ([^;\n]+);',(d/'paints.log').read_text(errors='replace')):
    G[s][h]=(n,N.get(h,'?'))
assert sum(map(len,G.values()))>390
for s,c in G.items():
    k=collections.Counter(re.sub(r'weapondeco_(material_[a-z]+_[a-z]+|[a-z]+).*',r'\1',v[1]) for v in c.values())
    print(s,len(c),k.most_common(4)); 
    print('    ',list(c.values())[:3])
