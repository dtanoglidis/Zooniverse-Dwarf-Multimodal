DWARF_CLASS_SCHEMA = {
    "name": "galaxy_classification",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "label": {
                "type": "string",
                "enum": ["Dwarf", "Junk"]
            },
            "score": {
                "type": "number"
            },
            "justification": {
                "type": "string"
            }
        },
        "required": ["label", "score", "justification"],
        "additionalProperties": False
    }
}