"""Functions for signing messages on the Ledger device."""

from __future__ import annotations

import binascii
import struct
from typing import Any

from ledgereth.comms import Dongle, dongle_send_data, init_dongle
from ledgereth.constants import DATA_CHUNK_SIZE, DEFAULT_PATH_STRING
from ledgereth.eip712 import build_typed_data_commands, hash_typed_data
from ledgereth.objects import SignedMessage, SignedTypedMessage
from ledgereth.types import Text
from ledgereth.utils import (
    chunks,
    is_bip32_path,
    parse_bip32_path,
)


def decode_signature(retval: bytes | None) -> tuple[int, int, int]:
    """Decode the v, r and s values of a signature returned by the Ledger."""
    if retval is None or len(retval) < 64:
        raise Exception("Invalid response from Ledger")

    return (
        int(retval[0]),
        int(binascii.hexlify(retval[1:33]), 16),
        int(binascii.hexlify(retval[33:65]), 16),
    )


def sign_message(
    message: Text,
    sender_path: str = DEFAULT_PATH_STRING,
    dongle: Dongle | None = None,
) -> SignedMessage:
    """Sign a simple text message.

    The message will be prefixed by the Ethereum app on the Ledger device according to
    `EIP-191`_.

    :param message: (:code:`str|bytes`) - A bit of text to sign
    :param sender_path: (:code:`str`) - HD derivation path for the account to
        sign with.
    :param dongle: (:class:`ledgerblue.Dongle.Dongle`) - The Web3 instance to use
    :return: :class:`ledgereth.objects.SignedMessage`

    .. _`EIP-191`: https://eips.ethereum.org/EIPS/eip-191
    """
    given_dongle = dongle is not None
    dongle = init_dongle(dongle)
    retval = None

    if isinstance(message, str):
        message = message.encode("utf-8")

    # Silence mypy due to type cohersion above
    assert isinstance(message, bytes)

    encoded = struct.pack(">I", len(message))
    encoded += message

    if not is_bip32_path(sender_path):
        raise ValueError("Invalid sender BIP32 path given to sign_transaction")

    path = parse_bip32_path(sender_path)
    payload = (len(path) // 4).to_bytes(1, "big") + path + encoded

    chunk_count = 0
    for chunk in chunks(payload, DATA_CHUNK_SIZE):
        chunk_size = len(chunk)

        if chunk_count == 0:
            retval = dongle_send_data(
                dongle,
                "SIGN_MESSAGE_FIRST_DATA",
                chunk,
                Lc=chunk_size.to_bytes(1, "big"),
            )
        else:
            retval = dongle_send_data(
                dongle,
                "SIGN_MESSAGE_SECONDARY_DATA",
                chunk,
                Lc=chunk_size.to_bytes(1, "big"),
            )
        chunk_count += 1

    signed = SignedMessage(message, *decode_signature(retval))

    # If this func inited the dongle, then close it, otherwise core dump
    if not given_dongle:
        dongle.close()

    return signed


def sign_typed_data_draft(
    domain_hash: Text,
    message_hash: Text,
    sender_path: str = DEFAULT_PATH_STRING,
    dongle: Dongle | None = None,
) -> SignedTypedMessage:
    """Sign `EIP-721`_ typed data.

    .. DANGER::
        EIP-712 is still in DRAFT status and APIs may change, including the
        Ledger app-ethereum implementation.

    :param domain_hash: (:code:`str`) - Hash of the EIP-712 domain
    :param message_hash: (:code:`str`) - Hash of the message
    :param sender_path: (:code:`str`) - HD derivation path for the account to
        sign with. Defaults to first account in the derivation path.
    :param dongle: (:class:`ledgerblue.Dongle.Dongle`) -  The Dongle instance to
        use to communicate with the Ledger device
    :return: :class:`ledgereth.objects.SignedTypedMessage` Signed message object

    For a real example of usage, see how this is used with `eth_account`_ in
    `ledgereth's unit tests`_.

    .. _`EIP-721`: https://eips.ethereum.org/EIPS/eip-712
    .. _`eth_account`: https://eth-account.readthedocs.io/
    .. _`ledgereth's unit tests`: https://github.com/mikeshultz/ledger-eth-lib/blob/2e47e7b9d70136a6dda0229c7bf516ed6bbe850f/tests/test_message_signing.py#L55-L74
    """
    given_dongle = dongle is not None
    dongle = init_dongle(dongle)
    retval = None

    if isinstance(domain_hash, str):
        domain_hash = domain_hash.encode("utf-8")
    if isinstance(message_hash, str):
        message_hash = message_hash.encode("utf-8")

    # Silence mypy due to type cohersion above
    assert isinstance(domain_hash, bytes)
    assert isinstance(message_hash, bytes)

    encoded = domain_hash + message_hash

    if not is_bip32_path(sender_path):
        raise ValueError("Invalid sender BIP32 path given to sign_transaction")

    path = parse_bip32_path(sender_path)
    payload = (len(path) // 4).to_bytes(1, "big") + path + encoded

    retval = dongle_send_data(
        dongle,
        "SIGN_TYPED_DATA",
        payload,
        Lc=len(payload).to_bytes(1, "big"),
    )

    signed = SignedTypedMessage(domain_hash, message_hash, *decode_signature(retval))

    # If this func inited the dongle, then close it, otherwise core dump
    if not given_dongle:
        dongle.close()

    return signed


def sign_typed_data(
    typed_data: dict[str, Any],
    sender_path: str = DEFAULT_PATH_STRING,
    dongle: Dongle | None = None,
) -> SignedTypedMessage:
    """Sign `EIP-712`_ typed data, showing its fields on the Ledger device.

    The device displays every field of the domain and the message for review. The
    Ethereum app only accepts messages without Ledger metadata when its "Raw
    messages" or "Blind signing" setting is enabled.

    :param typed_data: (:code:`dict`) - Typed data with ``types``,
        ``primaryType``, ``domain`` and ``message``, as given to
        ``eth_signTypedData_v4``
    :param sender_path: (:code:`str`) - HD derivation path for the account to
        sign with. Defaults to first account in the derivation path.
    :param dongle: (:class:`ledgerblue.Dongle.Dongle`) -  The Dongle instance to
        use to communicate with the Ledger device
    :return: :class:`ledgereth.objects.SignedTypedMessage` Signed message object

    .. _`EIP-712`: https://eips.ethereum.org/EIPS/eip-712
    """
    if not is_bip32_path(sender_path):
        raise ValueError("Invalid sender BIP32 path given to sign_typed_data")

    commands = build_typed_data_commands(typed_data)
    domain_hash, message_hash = hash_typed_data(typed_data)
    path = parse_bip32_path(sender_path)

    given_dongle = dongle is not None
    dongle = init_dongle(dongle)

    for command_name, data in commands:
        dongle_send_data(dongle, command_name, data)

    retval = dongle_send_data(
        dongle,
        "SIGN_TYPED_DATA_FULL",
        (len(path) // 4).to_bytes(1, "big") + path,
    )
    signed = SignedTypedMessage(domain_hash, message_hash, *decode_signature(retval))

    if not given_dongle:
        dongle.close()

    return signed
