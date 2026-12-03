# Downstream Integration

Consumers should import the version 2 JSON export and verify its schema before use.

## JSON import

After installing the dependencies in [`requirements-ci.txt`](../../requirements-ci.txt),
run this example from the repository root. It checks the schema and the identity
of the graph nodes before using them.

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

Serve the export over HTTP and update the URL to match where you host it.
This example checks the export version and graph identities.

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

The CSV is a generated spreadsheet export. Use the [v2 JSON export schema](../../schemas/export-v2.json)
to validate the JSON before processing it. For the meaning of the individual
fields, see the [export contract](../reference/json-export-contract.md).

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
[page template](../../scripts/ontology_site.html) is separate from the generated
output. After rebuilding release artifacts, run `python3 scripts/ontology.py sync-manifest`
to record the current release hashes.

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
| `matchRule` | The deterministic rule used to resolve the declared GNN labels. |
| `terms` | Every canonical ontology label mapped to `id`, `status`, `tag`, and primary `description`. Join on `id`. |
| `declared` | The labels declared by GNN's bundled vocabulary (pinned in [`GNN/declared-labels.json`](../../GNN/declared-labels.json)) with `status`, `match`, `id`, and `ontologyTerm`. |

Declared-label resolution status:

- `resolved` — exactly one ontology label (or alias) normalizes to the same key under
  the documented rule. The mapping target is the ontology stable `id`.
- `unresolved` — zero or several ontology labels or aliases match. `id`, `match`,
  and `ontologyTerm` stay `null`. A curator can review the label and its candidates
  before making any mapping change.

### Freshness and pinning

```bash
python3 scripts/ontology.py gnn-terms
python3 scripts/ontology.py gnn-terms --check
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

### Declared `obo:` values are not identifiers

The audited GNN vocabulary declares OBO-style `uri` values such as `obo:ACTO_000001`
and `obo:TEMP_000016`. No `ACTO` ontology exists in the OBO Foundry registry, the
Bioregistry, or OLS, and `http://purl.obolibrary.org/obo/ACTO_000001` does not resolve.
Those values are local placeholders recorded in
[`GNN/declared-labels.json`](../../GNN/declared-labels.json) for audit only. This bridge
maps labels to stable `term-*` IDs and never adopts a declared placeholder as an
identifier.

