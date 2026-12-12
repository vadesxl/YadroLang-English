# Policy specification v1.0

A source policy is a UTF-8 JSON object. It requires `version` set to the string `"1.0"` and accepts the following optional objects. Omitted objects are empty.

| Field | Meaning |
| --- | --- |
| `sources` | Maps a zero-argument external symbol to one built-in sensitivity label |
| `sinks` | Maps an external symbol accepting one `i64` to a nonblank capability string |
| `sanitizers` | Maps an external symbol accepting one `i64` to the array of labels it may declassify |

The built-in labels are `PII`, `Financial`, `Health`, `Credentials` and `Location`. Names use identifier segments separated by dots. Unknown fields, invalid shapes or labels, reserved symbols and symbol collisions are rejected.

Custom entries extend the defaults for a single invocation. External code supplies the runtime behavior described by the policy. [Example policy](policies/example.json) · [Native ABI](ABI.md)
