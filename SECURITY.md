# Security policy

| Version | Security maintenance |
| --- | --- |
| Current `main` | Report issues reproducible on the development branch |
| Published `v2.1.0` and earlier tags | Historical release snapshots |

Include the version, checkout SHA, impact and a minimal reproduction when you have a private channel.

## Reporting a vulnerability

GitHub Private Vulnerability Reporting is currently disabled for this repository. When a **Report a vulnerability** button is available, use it to open a private report. [GitHub Security Advisories](https://github.com/vadesxl/YadroLang-English/security/advisories)

Use the repository's public issue tracker to request a private reporting channel from the maintainers if the button is unavailable. Keep the initial request generic and omit affected paths, reproduction details, credentials and sensitive input. The repository has no published security email address. [Repository issues](https://github.com/vadesxl/YadroLang-English/issues)

## Analysis scope

The compiler enforces capability and data-flow rules over YadroLang source. The MCP scanner checks declared tool graph metadata. The rules depend on the supplied policy, the modeled flows and the behavior of external implementations. Runtime enforcement, malicious toolchains, microarchitectural side channels and complete dynamic overflow detection are outside the analysis scope. [Threat model](THREAT_MODEL.md)
