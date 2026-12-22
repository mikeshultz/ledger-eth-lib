"""Various useful fixtures."""

# A large string
large_message = """
Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""  # noqa: E501

# EIP-712 typed data for signing.  Shamelessly stolen from eth_account test
# fixtures.
eip712_dict = {
    "types": {
        "EIP712Domain": [
            {"name": "name", "type": "string"},
            {"name": "version", "type": "string"},
            {"name": "chainId", "type": "uint256"},
            {"name": "verifyingContract", "type": "address"},
        ],
        "Person": [
            {"name": "name", "type": "string"},
            {"name": "wallet", "type": "address"},
        ],
        "Mail": [
            {"name": "from", "type": "Person"},
            {"name": "to", "type": "Person"},
            {"name": "cc", "type": "Person[]"},
            {"name": "contents", "type": "string"},
        ],
    },
    "primaryType": "Mail",
    "domain": {
        "name": "Ether Mail",
        "version": "1",
        "chainId": 1,
        "verifyingContract": "0xCcCCccccCCCCcCCCCCCcCcCccCcCCCcCcccccccC",
    },
    "message": {
        "from": {"name": "Cow", "wallet": "0xCD2a3d9F938E13CD947Ec05AbC7FE734Df8DD826"},
        "to": {"name": "Bob", "wallet": "0xbBbBBBBbbBBBbbbBbbBbbbbBBbBbbbbBbBbbBBbB"},
        "cc": [
            {"name": "Alice", "wallet": "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
            {"name": "Dot", "wallet": "0xdddddddddddddddddddddddddddddddddddddddd"},
        ],
        "contents": "Hello, Bob!",
    },
}

# EIP-712 typed data with nested structs, arrays and a multi-APDU string
eip712_nested_dict = {
    "types": {
        "EIP712Domain": [
            {"name": "name", "type": "string"},
            {"name": "version", "type": "string"},
            {"name": "chainId", "type": "uint256"},
            {"name": "verifyingContract", "type": "address"},
        ],
        "Asset": [
            {"name": "token", "type": "address"},
            {"name": "amount", "type": "uint256"},
            {"name": "delta", "type": "int64"},
        ],
        "Leg": [
            {"name": "label", "type": "string"},
            {"name": "assets", "type": "Asset[]"},
        ],
        "Order": [
            {"name": "maker", "type": "address"},
            {"name": "legs", "type": "Leg[]"},
            {"name": "ids", "type": "uint16[]"},
            {"name": "grid", "type": "uint8[2][]"},
            {"name": "salt", "type": "bytes32"},
            {"name": "data", "type": "bytes"},
            {"name": "active", "type": "bool"},
            {"name": "memo", "type": "string"},
        ],
    },
    "primaryType": "Order",
    "domain": {
        "name": "Clear Sign",
        "version": "2",
        "chainId": 1,
        "verifyingContract": "0xCcCCccccCCCCcCCCCCCcCcCccCcCCCcCcccccccC",
    },
    "message": {
        "maker": "0xDad77910DbDFdE764fC21FCD4E74D71bBACA6D8D",
        "legs": [
            {
                "label": "first",
                "assets": [
                    {
                        "token": "0xaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                        "amount": 10**18,
                        "delta": -5,
                    },
                    {
                        "token": "0xbBbBBBBbbBBBbbbBbbBbbbbBBbBbbbbBbBbbBBbB",
                        "amount": "0x0",
                        "delta": 7,
                    },
                ],
            },
            {"label": "second", "assets": []},
        ],
        "ids": [1, 256, 65_535],
        "grid": [[1, 2], [3, 255]],
        "salt": "0x1234",
        "data": "0xdeadbeef",
        "active": True,
        "memo": "Lorem ipsum dolor sit amet, " * 12,
    },
}

# APDUs that LedgerHQ's app-ethereum client sends for eip712_nested_dict
eip712_nested_apdus = [
    "e01a00000c454950373132446f6d61696e",
    "e01a00ff0605046e616d65",
    "e01a00ff09050776657273696f6e",
    "e01a00ff0a422007636861696e4964",
    "e01a00ff130311766572696679696e67436f6e7472616374",
    "e01a0000054173736574",
    "e01a00ff070305746f6b656e",
    "e01a00ff09422006616d6f756e74",
    "e01a00ff0841080564656c7461",
    "e01a0000034c6567",
    "e01a00ff0705056c6162656c",
    "e01a00ff1080054173736574010006617373657473",
    "e01a0000054f72646572",
    "e01a00ff0703056d616b6572",
    "e01a00ff0c80034c65670100046c656773",
    "e01a00ff08c202010003696473",
    "e01a00ff0bc201020102000467726964",
    "e01a00ff0746200473616c74",
    "e01a00ff06070464617461",
    "e01a00ff080406616374697665",
    "e01a00ff0605046d656d6f",
    "e01c00000c454950373132446f6d61696e",
    "e01c00ff0c000a436c656172205369676e",
    "e01c00ff03000132",
    "e01c00ff03000101",
    "e01c00ff160014cccccccccccccccccccccccccccccccccccccccc",
    "e01c0000054f72646572",
    "e01c00ff160014dad77910dbdfde764fc21fcd4e74d71bbaca6d8d",
    "e01c000f0102",
    "e01c00ff0700056669727374",
    "e01c000f0102",
    "e01c00ff160014aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "e01c00ff0a00080de0b6b3a7640000",
    "e01c00ff0a0008fffffffffffffffb",
    "e01c00ff160014bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "e01c00ff03000100",
    "e01c00ff03000107",
    "e01c00ff0800067365636f6e64",
    "e01c000f0100",
    "e01c000f0103",
    "e01c00ff03000101",
    "e01c00ff0400020100",
    "e01c00ff040002ffff",
    "e01c000f0102",
    "e01c000f0102",
    "e01c00ff03000101",
    "e01c00ff03000102",
    "e01c000f0102",
    "e01c00ff03000103",
    "e01c00ff030001ff",
    (
        "e01c00ff22002012340000000000000000000000000000000000000000000000000000000000"
        "00"
    ),
    "e01c00ff060004deadbeef",
    "e01c00ff03000101",
    (
        "e01c01ffff01504c6f72656d20697073756d20646f6c6f722073697420616d65742c204c6f72"
        "656d20697073756d20646f6c6f722073697420616d65742c204c6f72656d20697073756d2064"
        "6f6c6f722073697420616d65742c204c6f72656d20697073756d20646f6c6f72207369742061"
        "6d65742c204c6f72656d20697073756d20646f6c6f722073697420616d65742c204c6f72656d"
        "20697073756d20646f6c6f722073697420616d65742c204c6f72656d20697073756d20646f6c"
        "6f722073697420616d65742c204c6f72656d20697073756d20646f6c6f722073697420616d65"
        "742c204c6f72656d20697073756d20646f6c6f722073697420616d65742c204c"
    ),
    (
        "e01c00ff536f72656d20697073756d20646f6c6f722073697420616d65742c204c6f72656d20"
        "697073756d20646f6c6f722073697420616d65742c204c6f72656d20697073756d20646f6c6f"
        "722073697420616d65742c20"
    ),
    "e00c000115058000002c8000003c800000000000000000000000",
]
