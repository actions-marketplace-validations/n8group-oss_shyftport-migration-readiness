# Shyftport GitLab Migration Readiness

How many GitLab projects need a separate migration rehearsal? Run this free GitHub Action against a GitLab inventory CSV. It counts large repositories, reported LFS usage, archived and empty projects, and missing size data. When available, it also flags CI configuration, submodules and open merge requests.

**No API credentials or Shyftport account required.** The analyzer runs offline. It prints aggregate counts to the log and job summary. Keep real inventories in a private workspace. Never attach them to a public issue.

## Try it locally

With Python 3.10 or later, run `python3 assess.py sample.csv` from this repository. The three synthetic projects include one archived project, one empty project and one active repository with LFS and open reviews. Run `python3 -m unittest` to check both input formats.

## Use in GitHub Actions

Generate the CSV in an earlier step or place it in a trusted private workspace. For a demo, copy [sample.csv](sample.csv) into your repository as `inventory.csv`.

```yaml
name: Migration assessment
on: workflow_dispatch
permissions:
  contents: read
jobs:
  readiness:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
        with:
          persist-credentials: false
      - uses: n8group-oss/shyftport-migration-readiness@afb76b6b352f25ac7bffd21d9de7d16ce810d0da
        id: readiness
        with:
          inventory: inventory.csv
      - uses: actions/upload-artifact@v4
        with:
          name: migration-readiness
          path: ${{ steps.readiness.outputs.report }}
          retention-days: 7
```

The required `inventory` input is a UTF-8 CSV inside the workspace. The `report` output is the absolute path of a Markdown file. The optional upload step stores only the report in GitHub. Omit that step if counts should stay in the job log and summary.

## Input and interpretation

| Source | Required columns | Optional checks |
|---|---|---|
| [GitLab Discovery](https://github.com/n8group-oss/gl_discovery) | `archived`, `empty_repo`, `repo_size_bytes` | `lfs_objects_size_bytes` |
| Extended inventory | `archived`, `empty_repo`, `repo_MB` | `lfs_MB`, `has_ci_file`, `has_submodules`, `mrs_open` |

Use one row per project. Extended sizes are whole MiB. A zero in this format can mean rounding or missing data. The report treats it as unconfirmed. The 1 GiB threshold is a planning heuristic. It is not a GitHub import limit. Scope counts prioritize archived over empty. Other checks overlap and include every row.

A CSV cannot verify Git objects, branch or tag parity, pipeline complexity or permission mappings. Rehearse a representative migration and verify each of those separately.

[Plan a GitLab to GitHub migration with Shyftport](https://shyftport.dev/en/gitlab-to-github-migration?utm_source=github&utm_medium=action&utm_campaign=readiness) · [Report an issue](https://github.com/n8group-oss/shyftport-migration-readiness/issues)
