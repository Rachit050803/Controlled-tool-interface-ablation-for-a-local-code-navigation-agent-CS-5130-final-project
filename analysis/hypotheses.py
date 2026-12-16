"""H1-H5 wording and the result-label rule: the one place both are defined.

After the progress report, H1-H5 were reframed from directional
predictions ("X improves success") into non-directional questions about how each interface change
alters the agent's output. Each hypothesis keeps its original scope (same conditions, tasks and
measure); only the predicted direction was removed. The original wording is kept below in
ORIGINAL_WORDING for comparison, and it also appears in the progress report (section 3.2).

Labels are applied by `result_label` to the two-sided tests that `hypothesis_tables.py` already
runs (paired bootstrap 95% CI, sign-flip p, Holm). No new statistical tests are added. Metrics
that were never tested (turns, tokens) are reported only as observed values and get no label.
"""
from __future__ import annotations

from typing import Iterable, Optional

HYPOTHESES: dict[str, str] = {
    "H1": "Window size (whole file, 100 lines, 30 lines; C0, C1, C2) changes success rate and the number of turns used.",
    "H2": "Line numbers (C3 vs C0) change success rate on fix tasks.",
    "H3": "Structured errors (C4 vs C0) change the rate of invalid or repeated tool calls per episode.",
    "H4": "Paginated search (C5 vs C0) changes success rate on locate and trace tasks.",
    "H5": "The combined condition (C6) differs in success rate from C0 and from every single-change condition.",
}

# Exact wording from the progress report (section 3.2), kept for comparison. Not used for labels.
ORIGINAL_WORDING: dict[str, str] = {
    "H1": "a 100-line window works better than showing whole files, and a 30-line window works worse than 100.",
    "H2": "line numbers help on fix tasks.",
    "H3": "structured errors lead to fewer invalid or repeated tool calls.",
    "H4": "paginated search helps on locate and trace tasks.",
    "H5": "the combined setup improves on the baseline more than any single change.",
}

REFRAMING_NOTE = ("H1-H5 were reframed after the progress report from directional "
                  "predictions to non-directional questions; scope, conditions, data and tests are unchanged. "
                  "The original wording is in the progress report.")

CHANGE = "Change detected"
NO_CHANGE = "No change detected"
ALPHA = 0.05

# The progress report (section 3.4) said differences under about 15-20 points would not count as findings.
# Decision: that minimum is not applied as a label criterion (MIN_EFFECT = None). To apply it, set
# MIN_EFFECT = 0.15 (success contrasts only). With the test data no contrast meets the Holm/CI rule, so
# applying it would not change any label.
MIN_EFFECT: Optional[float] = None
MIN_EFFECT_NOTE = "The ~15-point minimum effect from the progress report is not applied as a label criterion."

RULE_TEXT = (f'"{CHANGE}" only if the Holm-adjusted two-sided p < {ALPHA:g} and the 95% CI excludes zero; '
             f'otherwise "{NO_CHANGE}".')


def ci_excludes_zero(ci_lo: float, ci_hi: float) -> bool:
    """True only if the whole interval is on one side of zero. An interval that ends at zero does not exclude it."""
    return ci_lo > 0 or ci_hi < 0


def result_label(p_holm: float, ci_lo: float, ci_hi: float, diff: Optional[float] = None,
                 alpha: float = ALPHA, min_effect: Optional[float] = MIN_EFFECT) -> str:
    """Label one tested contrast. Non-directional: an increase and a decrease are treated alike.

    min_effect (a proportion, e.g. 0.15) applies only when given, and then needs |diff| >= min_effect.
    """
    detected = p_holm < alpha and ci_excludes_zero(ci_lo, ci_hi)
    if detected and min_effect is not None:
        if diff is None:
            raise ValueError("diff is required when min_effect is set")
        detected = abs(diff) >= min_effect
    return CHANGE if detected else NO_CHANGE


def hypothesis_label(contrast_labels: Iterable[str]) -> str:
    """One label per hypothesis: "Change detected" if any of its tested contrasts shows a change.

    For H5 ("differs ... from C0 and from every single-change condition") the stricter reading would
    require all six contrasts to show a change. With the test data no contrast shows a change, so both
    readings give the same label; the "any" rule is used for every hypothesis for consistency.
    """
    labels = list(contrast_labels)
    if not labels:
        raise ValueError("a hypothesis needs at least one tested contrast")
    return CHANGE if any(lab == CHANGE for lab in labels) else NO_CHANGE
