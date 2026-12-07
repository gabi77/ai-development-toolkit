# PHP runtimes / Runtimes PHP (v4.4.0)

## Select a trusted development runtime

Host PHP remains the default for backwards compatibility. Auto mode detects the host executable and shows local Compose file candidates, but does not guess which service or container to trust. Choose Docker or Compose explicitly. No root privileges are requested and the toolkit never changes Docker socket permissions.

From the installed project:

```bash
python3 .ai-toolkit/runtime/cli.py php-detect
python3 .ai-toolkit/runtime/cli.py php-detect --php-runtime compose --php-service php --php-workdir /app
python3 .ai-toolkit/runtime/cli.py php-detect --php-runtime compose --php-service php --php-workdir /app --probe
python3 .ai-toolkit/runtime/cli.py quality-run --checks lint,phpstan,php-cs-fixer --php-runtime compose --php-service php --php-workdir /app
python3 .ai-toolkit/runtime/cli.py quality-run --checks lint,phpstan,php-cs-fixer --php-runtime compose --php-service php --php-workdir /app --execute
```

For a standalone already-running container, replace the Compose selection with `--php-runtime docker --php-container NAME --php-workdir /app`. The service/container names and workdir are examples, not defaults. With multiple Compose files, use `--compose-file compose.yaml` to select one relative project file. Only a single selected file and one running service replica are supported; Compose overrides and custom project-name selections are not resolved. Use the explicit Docker container option in those cases.

The same options work with environment and doctor.py (add --probe for observed container PHP), and workspace-quality. For workspace-quality, the container must bind-mount the exact isolated worktree; a mount of the original project is refused. The legacy quality command remains host-only. Select the checks relevant to the installed stack; auto may also recommend separate infrastructure checks. The installer does not install PHP or Docker.

## Execution

Container mode supports Linux system Docker via the local unix:///var/run/docker.sock endpoint. Docker Desktop, rootless/custom sockets and remote contexts are not supported in this initial adapter. No daemon contact is made for PHP container previews. Explicit --probe or --execute resolves the existing running container, checks its ID, verifies an exact bind mount from the local project root to the selected workdir and rejects nested source/config mounts. A separate vendor mount is permitted. It then observes PHP_VERSION with a fixed CLI command. Known Composer PHP constraint mismatches block checks; an unresolved declaration is reported separately. An unavailable container or missing tool never falls back to the host.

| Check | Container behavior |
| --- | --- |
| lint | Sends each bounded tracked PHP/PHTML file snapshot via stdin to PHP -n -l; never executes application code |
| phpunit | Runs existing vendor/bin/phpunit |
| phpstan | Runs existing vendor/bin/phpstan analyse |
| php-cs-fixer | Dry-run, diff, no cache |
| composer-platform | Existing Composer check-platform-reqs, no plugins/scripts |
| composer-audit | Explicit --allow-network required; no plugins/scripts |

The vendor tools can exist only in the container. PHP lint uses the actual host source bytes; other tools use the mounted project and their existing configuration. Dependencies in an independently mounted vendor directory may differ from the host. This is not a full dependency solver or proof of production compatibility. To validate minimum and production PHP versions separately, use separately reviewed test containers or CI jobs.

No container creation, startup, pull, build, installation, privileged exec, shell wrapper or automatic fallback. Container tools can still execute project code, load configuration, write caches, access services or use network permissions already granted to the container. --allow-network gates explicit dependency audits, not the container's actual egress. Use only a trusted disposable test environment without real credentials or production services. A client timeout is not a guaranteed cancellation of a running container process. Reports omit raw stdout and stderr but include local paths and selected runtime evidence.

## Résumé français

Si PHP existe uniquement dans Docker, choisir le conteneur ou service Compose explicitement. Les modes --probe et --execute vérifient le montage exact du projet et la version réellement exécutée. Une incompatibilité de version connue bloque le contrôle. Aucun téléchargement, démarrage de service ou installation automatique. Les scripts PHP de validation peuvent toutefois exécuter du code du projet ; utiliser un environnement de test autorisé et isolé. Les tests de CI valident les contrats de l'adaptateur Docker à l'aide de simulations ; un essai réel sur le conteneur du projet reste nécessaire.

Official references: [Docker exec](https://docs.docker.com/reference/cli/docker/container/exec/), [Compose ps](https://docs.docker.com/reference/cli/docker/compose/ps/).
