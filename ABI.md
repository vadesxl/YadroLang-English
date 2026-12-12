# Native ABI v1

| Symbol | Form |
| --- | --- |
| User function | `yadro_fn_<readable>_<sha256-prefix>` |
| External policy function | `yadro_abi_v1_<readable>_<sha256-prefix>` |
| Process entry wrapper | `main` |

The readable segment is diagnostic. The 16-hex SHA-256 prefix derives from the complete UTF-8 source name.

User-function parameters, local storage and returns preserve inferred LLVM types. Source `i64` uses LLVM `i64`, and `bool` uses LLVM `i1` across typed loads, stores, user calls and user returns. Numeric printing zero-extends `bool` to `i64` for the `printf` argument. The native wrapper calls the source `main()`, prints its numeric result and returns process status `i32 0`.

External policy functions take and return signed `i64` values, represented by `int64_t` in C stubs. A source `bool` argument to a policy API is a type error. Every external name has one signature per module. [Type system](TYPE_SYSTEM.md)

## Windows toolchain

Windows object emission requires a compatible `clang` in `PATH` and passes verified IR with the host target triple. The compiler applies a 30-second emission timeout and requires the AMD64 COFF machine signature `0x8664`. The installed clang must accept the IR emitted by the pinned llvmlite release.

The native smoke test compiles Yadro source, links C fixtures, and checks output on Linux, Windows and macOS. It requires a C compiler and linker, including LLD on Windows. The linked fixtures illustrate the external ABI. A deployment supplies and assesses its own sanitizer and policy runtime implementations.
