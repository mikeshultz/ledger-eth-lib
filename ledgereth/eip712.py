"""EIP-712 typed data encoding for the Ledger Ethereum app and for hashing."""

from __future__ import annotations

import re
from typing import Any

from eth_utils.crypto import keccak

from ledgereth.constants import DATA_CHUNK_SIZE

DOMAIN_TYPE_NAME = "EIP712Domain"
ARRAY_PATTERN = re.compile(r"^(.*)\[(\d*)\]$")
SIZED_TYPE_PATTERN = re.compile(r"^(int|uint|bytes)(\d+)$")
FIELD_TYPE_IDS = {
    "struct": 0,
    "int": 1,
    "uint": 2,
    "address": 3,
    "bool": 4,
    "string": 5,
    "fixed_bytes": 6,
    "bytes": 7,
}
ARRAY_FLAG = 0x80
SIZE_FLAG = 0x40
FIELD_LENGTH_SIZE = 2

Command = tuple[str, bytes]


def split_array_levels(type_name: str) -> tuple[str, list[int | None]]:
    """Split a type into its element type and its array sizes, in declaration order."""
    levels: list[int | None] = []
    match = ARRAY_PATTERN.match(type_name)
    while match:
        type_name = match.group(1)
        levels.insert(0, int(match.group(2)) if match.group(2) else None)
        match = ARRAY_PATTERN.match(type_name)

    return type_name, levels


def classify_type(type_name: str, types: dict[str, Any]) -> tuple[str, int | None]:
    """Get the field kind and byte size of an element type."""
    if type_name in types:
        return "struct", None

    sized = SIZED_TYPE_PATTERN.match(type_name)
    if sized:
        kind, width = sized.group(1), int(sized.group(2))
        if kind == "bytes":
            if not 1 <= width <= 32:
                raise ValueError(f"Invalid type {type_name}")

            return "fixed_bytes", width

        if not (8 <= width <= 256 and width % 8 == 0):
            raise ValueError(f"Invalid type {type_name}")

        return kind, width // 8

    if type_name in ("address", "bool", "string", "bytes"):
        return type_name, None

    raise ValueError(f"Unknown type {type_name}")


def encode_field_definition(
    field_name: str, type_name: str, types: dict[str, Any]
) -> bytes:
    """Encode a struct field definition for the device."""
    element_type, levels = split_array_levels(type_name)
    kind, size = classify_type(element_type, types)

    type_desc = FIELD_TYPE_IDS[kind]
    if levels:
        type_desc |= ARRAY_FLAG
    if size is not None:
        type_desc |= SIZE_FLAG

    encoded = bytes([type_desc])
    if kind == "struct":
        encoded += encode_short_ascii(element_type)
    if size is not None:
        encoded += bytes([size])
    if levels:
        encoded += bytes([len(levels)])
        for level in levels:
            encoded += b"\x00" if level is None else bytes([1, level])

    return encoded + encode_short_ascii(field_name)


def encode_short_ascii(text: str) -> bytes:
    """Encode an ASCII string prefixed by its one byte length."""
    encoded = text.encode("ascii")
    if len(encoded) > 0xFF:
        raise ValueError(f"Name too long: {text}")

    return bytes([len(encoded)]) + encoded


def coerce_int(value: int | str) -> int:
    """Coerce an int or a decimal or 0x hex string into an int."""
    return int(value, 0) if isinstance(value, str) else int(value)


def coerce_bytes(value: bytes | str) -> bytes:
    """Coerce bytes or a 0x hex string into bytes."""
    if isinstance(value, bytes):
        return value

    if not value.startswith("0x"):
        raise ValueError(f"Missing 0x prefix: {value}")

    digits = value[2:]
    return bytes.fromhex(digits.rjust(len(digits) + len(digits) % 2, "0"))


def encode_integer_word(value: int | str, size: int, signed: bool) -> bytes:
    """Encode an integer of a size byte type as a 32 byte two's complement word."""
    number = coerce_int(value)
    bits = size * 8
    low, high = (-(1 << (bits - 1)), 1 << (bits - 1)) if signed else (0, 1 << bits)
    if not low <= number < high:
        raise ValueError(f"Value {value} out of range for {bits} bits")

    return (number % (1 << 256)).to_bytes(32, "big")


def encode_atomic_value(kind: str, size: int | None, value: Any) -> bytes:
    """Encode a non-struct value as the device expects it."""
    if kind in ("int", "uint"):
        assert size is not None
        encoded = encode_integer_word(value, size, signed=kind == "int")
        return encoded[-size:].lstrip(b"\x00") or b"\x00"

    if kind == "bool":
        return b"\x01" if value else b"\x00"

    if kind == "string":
        return value.encode("utf-8")

    encoded = coerce_bytes(value)
    if kind == "address" and len(encoded) != 20:
        raise ValueError(f"Invalid address {value}")

    if kind == "fixed_bytes":
        assert size is not None
        if len(encoded) > size:
            raise ValueError(f"Value {value} longer than bytes{size}")

        return encoded.ljust(size, b"\x00")

    return encoded


def build_value_commands(
    type_name: str, value: Any, types: dict[str, Any]
) -> list[Command]:
    """Build the commands that send one field value to the device."""
    element_type, levels = split_array_levels(type_name)
    if levels:
        if len(value) > 0xFF:
            raise ValueError("Arrays are limited to 255 elements")

        if levels[-1] is not None and len(value) != levels[-1]:
            raise ValueError(f"Expected {levels[-1]} elements for {type_name}")

        inner_type = type_name[: type_name.rindex("[")]
        commands: list[Command] = [("EIP712_STRUCT_IMPL_ARRAY", bytes([len(value)]))]
        for item in value:
            commands += build_value_commands(inner_type, item, types)

        return commands

    kind, size = classify_type(element_type, types)
    if kind == "struct":
        return build_struct_commands(element_type, value, types)

    encoded = encode_atomic_value(kind, size, value)
    payload = len(encoded).to_bytes(FIELD_LENGTH_SIZE, "big") + encoded
    chunk_starts = range(0, len(payload), DATA_CHUNK_SIZE)
    return [
        (
            "EIP712_STRUCT_IMPL_FIELD"
            if start + DATA_CHUNK_SIZE >= len(payload)
            else "EIP712_STRUCT_IMPL_FIELD_PARTIAL",
            payload[start : start + DATA_CHUNK_SIZE],
        )
        for start in chunk_starts
    ]


def build_struct_commands(
    struct_name: str, value: dict[str, Any], types: dict[str, Any]
) -> list[Command]:
    """Build the commands that send every field value of a struct."""
    commands: list[Command] = []
    for field in types[struct_name]:
        commands += build_value_commands(field["type"], value[field["name"]], types)

    return commands


def build_typed_data_commands(typed_data: dict[str, Any]) -> list[Command]:
    """Build the struct definition and implementation commands for typed data."""
    types = typed_data["types"]
    commands: list[Command] = []
    for struct_name, fields in types.items():
        commands.append(("EIP712_STRUCT_DEF_NAME", struct_name.encode("ascii")))
        commands += [
            (
                "EIP712_STRUCT_DEF_FIELD",
                encode_field_definition(field["name"], field["type"], types),
            )
            for field in fields
        ]

    for root_name, root_value in (
        (DOMAIN_TYPE_NAME, typed_data["domain"]),
        (typed_data["primaryType"], typed_data["message"]),
    ):
        commands.append(("EIP712_STRUCT_IMPL_ROOT", root_name.encode("ascii")))
        commands += build_struct_commands(root_name, root_value, types)

    return commands


def collect_dependencies(
    struct_name: str, types: dict[str, Any], found: set[str]
) -> set[str]:
    """Collect a struct and every struct it references."""
    if struct_name in found or struct_name not in types:
        return found

    found.add(struct_name)
    for field in types[struct_name]:
        collect_dependencies(split_array_levels(field["type"])[0], types, found)

    return found


def encode_type(struct_name: str, types: dict[str, Any]) -> bytes:
    """Encode a struct type as EIP-712 defines it."""
    dependencies = collect_dependencies(struct_name, types, set()) - {struct_name}
    return "".join(
        name
        + "("
        + ",".join(f"{field['type']} {field['name']}" for field in types[name])
        + ")"
        for name in [struct_name, *sorted(dependencies)]
    ).encode("utf-8")


def encode_hashed_value(type_name: str, value: Any, types: dict[str, Any]) -> bytes:
    """Encode one field value as a 32 byte word for hashing."""
    element_type, levels = split_array_levels(type_name)
    if levels:
        inner_type = type_name[: type_name.rindex("[")]
        return keccak(
            b"".join(encode_hashed_value(inner_type, item, types) for item in value)
        )

    kind, size = classify_type(element_type, types)
    if kind == "struct":
        return hash_struct(element_type, value, types)

    if kind in ("int", "uint"):
        assert size is not None
        return encode_integer_word(value, size, signed=kind == "int")

    encoded = encode_atomic_value(kind, size, value)
    if kind in ("string", "bytes"):
        return keccak(encoded)

    if kind == "fixed_bytes":
        return encoded.ljust(32, b"\x00")

    return encoded.rjust(32, b"\x00")


def hash_struct(
    struct_name: str, value: dict[str, Any], types: dict[str, Any]
) -> bytes:
    """Hash a struct value as EIP-712 defines it."""
    encoded = keccak(encode_type(struct_name, types))
    for field in types[struct_name]:
        encoded += encode_hashed_value(field["type"], value[field["name"]], types)

    return keccak(encoded)


def hash_typed_data(typed_data: dict[str, Any]) -> tuple[bytes, bytes]:
    """Hash the domain and the message of typed data."""
    types = typed_data["types"]
    return (
        hash_struct(DOMAIN_TYPE_NAME, typed_data["domain"], types),
        hash_struct(typed_data["primaryType"], typed_data["message"], types),
    )
