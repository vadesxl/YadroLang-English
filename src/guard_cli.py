"""Command-line interface for the Yadro source compiler and MCP graph scanner."""

import argparse
import json
import re
import sys
from pathlib import Path

from src import main as compiler
from src import mcp_guard_v2
from src.ethics import EthicalAnalyzer, EthicalError
from src.ethics_v21 import ALL_LABELS, DEFAULT_POLICY, Policy
from src.lexer import KEYWORDS, LexerError
from src.syntax import ParserError
from src.typesys import TypeCheckError
from src.version import VERSION

EXIT_OK, EXIT_POLICY, EXIT_SOURCE, EXIT_INTERNAL = 0, 2, 3, 4


class PolicyError(ValueError):
    pass


def load_policy(path):
    text = Path(path).read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as error:
        raise PolicyError(f"invalid policy JSON: {error}") from error
    if not isinstance(data, dict):
        raise PolicyError("policy root must be an object")
    unknown = data.keys() - {"version", "sources", "sinks", "sanitizers"}
    if unknown:
        raise PolicyError(f"unknown policy fields: {sorted(unknown)}")
    if data.get("version") != "1.0":
        raise PolicyError("policy.version must be '1.0'")

    reserved = set(DEFAULT_POLICY.arity) | KEYWORDS.keys() | {"main", "printf"}
    for field in ("sources", "sinks", "sanitizers"):
        entries = data.get(field, {})
        if not isinstance(entries, dict):
            raise PolicyError(f"policy.{field} must be an object")
        for name in entries:
            if (
                name in reserved
                or name.startswith("yadro_")
                or not all(part.isidentifier() for part in name.split("."))
            ):
                raise PolicyError(f"invalid or colliding {field} symbol: {name!r}")
            reserved.add(name)

    sources = data.get("sources", {})
    for name, label in sources.items():
        if not isinstance(label, str) or label not in ALL_LABELS:
            raise PolicyError(f"invalid source label for {name!r}")
    sinks = data.get("sinks", {})
    for name, capability in sinks.items():
        if not isinstance(capability, str) or not capability.strip():
            raise PolicyError(f"invalid sink capability for {name!r}")
    sanitizers = data.get("sanitizers", {})
    compliance = {
        label: set(names) for label, names in DEFAULT_POLICY.compliance.items()
    }
    for name, labels in sanitizers.items():
        if not isinstance(labels, list) or not all(
            isinstance(label, str) and label in ALL_LABELS for label in labels
        ):
            raise PolicyError(f"invalid sanitizer labels for {name!r}")
        for label in labels:
            compliance[label].add(name)
    return Policy(
        {**DEFAULT_POLICY.sources, **sources},
        {**DEFAULT_POLICY.sinks, **sinks},
        DEFAULT_POLICY.sanitizers | sanitizers.keys(),
        compliance,
    )


def diagnostic(error, path):
    message = str(error)
    location = re.search(r"\b(?:line|on) (\d+)\b", message)
    return {
        "tool": "yadro-guard",
        "version": VERSION,
        "path": str(Path(path).resolve()),
        "code": getattr(error, "code", "YADRO-SOURCE"),
        "line": int(location.group(1)) if location else 1,
        "message": message,
    }


def sarif(item=None):
    rules, results = [], []
    if item is not None:
        rules.append({"id": item["code"], "name": item["code"]})
        results.append(
            {
                "ruleId": item["code"],
                "level": "error",
                "message": {"text": item["message"]},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": Path(item["path"]).as_uri()},
                            "region": {"startLine": item["line"]},
                        }
                    }
                ],
            }
        )
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Yadro Guard",
                        "version": VERSION,
                        "rules": rules,
                    }
                },
                "results": results,
            }
        ],
    }


def emit(value, output_format, stream):
    if output_format == "sarif":
        value = sarif(value if "message" in value else None)
    if output_format in ("json", "sarif"):
        print(json.dumps(value, ensure_ascii=False, indent=2), file=stream)
    elif "message" in value:
        print(f"{value['path']}:{value['line']}: {value['message']}", file=stream)
    else:
        print(value, file=stream)


def execute(args, stdout):
    policy = load_policy(args.policy) if args.policy else DEFAULT_POLICY
    path = Path(args.source)
    source = path.read_text(encoding="utf-8")
    if args.command == "audit":
        analyzer = EthicalAnalyzer(policy)
        analyzer.check(compiler.checked_program(source, policy))
        if args.format == "text":
            print(analyzer.generate_audit_report(), file=stdout)
        else:
            emit(
                {
                    "status": "ok",
                    "findings": [vars(entry) for entry in analyzer.audit_trail],
                },
                args.format,
                stdout,
            )
        return
    ir = compiler.compile(source, policy=policy)
    if args.command == "scan":
        emit(
            {"status": "ok", "path": str(path.resolve()), "version": VERSION},
            args.format,
            stdout,
        )
    elif args.ir:
        print(ir, file=stdout)
    else:
        compiler.build_native(ir, args.output)


def parser():
    root = argparse.ArgumentParser(prog="yadro-guard")
    root.add_argument("--version", action="store_true")
    commands = root.add_subparsers(dest="command")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("source")
    common.add_argument("--policy")
    common.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    commands.add_parser("scan", parents=[common])
    compile_parser = commands.add_parser("compile", parents=[common])
    compile_parser.add_argument("-o", "--output", default="kernel.o")
    compile_parser.add_argument("--ir", action="store_true")
    commands.add_parser("audit", parents=[common])
    policy = commands.add_parser("policy")
    policy.add_subparsers(dest="policy_command", required=True).add_parser(
        "check"
    ).add_argument("path")
    commands.add_parser("mcp", help="scan an MCP tool graph")
    version = commands.add_parser("version")
    version.add_argument(
        "--verbose",
        action="store_true",
        help="show compiler and native toolchain versions",
    )
    return root


def run(argv=None, stdout=None, stderr=None):
    args = list(sys.argv[1:] if argv is None else argv)
    stdout = sys.stdout if stdout is None else stdout
    stderr = sys.stderr if stderr is None else stderr
    if args and args[0] == "mcp":
        return mcp_guard_v2.run(args[1:], stdout, stderr)
    root = parser()
    options = root.parse_args(args)
    if options.version or options.command == "version":
        print(VERSION, file=stdout)
        if getattr(options, "verbose", False):
            import platform
            import shutil
            from importlib.metadata import version

            from llvmlite import binding

            print(
                f"Python {platform.python_version()}, llvmlite {version('llvmlite')}, LLVM {binding.llvm_version_info}",
                file=stdout,
            )
            stamp = Path(__file__).with_name("revision.txt")
            revision = (
                stamp.read_text(encoding="ascii").strip()
                if stamp.is_file()
                else "unrecorded (local build)"
            )
            print(f"Source revision {revision}", file=stdout)
            print(f"Target {binding.get_default_triple()}", file=stdout)
            print(f"clang {shutil.which('clang') or 'unavailable'}", file=stdout)
        return EXIT_OK
    if options.command is None:
        root.print_help(stderr)
        return EXIT_SOURCE
    if options.command == "policy":
        try:
            load_policy(options.path)
        except (OSError, UnicodeError, json.JSONDecodeError, PolicyError) as error:
            print(f"invalid policy: {error}", file=stderr)
            return EXIT_SOURCE
        print(f"valid policy: {options.path}", file=stdout)
        return EXIT_OK
    try:
        execute(options, stdout)
    except BrokenPipeError:
        return EXIT_OK
    except EthicalError as error:
        emit(diagnostic(error, options.source), options.format, stderr)
        return EXIT_POLICY
    except (
        OSError,
        UnicodeError,
        json.JSONDecodeError,
        PolicyError,
        compiler.EntryPointError,
        compiler.SemanticError,
        ParserError,
        LexerError,
        TypeCheckError,
    ) as error:
        emit(diagnostic(error, options.source), options.format, stderr)
        return EXIT_SOURCE
    except Exception as error:  # noqa: BLE001 - preserve the documented internal-error exit code
        emit(diagnostic(error, options.source), options.format, stderr)
        return EXIT_INTERNAL
    return EXIT_OK


def main():
    raise SystemExit(run())


if __name__ == "__main__":
    main()
