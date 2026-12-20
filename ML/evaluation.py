"""Model evaluation helpers (accuracy, precision, recall, F1, confusion matrix)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import (accuracy_score, confusion_matrix,
                             precision_recall_fscore_support, roc_auc_score)

CLASS_NAMES = ["REAL", "FAKE"]


def evaluate(y_true, y_pred, y_score=None) -> dict:
    """Metrics are for the positive class FAKE (=1), plus macro-F1."""
    p, r, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="binary", pos_label=1, zero_division=0)
    macro_f1 = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0)[2]
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    out = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(p), 4),
        "recall": round(float(r), 4),
        "f1_score": round(float(f1), 4),
        "macro_f1": round(float(macro_f1), 4),
        "confusion_matrix": cm.tolist(),   # rows = actual [REAL, FAKE], cols = predicted
        "n_samples": int(len(y_true)),
    }
    if y_score is not None:
        out["roc_auc"] = round(float(roc_auc_score(y_true, y_score)), 4)
    return out


def plot_confusion_matrix(cm, path, title="Confusion Matrix (held-out test set)"):
    cm = np.array(cm)
    fig, ax = plt.subplots(figsize=(4.8, 4.2))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1], CLASS_NAMES)
    ax.set_yticks([0, 1], CLASS_NAMES)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title(title, fontsize=10)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, int(cm[i, j]), ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=14)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
