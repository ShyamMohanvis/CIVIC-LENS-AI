import cv2
import random
import os
from pathlib import Path
from classifier import get_classifier

def verify():
    classifier = get_classifier()
    
    # Pick a random image from the Datasets folder
    base_dir = Path('../Datasets')
    garbage_dir = base_dir / 'Garbage' / 'trash'
    pothole_dir = base_dir / 'pothole' / 'images'
    
    test_images = []
    
    if garbage_dir.exists():
        test_images.extend(list(garbage_dir.glob('*.jpg')))
    if pothole_dir.exists():
        test_images.extend(list(pothole_dir.glob('*.jpg')))
        
    if not test_images:
        print("No images found to verify.")
        return
        
    # Select 3 random images to verify
    samples = random.sample(test_images, min(3, len(test_images)))
    
    print("--- Verification Results ---")
    for img_path in samples:
        # Ground truth derived from folder path
        true_class = 'garbage_dumping' if 'Garbage' in str(img_path) else 'pothole'
        
        # Load image
        img_bgr = cv2.imread(str(img_path))
        if img_bgr is None:
            print(f"Failed to load image: {img_path}")
            continue
            
        # Predict
        predicted_class, confidence = classifier.predict(img_bgr)
        
        # Output
        print(f"\nFile: {img_path.name}")
        print(f"True Class: {true_class}")
        print(f"Predicted : {predicted_class} (Confidence: {confidence*100:.2f}%)")
        
        if true_class == predicted_class:
            print("[CORRECT]")
        else:
            print("[INCORRECT]")

if __name__ == '__main__':
    verify()
