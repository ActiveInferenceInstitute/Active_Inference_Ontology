# Downstream Integration

Import the [v2 JSON export](../../ontology.json) for structured terms and
relations, or open the [v5 spreadsheet](../../Ontology_v5_May_25_2023.csv) for
tabular browsing. Pin the repository revision and file digest when consumers need
reproducible data. See the [release manifest](../release/archive-and-provenance.md#release-manifest).

## JSON import

Run this example from the repository root with the dependencies in
[`requirements-ci.txt`](../../requirements-ci.txt) installed in your Python
environment. The example verifies the export schema and the graph's node identities.

```python
import json
from pathlib import Path

from jsonschema import Draft202012Validator

data = json.loads(Path("ontology.json").read_text(encoding="utf-8"))
schema = json.loads(Path("schemas/export-v2.json").read_text(encoding="utf-8"))
Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(data)

terms = {term["id"]: term for term in data["terms"]}
nodes = {node["id"] for node in data["graph"]["nodes"]}
if len(terms) != len(data["terms"]) or len(terms) != data["counts"]["terms"]:
    raise ValueError("duplicate term IDs or term count mismatch")
if nodes != terms.keys() or len(nodes) != len(data["graph"]["nodes"]):
    raise ValueError("graph nodes must match the term IDs one to one")
for edge in data["graph"]["edges"]:
    if edge["source"] not in nodes or edge["target"] not in nodes:
        raise ValueError("relation references a missing node")
```

## JavaScript import

Use the example in a JavaScript module served over HTTP. Set the URL to the
export's location relative to the page. The example checks the export version
and graph identities.

```javascript
const response = await fetch("../ontology.json");
if (!response.ok) throw new Error(`Ontology request failed with HTTP ${response.status}`);
const data = await response.json();
if (data.schema !== "active-inference-ontology/export/v2" || data.schemaVersion !== "2.0") {
  throw new Error("unsupported ontology export schema");
}

const terms = new Set(data.terms.map((term) => term.id));
const nodes = new Set(data.graph.nodes.map((node) => node.id));
if (terms.size !== data.terms.length || terms.size !== data.counts.terms) {
  throw new Error("duplicate term IDs or term count mismatch");
}
if (nodes.size !== data.graph.nodes.length || nodes.size !== terms.size ||
    [...terms].some((id) => !nodes.has(id))) {
  throw new Error("graph nodes must match the term IDs one to one");
}
if (data.graph.edges.some((edge) => !nodes.has(edge.source) || !nodes.has(edge.target))) {
  throw new Error("relation endpoint mismatch");
}
```

Use `terms[].id` for joins, `terms[].term` for display, `aliases` for lookup, and
`terms[].status` for lifecycle filtering. Tags are nullable for historical material.
The `mentions` relation type records an exact textual reference and must not be
treated as a stronger semantic assertion.

For the meaning of each field, see the
[export contract](../reference/json-export-contract.md).

## Offline term browser

Download [the generated HTML](../../site/index.html) and open it in a browser
with JavaScript enabled. The file includes the export data and runs offline.
Search matches each word of your query against term IDs, labels, aliases, lists,
tags, statuses, definitions, examples, and connection text. The list, tag, and
status filters combine with search. Choose **Untagged** to find terms without a
tag. The results count updates as you filter.

Each term heading links to its stable ID. Copy the URL with its
`#term-…` fragment to link to that term when hosting the page. Expand **Relation
neighborhood** to navigate incoming and outgoing relations. Following a link
to a filtered-out term clears the filters so you can see it. **Term provenance**
shows the imported source file and row. **Release provenance** shows the
canonical source path, schema, and SHA-256 digest.

Regenerate the file with `python3 scripts/ontology.py site` and verify freshness
with `python3 scripts/ontology.py site --check`. The editable
[page template](../../scripts/ontology_site.html) produces the HTML. Follow the
[release workflow](../release/workflow.md#regenerate-and-validate) to record the
resulting site digest.

## GNN vocabulary bridge

[`GNN/act_inf_ontology_terms.json`](../../GNN/act_inf_ontology_terms.json) is the generated
bridge to the GNN pipeline's `ActInfOntologyAnnotation` vocabulary (Step 10 ontology
processing). It is derived from the canonical source and export and is checked for
freshness by `validate`; it is an integration surface, not a release artifact, so it is
not listed in the release manifest.

| Field | Meaning |
| --- | --- |
| `release` | Content release metadata, copied from the source. |
| `source`, `export` | The source and export paths plus the SHA-256 digests the document was generated from. |
| `matchRule` | The spelling rule used to resolve declared GNN labels. It casefolds text and strips characters outside `[a-z0-9]`. |
| `terms` | Every canonical ontology label mapped to `id`, `status`, `tag`, and primary `description`. Join on `id`. |
| `declared` | The labels declared by GNN's bundled vocabulary (pinned in [`GNN/declared-labels.json`](../../GNN/declared-labels.json)) with `status`, `match`, `id`, and `ontologyTerm`. |

Declared-label resolution status:

- `resolved` — exactly one ontology label (or alias) normalizes to the same key under
  the documented rule. The mapping target is the ontology stable `id`.
- `unresolved` — zero or several ontology labels or aliases match. `id`, `match`,
  and `ontologyTerm` stay `null`. A curator can review the label and its candidates
  before making any mapping change.

The [bridge JSON Schema](../../schemas/gnn-terms-v1.json) defines the release and
provenance fields, counts, term projection and allowed resolution states.
The repository's schema gate also compares the live source and export digests,
checks counts and stable IDs, and recomputes each declared label's resolution.
Casefolded keys must be unique within each bridge map. Multiple normalized
source spellings still produce an unresolved entry.

### Freshness and pinning

```bash
python3 scripts/ontology.py gnn-terms
python3 scripts/ontology.py gnn-terms --check
python3 scripts/ontology.py schema-check
```

A consumer pin is the ontology repository commit plus the SHA-256 of
`GNN/act_inf_ontology_terms.json`. The document records the source and export digests
it was generated from, so a consumer can verify the projection as well as the file.
GNN should pin both its copy of the bridge and the ontology revision and fail its own
freshness check when the ontology side has moved, mirroring the repository's
companion-pin freshness pattern.

Run `./run.sh gnn` to install the GNN release specified in the [pin record](../../.github/gnn-pin.json)
and verify its installation origin, bundled vocabulary digest and URI values,
parsed term set, and bridge freshness. The `gnn-conformance` workflow job runs
the same gate. See the [conformance guide](../../.github/GNN.md).

The [label matching study](gnn-matching.md) tests how many declarations resolve under each rule and counts unique ontology targets.

The [GEO_INFER walkthrough](../../GNN/README.md#compare-a-geo_infer-annotation-receipt)
compares a model and its pinned annotation receipt with this checkout.
Use it before updating a consumer pin to see which direct IDs would change.

### Declared GNN identifiers

Join a resolved GNN entry to the ontology using its stable `id`. GNN's bundled
OBO-style values, including `obo:ACTO_000001` and `obo:TEMP_000016`, are
placeholders retained in the [reviewed input](../../GNN/declared-labels.json)
for auditing the pinned vocabulary.

