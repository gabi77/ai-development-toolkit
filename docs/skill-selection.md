# Skill selection and collision management / Sélection des skills (v4.6.0)

## Choose the installation scope

The repository retains all 18 canonical skills. A fresh installation defaults to all skills for compatibility. Use an allowlist or an exclusion list to reduce the set. Selection applies to canonical skills and all selected engine copies together.

```bash
python3 scripts/install.py /path/to/project --engines claude --skills project-discovery,unit-testing,dependency-audit
python3 scripts/install.py /path/to/project --engines claude --exclude-skills security-review,seo-geo-audit,cross-review,jira-ticket,release-management,project-memory
python3 scripts/install.py /path/to/project --engines claude --skills none
```

The commands preview only. Add --apply after reviewing the inventory and the proposed writes. Use --skills all to reselect all available skills. --skills none explicitly selects zero skills; agents and other legacy components remain installed. The manifest retains the selected names and any user-declared external names on update. Exclusions apply to the current selection. Since v5.0.0, use the [modular layout](modular-layout.md) guide for central paths and independent agent/module selection.

## Inspect collisions

```bash
python3 .ai-toolkit/runtime/cli.py skill-inventory
python3 .ai-toolkit/runtime/cli.py skill-inventory --known-skill-names security-review,code-review,claude-seo
python3 .ai-toolkit/runtime/cli.py skill-inventory --exclude-skills security-review,seo-geo-audit,cross-review
```

The inventory reads only the project skill roots for selected clients and flat Markdown commands under .claude/commands. It checks directory names and simple bounded SKILL.md frontmatter names, without executing instructions. Known personal, plugin or built-in names can be supplied manually using --known-skill-names on installation or inspection. A name collision or occupied selected path blocks application, including --force. Extra unmanaged files within selected managed skill directories also block application. Existing managed mirrors are not treated as separate duplicate skills. Unrecognized headers, symlinks and uninspected scopes are reported or refused as appropriate. The bounded metadata parser is not a full YAML parser. Review unresolved entries before applying.

| Possible overlap | Suggested decision |
| --- | --- |
| security-review vs Claude Code /security-review | Verify host command availability; exclude the toolkit skill if redundant |
| seo-geo-audit vs claude-seo | Keep the tool suited to the project |
| cross-review vs /code-review | Compare scope, provider costs and consent |
| project-memory vs Claude-Mem or existing memory | Avoid unnecessary capture |
| architecture-mapping vs Understand Anything or Floorplan | Select the useful architecture approach |

These are explicit heuristics, not semantic equivalence, proof of installation or verified precedence. See the [Claude Code command reference](https://code.claude.com/docs/en/commands). The tool does not read personal home directories, plugin caches, nested command namespaces or live host settings; use the host's available-command and skill inventory separately.

## Update without accidental removal

On an existing installation, deselecting a previously installed skill (or an engine) can leave native files active. The installer refuses to apply while deselected managed skill files remain. Work on a clean branch, review the RETAIN and REVIEW REQUIRED entries, preserve any customized content, and move/remove the relevant managed files manually outside discovery paths before retrying. Never remove unrelated external skills. No automatic rename, deletion, precedence change or client setting change is performed.

## Audit scope

Repository validation still requires all 18 canonical skills and both complete mirrors, independent of any installation manifest. In an installed project with a selection-aware manifest, security-scan checks the complete selected toolkit skill directories and required selected engine mirrors. Additional unrelated external skills are not included in that audit. Extra or missing files inside the selected directories fail validation. A zero-skill selection is not a successful security audit; --require-skill-audit refuses an empty payload. Review external skills separately with skill-audit and review their dependencies, permissions and provenance.

## Résumé français

Sélectionner les skills utiles, déclarer les noms connus des extensions personnelles, puis vérifier les collisions et les recouvrements possibles avant installation. Un conflit de nom avéré bloque même --force ; les extensions existantes sont conservées. La détection des doublons fonctionnels reste indicative et ne détermine pas les priorités de chargement réelles de Claude ou Codex. Pour désactiver des skills déjà installés, déplacer ou retirer manuellement les fichiers gérés concernés, après sauvegarde et vérification. La CI du dépôt audite toujours tous les skills ; l'audit d'un projet personnalisé ne certifie pas les extensions tierces.
