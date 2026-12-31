"""Cross-check the portable rational examples without a downstream checkout."""

import hashlib
import itertools
import json
import math
import subprocess
import sys
import tempfile
import unittest
from decimal import Inexact, localcontext
from fractions import Fraction as Q
from pathlib import Path, PureWindowsPath
from unittest.mock import patch

from scripts import formal_exchange as exchange
from scripts import ontology
from scripts.functional_projection import _cost_terms, _power, project, project_channel


def log_units(certificate):
    """Numerical cross-check only. Equality of products is tested separately."""
    return math.log(Q(certificate["ratio"])) / certificate["denominator"]


def balanced_inputs(width, first):
    """Perfect fine reports and two cells with equal numbers of states."""
    size = 2 * width
    return {
        "joint": (Q(1, 2 * size),) * size,
        "recognition": ((Q(1, 2),) + (0,) * (width - 1)) * 2,
        "prediction": (Q(1, size),) * size,
        "channel": tuple(tuple(int(i == j) for j in range(size)) for i in range(size)),
        "preference": tuple(Q(w, 3 * width) for w in (1, 2) for _ in range(width)),
        "grouping": ((1, 0),) * width + ((0, 1),) * width,
        "candidate": (first, 1 - first),
    }


def shared_state_inputs():
    """A perfect future sensor with the middle state split between cells."""
    prior = (Q(1, 4), Q(1, 2), Q(1, 4))
    return dict(
        joint=tuple(p / 2 for p in prior),
        recognition=(0, 1, 0),
        prediction=prior,
        channel=((1, 0, 0), (0, 1, 0), (0, 0, 1)),
        grouping=((1, 0), (Q(1, 2), Q(1, 2)), (0, 1)),
    )


class GroupingTests(unittest.TestCase):
    def setUp(self):
        self.models = exchange.examples()

    def test_exact_partition_signed_changes(self):
        for name, past, future in (
            ("partition-posterior", 0, Q(1, 4)),
            ("partition-mismatch", -1, Q(-3, 4)),
            ("partition-predictive", 0, Q(1, 2)),
        ):
            result = project_channel(**self.models[name], exact=True)
            changes = result["exact"]["coarse_minus_fine"]
            for key, exponent in (("VFE", past), ("EFE", Q(1, 2)), ("GFE", future)):
                with self.subTest(model=name, cost=key):
                    value = changes[key]
                    power = exponent * value["denominator"]
                    self.assertEqual(power, int(power))
                    self.assertEqual(Q(value["ratio"]), Q(2) ** int(power))
            self.assertEqual(result["within_cell_nats"]["state_kl_loss"], 0)
            partition = dict(self.models[name], cells=(0, 0, 1))
            del partition["grouping"]
            old = project(**partition)
            for key in ("fine", "coarse", "preference", "coarse_minus_fine"):
                self.assertEqual(old[key], result[key])
            self.assertNotIn("state_kl_loss", old["within_cell_nats"])
            self.assertNotIn("exact", old)

    def test_overlap_can_erase_state_complexity_even_with_a_blind_sensor(self):
        for name, bits in (("overlap-blind", 0), ("overlap-revealing", 1)):
            result = project_channel(**self.models[name], exact=True)
            self.assertEqual(result["fine"]["candidate"], ["1/2", "1/2"])
            self.assertEqual(result["coarse"]["candidate"], ["1", "0"])
            parts = result["within_cell_nats"]
            self.assertEqual(parts["observed_kl"], 0)
            self.assertAlmostEqual(parts["state_kl_loss"], math.log(2))
            self.assertAlmostEqual(parts["candidate_information"], bits * math.log(2))
            self.assertAlmostEqual(result["coarse_minus_fine"]["GFE"], (bits + 1) * math.log(2))

    def test_information_vanishes_exactly_on_compatible_supported_rows(self):
        # Compare the original rows pairwise. An inverse at a null cell
        # and a state of zero predicted mass cannot affect this decision.
        sparse = dict(self.models["null-cell"], grouping=((1, 0), (1, 0)))
        zero = set()
        for name, model in {**self.models, "sparse": sparse}.items():
            with self.subTest(model=name):
                occupied = [
                    {
                        row
                        for mass, weight, row in zip(
                            model["prediction"], column, model["channel"], strict=True
                        )
                        if mass and weight
                    }
                    for column in zip(*model["grouping"], strict=True)
                ]
                sufficient = all(len(rows) <= 1 for rows in occupied)
                parts = project_channel(**model, exact=True)["exact"]["components"]
                factor = Q(parts["predictive_information"]["ratio"])
                self.assertGreaterEqual(factor, 1)
                self.assertEqual(factor == 1, sufficient)
                if sufficient:
                    zero.add(name)
        self.assertEqual(zero, {"overlap-blind", "null-cell", "revealing-optimum", "sparse"})

    def test_overlapping_bit_entropy_criterion_including_boundary_ties(self):
        # Independent formula for the two identical grouping rows.
        # The blind trial gap is H(q) - H(b). The perfect sensor adds log 2.
        grid = [(Q(i, 8), Q(8 - i, 8)) for i in range(9)]

        def mass_product(law):
            # exp(-8 H(law)), with the zero terms omitted.
            return math.prod(w ** int(8 * w) for w in law if w)

        for model, offset in (("overlap-blind", 1), ("overlap-revealing", 256)):
            for q, b in itertools.product(grid, repeat=2):
                with self.subTest(model=model, recognition=q, candidate=b):
                    m = dict(self.models[model], recognition=q, candidate=b)
                    exact = project_channel(**m, exact=True)["exact"]
                    cert = exact["coarse_minus_fine"]["GFE"]
                    expected = offset * mass_product(b) / mass_product(q)
                    self.assertEqual(Q(cert["ratio"]) ** 8, expected ** cert["denominator"])
                    # A fair b maximizes its entropy. Both sensors have a fair
                    # fine optimum for these preferences and a fair forecast.
                    optimum = offset * mass_product(grid[4]) / mass_product(q)
                    self.assertEqual(expected == optimum, b == grid[4])
                    self.assertGreaterEqual(expected, optimum)
                    if model == "overlap-blind":
                        self.assertEqual(
                            expected == 1, b in (q, tuple(reversed(q)))
                        )
                        self.assertEqual(
                            optimum < 1 < expected, max(b) > max(q) > Q(1, 2)
                        )
                    else:
                        self.assertGreaterEqual(optimum, 1)
                        self.assertEqual(optimum == 1, max(q) == 1)

    def test_partition_matched_report_bound_is_preference_independent(self):
        # The fair cell law and uniform fine law both predict a fair report.
        # At fair preferences the latter is the exact fine optimum. At
        # other preferences this trial still gives an upper bound on it.
        fair = (Q(1, 2), Q(1, 2))
        uniform = (Q(1, 3),) * 3
        singleton = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
        model = dict(self.models["partition-posterior"], recognition=(fair[0], 0, fair[1]))

        def factor(cert, scale):
            d = cert["denominator"]
            self.assertEqual(scale % d, 0)
            return Q(cert["ratio"]) ** (scale // d)

        for x in (Q(1, 100), Q(1, 3), Q(1, 2), Q(2, 3), Q(99, 100)):
            with self.subTest(first_preference=x):
                base = dict(model, preference=(x, 1 - x))
                fixed = project_channel(**base, exact=True)["exact"]
                grouped = project_channel(**dict(base, candidate=fair), exact=True)["exact"]
                fine = project_channel(
                    **dict(base, candidate=uniform, grouping=singleton), exact=True
                )["exact"]
                self.assertEqual(factor(fixed["coarse_minus_fine"]["GFE"], 8), Q(1, 4))
                bound = factor(grouped["coarse"]["GFE"], 12) / factor(fine["fine"]["GFE"], 12)
                self.assertEqual(bound, Q(9, 8) ** 6)

    def test_swapping_preferences_changes_risk_but_preserves_the_grouping_gap(self):
        # Moving a factor of two in preference from the last report to
        # the first changes both trial costs by (1 - 2b) log(2) / width.
        # The prediction is uniform, so the two EFE scores stay fixed.
        for width in range(1, 9):
            for first, factor in ((Q(1, 2), 1), (Q(3, 4), Q(1, 2)), (Q(1, 4), 2)):
                with self.subTest(width=width, first=first):
                    model = balanced_inputs(width, first)
                    prefs = list(model["preference"])
                    prefs[0], prefs[-1] = prefs[-1], prefs[0]
                    before = exchange._case(model)["costs"]
                    after = exchange._case(dict(model, preference=tuple(prefs)))["costs"]
                    self.assertEqual(before["coarse_minus_fine"], after["coarse_minus_fine"])
                    self.assertEqual(before["components"], after["components"])
                    parts = before["components"]
                    for key in ("observed_kl", "candidate_information", "predictive_information"):
                        item = parts[key]
                        self.assertEqual(Q(item["ratio"]), width ** item["denominator"])
                    self.assertEqual(Q(parts["state_kl_loss"]["ratio"]), 1)
                    self.assertEqual(Q(before["coarse_minus_fine"]["GFE"]["ratio"]), 1)
                    for level in ("fine", "coarse"):
                        for score in ("VFE", "EFE"):
                            self.assertEqual(before[level][score], after[level][score])
                        a, b = before[level]["GFE"], after[level]["GFE"]
                        scale = math.lcm(2 * width, a["denominator"], b["denominator"])
                        left = Q(a["ratio"]) ** (scale // a["denominator"])
                        right = Q(b["ratio"]) ** (scale // b["denominator"])
                        self.assertEqual(right / left, factor ** (scale // (2 * width)))
                    if width == 1:
                        # Singleton cells preserve the entire state law under either preference.
                        for scores in (before, after):
                            self.assertEqual(scores["fine"], scores["coarse"])
                    if first == Q(1, 2):
                        self.assertEqual(before, after)

    def test_one_shared_state_loses_half_the_cell_divergence(self):
        """The future report reveals the fine state, and can leave its cell ambiguous."""
        inputs = shared_state_inputs()
        prior = inputs["prediction"]
        for preference in (prior, (prior[1], prior[0], prior[2]), (Q(1, 3),) * 3):
            for k in range(9):
                trial = (Q(k, 8), Q(8 - k, 8))
                with self.subTest(preference=preference, trial=trial):
                    result = project_channel(
                        **inputs, preference=preference, candidate=trial, exact=True
                    )
                    costs = result["exact"]
                    parts = costs["components"]
                    for name in ("observed_kl", "predictive_information", "candidate_information"):
                        value = parts[name]
                        self.assertEqual(Q(value["ratio"]), 2 ** value["denominator"])
                    # The expanded candidate is (b0/2, 1/2, b1/2). Exactly half
                    # the cell KL disappears when the middle state hides its origin.
                    expected = math.prod((2 * p) ** int(8 * p) for p in trial if p)
                    for value in (parts["state_kl_loss"], costs["coarse_minus_fine"]["GFE"]):
                        self.assertEqual(Q(value["ratio"]) ** 16, expected ** value["denominator"])
                    if k == 4 and preference[-1] == Q(1, 4):
                        fourth = 256 if preference == prior else 512
                        for level in ("fine", "coarse"):
                            score = costs[level]["GFE"]
                            self.assertEqual(Q(score["ratio"]) ** 4, fourth ** score["denominator"])

    def test_absolute_profiles_of_overlapping_cells(self):
        """Check the proposed optima, point trials and both excess coefficients."""
        inputs = shared_state_inputs()
        # Identity grouping permits any fine trial, including one that the
        # two-cell expansion could never produce.
        identity = dict(inputs, grouping=inputs["channel"])
        fair = (Q(1, 2), Q(1, 2))

        def check_profile(score, trial, optimum, minimum_squared, twice_rate):
            # If T(b) = T* + rate D(b || optimum), exponentiate at a
            # common integer scale. Neither logs nor roots are rounded.
            d = math.lcm(*(v.denominator for v in trial))
            product = math.prod(
                (v / p) ** int(v * d) for v, p in zip(trial, optimum, strict=True) if v
            )
            self.assertGreaterEqual(product, 1)
            self.assertEqual(product == 1, trial == optimum)
            target = minimum_squared**d * product**twice_rate
            self.assertEqual(
                Q(score["ratio"]) ** (2 * d), target ** score["denominator"]
            )

        # Neither loss, just the shared-state loss, just the split loss,
        # then both losses with each possible direction of asymmetry.
        for x, m, z in ((1, 2, 1), (1, 3, 1), (1, 9, 2), (1, 8, 2), (2, 10, 1)):
            with self.subTest(x=x, m=m, z=z):
                n = 2 * x**6 + m**2 + 2 * z**6
                c = tuple(Q(v, n) for v in (2 * x**6, m**2, 2 * z**6))
                s, k = x**3 + z**3, x**2 + z**2
                g = tuple(Q(v, s + m) for v in (x**3, m, z**3))
                h = (Q(x**2, k), Q(z**2, k))
                fine_squared = Q(8 * n, (s + m) ** 2) ** 2
                cell_squared = Q(8 * n**2, m**2 * k**3)

                for a in dict.fromkeys((g, inputs["prediction"], (Q(0), Q(1), Q(0)))):
                    result = project_channel(**identity, preference=c, candidate=a, exact=True)
                    costs = result["exact"]
                    self.assertEqual(costs["fine"], costs["coarse"])
                    check_profile(costs["fine"]["GFE"], a, g, fine_squared, 4)

                for b in dict.fromkeys((h, fair, (Q(1), Q(0)), (Q(0), Q(1)))):
                    result = project_channel(**inputs, preference=c, candidate=b, exact=True)
                    costs = result["exact"]
                    lifted = (b[0] / 2, Q(1, 2), b[1] / 2)
                    check_profile(costs["fine"]["GFE"], lifted, g, fine_squared, 4)
                    check_profile(costs["coarse"]["GFE"], b, h, cell_squared, 3)

                shared = Q((s + m) ** 2, 4 * s * m)
                split_squared = Q(2 * s**2, k**3)
                self.assertEqual(cell_squared / fine_squared, shared**2 * split_squared)
                self.assertEqual(shared == 1, g[1] == Q(1, 2))
                self.assertEqual(split_squared == 1, c[0] == c[2])
                self.assertEqual(cell_squared == fine_squared, c == inputs["prediction"])

    def test_recognition_range_on_all_supported_quarter_laws(self):
        """Compare observed KL to the point losses and two joint entropies."""
        top = {
            "overlap-asymmetric": (1,),
            "overlap-blind": (0, 1),
            "overlap-revealing": (0, 1),
            "revealing-optimum": (0, 1),
            "null-cell": (1,),
        }

        def power(cert, k):
            factor, rem = divmod(k, cert["denominator"])
            self.assertEqual(rem, 0)
            return Q(cert["ratio"]) ** factor

        def entropy(law, k):
            self.assertTrue(all((k * x).denominator == 1 for x in law))
            return math.prod(Q(x) ** -int(k * x) for x in law if x)

        for name, model in self.models.items():
            j, rows = model["joint"], model["grouping"]
            support = [i for i, w in enumerate(j) if w]

            def loss(q):
                case = exchange._case(dict(model, recognition=q))
                return case["costs"]["components"]["observed_kl"]

            points = {
                i: loss(tuple(int(i == a) for a in range(len(j)))) for i in support
            }
            # The recognition grid and grouping rows have denominators
            # dividing 4 and 2. Point scores use their own integer scales.
            k = math.lcm(8, *(v["denominator"] for v in points.values()))
            scores = {i: power(v, k) for i, v in points.items()}
            largest = max(scores.values())
            best = tuple(i for i, v in scores.items() if v == largest)
            self.assertEqual(best, top.get(name, (0, 1)))
            if name == "overlap-asymmetric":
                self.assertEqual(largest**2, 15**k)
            for counts in itertools.product(range(5), repeat=len(support)):
                if sum(counts) != 4:
                    continue
                weights = dict(zip(support, counts, strict=True))
                q = tuple(Q(weights.get(i, 0), 4) for i in range(len(j)))
                joint = [tuple(u * v for v in row) for u, row in zip(q, rows, strict=True)]
                cells = tuple(sum(column) for column in zip(*joint, strict=True))
                h = entropy([x for row in joint for x in row], k) / entropy(cells, k)
                mean = math.prod(scores[i] ** n for i, n in weights.items())
                actual = power(loss(q), k)
                determined = all(
                    sum(x > 0 for x in column) <= 1 for column in zip(*joint, strict=True)
                )
                with self.subTest(model=name, recognition=q):
                    self.assertEqual((actual * h) ** 4, mean)
                    self.assertTrue(1 <= actual <= largest)
                    self.assertEqual(h == 1, determined)
                    self.assertEqual(
                        actual == largest,
                        determined and all(i in best for i, w in weights.items() if w),
                    )

    def test_rational_recognition_witnesses_keep_the_future_fixed(self):
        """Check the trial side of the five reversals, leaving minima to Lean."""
        for name, law in (
            ("overlap-asymmetric", (Q(7, 10), Q(1, 15), Q(7, 30))),
            ("overlap-blind", (Q(3, 4), Q(1, 4))),
            ("partition-mismatch", (0, Q(3, 5), Q(2, 5))),
            ("partition-posterior", (0, Q(3, 5), Q(2, 5))),
            ("partition-predictive", (0, Q(3, 5), Q(2, 5))),
        ):
            row = self.models[name]
            before = exchange._case(row)
            after = exchange._case(dict(row, recognition=law))
            with self.subTest(model=name):
                self.assertEqual(before["posterior_gain"], after["posterior_gain"])
                for field in ("candidate_information", "state_kl_loss", "predictive_information"):
                    self.assertEqual(
                        before["costs"]["components"][field],
                        after["costs"]["components"][field],
                    )
                gap = Q(after["costs"]["coarse_minus_fine"]["GFE"]["ratio"])
                self.assertNotEqual(gap, 1)
                self.assertEqual(gap > 1, name == "overlap-blind")

    def test_state_and_cell_conditions_for_perfect_reports_are_independent(self):
        half = Q(1, 2)
        fair = (half, half)
        model = dict(
            prediction=fair, preference=fair, joint=(Q(1, 4),) * 2,
            recognition=(1, 0), channel=((1, 0), (0, 1)),
        )

        def factors(row, d):
            cert = project_channel(**row, exact=True)["exact"]
            observed = cert["components"]["observed_kl"]
            gap = cert["coarse_minus_fine"]["GFE"]
            return tuple((Q(v["ratio"]) ** d, v["denominator"]) for v in (observed, gap))

        # Each state is revealed half the time. Only the blank leaves
        # uncertainty. The prior cell law ties, but reducing the blank
        # probability to 1/3 strictly improves the grouped score.
        erase = ((half, 0, half), (0, half, half))
        for q in ((1, 0), (0, 1)):
            row = dict(model, grouping=erase, recognition=q)
            for candidate, ratio in (((Q(1, 4), Q(1, 4), half), 1), ((Q(1, 3),) * 3, Q(8, 9))):
                (loss, k), (gap, n) = factors(dict(row, candidate=candidate), 2)
                self.assertEqual(loss, 2**k)
                self.assertEqual(gap, ratio**n)

        # One cell has constant row entropy trivially. The rarer of two
        # states has the larger point loss and makes the grouped cost lower.
        p = (Q(1, 3), Q(2, 3))
        blind = dict(
            model, prediction=p, preference=p, joint=tuple(w / 2 for w in p),
            grouping=((1,), (1,)), candidate=(1,),
        )
        (loss, k), (gap, n) = factors(blind, 3)
        self.assertEqual(loss, 27**k)
        self.assertEqual(gap, Q(1, 4) ** n)

        # Neither reverse row is uniform, but both lists are constant.
        noisy = ((Q(3, 4), Q(1, 4)), (Q(1, 4), Q(3, 4)))
        for q in ((1, 0), (0, 1)):
            row = dict(model, grouping=noisy, recognition=q, candidate=fair)
            (loss, k), (gap, _) = factors(row, 4)
            self.assertEqual(loss, Q(256, 27) ** k)
            self.assertEqual(gap, 1)

    def test_consistent_report_relabeling_moves_posteriors_with_their_reports(self):
        # Changing labels must leave even the asymmetric trial costs
        # invariant. A preference permutation alone need not do so.
        model = balanced_inputs(2, Q(3, 4))
        original = exchange._case(model)
        gain = original["posterior_gain"]
        for order in itertools.permutations(range(4)):
            with self.subTest(order=order):
                renamed = exchange._case(dict(
                    model,
                    preference=tuple(model["preference"][j] for j in order),
                    channel=tuple(tuple(row[j] for j in order) for row in model["channel"]),
                ))
                self.assertEqual(renamed["costs"], original["costs"])
                self.assertEqual(renamed["posterior_gain"]["mean_kl"], gain["mean_kl"])
                self.assertEqual(
                    renamed["posterior_gain"]["reports"], [gain["reports"][j] for j in order]
                )

    def test_every_product_matches_absolute_costs_and_gaps(self):
        for name, inputs in self.models.items():
            result = project_channel(**inputs, exact=True)
            for key, values in result["exact"].items():
                scores = {
                    "fine": result["fine"]["nats"],
                    "coarse": result["coarse"]["nats"],
                    "components": result["within_cell_nats"],
                    "coarse_minus_fine": result["coarse_minus_fine"],
                }[key]
                self.assertEqual(scores.keys(), values.keys())
                for field, product in values.items():
                    with self.subTest(model=name, cost=key, field=field):
                        self.assertGreaterEqual(product["denominator"], 1)
                        self.assertGreater(Q(product["ratio"]), 0)
                        self.assertAlmostEqual(log_units(product), scores[field], delta=1e-12)

    def test_zero_prediction_and_unused_rows(self):
        model = self.models["null-cell"]
        result = project_channel(**model)
        self.assertEqual(result["lift"], [["1", "0"], ["1", "0"]])
        self.assertEqual(result["coarse"]["channel"], [["1", "0"], ["1", "0"]])
        self.assertEqual(set(result["coarse_minus_fine"].values()), {0})
        self.assertAlmostEqual(result["fine"]["nats"]["VFE"], math.log(3))
        with self.assertRaisesRegex(ValueError, "Candidate"):
            project_channel(**{**model, "candidate": (0, 1)})

    def test_channel_and_cell_order_and_bad_masses(self):
        model = self.models["partition-posterior"]
        for change in (
            {"grouping": tuple(zip(*model["grouping"]))},
            {"grouping": ((1,),) * 3},
            {"grouping": ((0, 0),) * 3},
            {"grouping": ((-1, 2),) * 3},
            {"grouping": ((False, 1),) * 3},
            {"grouping": ((0.5, 0.5),) * 3},
            {"channel": ((Q(1, 3),) * 3,) * 2},
            {"channel": ((1,),) * 3},
            {"joint": (0, 1, 0)},
            {"preference": (1, 0)},
            {"exact": 1},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                project_channel(**{**model, **change})

    def test_exact_resource_guards(self):
        with self.assertRaisesRegex(ValueError, "common denominator"):
            _power(((Q(1, 1009), Q(2)), (Q(1, 1013), Q(3))))
        with self.assertRaisesRegex(ValueError, "size bound"):
            _power(((Q(1, 10000), Q(2)), (Q(1), Q(2))))

    def test_log_of_small_evidence_does_not_round_to_log_zero(self):
        result = project_channel(
            joint=(Q(1, 2**1100),), recognition=(1,), prediction=(1,),
            channel=((1,),), candidate=(1,), preference=(1,), grouping=((1,),), exact=True,
        )
        self.assertEqual(result["exact"]["fine"]["VFE"], {"ratio": str(2**1100), "denominator": 1})
        self.assertAlmostEqual(result["coarse"]["nats"]["VFE"], 1100 * math.log(2))

    def test_small_evidence_does_not_mask_a_finite_gap(self):
        # Conditioning on the first state costs log(11/7) more than
        # conditioning on the single cell, independent of the evidence.
        for bits in (24, 1100, 11823, 11825):
            scale = 1 << bits
            model = dict(
                joint=(Q(7, scale), Q(4, scale)), recognition=(1, 0), prediction=(1, 0),
                channel=((1,), (1,)), candidate=(1,), preference=(1,), grouping=((1,), (1,)),
            )
            with self.subTest(bits=bits), localcontext() as ctx:
                ctx.prec = 4
                ctx.traps[Inexact] = True
                scores = project_channel(**model, exact=True)
                self.assertEqual(ctx.prec, 4)
                self.assertTrue(ctx.traps[Inexact])
                self.assertEqual(project_channel(**model)["coarse_minus_fine"], scores["coarse_minus_fine"])
                for key in ("VFE", "GFE"):
                    values = scores["exact"]
                    self.assertEqual(Q(values["fine"][key]["ratio"]), Q(scale, 7))
                    self.assertEqual(Q(values["coarse"][key]["ratio"]), Q(scale, 11))
                    self.assertEqual(values["coarse_minus_fine"][key], {"ratio": "7/11", "denominator": 1})
                    self.assertAlmostEqual(scores["coarse_minus_fine"][key], math.log(7 / 11), delta=1e-15)

    def test_moderate_ratio_with_large_coprime_integers(self):
        n = (1 << 11990) + 3
        p = Q(n, 3 * n - 1)
        scores = project_channel(
            joint=(p, 1 - p), recognition=(1, 0), prediction=(1, 0),
            channel=((1,), (1,)), candidate=(1,), preference=(1,), grouping=((1,), (1,)),
            exact=True,
        )
        self.assertEqual(Q(scores["exact"]["coarse_minus_fine"]["VFE"]["ratio"]), p)
        self.assertAlmostEqual(scores["coarse_minus_fine"]["VFE"], -math.log(3), delta=1e-15)

    def test_tiny_weight_can_have_a_representable_weighted_log(self):
        w = Q(1, 1 << 1076)
        scores = project_channel(
            joint=(w / (1 << 900), 1 - w), recognition=(w, 1 - w), prediction=(1, 0),
            channel=((1,), (1,)), candidate=(1,), preference=(1,), grouping=((1,), (1,)),
        )
        expected = math.ldexp(900 * math.log(2), -1076)
        self.assertEqual(float(w), 0)
        self.assertGreater(expected, 0)
        self.assertEqual(scores["fine"]["nats"]["VFE"], expected)

    def test_large_observed_and_state_kl_losses_can_cancel(self):
        # A state-independent cell label erases its entire candidate KL on
        # expansion. The independent observed KL has the same large offset.
        seen, label = Q(7, 1 << 11823), Q(11, 1 << 11823)
        scores = project_channel(
            joint=(seen, 1 - seen), recognition=(1, 0), prediction=(1, 0),
            channel=((1,), (1,)), candidate=(1, 0), preference=(1,),
            grouping=((label, 1 - label),) * 2,
        )
        parts = scores["within_cell_nats"]
        self.assertGreater(min(parts["observed_kl"], parts["state_kl_loss"]), 8000)
        self.assertAlmostEqual(scores["coarse_minus_fine"]["GFE"], math.log(7 / 11), delta=1e-15)

    def test_opposing_losses_preserve_both_signs_and_an_exact_tie(self):
        # The two KL losses are both near 699 nats. Their difference is
        # log(t)/2 even when the two absolute scores round to the same float.
        a, evidence = Q(1, 1 << 1008), Q(1, 1 << 4800)
        for offset in (-Q(5, 10**14), Q(0), Q(5, 10**14)):
            t = 1 + offset
            model = dict(
                joint=tuple(evidence * x for x in (a, a * t / 4, 1 - a - a * t / 4, 0)),
                recognition=(Q(1, 2), Q(1, 2), 0, 0), prediction=(0, 0, 0, 1),
                candidate=(1, 0), preference=(1,), grouping=((1, 0),) * 3 + ((a, 1 - a),),
                channel=((1,),) * 4,
            )
            for exact in (False, True):
                with self.subTest(offset=offset, exact=exact):
                    r = project_channel(**model, exact=exact)
                    delta = r["coarse_minus_fine"]["GFE"]
                    self.assertTrue(math.isclose(delta, math.log1p(offset) / 2, rel_tol=1e-14))
                    if exact:
                        proof = r["exact"]["coarse_minus_fine"]["GFE"]
                        self.assertEqual(Q(proof["ratio"]) ** 2, t ** proof["denominator"])

    def test_nearby_laws_have_positive_kl_even_with_an_unused_tiny_cell(self):
        w = Q(1, 1 << 1100)
        for digits in (26, 55, 145, 160):
            d = Q(1, 10**digits)
            for exact in (False, True):
                with self.subTest(digits=digits, exact=exact):
                    r = project_channel(
                        joint=((1 - d) / 4, (1 + d) / 4, Q(1, 2)),
                        recognition=(Q(1, 4), Q(1, 4), Q(1, 2)),
                        prediction=(1, 0, 0), candidate=(1, 0, 0), preference=(1,),
                        grouping=((1, 0, 0), (1, 0, 0), (0, w, 1 - w)), channel=((1,),) * 3,
                        exact=exact,
                    )
                    loss = r["within_cell_nats"]["observed_kl"]
                    self.assertGreater(loss, 0)
                    self.assertEqual(r["coarse_minus_fine"]["VFE"], -loss)
                    # -log(1-d^2)/4 agrees with its leading term to binary64 accuracy here.
                    self.assertTrue(math.isclose(loss, float(d * d / 4), rel_tol=1e-14))
                    if exact:
                        product = r["exact"]["components"]["observed_kl"]
                        self.assertEqual(product, {"ratio": str(1 / (1 - d * d)), "denominator": 4})

    def test_large_common_cost_cannot_hide_a_perturbed_score(self):
        scale = 1 << 11825
        model = dict(
            joint=(Q(7, scale), Q(4, scale)), recognition=(1, 0), prediction=(1, 0),
            channel=((1,), (1,)), candidate=(1,), preference=(1,), grouping=((1,), (1,)),
        )

        def shifted(*args):
            terms = _cost_terms(*args)
            if len(args[0]) == 2:
                terms["VFE"] += ((Q(1), Q(10**9 + 1, 10**9)),)
            return terms

        with patch("scripts.functional_projection._cost_terms", side_effect=shifted):
            for exact in (False, True):
                with self.subTest(exact=exact), self.assertRaisesRegex(ArithmeticError, "identity"):
                    project_channel(**model, exact=exact)

    def test_certificate_must_encode_the_unrounded_log_sum(self):
        with patch("scripts.functional_projection._power", return_value={"ratio": "3", "denominator": 1}):
            with self.assertRaisesRegex(ArithmeticError, "certificate"):
                project_channel(**self.models["overlap-blind"], exact=True)

    def test_binary_groupings_exhaustively(self):
        # A direct fit on states and a direct fit on cells need to agree
        # with every component identity, including zeros and overlaps.
        laws = ((1, 0), (Q(1, 2), Q(1, 2)), (0, 1))
        template = self.models["overlap-revealing"]
        for x, y, q, b, a in itertools.product(laws, repeat=5):
            model = dict(template, grouping=(x, y), recognition=q, candidate=b, channel=(a, laws[2]))
            if any(w and not (u or v) for w, u, v in zip(b, x, y, strict=True)):
                with self.assertRaises(ValueError):
                    project_channel(**model)
                continue
            result = project_channel(**model)
            for value in result["within_cell_nats"].values():
                self.assertGreaterEqual(value, -1e-14)
            for key, delta in result["coarse_minus_fine"].items():
                self.assertAlmostEqual(
                    delta, result["coarse"]["nats"][key] - result["fine"]["nats"][key]
                )

    def test_two_stochastic_groupings_agree_with_their_composite(self):
        # In the asymmetric model the first prediction on cells is (3/8, 5/8).
        # Split off an unused third cell, then send 1/5 of cell one to zero.
        # The final prediction is (1/2, 1/2, 0). Conditional on final cell zero,
        # the intermediate cell has law (3/4, 1/4, 0).
        model = self.models["overlap-asymmetric"]
        first = tuple((*row, 0) for row in model["grouping"])
        second = ((1, 0, 0), (Q(1, 5), Q(4, 5), 0), (0, 0, 1))
        composite = ((1, 0, 0), (Q(3, 5), Q(2, 5), 0), (Q(1, 5), Q(4, 5), 0))
        for h in (Q(0), Q(1, 4), Q(1, 2), Q(1)):
            candidate = (h, 1 - h, 0)
            middle = (3 * h / 4, 1 - 3 * h / 4, 0)
            inner = project_channel(**dict(model, grouping=first, candidate=middle), exact=True)
            data = inner["coarse"]
            outer = project_channel(
                joint=tuple(map(Q, data["joint"])),
                recognition=tuple(map(Q, data["recognition"])),
                prediction=tuple(map(Q, data["prediction"])),
                channel=tuple(tuple(map(Q, row)) for row in data["channel"]),
                preference=model["preference"], grouping=second, candidate=candidate, exact=True,
            )
            direct = project_channel(**dict(model, grouping=composite, candidate=candidate), exact=True)
            self.assertEqual(outer["coarse"]["prediction"], ["1/2", "1/2", "0"])
            self.assertEqual(outer["fine"], data)
            self.assertEqual(direct["fine"], inner["fine"])
            self.assertEqual(direct["coarse"], outer["coarse"])
            # Each component separately adds, including the state KL lost in
            # the reverse experiment. Compare products without evaluating logs.
            for block in ("components", "coarse_minus_fine"):
                for key in direct["exact"][block]:
                    with self.subTest(mass=h, block=block, key=key):
                        terms = [x["exact"][block][key] for x in (inner, outer, direct)]
                        scale = math.lcm(*(x["denominator"] for x in terms))
                        left, right, total = (
                            Q(x["ratio"]) ** (scale // x["denominator"]) for x in terms
                        )
                        self.assertEqual(left * right, total)

    def test_asymmetric_certificates_survive_independent_axis_permutations(self):
        model = self.models["overlap-asymmetric"]
        original = project_channel(**model, exact=True)
        orders = [tuple(itertools.permutations(range(n))) for n in (3, 2, 3)]
        for states, cells, reports in itertools.product(*orders):
            with self.subTest(states=states, cells=cells, reports=reports):
                result = project_channel(
                    **{key: tuple(model[key][i] for i in states)
                       for key in ("joint", "recognition", "prediction")},
                    candidate=tuple(model["candidate"][z] for z in cells),
                    preference=tuple(model["preference"][y] for y in reports),
                    grouping=tuple(tuple(model["grouping"][i][z] for z in cells) for i in states),
                    channel=tuple(tuple(model["channel"][i][y] for y in reports) for i in states),
                    exact=True,
                )
                self.assertEqual(result["exact"], original["exact"])
                self.assertEqual(
                    result["lift"], [[original["lift"][z][i] for i in states] for z in cells]
                )


class ExchangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = exchange.exchange()

    def test_binding_states_and_aliases(self):
        labels = self.data["gnn"]["declared"]
        self.assertNotIn("GeneralizedFreeEnergy", labels)
        self.assertIn("ExpectedFreeEnergyPerPolicy", labels)
        self.assertIsNone(labels["ExpectedFreeEnergyPerPolicy"])
        self.assertEqual(labels["ExpectedFreeEnergy"], "term-expected-free-energy")
        self.assertEqual(labels["VariationalFreeEnergy"], "term-variational-free-energy")
        self.assertEqual(labels["LikelihoodMatrix"], labels["LikelihoodMapping"])
        self.assertIsNone(self.data["terms"]["term-bayesian-surprise"]["definitions"]["primary"])
        self.assertEqual(self.data["schema"], "active-inference-ontology/formal-exchange/v1")
        self.assertEqual(self.data["owners_sha256"].keys(), {
            "ontology.toml", "ontology.source.json", "ontology.json", "releases.json",
            ".github/gnn-pin.json", "GNN/declared-labels.json", "GNN/act_inf_ontology_terms.json",
            "schemas/gnn-terms-v1.json", "scripts/ontology.py", "scripts/validate_gnn_conformance.py",
            "scripts/free_energy_example.py", "scripts/functional_projection.py", "scripts/formal_exchange.py",
        })
        for name, expected in self.data["owners_sha256"].items():
            self.assertEqual(hashlib.sha256((ontology.ROOT / name).read_bytes()).hexdigest(), expected)

        paths = ontology.configured_paths(ontology.load_config())
        reviewed = ontology.load_gnn_declared_labels(paths["gnn_declared_labels"])
        bridge = ontology.read_json(paths["gnn_terms"])
        self.assertEqual(labels.keys(), {item["label"] for item in reviewed["labels"]})
        self.assertEqual(labels, {key: row["id"] for key, row in bridge["declared"].items()})
        self.assertEqual(self.data["gnn"]["vocabulary_sha256"], reviewed["source"]["sha256"])
        self.assertEqual(self.data["gnn"]["revision"], reviewed["source"]["commit"])

        # The exchange rereads the bridge after strict validation. Give that
        # read a different mapping, including a plausible but incorrect ID.
        source = ontology.read_json(paths["source"])
        declared = bridge["declared"]
        for change, mapping in (
            ("missing", {key: row for key, row in declared.items() if key != "Action"}),
            ("extra", dict(declared, Extra=declared["Action"])),
            ("wrong target", dict(declared, Action=declared["Policy"])),
            ("lost match", dict(declared, Action=declared["ExpectedFreeEnergyPerPolicy"])),
            ("false match", dict(declared, ExpectedFreeEnergyPerPolicy=declared["Action"])),
        ):
            with self.subTest(change=change), patch.dict(bridge, declared=mapping):
                self._reject_bridge(paths, source, bridge, "reviewed label resolutions")

        # An unpublished term can still match a label in both tables.
        self.assertEqual(labels["Action"], "term-action")
        self.assertNotIn("term-action", self.data["terms"])
        action = next(term for term in source["terms"] if term["id"] == "term-action")
        record = bridge["terms"]["Action"]
        for status in ("draft", "deprecated", "merged", "retired"):
            with (
                self.subTest(status=status),
                patch.dict(action, status=status),
                patch.dict(record, status=status),
            ):
                self._reject_bridge(paths, source, bridge, "published term: term-action")
        for change in ({"status": "draft"}, {"id": "term-policy"}):
            with self.subTest(record=change), patch.dict(record, change):
                self._reject_bridge(paths, source, bridge, "target disagrees")

    def _reject_bridge(self, paths, source, bridge, message):
        read = ontology.read_json

        def reread(path):
            return bridge if path == paths["gnn_terms"] else read(path)

        with (
            patch.object(ontology, "load_and_validate", return_value=(source, paths, [])),
            patch.object(ontology, "read_json", side_effect=reread),
            self.assertRaisesRegex(ontology.OntologyError, message),
        ):
            exchange._vocabulary()

    def test_mean_posterior_kl_is_not_surprisal(self):
        rows = self.data["examples"]
        blind = rows["overlap-blind"]
        self.assertAlmostEqual(log_units(blind["costs"]["fine"]["VFE"]), math.log(2))
        self.assertEqual(log_units(blind["posterior_gain"]["mean_kl"]), 0)
        revealing = rows["overlap-revealing"]
        self.assertAlmostEqual(log_units(revealing["posterior_gain"]["mean_kl"]), math.log(2))
        unused = rows["null-cell"]["posterior_gain"]
        self.assertEqual(unused["reports"][1], {"mass": "0", "posterior": None})
        self.assertEqual(log_units(unused["mean_kl"]), 0)
        middle = rows["overlap-asymmetric"]["posterior_gain"]["reports"][1]
        self.assertEqual(middle, {"mass": "13/24", "posterior": ["3/13", "6/13", "4/13"]})

    def test_revealing_candidate_improves_on_prediction(self):
        scores = self.data["examples"]["revealing-optimum"]["costs"]["fine"]
        self.assertAlmostEqual(log_units(scores["GFE"]), math.log(2) + math.log(10 / 9))
        self.assertAlmostEqual(
            log_units(scores["VFE"]) + log_units(scores["EFE"]) - log_units(scores["GFE"]),
            math.log(9 / 8),
        )

    def test_common_future_policy_odds_at_two_resolutions(self):
        # Treat the two recorded recognition laws as fixed, distinct policy
        # trials. The common optimized future cost cancels from the odds.
        examples = self.data["examples"]
        first, second = (examples[k] for k in ("partition-mismatch", "partition-posterior"))
        self.assertEqual(
            {k for k, v in first["inputs"].items() if v != second["inputs"][k]},
            {"recognition"},
        )
        for level, penalty, selected in (("fine", 4, Q(3, 7)), ("coarse", 2, Q(3, 5))):
            costs = [case["costs"][level]["VFE"] for case in (first, second)]
            a, b = (Q(score["ratio"]) for score in costs)
            m, n = (score["denominator"] for score in costs)
            # exp(V_1 - V_2) = penalty without evaluating any logarithms.
            self.assertEqual(a**n, Q(penalty) ** (m * n) * b**m)
            for value in range(61):
                prior = Q(value, 60)
                weights = (prior / penalty, 1 - prior)
                posterior = weights[0] / sum(weights)
                with self.subTest(level=level, prior=prior):
                    self.assertEqual(posterior > Q(1, 2), prior > Q(penalty, penalty + 1))
                    self.assertEqual(posterior == Q(1, 2), prior == Q(penalty, penalty + 1))
                    if prior == Q(3, 4):
                        self.assertEqual(posterior, selected)

    def test_selected_definitions_and_aliases_equal_the_release(self):
        export = ontology.read_json(ontology.ROOT / "ontology.json")
        self.assertEqual(self.data["release"], export["release"])
        rows = {term["id"]: term for term in export["terms"]}
        self.assertEqual(self.data["terms"].keys(), set(exchange.TERM_IDS))
        self.assertEqual(len(exchange.TERM_IDS), len(set(exchange.TERM_IDS)))
        for key, record in self.data["terms"].items():
            with self.subTest(term=key):
                self.assertEqual(record["status"], "published")
                self.assertEqual(record, {
                    name: rows[key][name] for name in ("term", "aliases", "definitions", "status")
                })

    def test_pin_requires_identifiable_version_and_vocabulary(self):
        pin = ontology.read_json(ontology.ROOT / ".github/gnn-pin.json")
        labels = ontology.read_json(ontology.ROOT / "GNN/declared-labels.json")["source"]
        for field in (None, "", " "):
            with self.subTest(tag=field), self.assertRaises(ontology.OntologyError):
                exchange._check_pin(dict(pin, tag=field), dict(labels, release=field))
        with self.assertRaises(ontology.OntologyError):
            exchange._check_pin(pin, dict(labels, path="other.json"))

        config = ontology.load_config()
        paths = ontology.configured_paths(config)
        # Configured paths use POSIX spelling. Native paths may have
        # Windows separators, and Windows path equality ignores letter case.
        root = PureWindowsPath("C:/checkout")
        native = {key: root / name for key, name in config["paths"].items()}
        with patch.object(ontology, "ROOT", root):
            exchange._check_paths(config, native)
            for path in (root / "gnn/declared-labels.json", root.parent / "GNN/declared-labels.json"):
                with (
                    self.subTest(native=path),
                    self.assertRaisesRegex(ontology.OntologyError, "gnn_declared_labels"),
                ):
                    exchange._check_paths(config, dict(native, gnn_declared_labels=path))

        for name in (
            "GNN//declared-labels.json",
            "GNN/./declared-labels.json",
            "GNN/../GNN/declared-labels.json",
            r"GNN\declared-labels.json",
            str(paths["gnn_declared_labels"]),
        ):
            with (
                self.subTest(configured=name),
                patch.dict(config["paths"], gnn_declared_labels=name),
                patch.object(ontology, "load_config", return_value=config),
                patch.object(ontology, "load_and_validate") as validate,
            ):
                with self.assertRaisesRegex(ontology.OntologyError, "gnn_declared_labels"):
                    exchange._vocabulary()
                validate.assert_not_called()
        for role, other in (
            ("source", "export"),
            ("gnn_terms", "gnn_declared_labels"),
            ("manifest", "gnn_terms_schema"),
        ):
            swapped = {**paths, role: paths[other], other: paths[role]}
            with (
                self.subTest(role=role, other=other),
                patch.object(ontology, "load_and_validate", return_value=({}, swapped, [])),
                self.assertRaisesRegex(ontology.OntologyError, "Unbound exchange input"),
            ):
                exchange._vocabulary()

    def test_fails_closed_on_content_and_provenance_drift(self):
        with patch.object(exchange, "_owners", side_effect=[{"a": "1"}, {"a": "2"}]):
            with self.assertRaisesRegex(ontology.OntologyError, "changed"):
                exchange.exchange()
        read = ontology.read_json

        def stale_pin(path):
            result = read(path)
            if path.name == "gnn-pin.json":
                result["revision"] = "f" * 40
            return result

        with patch.object(ontology, "read_json", side_effect=stale_pin):
            with self.assertRaisesRegex(ontology.OntologyError, "pin disagrees"):
                exchange.exchange()
        with patch.object(ontology, "load_and_validate", return_value=({}, {}, ["stale export"])):
            with self.assertRaisesRegex(ontology.OntologyError, "stale export"):
                exchange.exchange()

        # Use real file replacements in a private tree. Only the producers
        # need content here because the vocabulary checks have their own cases.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            producers = {}
            for name in exchange._input_versions():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                if name.endswith(".py"):
                    path.write_bytes((ontology.ROOT / name).read_bytes())
                    producers[name] = path
                else:
                    path.touch()

            with (
                patch.object(ontology, "ROOT", root),
                patch.dict(exchange.PRODUCERS, producers),
                patch.object(exchange, "_vocabulary", return_value={}),
            ):
                # Both digest passes would agree on bytes edited before the call.
                for name, path in producers.items():
                    original = path.read_bytes()
                    path.write_bytes(original + b"# edit\n")
                    with (
                        self.subTest(producer=name),
                        self.assertRaisesRegex(ontology.OntologyError, "changed since import"),
                    ):
                        exchange.exchange()
                    path.write_bytes(original)

                # Identical source bytes in a different checkout cannot establish origin.
                with (
                    patch.dict(exchange.PRODUCERS, {"scripts/ontology.py": ontology.__file__}),
                    self.assertRaisesRegex(ontology.OntologyError, "origin"),
                ):
                    exchange.exchange()

                # Restore the same bytes during serialization, with a new file identity.
                render = ontology.canonical_json

                def replace_while_rendering(document):
                    replacement = root / "replacement.json"
                    replacement.touch()
                    replacement.replace(root / "ontology.source.json")
                    return render(document)

                with (
                    patch.object(ontology, "canonical_json", side_effect=replace_while_rendering),
                    self.assertRaisesRegex(ontology.OntologyError, "changed while reading"),
                ):
                    exchange._generate(as_text=True)

    def test_cli_deterministic_no_floats_and_read_only_comparison(self):
        cmd = [sys.executable, "-m", "scripts.formal_exchange"]
        with tempfile.TemporaryDirectory() as tmp:
            fresh = [sys.executable, "-B", "-X", f"pycache_prefix={tmp}", "-m", "scripts.formal_exchange"]
            data = subprocess.check_output(fresh, cwd=ontology.ROOT)
            self.assertEqual(data, ontology.canonical_json(self.data).encode())
            self.assertEqual(json.loads(data, parse_float=self.fail), self.data)
            copy = Path(tmp) / "exchange.json"
            copy.write_bytes(data)
            subprocess.run([*cmd, "--check", copy], cwd=ontology.ROOT, check=True)
            copy.write_bytes(data + b" ")
            bad = subprocess.run([*cmd, "--check", copy], cwd=ontology.ROOT, capture_output=True)
            self.assertEqual(bad.returncode, 1)
            self.assertIn(b"stale", bad.stderr)
            self.assertEqual(copy.read_bytes(), data + b" ")
