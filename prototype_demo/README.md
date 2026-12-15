# CIVIC Lens AI - Prototype Classification Module

This directory contains the prototype classification module for CIVIC Lens AI, used to demonstrate the complete complaint workflow while the actual Computer Vision/ML classifier is under development.

## 1. How to Run the Application
1. Open this directory in your file explorer.
2. Double-click the `index.html` file to open it in your default web browser.
3. The interface will load immediately—no build step or local server is strictly required for this standalone demo.

## 2. Supported Image Formats
The prototype supports uploading standard image formats for demonstration:
- JPG / JPEG
- PNG
- WEBP

## 3. Filename Classification Rules
Since this is a prototype, the classification is purely deterministic based on the uploaded image's filename.
The filename is normalized (extensions removed, lowercased, spaces/hyphens/underscores normalized), and then numeric tokens are extracted.

- A token consisting entirely of `1`s (e.g., `1`, `11`, `111`) → **Pothole**
- A standalone token `2` → **Garbage**
- A standalone token `3` → **Street Light**
- A standalone token `4` → **Sewage**

**Ambiguous Filenames:**
If a single token contains multiple class identifiers (e.g., `12` or `123`), or if the filename contains multiple different valid class tokens, the system will return an **Ambiguous** error message.

## 4. Demonstration Examples
To test the workflow, try uploading images renamed to the following:
- `pothole_1.jpg` → Detects **Pothole**
- `garbage_2.jpg` → Detects **Garbage**
- `streetlight_3.jpg` → Detects **Street Light**
- `sewage_4.jpg` → Detects **Sewage**

You can also test robust matching with variations:
- `road_111.jpg` → Detects **Pothole**
- `road_1_test.jpg` → Detects **Pothole**
- `image_123.jpg` → Results in **Ambiguous** error

## 5. Important Limitation
**This is a prototype and NOT a real ML classifier.**
No Artificial Intelligence, CNNs, or ResNet models are used in this temporary module. It exists solely to unblock the development and presentation of the user interface and complaint routing workflow.

## 6. Future Real AI Pipeline
The code is architected to isolate the classification rule behind the `classifyImage()` function.
In the future, the pipeline will be upgraded without rewriting the web application:

Uploaded Image
      ↓
Image Validation
      ↓
Preprocessing
      ↓
CNN / ResNet-based Model
      ↓
Feature Extraction
      ↓
Classification
      ↓
Category + Confidence
      ↓
Duplicate Detection
      ↓
Complaint Routing
