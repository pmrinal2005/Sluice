from typing import Any


def verify(output: Any, schema: dict[str, Any], context: dict[str, Any]) -> bool:
    types: dict[str, Any] = {
        "object": dict,
        "array": list,
        "integer": int,
        "number": (int, float),
        "string": str,
        "boolean": bool,
        "null": type(None),
    }
    t = schema.get("type")
    props = schema.get("properties", {})
    if t and (
        t not in types
        or not isinstance(output, types[t])
        or (isinstance(output, bool) and t != "boolean")
    ):
        return False
    if type(output) in (int, float) and not schema.get(
        "minimum", float("-inf")
    ) <= output <= schema.get("maximum", float("inf")):
        return False
    if "const" in schema and output != schema["const"]:
        return False
    if "enum" in schema and output not in schema["enum"]:
        return False
    if isinstance(output, dict):
        return (
            all(k in output for k in schema.get("required", []))
            and all(
                (k in props or schema.get("additionalProperties", True))
                and verify(v, props.get(k, {}), {})
                for k, v in output.items()
            )
            and all(output.get(k) == v for k, v in context.get("expected", {}).items())
        )
    if isinstance(output, list):
        return bool(
            schema.get("minItems", 0) <= len(output) <= schema.get("maxItems", 262144)
            and all(verify(v, schema.get("items", {}), {}) for v in output)
        )
    if isinstance(output, str):
        return bool(
            len(output) >= schema.get("minLength", 0)
            and len(output) <= schema.get("maxLength", 262144)
        )
    return output is not None or t == "null"
