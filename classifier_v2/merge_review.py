"""Merge heterogeneous candidate CSVs without silently dropping provenance."""
import argparse
from kit import rows,write
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',nargs='+',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    rr=[r for f in a.inputs for r in rows(f)]
    if not rr:raise ValueError('No candidate rows')
    fields=list(dict.fromkeys(k for r in rr for k in r))
    write(a.output,rr,fields)
    print(f'{len(rr)} candidate rows; duplicates and conflicting annotations must be reviewed before balancing.')
if __name__=='__main__':main()
