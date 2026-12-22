# Security Policy

## Supported Versions

The project is pre-release. Security fixes go to `main`.

| Version | Supported          |
| ------- | ------------------ |
| main    | :white_check_mark: |

## Reporting a Vulnerability

We take the security of our software seriously. If you discover a security vulnerability, please follow these steps:

### 1. Do Not Disclose Publicly

Please **do not** create a public GitHub issue for security vulnerabilities. This could put all users at risk.

### 2. Report Privately

Send your vulnerability report to **security@ainvirion.com** with the following information:

- Description of the vulnerability
- Steps to reproduce the issue
- Potential impact
- Suggested fix (if any)
- Your contact information

### 3. Response Timeline

- **Initial Response**: Within 48 hours of your report
- **Status Update**: Within 7 days with either a fix timeline or request for more information
- **Resolution**: We aim to patch critical vulnerabilities within 30 days

### 4. Disclosure Policy

- We will work with you to understand and resolve the issue
- Once fixed, we will coordinate disclosure timing with you
- You will be credited in our security advisory (unless you prefer to remain anonymous)

## Security Best Practices

When using this project, please follow these security best practices:

1. **Keep Dependencies Updated**: Regularly update dependencies
2. **Use Environment Variables**: Never commit secrets, API keys, or credentials to the repository
3. **Review Code**: Review any code changes before deployment
4. **Enable Security Features**: Use security headers, HTTPS, and other built-in security features

## Known Security Considerations

This repository builds a container image. What it ships is the official `postgres` image plus the
pgvector extension, so nearly every advisory against it is an advisory against Debian or against
Postgres, not against code written here.

`security/image-baseline.json` lists the critical advisories we currently accept and the reason for
each, and `scripts/check_criticals.py` fails the build on any critical that is not on that list. As
of the last update there are four, and none has a fix available to us: three have no published
Debian fix for any suite, and the fourth is the Go standard library compiled into `gosu`.

So a report that this image carries a known CVE is probably already on that list with its reason. A
report that it carries one which is **not** on that list, or that one on the list now has a fix
published, is useful and we want it.

The image runs Postgres as the `postgres` user and expects to sit on a private network. It is not
hardened for direct exposure to the internet, and `POSTGRES_PASSWORD` is whatever the deployment
sets.

## Security Updates

Security updates will be released as patch versions (e.g., 1.0.1) and announced via:

- GitHub Security Advisories
- Release notes
- Our security mailing list (subscribe at security@ainvirion.com)

## Bug Bounty Program

We do not currently have a bug bounty program.

## Contact

For security-related questions or concerns:

- **Email**: security@ainvirion.com

---

Thank you for helping keep AInvirion and our users safe!
