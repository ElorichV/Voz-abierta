"""Entrenamiento de clasificadores estático (Fase 1) y dinámico (Fase 2) con scikit-learn."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from recognition.collector import METADATA_DEFAULTS


@dataclass
class TrainingReport:
    """Resumen de resultados tras entrenar un clasificador de señas."""

    phase: str
    model_path: Path
    classes: list[str]
    num_samples: int
    validation_mode: str
    validation_group: str | None
    num_validation_samples: int
    accuracy: float | None
    macro_f1: float | None
    confusion_matrix: np.ndarray | None
    classification_summary: str
    confusion_matrix_png: str | None = None


VALID_VALIDATION_STRATEGIES = ("group_kfold", "leave_one_group_out")


def save_confusion_matrix_png(
    classes: list[str],
    cm: np.ndarray,
    output_path: str | Path,
    title: str = "Matriz de Confusión",
) -> Path:
    """Exporta la matriz de confusión como imagen PNG headless (sin requerir ventana)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    n = max(1, len(classes))
    fig_size = max(5.5, min(14.0, 0.55 * n + 2.5))
    fig, ax = plt.subplots(figsize=(fig_size, fig_size * 0.85))
    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ax.set(
        xticks=np.arange(len(classes)),
        yticks=np.arange(len(classes)),
        xticklabels=classes,
        yticklabels=classes,
        ylabel="Etiqueta real",
        xlabel="Predicción",
        title=title,
    )
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor")

    thresh = float(cm.max()) / 2.0 if cm.size else 0.0
    for row_i in range(cm.shape[0]):
        for col_j in range(cm.shape[1]):
            val = int(cm[row_i, col_j])
            ax.text(
                col_j,
                row_i,
                str(val),
                ha="center",
                va="center",
                color="white" if val > thresh else "black",
                fontsize=max(6, min(10, int(120 / n))),
            )

    fig.tight_layout()
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out


def _build_classifier(classifier_type: str = "mlp", num_samples: int = 100) -> Pipeline:
    kind = classifier_type.strip().lower()
    if kind == "knn":
        k = max(1, min(5, num_samples // 3))
        clf = KNeighborsClassifier(n_neighbors=k, weights="distance")
    else:
        clf = MLPClassifier(
            hidden_layer_sizes=(128, 64),
            activation="relu",
            max_iter=600,
            random_state=42,
        )
    return Pipeline([("scaler", StandardScaler()), ("clf", clf)])


def _train_single_csv(
    csv_path: Path,
    model_path: Path,
    classifier_type: str,
    alphabet: str,
    phase_name: str,
    base_csv: Path | None = None,
    validation_strategy: str = "group_kfold",
) -> TrainingReport:
    if validation_strategy not in VALID_VALIDATION_STRATEGIES:
        raise ValueError(
            f"validation_strategy inválida: '{validation_strategy}'. "
            f"Opciones: {VALID_VALIDATION_STRATEGIES}."
        )
    if base_csv is not None and alphabet != "ASL":
        raise ValueError("El dataset bootstrap solo corresponde a ASL.")
    user_exists = csv_path.exists() and csv_path.stat().st_size > 0
    base_exists = base_csv is not None and base_csv.exists() and base_csv.stat().st_size > 0
    if not user_exists and not base_exists:
        raise FileNotFoundError(
            f"No se encontró el archivo de datos '{csv_path}'. "
            "Ejecuta primero: python -m app collect"
        )

    csv_options = {"dtype": {key: str for key in METADATA_DEFAULTS}, "keep_default_na": False}
    user_df = pd.read_csv(csv_path, **csv_options) if user_exists else None
    base_df = pd.read_csv(base_csv, **csv_options) if base_exists else None
    if user_df is not None and base_df is not None:
        if "label" in user_df.columns and "label" in base_df.columns:
            user_labels = user_df["label"].astype(str).str.upper().unique()
            base_df = base_df[~base_df["label"].astype(str).str.upper().isin(user_labels)]
        df = pd.concat([base_df, user_df], ignore_index=True)
    else:
        df = user_df if user_df is not None else base_df

    if "label" not in df.columns or len(df) < 4:
        raise ValueError(
            f"El dataset '{csv_path}' tiene muy pocas muestras ({len(df)}). "
            "Captura muestras con: python -m app collect"
        )

    feature_cols = [c for c in df.columns if c != "label" and c not in METADATA_DEFAULTS]
    X = df[feature_cols].to_numpy(dtype=np.float32)
    y = df["label"].astype(str).str.upper().to_numpy()

    labels_sorted = np.unique(y).tolist()
    if len(labels_sorted) < 2:
        raise ValueError(
            f"Se necesitan al menos 2 letras distintas en '{csv_path}' para entrenar "
            f"(actualmente solo existe: {labels_sorted})."
        )

    validation_mode = "insufficient_for_independent_eval"
    validation_group = None
    num_validation_samples = 0
    acc = macro_f1 = cm = None
    summary = ""
    for group_column in ("user_id", "session_id"):
        if group_column not in df:
            continue
        group_ids = df[group_column].fillna("").str.strip()
        known = group_ids.ne("").to_numpy()
        groups = group_ids[known].to_numpy()
        n_groups = len(np.unique(groups))
        if n_groups < 2:
            continue
        X_eval, y_eval = X[known], y[known]
        y_pred = np.empty_like(y_eval)
        if validation_strategy == "leave_one_group_out":
            folds = LeaveOneGroupOut()
            validation_mode = "leave_one_group_out"
        else:
            folds = GroupKFold(n_splits=min(n_groups, 5))
            validation_mode = "group_kfold"
        for train, test in folds.split(X_eval, y_eval, groups):
            pipeline = _build_classifier(classifier_type, len(train))
            pipeline.fit(X_eval[train], y_eval[train])
            y_pred[test] = pipeline.predict(X_eval[test])
        validation_group = group_column
        num_validation_samples = len(y_eval)
        acc = float(accuracy_score(y_eval, y_pred))
        macro_f1 = float(f1_score(y_eval, y_pred, average="macro", zero_division=0))
        cm = confusion_matrix(y_eval, y_pred, labels=labels_sorted)
        summary = classification_report(y_eval, y_pred, labels=labels_sorted, zero_division=0)
        break

    # Re-entrenar con el 100% de las muestras antes de persistir el modelo final
    final_pipeline = _build_classifier(classifier_type, len(X))
    final_pipeline.fit(X, y)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "model": final_pipeline,
        "classes": labels_sorted,
        "alphabet": alphabet,
        "phase": phase_name,
        "feature_dim": X.shape[1],
        "accuracy": acc,
        "validation_mode": validation_mode,
        "num_samples": int(len(X)),
    }
    joblib.dump(payload, model_path)

    return TrainingReport(
        phase=phase_name,
        model_path=model_path,
        classes=labels_sorted,
        num_samples=int(len(X)),
        validation_mode=validation_mode,
        validation_group=validation_group,
        num_validation_samples=num_validation_samples,
        accuracy=acc,
        macro_f1=macro_f1,
        confusion_matrix=cm,
        classification_summary=summary,
    )


def format_confusion_matrix(classes: list[str], cm: np.ndarray) -> str:
    """Formatea la matriz de confusión como tabla legible por consola."""
    col_w = max(4, max((len(c) for c in classes), default=3) + 1)
    header = " " * (col_w + 3) + "".join(f"{c:>{col_w}}" for c in classes)
    sep = " " * (col_w + 3) + "-" * (col_w * len(classes))
    rows = [header, sep]
    for idx, cls_name in enumerate(classes):
        row_vals = "".join(f"{int(val):>{col_w}}" for val in cm[idx])
        rows.append(f"{cls_name:>{col_w}} | {row_vals}")
    return "\n".join(rows)


def train_models(
    static_csv: str | Path = "data/landmarks_static.csv",
    dynamic_csv: str | Path = "data/landmarks_dynamic.csv",
    static_model_path: str | Path = "models/sign_classifier.joblib",
    dynamic_model_path: str | Path = "models/sign_dynamic_classifier.joblib",
    classifier_type: str = "mlp",
    alphabet: str = "ASL",
    bootstrap_static_csv: str | Path | None = None,
    validation_strategy: str = "group_kfold",
    export_confusion_png: bool = False,
) -> list[TrainingReport]:
    """
    Entrena el modelo estático (Fase 1) y, si existen suficientes datos dinámicos,
    también entrena el modelo dinámico (Fase 2).
    """
    if validation_strategy not in VALID_VALIDATION_STRATEGIES:
        raise ValueError(
            f"validation_strategy inválida: '{validation_strategy}'. "
            f"Opciones: {VALID_VALIDATION_STRATEGIES}."
        )
    reports: list[TrainingReport] = []

    static_report = _train_single_csv(
        csv_path=Path(static_csv),
        model_path=Path(static_model_path),
        classifier_type=classifier_type,
        alphabet=alphabet,
        phase_name="Fase 1 (Letras Estáticas)",
        base_csv=Path(bootstrap_static_csv) if bootstrap_static_csv is not None else None,
        validation_strategy=validation_strategy,
    )
    reports.append(static_report)

    dyn_path = Path(dynamic_csv)
    if dyn_path.exists() and dyn_path.stat().st_size > 0:
        try:
            dyn_report = _train_single_csv(
                csv_path=dyn_path,
                model_path=Path(dynamic_model_path),
                classifier_type=classifier_type,
                alphabet=alphabet,
                phase_name="Fase 2 (Letras Dinámicas)",
                validation_strategy=validation_strategy,
            )
            reports.append(dyn_report)
        except ValueError as exc:
            print(f"[Aviso Fase 2] Se omite entrenamiento dinámico: {exc}")

    if export_confusion_png:
        for report in reports:
            if report.confusion_matrix is not None:
                png_path = report.model_path.with_name(
                    f"{report.model_path.stem}_confusion_matrix.png"
                )
                save_confusion_matrix_png(
                    report.classes,
                    report.confusion_matrix,
                    png_path,
                    title=f"{alphabet} — {report.phase} ({report.validation_mode})",
                )
                report.confusion_matrix_png = str(png_path)

    report_path = Path(static_model_path).with_name("training_report.json")
    model_reports = []
    for report in reports:
        model_report = asdict(report)
        model_report["model_path"] = str(report.model_path)
        model_report["confusion_matrix"] = (
            report.confusion_matrix.tolist() if report.confusion_matrix is not None else None
        )
        model_reports.append(model_report)
    report_path.write_text(
        json.dumps({"alphabet": alphabet, "models": model_reports}, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return reports
