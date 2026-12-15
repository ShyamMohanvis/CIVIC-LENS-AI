import torch
import torch.nn as nn
from torchvision import datasets, transforms, models
import os

def evaluate_model():
    data_dir = 'dataset'
    
    if not os.path.exists(data_dir):
        print("Dataset not found.")
        return

    # Load classes
    with open('classes.txt', 'r') as f:
        class_names = f.read().splitlines()

    # Validation transforms
    val_transforms = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    val_dataset = datasets.ImageFolder(os.path.join(data_dir, 'val'), val_transforms)
    val_loader = torch.utils.data.DataLoader(val_dataset, batch_size=16, shuffle=False)

    device = torch.device("cpu")

    print(f"Loading EfficientNet-B0 trained on {len(class_names)} classes: {class_names}")
    model = models.efficientnet_b0(weights=None)
    num_ftrs = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(num_ftrs, len(class_names))
    
    if os.path.exists('civic_model.pth'):
        model.load_state_dict(torch.load('civic_model.pth', map_location=device, weights_only=True))
    else:
        print("Model file not found!")
        return

    model = model.to(device)
    model.eval()
    
    criterion = nn.CrossEntropyLoss()

    running_loss = 0.0
    correct = 0
    total = 0
    
    class_correct = {classname: 0 for classname in class_names}
    class_total = {classname: 0 for classname in class_names}

    print("Running evaluation on the validation set...")
    with torch.no_grad():
        for inputs, labels in val_loader:
            inputs, labels = inputs.to(device), labels.to(device)
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            
            running_loss += loss.item() * inputs.size(0)
            
            _, predicted = torch.max(outputs, 1)
            total += labels.size(0)
            correct += (predicted == labels).sum().item()
            
            for i in range(labels.size(0)):
                label = class_names[labels[i]]
                class_correct[label] += (predicted[i] == labels[i]).item()
                class_total[label] += 1

    epoch_loss = running_loss / total
    epoch_acc = correct / total

    print("-" * 30)
    print(f"Validation Loss: {epoch_loss:.4f}")
    print(f"Overall Accuracy: {epoch_acc:.4f} ({correct}/{total})")
    print("-" * 30)
    
    for classname in class_names:
        if class_total[classname] > 0:
            acc = class_correct[classname] / class_total[classname]
            print(f"Accuracy for '{classname}': {acc:.4f} ({class_correct[classname]}/{class_total[classname]})")

if __name__ == '__main__':
    evaluate_model()
