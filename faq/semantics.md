# How do I describe a payload and interpret its assessment?

In ODPS 4.3 RC, a payload profile describes the fields a consumer receives. Start with the default payload. Add an assessment when you have evidence to share. [ODPS Data Semantics](https://opendataproducts.org/v4.3RC/#data-semantics)

## Describe a payload

An accounts API returns an account identifier. Its default payload profile links the field to the definition a consumer should use.

```yaml
product:
  semantics:
    sources:
      - name: Accounts glossary
        url: https://example.org/glossary
    payloads:
      default:
        format: application/ld+json
        sources: [Accounts glossary]
        spec: |
          {"@context":{"accountId":"https://example.org/glossary/account-id"}}
```

A document's `sources` lists source names, or their stable IDs when supplied. The registry needs only a name and URL per system. A second interface can point to the same payload. If two API operations deliver different records, give the second payload its own profile and bind each operation to the appropriate one. [Example product and external profiles](https://opendataproducts.org/v4.3RC/semantics-examples/product.yaml)

## Process repeated lookups with the Open Semantics plugin

When you install Open Semantics with the Open Data Products SDK, the plugin uses the SDK workspace’s SQLite database as a vocabulary cache. In a batch of products, recurring field names can reuse fresh results for the same service, language and search configuration. This reduces requests to the vocabulary service and can speed up large runs. Initialize workspace storage before the first cached run. The CLI and MCP server use the same workspace cache. [Open Semantics cache setup and controls](https://github.com/Open-Data-Product-Initiative/open-semantics/blob/v0.1.5/docs/usage.md)

## Choose a matching method

| Value | What the score measures | When to use it |
|---|---|---|
| `exact` | Equality after label normalization, scored 100 or 0. | Known labels with consistent spelling. |
| `normalized-levenshtein` | Character insertions, deletions and substitutions relative to the longer normalized label. | Small spelling differences. |
| `jaro-winkler` | Matching characters and transpositions, with an adjustment for a shared prefix. | Short labels with transposed characters. |
| `jaccard` | Number of shared distinct tokens divided by the number of distinct tokens in either label. | Multiword labels where word order varies. |
| `mixed` | Highest available score across the four component methods. | Comparing candidates across several lexical measures. |

For a mixed run, the report records `assessment.method: mixed`. A candidate can have `winningMethod: jaro-winkler` and a separate score for each component. Matching “bank” exactly can still return both a financial institution and a riverbank. Use the definition, context and provenance to decide whether to accept a proposed mapping. Document normalization and tie handling where the scores are produced.

## Read a report

Begin with `artifact.reference`, the assessment time and the scope. An observed sample supports conclusions about the fields present in that sample. The ordered process phases show how searches, suggestions and reviews led to the field-level outcomes. Treat redacted or unavailable details as unknown. Include only authorized inputs and query text.

| Question | Look here |
|---|---|
| What did the search return? | Check each field's search status and candidate count. A completed search with zero candidates is a result. A failed or unperformed search supplies no such count. |
| Why was a candidate proposed? | Inspect the concept URI, source labels, definitions, evidence and scores. For mixed scoring, inspect the component scores, winning method and any selection threshold. |
| Did anyone accept the mapping? | Check the mapping status and, when available, the review record. A proposal can count toward mapping coverage. Recorded acceptance alone does not identify a human reviewer. |
| What does confidence mean? | Read the score's kind, scale, method and provenance. A claim of calibrated probability needs independent evaluation against an identified reference set. |
| What did model assistance contribute? | Inspect the suggestion and assessment phases, suitability and semantic relation. An explanation from a model has different provenance from a source definition. |

## Calculate field coverage

The draft coverage method counts distinct field paths. In the [worked report](https://opendataproducts.org/v4.3RC/semantics-examples/assessment-report.json), four fields were observed, three searches completed, two fields had candidates, two had a proposed or accepted mapping, and one had a recorded acceptance.

| Metric | Numerator | Denominator | Example |
|---|---|---|---|
| `candidateCoverage` | Complete-search fields with candidates | All complete-search fields | 2/3 → 67 |
| `mappingCoverage` | Evaluated fields with proposed or accepted mappings | Complete-search fields with evaluated mappings | 2/3 → 67 |
| `acceptedCoverage` | Evaluated fields with accepted mappings | Same as mapping coverage | 1/3 → 33 |

Record the counts and round percentages to the nearest integer, with halves rounded up. Omit a metric with a zero denominator. Keep partial, failed and unperformed searches visible in the report. Copy mapping coverage into the product summary only when the scope and treatment of proposals are clear. [RC method definition](https://github.com/Open-Data-Product-Initiative/v4.3RC/blob/main/drafts/semantics/methods/field-coverage-v1.md)

## Validate and share

Validate the product and report separately against their respective schemas. The RC reference checker also verifies counts, phase dependencies, candidate references and coverage arithmetic. A passing result establishes structural consistency. To verify a mapping, check the evidence against the vocabulary and the intended meaning of the field. When packaging local artifacts, preserve relative paths and record unresolved external dependencies. [Product schema](https://opendataproducts.org/v4.3RC/schema/odps.json) · [Report schema](https://opendataproducts.org/v4.3RC/schema/assessment-report.json) · [Reference checker](https://github.com/Open-Data-Product-Initiative/v4.3RC/blob/main/drafts/semantics/assessment_report.py)

### Validate the annotation in any of the eight formats

First identify the annotation model. A media type identifies how to read the bytes. Two JSON files can describe fields using different models. The following checks apply to the **Open Semantics SDK 0.1.5 payload mappings**.

| Annotation format | Content check |
|---|---|
| JSON, YAML | Parse the document into JSON-compatible data, then validate the SDK mapping document against its [versioned JSON Schema](https://github.com/Open-Data-Product-Initiative/open-semantics/blob/v0.1.5/src/open_data_products_semantics/data/semantic-document.schema.json). This schema covers the full mapping document. For a compact SDK field list, use the [compact JSON Schema](semantics/field-meanings.schema.json). |
| Turtle, RDF/XML, JSON-LD, N-Triples | Parse the declared serialization into an RDF graph. Apply the [SDK payload mapping shapes](semantics/sdk-payload-mappings.shacl.ttl) to that graph. |
| TriG, N-Quads | Parse as an RDF dataset. Validate the graph containing the annotation with the same shapes. SDK exports place the annotation in the default graph. If a publisher selects a named graph, validate that graph individually. |

For example, a missing concept IRI or an unknown mapping decision fails the graph check. The shapes also require a typed annotation root so that an empty graph fails. Other RDF vocabularies can define their own shapes. A reviewer still needs evidence to decide whether the concept fits the field. [W3C SHACL](https://www.w3.org/TR/shacl/)
