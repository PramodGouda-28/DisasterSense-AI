
import matplotlib.pyplot as plt
from pathlib import Path

# Actual EfficientNetB0 frozen-model training logs
epochs = list(range(1, 11))

accuracy = [
    0.4880, 0.5855, 0.6083, 0.6583, 0.6719,
    0.6711, 0.6847, 0.6868, 0.6826, 0.6909
]

val_accuracy = [
    0.6065, 0.6065, 0.6392, 0.6238, 0.6315,
    0.6372, 0.6161, 0.6334, 0.6276, 0.5873
]

loss = [
    1.0631, 0.9359, 0.8871, 0.8376, 0.7962,
    0.7744, 0.7566, 0.7489, 0.7532, 0.7540
]

val_loss = [
    0.8708, 0.8758, 0.8490, 0.8432, 0.8212,
    0.8178, 0.8410, 0.8147, 0.8224, 0.9073
]

output_dir = Path("evaluation_results")
output_dir.mkdir(exist_ok=True)

# Figure 6.2: Accuracy curve
plt.figure(figsize=(9, 5))
plt.plot(epochs, accuracy, marker="o", label="Training Accuracy")
plt.plot(epochs, val_accuracy, marker="o", label="Validation Accuracy")
plt.xlabel("Epoch")
plt.ylabel("Accuracy")
plt.title("EfficientNetB0 Training and Validation Accuracy")
plt.xticks(epochs)
plt.grid(True)
plt.legend()
plt.tight_layout()

accuracy_path = output_dir / "efficientnetb0_accuracy_curve.png"
plt.savefig(accuracy_path, dpi=300, bbox_inches="tight")
plt.close()

# Figure 6.3: Loss curve
plt.figure(figsize=(9, 5))
plt.plot(epochs, loss, marker="o", label="Training Loss")
plt.plot(epochs, val_loss, marker="o", label="Validation Loss")
plt.xlabel("Epoch")
plt.ylabel("Loss")
plt.title("EfficientNetB0 Training and Validation Loss")
plt.xticks(epochs)
plt.grid(True)
plt.legend()
plt.tight_layout()

loss_path = output_dir / "efficientnetb0_loss_curve.png"
plt.savefig(loss_path, dpi=300, bbox_inches="tight")
plt.close()

print("Graphs generated successfully:")
print(accuracy_path)
print(loss_path)
