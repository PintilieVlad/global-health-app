"""The classification algorithms and the description of their parameters.

Each algorithm describes its parameters once, here. The API sends these descriptions to
the browser, which builds the inputs of the form from them, and the service checks the
values that come back against the same descriptions. Adding an algorithm means adding
one entry, with no change to the page.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from typing import Any, Literal

from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from app.domain import ParameterValue
from app.errors import InvalidQueryError

# The "stratified" baseline guesses at random; a fixed seed makes every run the same.
BASELINE_RANDOM_STATE = 0


@dataclass(frozen=True)
class ParameterSpec:
    name: str
    label: str
    kind: Literal["int", "float", "choice"]
    default: ParameterValue
    minimum: float | None = None
    maximum: float | None = None
    choices: tuple[str, ...] = ()
    help: str = ""

    def parse(self, value: object) -> ParameterValue:
        """The value converted to the kind of the parameter; InvalidQueryError if it
        does not fit."""
        if self.kind == "choice":
            if value not in self.choices:
                raise InvalidQueryError(
                    f"{self.name} must be one of: {', '.join(self.choices)}"
                )
            return value
        # bool is an int in Python, but true is not a number of neighbours.
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise InvalidQueryError(f"{self.name} must be a number")
        if self.kind == "int":
            if not float(value).is_integer():
                raise InvalidQueryError(f"{self.name} must be a whole number")
            value = int(value)
        else:
            value = float(value)
        too_small = self.minimum is not None and value < self.minimum
        too_large = self.maximum is not None and value > self.maximum
        if too_small or too_large:
            raise InvalidQueryError(f"{self.name} must be {self.allowed_range()}")
        return value

    def allowed_range(self) -> str:
        """The limits in words; a parameter may have only one of them."""
        if self.minimum is not None and self.maximum is not None:
            return f"between {self.minimum:g} and {self.maximum:g}"
        if self.minimum is not None:
            return f"at least {self.minimum:g}"
        return f"at most {self.maximum:g}"


@dataclass(frozen=True)
class Algorithm:
    key: str
    label: str
    parameters: tuple[ParameterSpec, ...]
    # The scikit-learn class, called with the checked parameters.
    make: Callable[..., Any]

    def parse(self, values: Mapping[str, object]) -> dict[str, ParameterValue]:
        """All the parameters, checked, with the defaults filled in. Unknown names (such
        as C for KNN) are rejected."""
        known = {spec.name for spec in self.parameters}
        unknown = sorted(set(values) - known)
        if unknown:
            raise InvalidQueryError(
                f"{self.label} has no parameter {', '.join(map(repr, unknown))}"
            )
        return {
            spec.name: spec.parse(values[spec.name]) if spec.name in values else spec.default
            for spec in self.parameters
        }


ALGORITHMS: dict[str, Algorithm] = {
    algorithm.key: algorithm
    for algorithm in (
        Algorithm(
            key="dummy",
            label="Baseline (no learning)",
            parameters=(
                ParameterSpec(
                    name="strategy",
                    label="Strategy",
                    kind="choice",
                    default="most_frequent",
                    choices=("most_frequent", "stratified"),
                    help="always the larger class, or random guesses in the class "
                    "proportions",
                ),
            ),
            make=partial(DummyClassifier, random_state=BASELINE_RANDOM_STATE),
        ),
        Algorithm(
            key="knn",
            label="k-nearest neighbours (KNN)",
            parameters=(
                ParameterSpec(
                    name="n_neighbors",
                    label="k (neighbours)",
                    kind="int",
                    default=5,
                    minimum=1,
                    maximum=50,
                    help="small k follows noise, large k smooths too much",
                ),
                ParameterSpec(
                    name="weights",
                    label="Vote",
                    kind="choice",
                    default="uniform",
                    choices=("uniform", "distance"),
                    help="distance: closer neighbours count more",
                ),
                ParameterSpec(
                    name="metric",
                    label="Distance",
                    kind="choice",
                    default="euclidean",
                    choices=("euclidean", "manhattan"),
                    help="how the distance between two countries is measured",
                ),
            ),
            make=KNeighborsClassifier,
        ),
        Algorithm(
            key="svm",
            label="Support vector machine (SVM)",
            parameters=(
                ParameterSpec(
                    name="C",
                    label="C (penalty)",
                    kind="float",
                    default=1.0,
                    minimum=0.001,
                    maximum=1000,
                    help="larger C: a narrower margin, fewer training errors allowed; "
                    "too large overfits",
                ),
                ParameterSpec(
                    name="kernel",
                    label="Kernel",
                    kind="choice",
                    default="rbf",
                    choices=("rbf", "linear"),
                    help="a curved boundary, or a straight one",
                ),
                ParameterSpec(
                    name="gamma",
                    label="gamma (rbf only)",
                    kind="float",
                    # About 1 / (number of features) for scaled features, the value
                    # scikit-learn calls "scale".
                    default=0.3,
                    minimum=0.0001,
                    maximum=100,
                    help="larger gamma: each country influences a smaller area, a "
                    "wigglier boundary",
                ),
            ),
            make=SVC,
        ),
    )
}


def build_pipeline(
    algorithm: Algorithm,
    parameters: Mapping[str, ParameterValue],
    *,
    imputer_strategy: str,
    scale: bool,
) -> Pipeline:
    """The pipeline of the course: imputer -> scaler (optional) -> classifier.

    The imputer and the scaler learn from the training countries only, because they are
    steps of the pipeline. Leaving out the scaler is a bad idea for KNN and SVM; it is an
    option to show why.
    """
    steps = [("imputer", SimpleImputer(strategy=imputer_strategy))]
    if scale:
        steps.append(("scaler", StandardScaler()))
    steps.append(("model", algorithm.make(**parameters)))
    return Pipeline(steps)
