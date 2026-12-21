"""Compare the two parsed GNN experiments with the exact row kernels."""

import json
import unittest
from fractions import Fraction as Q
from pathlib import Path

from gnn.ontology import bridge as consumer
from gnn.parsers.markdown_parser import MarkdownGNNParser

from scripts.trace_approximation import grid
from scripts.trace_equivalence import Model

ROOT = Path(__file__).resolve().parents[1]


class MidpointConformanceTests(unittest.TestCase):
    def test_likelihood_annotation_through_parser_and_consumer(self):
        """Vary only the annotation on a fixed two-state observation table."""
        resolved = ("resolved", "term-likelihood")
        unresolved = ("unresolved", None)
        absent = ("not_declared", None)
        self.check_annotations("A", "LikelihoodMapping", (
            ("LikelihoodMapping", resolved, resolved),
            ("LikelihoodMatrix", resolved, unresolved),
            ("LikelihoodMatrixModality0", unresolved, unresolved),
            ("Likelihood Mapping", absent, absent),
            ("Likelihood Matrix", absent, absent),
        ))

    def test_prior_annotation_through_parser_and_consumer(self):
        """Keep the initial state distribution fixed across both bridge versions."""
        resolved = ("resolved", "term-prior")
        unresolved = ("unresolved", None)
        absent = ("not_declared", None)
        self.check_annotations("D", "Prior", (
            ("Prior", resolved, resolved),
            ("PriorOverHiddenStates", resolved, unresolved),
            ("prioroverhiddenstates", resolved, unresolved),
            ("PriorOverHiddenStatesFactor0", unresolved, unresolved),
            ("PriorOverHiddenStatesFactor1", unresolved, unresolved),
            ("Prior over Hidden States", absent, absent),
            ("PriorOverHiddenState", absent, absent),
            ("PriorFactor0", absent, absent),
        ))

    def check_annotations(self, variable, original, cases):
        source = (ROOT / "GNN/reflect-2.gnn.md").read_text(encoding="utf-8")
        binding = f"{variable}={original}"
        self.assertEqual(source.count(binding), 1)
        local = consumer.load_ontology_bridge(str(ROOT / "GNN/act_inf_ontology_terms.json"))
        verification = consumer.verify_ontology_pin()
        self.assertTrue(verification["verified"], verification["errors"])
        pinned, error = consumer.pinned_declared_index()
        self.assertIsNone(error)
        current = consumer.declared_label_index(local)
        for label, local_result, pinned_result in cases:
            with self.subTest(label=label):
                text = source.replace(binding, f"{variable}={label}")
                result = MarkdownGNNParser().parse_string(text)
                self.assertTrue(result.success, result.errors)
                self.assertEqual((result.errors, result.warnings), ([], []))
                annotations = [
                    m.ontology_term for m in result.model.ontology_mappings if m.variable_name == variable
                ]
                self.assertEqual(annotations, [label])
                (table,) = [p.value for p in result.model.parameters if p.name == "A"]
                self.assertEqual(table, [[0.75, 0.25], [0.25, 0.75]])
                (prior,) = [p.value for p in result.model.parameters if p.name == "D"]
                self.assertEqual(prior, [0.5, 0.5])
                self.assertIn((["D"], ["s"], "directed"), [
                    (c.source_variables, c.target_variables, c.connection_type.value)
                    for c in result.model.connections
                ])
                for name, index, expected in (
                    ("local", current, local_result), ("pinned", pinned, pinned_result),
                ):
                    with self.subTest(bridge=name):
                        resolution = consumer.resolve_declared_label(annotations[0], index)
                        self.assertEqual((resolution.status, resolution.identifier), expected)

    def test_parsed_models_match_every_label_axis_and_joint_probability(self):
        labels = {
            "A": ("LikelihoodMapping", "term-likelihood"),
            "B": ("TransitionMatrix", "term-transition"),
            "C": ("Preference", "term-preference"),
            "D": ("Prior", "term-prior"),
            "s": ("HiddenState", "term-hidden-state"),
            "o": ("Observation", "term-observation"),
            "u": ("Action", "term-action"),
        }
        bridge = json.loads((ROOT / "GNN/act_inf_ontology_terms.json").read_text(encoding="utf-8"))
        for label, term_id in labels.values():
            link = bridge["declared"][label]
            self.assertEqual((link["status"], link["id"]), ("resolved", term_id))
        for size in (2, 4):
            with self.subTest(cells=size):
                result = MarkdownGNNParser().parse_file(ROOT / f"GNN/reflect-{size}.gnn.md")
                self.assertTrue(result.success, result.errors)
                self.assertEqual((result.errors, result.warnings), ([], []))
                model = result.model
                time = model.time_specification
                self.assertEqual(
                    (time.time_type, time.discretization, time.horizon),
                    ("Dynamic", "DiscreteTime", 2),
                )
                self.assertCountEqual(
                    [(v.variable_name, v.ontology_term) for v in model.ontology_mappings],
                    [(name, label) for name, (label, _) in labels.items()],
                )
                self.assertCountEqual(
                    [(v.name, v.data_type.value, v.dimensions) for v in model.variables],
                    [
                        ("A", "float", [2, size]),
                        ("B", "float", [size, size, 2]),
                        ("C", "float", [2]),
                        ("D", "float", [size]),
                        ("s", "float", [size, 1]),
                        ("o", "integer", [2, 1]),
                        ("u", "integer", [2]),
                    ],
                )
                self.assertCountEqual(
                    [
                        (c.source_variables, c.target_variables, c.connection_type.value)
                        for c in model.connections
                    ],
                    [
                        (["D"], ["s"], "directed"),
                        (["s"], ["A"], "undirected"),
                        (["A"], ["o"], "undirected"),
                        (["s"], ["B"], "undirected"),
                        (["u"], ["B"], "directed"),
                        (["B"], ["s"], "directed"),
                    ],
                )
                p = {param.name: param.value for param in model.parameters}
                self.assertEqual(len(p), len(model.parameters))
                self.assertEqual(p["b_tensor_order"], "next_state_previous_state_action")
                self.assertEqual(p["num_hidden_states"], size)
                self.assertEqual((p["num_actions"], p["num_obs"], p["num_timesteps"]), (2, 2, 2))
                self.assertEqual(p["C"], [0, 0])
                # The fixture uses only exactly representable dyadic numbers.
                states = range(size)
                centres = [Q(2 * i + 1, 2 * size) for i in states]
                self.assertEqual(p["A"], [[1 - x for x in centres], centres])
                self.assertEqual(
                    p["B"],
                    [[[int(i == j), int(i + j == size - 1)] for i in states] for j in states],
                )
                kernels = {
                    (a, str(y)): [
                        [Q(p["A"][y][j]) * Q(p["B"][j][i][k]) for j in states] for i in states
                    ]
                    for k, a in enumerate(("hold", "reflect"))
                    for y in (0, 1)
                }
                parsed = Model(tuple(map(Q, p["D"])), kernels)
                self.assertEqual(parsed, grid(size))
