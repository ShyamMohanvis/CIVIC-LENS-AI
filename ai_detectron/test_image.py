import sys
import cv2
from classifier import get_classifier

def manual_verify(image_path):
    print(f"Loading image from: {image_path}")
    
    img_bgr = cv2.imread(image_path)
    if img_bgr is None:
        print("[Error] Could not load the image. Please check the file path.")
        return
        
    classifier = get_classifier()
    print("Model loaded. Analyzing image...")
    
    predicted_class, confidence = classifier.predict(img_bgr)
    
    print("\n" + "="*30)
    print(f"File: {image_path}")
    print(f"Prediction: {predicted_class}")
    print(f"Confidence: {confidence*100:.2f}%")
    print("="*30 + "\n")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_image.py <path_to_image>")
        print("Example: python test_image.py ../Datasets/pothole/images/1.jpg")
    else:
        manual_verify(sys.argv[1])
