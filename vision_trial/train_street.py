"""Train a road, lighting and leak specialist on review manifests only."""
from train_damage import fit

if __name__ == '__main__':
    fit(['screen5.json', 'screen6.json', 'screen7.json'],
        ['electricity', 'water', 'pothole', 'background'], 'street.npz')
