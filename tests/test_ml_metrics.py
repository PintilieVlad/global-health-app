"""Machine learning: the metrics of the confusion matrix. No database."""

import pytest

from app.ml.metrics import binary_metrics


def test_metrics_of_a_known_confusion_matrix() -> None:
    #          TP TP FN TN TN FP TN
    y_true = [1, 1, 1, 0, 0, 0, 0]
    y_pred = [1, 1, 0, 0, 0, 1, 0]

    metrics = binary_metrics(y_true, y_pred)

    assert (metrics.tp, metrics.fn, metrics.tn, metrics.fp) == (2, 1, 3, 1)
    assert metrics.sensitivity == pytest.approx(2 / 3)
    assert metrics.specificity == pytest.approx(3 / 4)
    assert metrics.precision == pytest.approx(2 / 3)
    assert metrics.npv == pytest.approx(3 / 4)
    assert metrics.accuracy == pytest.approx(5 / 7)


def test_a_model_that_never_predicts_the_positive_class() -> None:
    # Like the baseline when the larger class is 0.
    metrics = binary_metrics([1, 0, 0, 1, 0], [0, 0, 0, 0, 0])

    assert (metrics.tp, metrics.fn, metrics.tn, metrics.fp) == (0, 2, 3, 0)
    assert metrics.sensitivity == 0.0
    assert metrics.specificity == 1.0
    # No country flagged: the precision would divide by zero.
    assert metrics.precision is None
    assert metrics.accuracy == pytest.approx(3 / 5)


def test_only_one_class_in_the_test_set() -> None:
    metrics = binary_metrics([0, 0, 0], [0, 1, 0])

    assert (metrics.tp, metrics.fn, metrics.tn, metrics.fp) == (0, 0, 2, 1)
    assert metrics.sensitivity is None
    assert metrics.npv == 1.0
