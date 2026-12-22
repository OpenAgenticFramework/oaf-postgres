# Support

`oaf-postgres` is open source under Apache-2.0. This page says where to ask, what is supported, and
what this image deliberately does not do.

## Where to ask

| You want to | Go to |
|---|---|
| Report a bug in this image | An issue on this repository |
| Report a bug in Postgres or pgvector | Upstream. This repository packages them and does not patch them |
| Ask how something works | A discussion, or an issue labelled `question` |
| Report a security problem | **Do not open an issue.** See [`SECURITY.md`](SECURITY.md) |
| Propose a change | An issue first, then a pull request. See [`CONTRIBUTING.md`](CONTRIBUTING.md) |

## What is supported

Community support, on a best-effort basis, through the issue tracker. There is no service-level
agreement and no response-time commitment. Nobody is on call.

Supported configuration: the published image, pinned by digest, used as the database for an
OpenAgenticFramework installation. It is a thin layer over the official `postgres` image, so it
works anywhere that image does, and anything outside that use is welcome to file an issue — please
say what you were doing.

## What this does not do

Stated plainly, because finding out later is worse.

- **It does not upgrade the extension in a database that already exists.** Pulling a newer image
  leaves `pg_extension.extversion` where bootstrap left it until something runs
  `ALTER EXTENSION vector UPDATE`. See
  [oaf-api#163](https://github.com/OpenAgenticFramework/oaf-api/issues/163).
- **It does not reach zero known criticals, and cannot.** Of the four it carries, three have no
  published Debian fix for any suite and the fourth is upstream's to rebuild. See
  [`SECURITY.md`](SECURITY.md) and `security/image-baseline.json`.
- **It is not hardened for direct exposure to the internet.** It expects a private network.
- **It does not back anything up, and it does not tune anything.** Configuration, storage and
  backups belong to whoever deploys it.
- **It tracks one Postgres major version at a time.** There is no multi-version matrix, and a major
  upgrade is a migration rather than a tag change.

If something here is out of date, that is a bug worth filing.

## Commercial support

None is offered today. If that changes it will be announced in the repository, and it will never
move a feature out of this one.
