# Contributing to oaf-postgres

Thank you for your interest in contributing to oaf-postgres, part of OpenAgenticFramework! We welcome contributions from the community.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [How to Contribute](#how-to-contribute)
- [Development Workflow](#development-workflow)
- [Coding Standards](#coding-standards)
- [Commit Guidelines](#commit-guidelines)
- [Pull Request Process](#pull-request-process)
- [Contributor License Agreement](#contributor-license-agreement)

## Code of Conduct

By participating in this project, you agree to maintain a respectful and inclusive environment. We expect all contributors to:

- Be respectful and constructive
- Welcome newcomers and help them get started
- Focus on what is best for the community
- Show empathy towards other community members

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/<your-username>/oaf-postgres.git
   cd oaf-postgres
   ```
3. **Add upstream remote**:
   ```bash
   git remote add upstream https://github.com/OpenAgenticFramework/oaf-postgres.git
   ```
4. **Check you can build it**: see [Commands](#commands) below. Docker is the only requirement.
5. **Create a branch** for your work:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## How to Contribute

### Reporting Bugs

Before creating a bug report:
- Check the [existing issues](https://github.com/OpenAgenticFramework/oaf-postgres/issues) to avoid duplicates
- Collect information about the bug (version, OS, error messages, etc.)

When filing a bug report, include:
- Clear title and description
- Steps to reproduce
- Expected vs actual behavior
- Screenshots (if applicable)
- Environment details

### Suggesting Enhancements

Enhancement suggestions are welcome! Please:
- Check existing issues and discussions first
- Provide a clear use case
- Explain why this enhancement would be useful
- Consider backward compatibility

### Code Contributions

We welcome code contributions for:
- Bug fixes
- New features
- Performance improvements
- Documentation improvements
- Test coverage

## Development Workflow

1. **Sync with upstream**:
   ```bash
   git fetch upstream
   git checkout main
   git merge upstream/main
   ```

2. **Create a feature branch**:
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make your changes** following our coding standards

4. **Write tests** for new functionality

5. **Run tests and the linter** to ensure nothing breaks: see [Commands](#commands).


7. **Commit your changes** following commit guidelines

8. **Push to your fork**:
   ```bash
   git push origin feature/your-feature-name
   ```

9. **Open a Pull Request** on GitHub

### Commands

Run these from the repository root. CI runs the same ones, through
`scripts/build_and_prove.sh`.

Docker is required. Everything else is in the base image.

| What | Command |
|---|---|
| Build | `docker build -t oaf-postgres:local images/postgres` |
| Self-test the built image | `PGVECTOR_VERSION_EXPECTED=0.8.1 PG_MAJOR_EXPECTED=16 GLIBC_EXPECTED=2.36 ./scripts/self_test.sh oaf-postgres:local` |
| Tests for the advisory check | `python3 -I -m unittest discover -s tests -q` |
| Build, self-test and scan, as CI does | `TRIVY=<the pinned ref from .github/workflows/image.yml> ./scripts/build_and_prove.sh oaf-postgres:local` |

There is no linter and no type checker here: the repository is a Dockerfile, two shell scripts and
one Python script with its tests.

**Changing the base image, the Postgres major version or the glibc version is not a version bump.**
Existing installations hold a `pgdata` volume, and a glibc change means their collation-dependent
indexes need `REINDEX`. The self-test asserts all three, so such a change fails the build until the
expectations are changed with it. Change them in the same commit and put the migration in the pull
request.

**Changing `security/image-baseline.json` needs a reason per entry.** The check refuses an accepted
advisory with no reason given, because an acceptance nobody can re-evaluate becomes permanent. Say
in the pull request whether the base regressed or the change raises what we ship.

## Coding Standards

### General Guidelines

- Write clear, readable, and maintainable code
- Follow existing code style and patterns
- Add comments for complex logic
- Keep functions small and focused
- Avoid code duplication

### Language-Specific Standards

- The Dockerfile is Docker; the scripts are POSIX shell run under `bash -euo pipefail`; the
  advisory check is Python 3 with no third-party dependencies, so it runs under `python3 -I`.
- There is no application code here. The Dockerfile is the design: keep the toolchain install,
  use and purge in one layer, and keep every version assertion in `scripts/self_test.sh`.

### Testing

- Write unit tests for new functionality
- Maintain or improve test coverage
- Ensure all tests pass before submitting PR
- Include integration tests where appropriate

## Commit Guidelines

We follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

- **feat**: New feature
- **fix**: Bug fix
- **docs**: Documentation changes
- **style**: Code style changes (formatting, missing semicolons, etc.)
- **refactor**: Code refactoring
- **perf**: Performance improvements
- **test**: Adding or updating tests
- **chore**: Maintenance tasks

### Examples

```
feat(auth): add OAuth2 authentication

Implement OAuth2 authentication flow using the authorization code grant.
Includes token refresh and revocation.

Closes #123
```

```
fix(api): handle null response in user endpoint

Add null check to prevent crash when API returns empty response.

Fixes #456
```

## Pull Request Process

1. **Update documentation** if needed
2. **Add tests** for new functionality
3. **Ensure CI passes** (all tests and linting)
4. **Request review** from maintainers
5. **Address feedback** promptly and professionally
6. **Squash commits** if requested (we may do this when merging)

### PR Checklist

- [ ] Code follows project style guidelines
- [ ] Tests added/updated and passing
- [ ] Documentation updated
- [ ] Commits follow commit guidelines
- [ ] No breaking changes (or documented if necessary)
- [ ] If the base, the Postgres major or glibc changed, the migration is described

## Contributor License Agreement

Before we can merge your first pull request you must sign our Contributor License Agreement. A bot posts the agreement on your pull request; reply with the statement it asks for.

Everything here is under the **Apache License 2.0**. See [LICENSE](LICENSE).

Your contribution is licensed under that same license. You keep the copyright in what you
write; the agreement is a license grant, not an assignment.

## Questions?

If you have questions about contributing, please:
- Check existing documentation
- Search closed issues
- Ask in GitHub Discussions
- Contact us at contact@ainvirion.com

---

Thank you for contributing to OpenAgenticFramework!
