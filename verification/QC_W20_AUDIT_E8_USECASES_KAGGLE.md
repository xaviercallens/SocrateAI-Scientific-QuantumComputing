# QC-W20 — Audit E8 / cas d'usage quantiques / campagne Kaggle

Produit par l'agent principal à partir de trois sous-audits en lecture seule (statiques, sans exécution de Rust's package manager

Usage: cargo [+toolchain] [OPTIONS] [COMMAND]
       cargo [+toolchain] [OPTIONS] -Zscript <MANIFEST_RS> [ARGS]...

Options:
  -V, --version                  Print version info and exit
      --list                     List installed commands
      --explain <CODE>           Provide a detailed explanation of a rustc error message
  -v, --verbose...               Use verbose output (-vv very verbose/build.rs output)
  -q, --quiet                    Do not print cargo log messages
      --color <WHEN>             Coloring [possible values: auto, always, never]
  -C <DIRECTORY>                 Change to DIRECTORY before doing anything (nightly-only)
      --locked                   Assert that `Cargo.lock` will remain unchanged
      --offline                  Run without accessing the network
      --frozen                   Equivalent to specifying both --locked and --offline
      --config <KEY=VALUE|PATH>  Override a configuration value
  -Z <FLAG>                      Unstable (nightly-only) flags to Cargo, see 'cargo -Z help' for
                                 details
  -h, --help                     Print help

Commands:
    build, b    Compile the current package
    check, c    Analyze the current package and report errors, but don't build object files
    clean       Remove the target directory
    doc, d      Build this package's and its dependencies' documentation
    new         Create a new cargo package
    init        Create a new cargo package in an existing directory
    add         Add dependencies to a manifest file
    remove      Remove dependencies from a manifest file
    run, r      Run a binary or example of the local package
    test, t     Run the tests
    bench       Run the benchmarks
    update      Update dependencies listed in Cargo.lock
    search      Search registry for crates
    publish     Package and upload this package to the registry
    install     Install a Rust binary
    uninstall   Uninstall a Rust binary
    ...         See all commands with --list

See 'cargo help <command>' for more information on a specific command./Lake version 5.0.0-src+5045d00 (Lean version 4.34.1)

USAGE:
  lake [OPTIONS] <COMMAND>

COMMANDS:
  new <name> <temp>     create a Lean package in a new directory
  init <name> <temp>    create a Lean package in the current directory
  build <targets>...    build targets
  query <targets>...    build targets and output results
  exe <exe> <args>...   build an exe and run it in Lake's environment
  check-build           check if any default build targets are configured
  test                  test the package using the configured test driver
  check-test            check if there is a properly configured test driver
  lint                  lint the package
  check-lint            check if there is a properly configured lint driver
  clean                 remove build outputs
  shake                 minimize imports in source files
  env <cmd> <args>...   execute a command in Lake's environment
  lean <file>           elaborate a Lean file in Lake's context
  update                update dependencies and save them to the manifest
  pack                  pack build artifacts into an archive for distribution
  unpack                unpack build artifacts from an distributed archive
  upload <tag>          upload build artifacts to a GitHub release
  cache                 manage the Lake cache
  script                manage and run workspace scripts
  scripts               shorthand for `lake script list`
  run <script>          shorthand for `lake script run`
  translate-config      change language of the package configuration
  serve                 start the Lean language server

BASIC OPTIONS:
  --version             print version and exit
  --help, -h            print help of the program or a command and exit
  --dir, -d=file        use the package configuration in a specific directory
  --file, -f=file       use a specific file for the package configuration
  -K key[=value]        set the configuration file option named key
  --old                 only rebuild modified modules (ignore transitive deps)
  --rehash, -H          hash all files for traces (do not trust `.hash` files)
  --update              update dependencies on load (e.g., before a build)
  --packages=file       JSON file of package entries that override the manifest
  --reconfigure, -R     elaborate configuration files instead of using OLeans
  --keep-toolchain      do not update toolchain on workspace update
  --allow-empty         accept bare builds with no default targets configured
  --no-build            exit immediately if a build target is not up-to-date
  --no-cache            build packages locally; do not download build caches
  --try-cache           attempt to download build caches for supported packages
  --json, -J            output JSON-formatted results (in `lake query`)
  --text                output results as plain text (in `lake query`)

OUTPUT OPTIONS:
  --quiet, -q           hide informational logs and the progress indicator
  --verbose, -v         show trace logs (command invocations) and built targets
  --ansi, --no-ansi     toggle the use of ANSI escape codes to prettify output
  --log-level=lv        minimum log level to output on success
                        (levels: trace, info, warning, error)
  --fail-level=lv       minimum log level to fail a build (default: error)
  --iofail              fail build if any I/O or other info is logged
                        (same as --fail-level=info)
  --wfail               fail build if warnings are logged
                        (same as --fail-level=warning)


See `lake help <command>` for more information on a specific command./ par les sous-agents). Non vérifié par un agent distinct ; aucun palier promu. Prereg : `prereg/QC-W20-AUDIT-E8-USECASES-KAGGLE.json` (tag local `prereg/qc-w20`).

## Fait dans ce lot
| Élément | Résultat |
|---|---|
| H1 — optimalité E8 à large plage | `solvers/astrolabe_qec/rust_nostd/tests/wide_range_optimality_w20.rs` : 2 307 entrées (y ∈ [-64, 64]⁸, classes d'égalité, extrêmes) contre un oracle exhaustif par fenêtre ; **0 violation, 0 écart `dist_sq_s4`**. Contrôle négatif (sortie corrompue) détecté. *proposed tier N (awaiting review)* |
| H2 — lint de formulation | `scripts/lint_forbidden_wording.py`. 5 occurrences hors citation dans `docs/` (surtout `QC_STREAM1_BRAINSTORM.md`, affirmations « guarantees » plus fortes qu'un palier A-cond) : reformulées. 5 occurrences restantes dans les en-têtes Lean (« 0 axiome », « garanti ») : **non modifiées** (énoncés/fichiers Lean figés), à traiter par `T1-Lean-Prover`. |
| Contrôle négatif thêta (Q5-03) | Coefficient N₄ de Leech décalé de 1 : le script est rejeté (`out_theta_mutant.txt`) ; script non muté inchangé. |
| H3 — constantes divergentes | Consigné en `LL-36`, **non réconcilié** (aucune source tranchante lue ici). |

## Constats non traités (backlog classé)
**E8** : largeurs entières divergentes (Lean `Int`, Rust `i32`, RTL `signed[15:0]` : pas de précondition de plage documentée) ; absence de parité RTL↔Rust dans `cargo test`/CI (la comparaison iverilog n'est que dans `rtl/run_fpga_flow.py`) ; masque `&3` silencieux dans `preweight_cat_llr_shifts` ; test de latence écrivant un reçu comme effet de bord ; théorèmes de détection de saut possiblement limités à des instances.
**Cas d'usage** : modèle de bit-flip du chat différent dans 4 fichiers ; seuil de phase-flip 0,013 (Rust, arXiv:2302.06639 Eq. 4 selon l'auditeur, **non revérifié ici**) contre 0,00113 (harnais Python) ; ratios κ1/κ2 sans source (1e-5 à 5e-3) ; démo 60 s étiquetée « tier B / N » globalement alors que Card A est une simulation (N) ; seuil 85 % (script) contre « > 90 % » (README) ; aucun test CI sur la démo. *Vérifié ici :* le soupçon d'erreur de signe (ligne 316 du harnais) est en fait l'exemple volontairement rejeté d'une paire (chosen/rejected), mais sans commentaire l'indiquant.
**Kaggle** : aucune soumission réelle ; fidélités ETH25 mesurées contre une vérité synthétique produite par le producteur (émulation, pas performance sur données cachées) ; contrôle de fuite non indépendant du code producteur, sur texte brut (difflib) ; AUROC de longueur sur 24 échantillons ; seuils val ≥ 16 / test_ext ≥ 16 non testés pour ce shard ; rapport kickmix en flottant (tier N plutôt que B) ; chiffres de tête du README sans étiquette de palier.

## Améliorations proposées (ordre valeur/effort)
1. Module commun `cat_noise_models` (Python + Rust) avec table de constantes sourcées + test de parité sur ≈ 20 points.
2. Étiquettes de palier par carte dans la démo et le README ; test de fumée de la démo en CI (skip si qutip/dynamiqs absents).
3. Parité RTL↔Rust dans `cargo test` avec vecteurs d'égalité et de saturation ; documenter ou élargir la plage d'entrée.
4. Vérificateur de fuite indépendant (AST normalisé / MinHash) sur les 88 triplets ; ≥ 32 tâches à contre-exemples ; évaluation ETH25/kickmix sur ≥ 5 graines scellées.
5. Étendre le lint aux en-têtes Lean via `T1-Lean-Prover`.
