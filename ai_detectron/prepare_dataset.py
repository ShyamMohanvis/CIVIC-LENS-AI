import os
import shutil
import random
from pathlib import Path

def prepare_dataset():
    src_dir = Path('../Datasets')
    dest_dir = Path('./dataset')
    
    # Classes we want to extract
    classes_map = {
        'garbage_dumping': src_dir / 'Garbage',
        'pothole': src_dir / 'pothole' / 'images' # Only taking images folder for pothole
    }
    
    # Clean up old dataset
    if dest_dir.exists():
        print(f"Removing old dataset directory {dest_dir}...")
        shutil.rmtree(dest_dir)
        
    # Create train and val directories
    train_dir = dest_dir / 'train'
    val_dir = dest_dir / 'val'
    
    for split in [train_dir, val_dir]:
        for cls in classes_map.keys():
            os.makedirs(split / cls, exist_ok=True)
            
    print("Copying and splitting files...")
    
    # Limit number of files per class to speed up demo training, or set to None for all
    # Using a subset (e.g., 200 per class) for quick hackathon training.
    # We can increase this if full training is desired.
    MAX_FILES = 200 
    
    for cls, src_path in classes_map.items():
        if not src_path.exists():
            print(f"Warning: Source path {src_path} not found.")
            continue
            
        # Collect all images for this class
        all_files = []
        if cls == 'garbage_dumping':
            # Subfolders exist (cardboard, glass, etc.)
            for sub_dir in src_path.iterdir():
                if sub_dir.is_dir():
                    for f in sub_dir.glob('*.*'):
                        if f.suffix.lower() in ['.jpg', '.jpeg', '.png']:
                            all_files.append(f)
        else:
            # Just files in the directory
            for f in src_path.glob('*.*'):
                if f.suffix.lower() in ['.jpg', '.jpeg', '.png']:
                    all_files.append(f)
                    
        # Shuffle and limit
        random.shuffle(all_files)
        if MAX_FILES:
            all_files = all_files[:MAX_FILES]
            
        # Split 80/20
        split_idx = int(len(all_files) * 0.8)
        train_files = all_files[:split_idx]
        val_files = all_files[split_idx:]
        
        # Copy to train
        for f in train_files:
            shutil.copy(f, train_dir / cls / f.name)
            
        # Copy to val
        for f in val_files:
            shutil.copy(f, val_dir / cls / f.name)
            
        print(f"Class '{cls}': {len(train_files)} train, {len(val_files)} val.")
        
    print("Dataset preparation complete!")

if __name__ == '__main__':
    prepare_dataset()
