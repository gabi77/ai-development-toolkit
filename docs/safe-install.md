# Safe installation / Installation non destructive

## Preview and apply

From a clean feature branch of the target project, with a separate toolkit checkout:

```bash
python3 scripts/install.py /path/to/project --profile auto --engines claude
python3 scripts/install.py /path/to/project --profile auto --engines claude --apply
python3 scripts/doctor.py /path/to/project
```

For an existing manifest, use update.py and preserve the selected engines and profiles unless explicitly changing them. The preview does not write files, install external packages, or activate hooks/MCP. Review every ADD, MERGE, UPDATE, RETAIN and CONFLICT entry.

## Ownership and merge rules

| File | Policy |
| --- | --- |
| New root CLAUDE.md or AGENTS.md | Created and tracked in the manifest |
| Unmodified previously managed root document | Updated when required |
| Existing or locally changed CLAUDE.md | Preserve original bytes; append a missing standalone @AGENTS.md import |
| Existing or locally changed AGENTS.md | Preserve original bytes; when needed append a reference to separately managed .ai-toolkit/AGENTS.md |
| Project-owned root documents | Not claimed in managed checksums |
| Pre-existing identical non-managed files | Preserved without silent ownership adoption |
| Modified memory notes | Preserved |
| Other unmanaged conflicts | Abort, including with --force |
| Other previously managed conflicts | Abort by default; --force --apply explicitly authorizes replacement |

The root instruction file remains project-owned once customized. Generic toolkit guidance does not supersede project-specific constraints. Claude can follow the Markdown import; other agents must read the referenced file when relevant. Existing standalone imports are not duplicated; fenced examples do not count as active imports. Ambiguous unclosed code fences or invalid UTF-8 require manual reconciliation. This is not a full Markdown parser.

Original instruction bytes are backed up before each merge in .ai-toolkit/state/backups/<filename>.<sha256>, with mode 0600. The state directory contains a Git ignore file. Keep backups private and outside the public web root. Git ignore does not protect files that are already tracked or deliberately added; check the target repository and web server configuration. The installer cannot guarantee deployment confidentiality. Existing file permissions are preserved; new files are owner-readable/writable by default.

## Recovery

Writes are individually atomic. On ordinary I/O or validation errors during writing, the installer attempts to restore the previous bytes and permission bits, remove newly written files and remove empty directories created by the attempt. The manifest is written last. If any rollback fails, the error lists affected paths; do not rerun with --force before inspecting the result. A killed process, power loss, concurrent writer or failed rollback is not covered by a crash-safe transaction. Work in a clean Git branch with an independent backup and without simultaneous installs/edits.

## En français

Les documents CLAUDE.md et AGENTS.md propres au projet ne sont jamais remplacés par des consignes génériques, même avec --force. Les imports manquants sont ajoutés sans dupliquer les imports autonomes déjà présents ; le texte initial reste intact. Lorsque AGENTS.md est personnalisé, la documentation générique du toolkit est conservée séparément dans .ai-toolkit/AGENTS.md. Les fichiers d’origine sont sauvegardés localement avant fusion. Les fichiers identiques préexistants ne sont pas automatiquement déclarés gérés.

--force est limité aux conflits sur les fichiers déjà gérés, hors documents d’instructions personnalisés et notes de mémoire. En cas de conflit avec un fichier du projet, rapprocher les contenus manuellement. En cas d'erreur d'écriture, le retour arrière est effectué dans la mesure du possible ; aucune garantie de restauration après un arrêt brutal ou en présence d'écritures concurrentes.

Depuis la v5.0.0, une nouvelle installation peut centraliser ses composants avec --layout central ; les installations existantes conservent leur disposition. Voir [architecture modulaire](modular-layout.md). Depuis la v4.6.0, la sélection des skills et les collisions sont contrôlées avant écriture ; voir [le guide de sélection](skill-selection.md).

## Layout migration / Migration de disposition

See the [assisted migration guide](migration.md) / [guide de migration en français](migration.fr.md). The existing layout guard remains unchanged; do not use --force or remove a manifest to bypass it.
