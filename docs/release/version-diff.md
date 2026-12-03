# Version Diff

Compare two v2 structured sources by stable ID. For release review, use the
previous approved source and the candidate source from the repository root.

```bash
python3 scripts/ontology.py diff OLD_SOURCE.json NEW_SOURCE.json
```

| Report fields | What they show |
| --- | --- |
| `addedIds`, `removedIds` | IDs present in only one source. |
| `renamed`, `caseOnlyRenames` | Display-label changes to an existing ID. Case-only changes appear in both fields. |
| `aliasChanges`, `listChanges`, `tagChanges`, `statusChanges` | Old and new values for classification and lifecycle changes. |
| `relationChanges` | Old and new relation lists for affected IDs. |
| `metadataChanges`, `changed` | Changed-field summaries. Provenance fields are outside the content comparison. |

The command validates both sources with the selected policy before emitting
a diff. For historical spreadsheets, first review a
[candidate v2 import](migration-v2.md#historical-csv-import).
