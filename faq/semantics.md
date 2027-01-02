# How do I describe a payload and interpret its assessment?

In ODPS 4.3 RC, a payload profile describes the fields a consumer receives. Start with the default payload. Add an assessment when you have evidence to share. [Data Semantics in ODPS 4.3 RC](https://opendataproducts.org/v4.3RC/#data-semantics)

<a id="describe-a-payload"></a>

## Define a payload profile and select it from Data Access

An accounts API returns `{"accountId":"A123"}`. Define what `accountId` means under `product.semantics.payloads.default`. Then set the access item’s `semantics` field to the path of that profile.

```yaml
schema: https://opendataproducts.org/v4.3RC/schema/odps.json
version: '4.3'
product:
  semantics:
    payloads:
      default:
        format: application/ld+json
        spec: |
          {"@context":{"accountId":"https://example.org/glossary/account-id"}}
  dataAccess:
    default:
      outputPortType: API
      format: JSON
      semantics: '#/product/semantics/payloads/default'
```

A consumer follows the quoted path from the product document root to the profile, then uses its annotation to find the glossary definition for `accountId`. Another access item serving the same payload can reuse that path. For a different payload, add a named profile such as `transactions` and point its access item to `#/product/semantics/payloads/transactions`. [Example with two interfaces](https://opendataproducts.org/v4.3RC/semantics-examples/product.yaml)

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

## Interoperable assessment report profile

A payload profile in `product.semantics.payloads` can link to detailed evidence through `assessment.$ref`. Use the optional RC report format when another tool needs to read the field-level results. A file-based payload can use two references. The profile’s `$ref` identifies the annotation, and `assessment.$ref` identifies its report. For an inline summary, put the summary fields directly inside `assessment`. [ODPS assessment fields](https://opendataproducts.org/v4.3RC/#assessment)

For example, the [weather report](https://opendataproducts.org/v4.3RC/semantics-examples/assessment-report.json) records a proposed mapping for `/wind` and a partial search for `/pressure`. A consumer can follow that evidence from the summary coverage score down to a single field. Validate the complete report against the [RC report JSON Schema](https://opendataproducts.org/v4.3RC/schema/assessment-report.json).

Paths in the table start at the report root. `[]` identifies an array entry.

| Attribute | Type | Options | Description |
|---|---|---|---|
| **reportType** | string | `odps-semantic-assessment-report` | Required. Identifies this report profile. |
| **reportVersion** | string | `1.0-draft` | Required. Identifies the report version. |
| **profileSchema** | string | Nonempty URI-reference | Required. Identifies the JSON Schema for the report. |
| **artifact** | object | `reference`, `version` | Required. Identifies the assessed annotation by reference. Its version is optional. |
| **scope** | object | `kind`, `description`, `pathNotation` | Required. Identifies the assessment population, describes it, and states how field paths are written. `kind` accepts `observedSample`, `completeSchema`, or `declaredSet`. |
| **assessment** | object | `method`, `assessedAt` | Required. Records the matching method and assessment time. Both fields are required. |
| **assessment.method** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Required. Records the selected matching method. A mixed run records `mixed` even when one component wins. [Method definitions](#choose-a-matching-method). |
| **assessment.assessedAt** | string | RFC 3339 date-time | Required. Records when the assessment took place. |
| **process** | object | `context`, `phases` | Required. Records inputs and processing steps, including failed searches. Disclose only authorized evidence. |
| **fields** | array of objects | — | Required. Records field paths, searches and mapping decisions. Include one entry per assessed field. |
| **metrics** | object | `candidateCoverage`, `mappingCoverage`, `acceptedCoverage` | Required. Records the shares of fields with candidates, with a mapping, or with an accepted mapping. Each measure provides its method, numerator, denominator and value. [Calculation rules](https://github.com/Open-Data-Product-Initiative/v4.3RC/blob/main/drafts/semantics/methods/field-coverage-v1.md) |
| **confidenceMethod** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `mixed` | Optional. Identifies the method used to score candidate labels. |
| **confidenceNormalization** | string | — | Optional. Describes how labels were normalized before scoring. Supply nonempty text. |
| **scoringThreshold** | integer | 0–100 | Optional. Records the threshold used for automatic selection. |
| **fields[].mapping.confidence** | integer or null | 0–100 or `null` | Optional. Confidence recorded for the selected field-to-concept mapping. |
| **fields[].mapping.selectionMethod** | string | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `llm` | Optional. Identifies how the mapping was selected. |
| **fields[].mapping.selectionScore** | integer | 0–100 | Optional. Score used in that selection. |
| **fields[].candidates[].confidence** | integer or null | 0–100 or `null` | Optional. Confidence recorded for this candidate. |
| **fields[].candidates[].methodScores** | object | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard` | Optional. When supplied, includes all four scores. Each is an integer from 0 to 100 or `null`. |
| **fields[].candidates[].winningMethod** | string or null | `exact`, `normalized-levenshtein`, `jaro-winkler`, `jaccard`, `null` | Optional. Identifies the winning component method when available. |
| **fields[].candidates[].discovery[].labelSimilarity** | integer | 0–100 | Optional. Records label similarity for a particular search result. |
| **fields[].candidates[].scores** | array of objects | — | Optional. Each measurement records its kind, value, scale, method and calibration status. |
| **fields[].candidates[].evidence** | array of objects | — | Optional. Records supporting evidence for this candidate. |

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

In the SDK mapping document, each field’s confidence is stored in `mappings[].confidence`. In the compact field list, it is stored in `[].confidence`. Both accept a score from 0 to 100 or `null` for an unavailable score.

For example, a missing concept IRI or an unknown mapping decision fails the graph check. The shapes also require a typed annotation root so that an empty graph fails. Other RDF vocabularies can define their own shapes. A reviewer still needs evidence to decide whether the concept fits the field. [W3C SHACL](https://www.w3.org/TR/shacl/)
