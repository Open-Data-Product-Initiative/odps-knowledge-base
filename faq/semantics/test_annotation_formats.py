"""Check the SDK 0.1.5 mapping model in each ODPS 4.3 RC serialization."""
import json
from importlib.resources import files
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker
from open_data_products_semantics.core import serialize_semantics
from pyshacl import validate
from rdflib import Dataset, Graph, Namespace, RDF

FORMATS = {
    "application/json": "json",
    "application/yaml": "yaml",
    "text/turtle": "turtle",
    "application/rdf+xml": "xml",
    "application/ld+json": "json-ld",
    "application/n-triples": "nt",
    "application/trig": "trig",
    "application/n-quads": "nquads",
}
SHAPES = Path(__file__).with_name("sdk-payload-mappings.shacl.ttl")
SEM = Namespace("urn:odp-sdk:semantics:v1:")


@pytest.mark.parametrize("media_type, parser", FORMATS.items())
def test_payload_annotation(media_type, parser):
    model = {
        "format_version": "1.0",
        "kind": "payload_semantic_mappings",
        "scope": "observed_sample_only",
        "path_notation": "JSON Pointer",
        "service": None,
        "generated_at": "2026-12-31T10:00:00Z",
        "confidenceMethod": "exact",
        "mappings": [{
            "structural_path": "/wind",
            "observed_pointer": "/wind",
            "concept_uri": "urn:example:wind",
            "confidence": 100,
            "decision": "proposed",
            "selection": "automatic",
        }],
        "unresolved_paths": [],
    }
    content = serialize_semantics(model, media_type)
    if parser in ("json", "yaml"):
        data = json.loads(content) if parser == "json" else yaml.safe_load(content)
        schema = files("open_data_products_semantics").joinpath("data/semantic-document.schema.json")
        checker = Draft202012Validator(json.loads(schema.read_text()), format_checker=FormatChecker())
        checker.validate(data)
        data["mappings"][0]["decision"] = "unknown"
        assert not checker.is_valid(data)
        return

    if parser in ("trig", "nquads"):
        dataset = Dataset()
        dataset.parse(data=content, format=parser)
        graph = dataset.default_graph
    else:
        graph = Graph().parse(data=content, format=parser)
    shapes = Graph().parse(SHAPES, format="turtle")
    assert validate(graph, shacl_graph=shapes)[0]
    mapping, = graph.subjects(RDF.type, SEM.FieldMapping)
    graph.remove((mapping, SEM.concept, None))
    assert not validate(graph, shacl_graph=shapes)[0]


def test_empty_graph_fails():
    shapes = Graph().parse(SHAPES, format="turtle")
    assert not validate(Graph(), shacl_graph=shapes)[0]
