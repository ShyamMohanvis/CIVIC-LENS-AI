"""Train a road, lighting and leak specialist on review manifests only."""
import argparse
from train_damage import fit

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--legacy', action='store_true', help='Rebuild the original street head')
    args = parser.parse_args()
    sources = ['screen5.json', 'screen6.json', 'screen7.json']
    if not args.legacy:
        sources.append('screen8.json')
    fit(sources, ['electricity', 'water', 'pothole', 'background'],
        'street.npz' if args.legacy else 'street8.npz')
