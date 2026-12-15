# Security policy

| Version | Security maintenance |
| --- | --- |
| Current `main` | Report issues reproducible on the development branch |
| Published `v2.1.0` and earlier tags | Historical release snapshots |

Include the version, checkout SHA, impact and a minimal reproduction when you have a private channel.

## Reporting a vulnerability

GitHub Private Vulnerability Reporting is enabled for this repository. Use the **Report a vulnerability** button under GitHub Security Advisories to open a private report. [GitHub Security Advisories](https://github.com/vadesxl/YadroLang-English/security/advisories)

If the private reporting form is unavailable for any reason, open a generic request in the repository issue tracker asking maintainers for a private contact channel without posting affected paths, reproduction steps, credentials, or sensitive inputs. [Repository issues](https://github.com/vadesxl/YadroLang-English/issues)

## Analysis scope

The compiler enforces capability and data-flow rules over YadroLang source. The MCP scanner checks declared tool graph metadata. The rules depend on the supplied policy, the modeled flows and the behavior of external implementations. Runtime enforcement, malicious toolchains, microarchitectural side channels and complete dynamic overflow detection are outside the analysis scope. [Threat model](THREAT_MODEL.md)
